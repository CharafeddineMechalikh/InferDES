"""Exploratory: score the models again with vLLM's extra decode step removed from prefill.

    python analysis/corrected.py

vLLM 0.6.4.post1 runs one more decode step after the last token and discards it (vllm/core/scheduler.py,
"an extra decode run"). A one-token request is therefore a prefill plus one decode step. Decode time is not
affected, because the step is in both terms of (generation - one-token request) / 511.

This was written after seeing the results, so it is not part of the held-out test. November has no step
counters; data/november_engine_log.txt shows the same version and setting on all 12 fit boards.
Writes tables/CORRECTED.md, corrected_timing.csv, corrected_by_config.csv corrected_coefficients.csv
and corrected_power.csv.
"""
import csv
import json
import statistics as st

import roofline
from common import FIT_SET, GPUS, LIMIT_W, ROOT, new_runs, november, protocol, timing_rows
from evaluate import metrics, table


def count_extra_steps(results):
    """Stop unless every counted warm-up shows exactly one decode step per one-token request."""
    counted = 0
    for path in sorted(results.glob("*/*/trials.jsonl")):
        for r in protocol.read_trials(path):
            if not r["warmup"]:
                continue
            short, full = r["phases"]["prefill"], r["phases"]["generate"]
            steps = sum(n for name, n in r["graph_steps"].items() if name.startswith("decode"))
            if steps != short["units"] + full["units"] * full["output_tokens"]:
                raise SystemExit(f"{path}: {r['config_id']} does not show one extra step per request")
            counted += 1
    return counted


def remove_step(cells):
    return {key: {**c, "ps": c["ps"] - c["ds"], "pj": c["pj"] - c["dj"]} for key, c in cells.items()}


def score(gpu, data, model, k, boards, keys):
    rows = []
    for phase, column in (("prefill", "ps"), ("decode", "ds")):
        pairs = [[(roofline.predict(k, phase, *key), cells[key][column]) for key in keys] for cells in boards]
        per_board = [metrics(p)["mape_pct"] for p in pairs]
        rows.append({"gpu": gpu, "prefill data": data, "model": model, "phase": phase,
                     **metrics([x for p in pairs for x in p]), "board_mape_min": min(per_board), "board_mape_max": max(per_board)})
    return rows


def main():
    counted = count_extra_steps(ROOT / "results")
    blocks = {(c["batch"], c["prompt_tokens"]): c["block"] for c in json.loads((ROOT / "plans/grid.json").read_text())["configs"]}
    held_out = sorted(k for k, block in blocks.items() if block == "B")
    old, (new, _) = november(), new_runs(ROOT / "results")
    scores, by_config, coefficients, long, power = [], [], [], [], []
    for gpu in GPUS:
        fit = [b["cells"] for b in old.values() if b["gpu"] == gpu and b["set"] == FIT_SET]
        runs = [b for b in new.values() if b["gpu"] == gpu]
        test = [b["grid"] for b in runs]
        for data, change in (("as measured", lambda c: c), ("corrected", remove_step)):
            fit_cells, test_cells = [change(c) for c in fit], [change(c) for c in test]
            rows = [r for cells in fit_cells for r in timing_rows(cells)]
            for model in roofline.MODELS:
                k = roofline.fit(model, rows)
                scores += score(gpu, data, model, k, test_cells, held_out)
                coefficients.append({"gpu": gpu, "prefill data": data, "model": model, "phi_tflops": k["phi"] / 1e12,
                                     "beta_gb_s": k["beta"] / 1e9, "prefill_overhead_ms": 1e3 * k["overhead_prefill"]})
                by_config += [{"gpu": gpu, "prefill data": data, "model": model, "block": blocks[key], "batch": key[0],
                               "prompt_tokens": key[1], "measured_ms": 1e3 * st.fmean(c[key]["ps"] for c in test_cells),
                               "mean_signed_error_pct": 100 * st.fmean(roofline.predict(k, "prefill", *key) / c[key]["ps"] - 1 for c in test_cells)}
                              for key in sorted(blocks)]
                if data == "as measured" and model != "M1b":
                    for key in ((8, 8192), (16, 8192)):
                        errors = [100 * (roofline.predict(k, "decode", *key) / b["long"][key]["ds"] - 1) for b in runs]
                        long.append({"gpu": gpu, "model": model, "batch": key[0], "prompt_tokens": key[1],
                                     "mean_error_pct": st.fmean(errors), "min_error_pct": min(errors), "max_error_pct": max(errors)})
            watts = roofline.fit_power(fit_cells)
            same_limit = [change(b["cells"]) for b in old.values() if b["gpu"] == gpu and b["limit"] == LIMIT_W[gpu]] + test_cells
            short = [c[1, 128]["pj"] / c[1, 128]["ps"] for c in same_limit]
            power.append({"gpu": gpu, "prefill data": data, "fitted_prefill_w": watts[0], "boards": len(short),
                          "prefill_w_1x128": st.fmean(short), "between_board_cv_pct_1x128": 100 * st.stdev(short) / st.fmean(short)})
    for name, rows in (("corrected_timing", scores), ("corrected_by_config", by_config), ("corrected_coefficients", coefficients),
                       ("corrected_power", power)):
        with (ROOT / f"tables/{name}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    show = lambda title, rows: [f"## {title}", "", table(rows, list(rows[0])), ""]
    (ROOT / "tables/CORRECTED.md").write_text("\n".join(
        ["# Exploratory correction: prefill without the extra decode step", "",
         f"All {counted} counted warm-up trials show one extra decode step per one-token request. The step is removed by "
         "subtracting each board's own mean decode step, so corrected prefill is an estimate, not a direct measurement. "
         "Written after the results were seen.", ""]
        + show("Held-out configurations, new boards", scores) + show("Coefficients", coefficients)
        + show("Prefill error by configuration, new boards", [r for r in by_config if r["model"] != "M1b"])
        + show("Decode at 8,192 tokens with the frozen coefficients", long) + show("Prefill power", power)))


if __name__ == "__main__":
    main()
