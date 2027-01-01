"""Second round: predictions fixed before the runs, and their scores.

    python analysis/round2.py --freeze    write frozen2/ (once, before the first rental)
    python analysis/round2.py --check     confirm that nothing in frozen2/ changed
    python analysis/round2.py             score round2/ and write tables/ROUND2.md and round2_*.csv

Models. "no overhead": the corrected InferDES fit. "small overhead": the same beta, with phi and a prefill overhead
fitted without the 1 x 128 prompt. "cache settings": "no overhead" with InferDES's two cache settings for decode.
All are fitted on the four November boards per GPU. Qwen2.5-7B uses the Llama-3.1-8B values unchanged.

Rules, fixed before the runs:
1. Subtraction: accepted on a GPU if the subtracted prefill is within 5% of the timed step, as the median over boards and configurations.
2. Small overhead: supported on a GPU if its prefill error on the eight new configurations is lower on every board,
   and lower by at least 1 percentage point on average.
3. Cache settings: supported on a GPU if they lower the decode error on the five long configurations not measured before
   on every board, and do not raise the error on the eight new short ones by more than 1 point on average.
4. Second model: the values carry over to a GPU if prefill, decode and request energy errors are each at most 10%.
   1 x 128 is left out of the prefill error and reported on its own, because it is already known to fail.
A board is left out only if a run is incomplete, was measured before, or its step counts are wrong, never because of its result.
"""
import csv
import hashlib
import io
import json
import statistics as st
import sys

import roofline
from common import FIT_SET, GPUS, ROOT, november, timing_rows
from corrected import remove_step
from evaluate import metrics, table
from followup import SHORT, fit_context, fit_overhead

FROZEN, PLAN = ROOT / "frozen2", json.loads((ROOT / "plans/round2.json").read_text())
INPUTS = ("ROUND2-PLAN.md", "plans/round2.json", "plans/grid.json", "plans/long.json", "harness/round2.py", "harness/direct_prefill.py",
          "harness/measure_gpu_energy.py", "harness/requirements.txt", "analysis/round2.py", "analysis/roofline.py", "analysis/common.py",
          "analysis/corrected.py", "analysis/evaluate.py", "analysis/followup.py", "data/november_boards.csv")
# parameters, layers, query dimension, cache bytes per token
ARCH = {"llama": (roofline.PARAMETERS, roofline.LAYERS, roofline.QUERY_DIMENSION, roofline.KV_BYTES),
        "qwen": (7_615_616_512, 28, 3584, 2 * 28 * 4 * 128 * 2)}
NEW, ANCHORS = ([tuple(c) for c in PLAN[k]] for k in ("new", "anchors"))
SEEN_LONG = {(16, 2048), (8, 8192), (16, 8192)}
OUTPUT = PLAN["output_tokens"]


def predict(k, arch, phase, batch, prompt):
    params, layers, query, kv = ARCH[arch]
    if phase == "prefill":
        flops = batch * (2 * params * prompt + 2 * layers * query * prompt * (prompt + 1))
        return max(flops / k["phi"], (2 * params + kv * batch * prompt) / k["beta"]) + k["overhead_prefill"]
    context = batch * (prompt + OUTPUT // 2)
    moved = 2 * params + kv * (k["read_fraction"] * context + batch) + k["extra_bytes"] * batch
    return max((2 * params * batch + 4 * layers * query * context) / k["phi"], moved / k["beta"])


def coefficients():
    out = {}
    for gpu in GPUS:
        fit = [remove_step(b["cells"]) for b in november().values() if b["gpu"] == gpu and b["set"] == FIT_SET]
        base = roofline.fit("M1", [r for c in fit for r in timing_rows(c)])
        small = fit_overhead(fit, base["beta"], SHORT)
        fraction, extra = fit_context(fit, base["beta"])
        plain = {"read_fraction": 1.0, "extra_bytes": 0.0}
        out[gpu] = {"no overhead": {**base, **plain}, "small overhead": {**small, **plain},
                    "cache settings": {**base, "read_fraction": fraction, "extra_bytes": extra},
                    "watts": dict(zip(("prefill", "decode"), roofline.fit_power(fit)))}
    return json.loads(json.dumps(out), parse_float=lambda x: float(f"{float(x):.9g}"))


def build():
    found, text = coefficients(), io.StringIO()
    out = csv.writer(text, lineterminator="\n")
    out.writerow(["gpu", "stage", "batch", "prompt_tokens", "phase", "model", "predicted_ms"])
    for gpu in GPUS:
        for stage in ("short", "long", "qwen"):
            for batch, prompt in PLAN["stages"][stage]["configs"]:
                for phase, models in (("prefill", ("no overhead", "small overhead")), ("decode", ("no overhead", "cache settings"))):
                    for model in models:
                        if phase == "prefill" and batch * prompt > 32768:
                            continue
                        value = predict(found[gpu][model], "qwen" if stage == "qwen" else "llama", phase, batch, prompt)
                        out.writerow([gpu, stage, batch, prompt, phase, model, f"{1e3 * value:.7g}"])
    files = {"coefficients.json": json.dumps(found, indent=1) + "\n", "predictions.csv": text.getvalue()}
    sums = [(hashlib.sha256(v.encode()).hexdigest(), f"frozen2/{k}") for k, v in files.items()]
    sums += [(hashlib.sha256((ROOT / n).read_bytes()).hexdigest(), n) for n in INPUTS]
    files["SHA256SUMS"] = "".join(f"{h}  {n}\n" for h, n in sums)
    return files


def changed():
    return [n for n, text in build().items() if not (FROZEN / n).exists() or (FROZEN / n).read_text() != text]


def load(path):
    """Header, idle watts, and {(batch, prompt): seconds and joules} of one stage. Raises ValueError if it cannot be used."""
    lines = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    if not lines or not lines[-1].get("finished"):
        raise ValueError(f"{path.name} is incomplete")
    head, idle, groups = lines[0], None, {}
    for r in lines[1:-1]:
        if "idle" in r:
            p = r["idle"]
            idle = (p["energy_mj_end"] - p["energy_mj_start"]) / 1e3 / (p["t1"] - p["t0"])
        elif r["warmup"]:
            decode = sum(n for name, n in r["graph_steps"].items() if name.startswith("decode"))
            full = OUTPUT if "generate" in r["phases"] else 0
            expected = r["phases"]["request"]["units"] + len(r["steps"]) if head["engine"] == "async" else 0
            if decode - full != expected or r["graph_steps"].get("decode_eager"):
                raise ValueError(f"{path.name} {r['batch']} x {r['prompt']}: unexpected step counts {r['graph_steps']}")
        else:
            if any(s[3] != 1 for s in r["steps"]):
                raise ValueError(f"{path.name}: a one-token request did not take two engine steps")
            groups.setdefault((r["batch"], r["prompt"]), []).append(r)
    if {k: len(v) for k, v in groups.items()} != {tuple(c): PLAN["trials"] for c in PLAN["stages"][head["stage"]]["configs"]}:
        raise ValueError(f"{path.name}: configurations or trials are missing")

    def unit(r, name):
        p = r["phases"][name]
        return (p["t1"] - p["t0"]) / p["units"], (p["energy_mj_end"] - p["energy_mj_start"]) / 1e3 / p["units"]

    cells = {}
    for key, trials in groups.items():
        c = cells[key] = {"rs": st.fmean(unit(r, "request")[0] for r in trials), "rj": st.fmean(unit(r, "request")[1] for r in trials)}
        if head["engine"] == "async":
            c["ds"], c["dj"] = (st.fmean((unit(r, "generate")[i] - unit(r, "request")[i]) / (OUTPUT - 1) for r in trials) for i in (0, 1))
            if trials[0]["one_step"]:
                c["step"] = st.fmean(st.median(s[1] for s in r["steps"]) for r in trials)
    return head, idle, cells


def boards(folder):
    known, used, left_out = json.loads((ROOT / "data/known_boards.json").read_text()), {}, []
    for run in sorted(p for p in folder.glob("*/")):
        try:
            stages = {name: load(run / f"{name}.jsonl") for name in PLAN["stages"]}
            uuids = {h["device"]["uuid"] for h, _, _ in stages.values()}
            if len(uuids) != 1:
                raise ValueError("the stages ran on different boards")
            uuid = uuids.pop()
            if known.get(uuid, run.name) != run.name or uuid in used:
                raise ValueError("this board was measured before")
        except ValueError as problem:
            left_out.append((run.name, str(problem)))
            continue
        used[uuid] = {"gpu": stages["short"][0]["device_key"], "run": run.name, "idle_w": stages["short"][1],
                      **{name: s[2] for name, s in stages.items()}}
    return used, left_out


def main():
    if changed():
        raise SystemExit("changed since the freeze: " + ", ".join(changed()))
    k, (used, left_out) = json.loads((FROZEN / "coefficients.json").read_text()), boards(ROOT / "round2")
    scores, checks, verdicts, power, by_config = [], [], [], [], []

    def score(gpu, mine, stage, phase, model, name, keys):
        arch, column = ("qwen" if stage == "qwen" else "llama"), {"prefill": "step", "decode": "ds"}[phase]
        pairs = [[(predict(k[gpu][model], arch, phase, *key), b[stage][key][column]) for key in keys] for b in mine]
        each = [metrics(p)["mape_pct"] for p in pairs]
        row = {"gpu": gpu, "test": name, "phase": phase, "model": model, "boards": len(mine), **metrics([x for p in pairs for x in p]),
               "bias_pct": 100 * st.fmean(p / m - 1 for pair in pairs for p, m in pair), "best board": min(each), "worst board": max(each)}
        scores.append(row)
        for i, key in enumerate(keys):
            by_config.append({"gpu": gpu, "test": name, "phase": phase, "model": model, "batch": key[0], "prompt_tokens": key[1],
                              "measured_ms": 1e3 * st.fmean(p[i][1] for p in pairs), "error_pct": 100 * st.fmean(p[i][0] / p[i][1] - 1 for p in pairs)})
        return row["mape_pct"], each

    for gpu in GPUS:
        mine = [b for b in used.values() if b["gpu"] == gpu]
        if not mine:
            continue
        say = lambda rule, value, passed: verdicts.append({"gpu": gpu, "rule": rule, "result": value, "met": "yes" if passed else "no"})
        gaps = [100 * ((c["rs"] - c["ds"]) / c["step"] - 1) for b in mine for c in b["short"].values()]
        off = [100 * (b["sync"][key]["rs"] / c["step"] - 1) for b in mine for key, c in b["short"].items()]
        checks.append({"gpu": gpu, "boards": len(mine), "subtracted vs timed step, median": st.median(map(abs, gaps)), "largest": max(map(abs, gaps)),
                       "step switched off vs timed step, median": st.median(map(abs, off)), "largest ": max(map(abs, off))})
        say("1. subtraction within 5%", f"{st.median(map(abs, gaps)):.2f}%", st.median(map(abs, gaps)) <= 5)

        plain, a = score(gpu, mine, "short", "prefill", "no overhead", "new configurations", NEW)
        small, b_ = score(gpu, mine, "short", "prefill", "small overhead", "new configurations", NEW)
        say("2. small overhead", f"{plain:.2f}% to {small:.2f}%", plain - small >= 1 and all(y < x for x, y in zip(a, b_)))
        for model in ("no overhead", "small overhead"):
            score(gpu, mine, "short", "prefill", model, "original six", ANCHORS)
            score(gpu, mine, "long", "prefill", model, "long prompts", [(1, 4096), (8, 4096), (1, 8192), (4, 8192)])

        fresh = [tuple(c) for c in PLAN["stages"]["long"]["configs"] if tuple(c) not in SEEN_LONG]
        plain, a = score(gpu, mine, "long", "decode", "no overhead", "long prompts, not measured before", fresh)
        cache, b_ = score(gpu, mine, "long", "decode", "cache settings", "long prompts, not measured before", fresh)
        short, _ = score(gpu, mine, "short", "decode", "no overhead", "new configurations", NEW)
        worse, _ = score(gpu, mine, "short", "decode", "cache settings", "new configurations", NEW)
        say("3. cache settings", f"long {plain:.2f}% to {cache:.2f}%, short {short:.2f}% to {worse:.2f}%",
            all(y < x for x, y in zip(a, b_)) and worse - short <= 1)
        for model in ("no overhead", "cache settings"):
            score(gpu, mine, "long", "decode", model, "long prompts, measured before", sorted(SEEN_LONG - {(16, 2048)}))
            score(gpu, mine, "short", "decode", model, "original six", ANCHORS)

        watts = k[gpu]["watts"]
        def energy(stage, keys):
            return [100 * ((watts["prefill"] * (c["rs"] - c["ds"]) + watts["decode"] * OUTPUT * c["ds"]) / (c["rj"] + (OUTPUT - 1) * c["dj"]) - 1)
                    for b in mine for key in keys for c in [b[stage][key]]]
        rest = [key for key in NEW + ANCHORS if key != SHORT]
        prefill, _ = score(gpu, mine, "qwen", "prefill", "no overhead", "second model, without 1 x 128", rest)
        score(gpu, mine, "qwen", "prefill", "small overhead", "second model, without 1 x 128", rest)
        score(gpu, mine, "qwen", "prefill", "no overhead", "second model, 1 x 128", [SHORT])
        decode, _ = score(gpu, mine, "qwen", "decode", "no overhead", "second model", NEW + ANCHORS)
        joules = st.fmean(map(abs, energy("qwen", NEW + ANCHORS)))
        say("4. second model within 10%", f"prefill {prefill:.1f}%, decode {decode:.1f}%, energy {joules:.1f}%", max(prefill, decode, joules) <= 10)

        cv = lambda values: 100 * st.stdev(values) / st.fmean(values) if len(values) > 1 else float("nan")
        direct = {key: [b["sync"][key]["rj"] / b["sync"][key]["rs"] for b in mine] for key in NEW + ANCHORS}
        idle = [b["idle_w"] for b in mine]
        power.append({"gpu": gpu, "idle_w": st.fmean(idle), "idle CV": cv(idle), "fitted prefill_w": watts["prefill"],
                      "measured prefill_w, 1 x 2048": st.fmean(direct[1, 2048]), "highest": max(st.fmean(v) for v in direct.values()),
                      "1 x 128": st.fmean(direct[SHORT]), "1 x 128 CV": cv(direct[SHORT]),
                      "largest other CV": max(cv(v) for key, v in direct.items() if key != SHORT),
                      "request energy error": st.fmean(map(abs, energy("short", NEW + ANCHORS))), "second model": joules})

    for name, rows in (("scores", scores), ("by_config", by_config), ("power", power)):
        with (ROOT / f"tables/round2_{name}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    show = lambda title, rows, note="": [f"## {title}", "", table(rows, list(rows[0])), "", note, ""]
    (ROOT / "tables/ROUND2.md").write_text("\n".join(
        ["# Second round", "", "Predictions, scoring and rules were fixed before the runs (`frozen2/`). Prefill is the timed engine step. Errors are in %.", ""]
        + show("Rules", verdicts) + show("Direct prefill timing", checks) + show("Scores", scores)
        + show("Power", power, "Prefill power here is measured with the extra step switched off, so nothing is subtracted.")
        + ["Boards left out: " + ("; ".join(f"{a} ({b})" for a, b in left_out) or "none"), ""]))
    print((ROOT / "tables/ROUND2.md").read_text())


if __name__ == "__main__":
    if "--check" in sys.argv:
        print("frozen2 is intact" if not changed() else "CHANGED: " + ", ".join(changed()))
        raise SystemExit(bool(changed()))
    if "--freeze" in sys.argv:
        if (FROZEN / "SHA256SUMS").exists():
            raise SystemExit("already frozen")
        FROZEN.mkdir(exist_ok=True)
        for name, text in build().items():
            (FROZEN / name).write_text(text)
        print((FROZEN / "SHA256SUMS").read_text())
    else:
        main()
