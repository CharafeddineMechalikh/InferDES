"""Checks the automated (AI) reviews asked for: board-level intervals, two unusual boards, and power on the new boards alone.

    python analysis/robustness.py

Exploratory. Intervals are 95% t intervals over boards (four per GPU). Writes tables/ROBUSTNESS.md.
"""
import csv
import json
import statistics as st

import roofline
from common import FIT_SET, GPUS, LIMIT_W, ROOT, new_runs, november, timing_rows
from corrected import remove_step
from evaluate import mape, metrics, table

UNSTABLE = "GPU-e590faac"
T95 = {2: 4.303, 3: 3.182}  # two-sided 95% t by degrees of freedom


def interval(values):
    half = T95[len(values) - 1] * st.stdev(values) / len(values) ** 0.5
    return {"mean": st.fmean(values), "low": st.fmean(values) - half, "high": st.fmean(values) + half}


def main():
    held_out = [(c["batch"], c["prompt_tokens"]) for c in json.loads((ROOT / "plans/grid.json").read_text())["configs"]
                if c["block"] == "B" and c["device"] == "H100"]
    old, (new, _) = november(), new_runs(ROOT / "results")
    frozen = json.loads((ROOT / "frozen/coefficients.json").read_text())
    errors, power, limit, overhead, november_step = [], [], [], [], []
    direct = {(r["gpu"], r["batch"], r["prompt_tokens"]): r for r in csv.DictReader((ROOT / "tables/direct_prefill.csv").open())}
    for gpu in GPUS:
        fit = [remove_step(b["cells"]) for b in old.values() if b["gpu"] == gpu and b["set"] == FIT_SET]
        rows = [r for cells in fit for r in timing_rows(cells)]
        k = {m: roofline.fit(m, rows) for m in ("M1", "M2")}
        boards = {u: remove_step(b["grid"]) for u, b in new.items() if b["gpu"] == gpu}
        for phase, column in (("prefill", "ps"), ("decode", "ds")):
            score = lambda m, cells: metrics([(roofline.predict(k[m], phase, *c), cells[c][column]) for c in held_out])["mape_pct"]
            values = {m: {u: score(m, cells) for u, cells in boards.items()} for m in k}
            for name, v in (("M1", list(values["M1"].values())), ("M2", list(values["M2"].values())),
                            ("M2 minus M1", [values["M2"][u] - values["M1"][u] for u in boards])):
                errors.append({"gpu": gpu, "phase": phase, "quantity": name, "boards": len(v), **interval(v)})
            stable = [v for u, v in values["M1"].items() if not u.startswith(UNSTABLE)]
            if len(stable) < len(boards):
                errors.append({"gpu": gpu, "phase": phase, "quantity": f"M1 without {UNSTABLE}", "boards": len(stable), **interval(stable)})
        short = [b["cells"][1, 128] for b in old.values() if b["gpu"] == gpu]
        off = float(direct[gpu, "1", "128"]["sync_request_ms"]) / 1e3
        excess = [(c["ps"] - off) / c["ds"] for c in short]
        november_step.append({"gpu": gpu, "November boards": len(short), "November request_ms": 1e3 * st.median(c["ps"] for c in short),
                              "new boards request_ms": 1e3 * st.fmean(b["grid"][1, 128]["ps"] for b in new.values() if b["gpu"] == gpu),
                              "extra step off_ms": 1e3 * off, "November excess in decode steps, median": st.median(excess), "min": min(excess),
                              "max": max(excess)})
        every = [remove_step(b["cells"]) for b in old.values() if b["gpu"] == gpu], list(boards.values())
        beta = k["M1"]["beta"]
        both = {**k["M2"], "beta": beta}
        keys = [key for key in next(iter(boards.values()))]
        prefill = lambda cells, skip=None: [r for r in timing_rows(cells) if r["phase"] == "prefill" and (r["batch"], r["prompt"]) != skip]
        refit = lambda sets, skip, on: roofline.fit_log([r for c in sets for r in prefill(c, skip)], prefill_overhead=on, beta=beta)
        left_out = {on: st.fmean(abs(100 * (roofline.predict(refit(every[1], key, on), "prefill", *key) / c[key]["ps"] - 1))
                                 for key in keys for c in every[1]) for on in (False, True)}
        own = [[1e3 * refit([c], None, True)["overhead_prefill"] for c in group] for group in every]
        error = lambda m, phase, column: st.fmean(metrics([(roofline.predict(m, phase, *c), b[c][column]) for c in held_out])["mape_pct"]
                                                  for b in boards.values())
        overhead.append({"gpu": gpu, "November overhead_ms": 1e3 * both["overhead_prefill"],
                         "held-out prefill, none": error(k["M1"], "prefill", "ps"), "with": error(both, "prefill", "ps"),
                         "held-out decode, none": error(k["M1"], "decode", "ds"), "with ": error(both, "decode", "ds"),
                         "refitted on new boards, none": left_out[False], "with  ": left_out[True],
                         "own overhead, November boards_ms": f"{min(own[0]):.1f} to {max(own[0]):.1f}",
                         "own overhead, new boards_ms": f"{min(own[1]):.1f} to {max(own[1]):.1f}"})
        watts = (frozen[gpu]["prefill_watts"], frozen[gpu]["decode_watts"])
        request = lambda cells: mape(roofline.energy_errors(watts, {c: v for c, v in cells.items() if c[0] != 4 and c[1] in (128, 2048)}))
        power.append({"gpu": gpu, "boards": len(boards), **interval([request(b["grid"]) for b in new.values() if b["gpu"] == gpu])})
        for u, b in old.items():
            if b["gpu"] == gpu and b["limit"] != LIMIT_W[gpu]:
                cells = remove_step(b["cells"])
                for phase, column in (("prefill", "ps"), ("decode", "ds")):
                    limit.append({"gpu": gpu, "board": u[:12], "power_limit_w": b["limit"], "phase": phase, "M1 error_pct":
                                  metrics([(roofline.predict(k["M1"], phase, *c), v[column]) for c, v in cells.items()])["mape_pct"]})
    show = lambda title, rows: [f"## {title}", "", table(rows, list(rows[0])), ""]
    (ROOT / "tables/ROBUSTNESS.md").write_text("\n".join(
        ["# Robustness checks (exploratory)", "", "95% t intervals over boards. Held-out error: % over the eight held-out configurations, prefill "
         "corrected for the extra decode step. Request energy: the six original configurations, prefill as measured. The 500 W "
         "A100: the six original configurations, prefill corrected.", ""] + show("Held-out error", errors)
        + show("Is the extra step in the November data?", november_step)
        + ["One-token requests with a single 128-token prompt. The time with the extra step off comes from one new board per GPU. An excess "
           "above one step is other request time, which varies between boards.", ""]
        + show("Does a prefill overhead help once the extra step is removed?", overhead)
        + ["Beta stays at its M1 value here, so decode does not change. The refitted columns fit phi, and the overhead where used, on "
           "the new boards and predict each of the 14 configurations with that configuration left out.", ""]
        + show("Request energy on the new boards alone, frozen watts", power) + show("The 500 W A100, reported separately", limit)))
    print((ROOT / "tables/ROBUSTNESS.md").read_text())


if __name__ == "__main__":
    main()
