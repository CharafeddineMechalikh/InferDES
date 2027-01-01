"""Compare the subtracted prefill time with the two direct measurements in direct/.

    python analysis/direct_check.py

Rule fixed before the runs: the subtraction is accepted on a GPU if it is within 5% of the timed prefill step,
as the median over the 14 configurations. The models are then scored on the timed step; that part was added after.
Writes tables/DIRECT.md and direct_prefill.csv.
"""
import csv
import json
import statistics as st

import roofline
from common import FIT_SET, ROOT, new_runs, november, timing_rows
from corrected import remove_step
from evaluate import metrics, table

LIMIT_PCT = 5


def load(path):
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    if not lines[-1].get("finished"):
        raise SystemExit(f"{path} is incomplete")
    groups, extra = {}, []
    for r in lines[1:-1]:
        if r["warmup"]:
            decode = sum(n for name, n in r["graph_steps"].items() if name.startswith("decode"))
            requests = r["phases"]["request"]["units"] + len(r["steps"])
            extra.append((decode - (512 if "generate" in r["phases"] else 0)) / requests)
        else:
            groups.setdefault((r["batch"], r["prompt"]), []).append(r)
    return lines[0], groups, extra


def per_unit(r, name):
    p = r["phases"][name]
    return (p["t1"] - p["t0"]) / p["units"], (p["energy_mj_end"] - p["energy_mj_start"]) / 1e3 / p["units"]


def compare(folder):
    header, default, extra = load(folder / "async.jsonl")
    _, sync, none = load(folder / "sync.jsonl")
    if set(extra) != {1.0} or set(none) != {0.0}:
        raise SystemExit(f"{folder.name}: extra decode steps per request: async {set(extra)}, sync {set(none)}")
    if any(s[3] != 1 for trials in default.values() for r in trials for s in r["steps"]):
        raise SystemExit(f"{folder.name}: a one-token request did not take exactly two engine steps")
    rows = []
    for (batch, prompt), trials in sorted(default.items()):
        request = st.fmean(per_unit(r, "request")[0] for r in trials)
        decode = st.fmean((per_unit(r, "generate")[0] - per_unit(r, "request")[0]) / 511 for r in trials)
        step = st.fmean(st.median(s[1] for s in r["steps"]) for r in trials)
        extra_step = st.fmean(st.median(s[2] for s in r["steps"]) for r in trials)
        seconds, joules = (st.fmean(per_unit(r, "request")[i] for r in sync[batch, prompt]) for i in (0, 1))
        rows.append({"gpu": header["device_key"], "batch": batch, "prompt_tokens": prompt, "request_ms": 1e3 * request,
                     "decode_ms": 1e3 * decode, "extra_step_ms": 1e3 * extra_step, "subtracted_ms": 1e3 * (request - decode), "timed_step_ms": 1e3 * step,
                     "sync_request_ms": 1e3 * seconds, "subtracted_vs_step_pct": 100 * ((request - decode) / step - 1),
                     "sync_vs_step_pct": 100 * (seconds / step - 1), "sync_prefill_w": joules / seconds})
    return header, rows


def main():
    rows, summary, scores, old, scored = [], [], [], november(), new_runs(ROOT / "results")[0]
    held_out = {(c["batch"], c["prompt_tokens"]) for c in json.loads((ROOT / "plans/grid.json").read_text())["configs"] if c["block"] == "B"}
    for folder in sorted(p for p in (ROOT / "direct").glob("*/") if (p / "sync.jsonl").exists()):
        header, mine = compare(folder)
        rows += mine
        gpu, uuid = header["device_key"], header["device"]["uuid"]
        if uuid in old or uuid in scored:
            raise SystemExit(f"{uuid} was measured before")
        fit = [r for b in old.values() if b["gpu"] == gpu and b["set"] == FIT_SET for r in timing_rows(remove_step(b["cells"]))]
        for model in ("M1", "M2"):
            k = roofline.fit(model, fit)
            for name, keep in (("held out", lambda key: key in held_out), ("1 x 128", lambda key: key == (1, 128))):
                pairs = [(roofline.predict(k, "prefill", r["batch"], r["prompt_tokens"]), r["timed_step_ms"] / 1e3)
                         for r in mine if keep((r["batch"], r["prompt_tokens"]))]
                scores.append({"gpu": gpu, "model": model, "configurations": name, **metrics(pairs)})
        gap = [r["subtracted_vs_step_pct"] for r in mine]
        # The InferDES recipe takes phi from the single 2,048-token prefill.
        flops, _ = roofline.work("prefill", 1, 2048)
        phi = {name: flops / next(r[name] for r in mine if (r["batch"], r["prompt_tokens"]) == (1, 2048)) * 1e3
               for name in ("timed_step_ms", "subtracted_ms")}
        summary.append({"gpu": header["device_key"], "board": header["device"]["uuid"],
                        "median_gap_pct": st.median(map(abs, gap)), "worst_gap_pct": max(gap, key=abs),
                        "sync_median_gap_pct": st.median(abs(r["sync_vs_step_pct"]) for r in mine),
                        "sync_worst_gap_pct": max((r["sync_vs_step_pct"] for r in mine), key=abs),
                        "accepted": st.median(map(abs, gap)) <= LIMIT_PCT,
                        "phi_timed_step_tflops": phi["timed_step_ms"] / 1e12, "phi_subtracted_tflops": phi["subtracted_ms"] / 1e12})
    with (ROOT / "tables/direct_prefill.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    with (ROOT / "tables/direct_scores.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, scores[0].keys())
        writer.writeheader()
        writer.writerows(scores)
    (ROOT / "tables/DIRECT.md").write_text("\n".join(
        ["# Direct prefill check", "", "One new board per GPU. The timed step is the first engine step: scheduling, prefill of the whole batch and sampling. "
         "`extra_step_ms` is the discarded decode step, timed on its own. The sync request has no extra step but includes adding "
         "requests and handling output. It is also slower where its clocks are lower, because its requests run back to back.",
         f"The subtraction is accepted if its median gap to the timed step is at most {LIMIT_PCT}%.", "",
         table(summary, list(summary[0])), "", "## Models fitted on corrected November data, scored on the timed step", "",
         table(scores, list(scores[0])), "", "## By configuration", "", table(rows, list(rows[0])), ""]))
    print((ROOT / "tables/DIRECT.md").read_text())


if __name__ == "__main__":
    main()
