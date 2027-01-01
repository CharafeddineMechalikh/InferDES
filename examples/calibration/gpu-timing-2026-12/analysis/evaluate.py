"""Score the frozen predictions and analyze board variability.

    python analysis/evaluate.py                    with the new runs in results/
    python analysis/evaluate.py --november-only    November data alone (T0, T1 and experiment 2)

Writes tables (CSV) to tables/ and a readable tables/REPORT.md.
"""
import argparse
import csv
import itertools
import json
import math
import statistics as st

import freeze
import roofline
from common import FIT_SET, GPUS, LIMIT_W, ROOT, new_runs, november, timing_rows


def metrics(pairs):
    """MAE and RMSE in ms and MAPE in %, from (predicted, measured) seconds."""
    d = [p - m for p, m in pairs]
    return {"mae_ms": 1e3 * st.fmean(map(abs, d)), "rmse_ms": 1e3 * math.sqrt(st.fmean(x * x for x in d)),
            "mape_pct": 100 * st.fmean(abs(p / m - 1) for p, m in pairs)}


def timing(name, gpu, boards, predictions, keep=lambda key: True):
    """One row per model and phase. ``boards`` maps a board to its cells; every cell weighs the same."""
    rows = []
    for model, phase in itertools.product(roofline.MODELS, ("prefill", "decode")):
        per_board, pairs = [], []
        for cells in boards.values():
            own = [(predictions[gpu, *key, phase, model], c["ps" if phase == "prefill" else "ds"])
                   for key, c in cells.items() if keep(key) and (gpu, *key, phase, model) in predictions]
            if own:
                per_board.append(metrics(own)["mape_pct"])
                pairs += own
        if pairs:
            rows.append({"test": name, "gpu": gpu, "model": model, "phase": phase, "boards": len(per_board),
                         **metrics(pairs), "board_mape_min": min(per_board), "board_mape_max": max(per_board)})
    return rows


def own_overhead(gpu, boards, k, anchor, held_out):
    """T2b, secondary: refit only the prefill overhead on each new board's anchors, then predict its held-out prefill.

    The overhead includes host CPU time, so this separates a different host from a wrong model form.
    """
    per_board, pairs, overheads = [], [], []
    for cells in boards.values():
        rows = [r for r in timing_rows({key: c for key, c in cells.items() if anchor(key)}) if r["phase"] == "prefill"]
        own = roofline.fit_log(rows, prefill_overhead=True, phi=k["phi"], beta=k["beta"])
        scored = [(roofline.predict(own, "prefill", *key), c["ps"]) for key, c in cells.items() if held_out(key)]
        per_board.append(metrics(scored)["mape_pct"])
        pairs += scored
        overheads.append(1e3 * own["overhead_prefill"])
    if not pairs:
        return []
    return [{"gpu": gpu, "boards": len(per_board), **metrics(pairs), "board_mape_min": min(per_board),
             "board_mape_max": max(per_board), "frozen_overhead_ms": 1e3 * k["overhead_prefill"],
             "own_overhead_min_ms": min(overheads), "own_overhead_max_ms": max(overheads)}]


def hosts(gpu, boards, predictions, anchor, held_out):
    """One row per new board: its host beside its M2 errors, so a slow host is visible."""
    out = []
    for uuid, b in boards.items():
        row = {"gpu": gpu, "run": b["run"], "board": uuid, "provider": b["provider"], **b["host"]}
        for name, keep in (("anchor", anchor), ("held_out", held_out)):
            for r in timing(name, gpu, {uuid: b["grid"]}, predictions, keep):
                if r["model"] == "M2":
                    row[f"{name}_{r['phase']}_mape_pct"] = r["mape_pct"]
        out.append(row)
    return out


def long_context(gpu, boards, phi):
    """T3: refit beta and a decode overhead on the other boards' decode, then predict 8 x 8192 on the left-out board.

    Decode does not determine phi, so phi stays at its frozen M2 value.
    """
    usable = {u: b for u, b in boards.items() if (8, 8192) in b["long"] and (16, 8192) in b["long"]}
    out = []
    if len(usable) < 2:
        return out
    decode = lambda b: [r for r in timing_rows({**{k: c for k, c in b["grid"].items()},
                                                (16, 8192): b["long"][16, 8192]}) if r["phase"] == "decode"]
    for left, board in usable.items():
        k = roofline.fit_log([r for u, b in usable.items() if u != left for r in decode(b)], decode_overhead=True, phi=phi)
        measured, predicted = board["long"][8, 8192]["ds"], roofline.predict(k, "decode", 8, 8192)
        out.append({"gpu": gpu, "left_out_board": left, "beta_gb_s": k["beta"] / 1e9,
                    "decode_overhead_ms": 1e3 * k["overhead_decode"], "measured_ms": 1e3 * measured,
                    "predicted_ms": 1e3 * predicted, "error_pct": 100 * (predicted / measured - 1),
                    "bridge_shift_pct": 100 * (board["long"][16, 2048]["ds"] / board["grid"][16, 2048]["ds"] - 1)})
    return out


def spread(gpu, boards):
    """Between-board CV beside the median within-run CV, for idle, prefill and decode power."""
    out = []
    for key in sorted({k for cells in boards.values() for k in cells}):
        cells = [c[key] for c in boards.values() if key in c]
        for name, value, cv in (("idle", lambda c: c.get("idle_w"), "cv_idle"),
                                ("prefill", lambda c: c["pj"] / c["ps"], "cv_pw"),
                                ("decode", lambda c: c["dj"] / c["ds"], "cv_dw")):
            values = [value(c) for c in cells if value(c) is not None]
            within = [c[cv] for c in cells if cv in c]
            if len(values) > 1:
                out.append({"gpu": gpu, "batch": key[0], "prompt_tokens": key[1], "power": name, "boards": len(values),
                            "mean_w": st.fmean(values), "min_w": min(values), "max_w": max(values),
                            "between_board_cv_pct": 100 * st.stdev(values) / st.fmean(values),
                            "within_run_cv_pct": 100 * st.median(within) if within else ""})
    return out


def mape(errors):
    return 100 * st.fmean(map(abs, errors))


def transfer(gpu, boards, watts, fit_boards):
    """Power on unseen boards: frozen watts, leave-one-board-out, learning curve, and own-board floor."""
    names, rows = sorted(boards), []
    for u in names:
        loo = roofline.energy_errors(roofline.fit_power([boards[x] for x in names if x != u]), boards[u])
        frozen = roofline.energy_errors(watts, boards[u])
        rows.append({"gpu": gpu, "board": u, "in_fit": u in fit_boards, "frozen_mape_pct": mape(frozen),
                     "frozen_bias_pct": 100 * st.fmean(frozen), "leave_one_out_mape_pct": mape(loo),
                     "leave_one_out_bias_pct": 100 * st.fmean(loo),
                     "own_board_mape_pct": mape(roofline.energy_errors(roofline.fit_power([boards[u]]), boards[u]))})
    curve = []
    for k in range(1, len(names)):
        errors = []
        for u in names:
            rest = [x for x in names if x != u]
            for chosen in itertools.islice(itertools.combinations(rest, k), 0, None, max(1, math.comb(len(rest), k) // 60)):
                errors.append(mape(roofline.energy_errors(roofline.fit_power([boards[x] for x in chosen]), boards[u])))
        errors.sort()
        curve.append({"gpu": gpu, "fit_boards": k, "mean_mape_pct": st.fmean(errors),
                      "p90_mape_pct": errors[math.ceil(0.9 * len(errors)) - 1]})
    return rows, curve


def table(rows, columns):
    show = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
                     + ["| " + " | ".join(show(r[c]) for c in columns) + " |" for r in rows])


def evaluate(new, out, excluded=()):
    changed = freeze.check()
    if changed:
        raise SystemExit("files changed since the freeze: " + ", ".join(changed))
    predictions = {(r["gpu"], int(r["batch"]), int(r["prompt_tokens"]), r["phase"], r["model"]): float(r["predicted_seconds"])
                   for r in csv.DictReader((freeze.FROZEN / "predictions.csv").open())}
    coefficients = json.loads((freeze.FROZEN / "coefficients.json").read_text())
    blocks = {(c["batch"], c["prompt_tokens"]): c["block"] for c in json.loads((ROOT / "plans/grid.json").read_text())["configs"]}
    anchor, held_out = (lambda key: blocks.get(key) == "A"), (lambda key: blocks.get(key) == "B")
    old = november()
    overlap = set(old) & set(new)
    if overlap:
        raise SystemExit(f"new runs repeat November boards: {sorted(overlap)}")
    results = {"timing": [], "single_short_prefill": [], "long_context": [], "power_spread": [], "power_transfer": [],
               "power_learning_curve": [], "other_power_limit": [], "own_overhead": [], "hosts": [],
               "excluded": list(excluded)}
    for gpu in GPUS:
        mine = {u: b for u, b in old.items() if b["gpu"] == gpu}
        fit = {u: b["cells"] for u, b in mine.items() if b["set"] == FIT_SET}
        others = {u: b["cells"] for u, b in mine.items() if b["set"] != FIT_SET}
        fresh = {u: b for u, b in new.items() if b["gpu"] == gpu}
        grid = {u: b["grid"] for u, b in fresh.items()}
        groups = [("T0 fit boards", fit, anchor), ("T1 other November boards", others, anchor),
                  ("T1 new boards", grid, anchor), ("T2 HELD OUT, new boards", grid, held_out)]
        for name, group, keep in groups:
            results["timing"] += timing(name, gpu, group, predictions, keep)
            results["single_short_prefill"] += [r for r in timing(name, gpu, group, predictions, lambda key, k=keep: k(key) and key == (1, 128))
                                                if r["phase"] == "prefill"]
        m2 = coefficients[gpu]["timing"]["M2"]
        results["long_context"] += long_context(gpu, fresh, m2["phi"])
        results["own_overhead"] += own_overhead(gpu, grid, m2, anchor, held_out)
        results["hosts"] += hosts(gpu, fresh, predictions, anchor, held_out)
        # Power: anchors only, so every board has the same configurations. Another power limit is another operating point.
        at_limit = {u: b["cells"] for u, b in mine.items() if b["limit"] == LIMIT_W[gpu]}
        at_limit |= {u: {k: c for k, c in cells.items() if anchor(k)} for u, cells in grid.items()}
        watts = (coefficients[gpu]["prefill_watts"], coefficients[gpu]["decode_watts"])
        results["power_spread"] += spread(gpu, at_limit)
        rows, curve = transfer(gpu, at_limit, watts, set(fit))
        results["power_transfer"] += rows
        results["power_learning_curve"] += curve
        for u, b in mine.items():
            if b["limit"] != LIMIT_W[gpu]:
                e = roofline.energy_errors(watts, b["cells"])
                results["other_power_limit"].append({"gpu": gpu, "board": u, "power_limit_w": b["limit"],
                                                     "frozen_mape_pct": mape(e), "frozen_bias_pct": 100 * st.fmean(e)})
    out.mkdir(exist_ok=True)
    for name, rows in results.items():
        if rows:
            with (out / f"{name}.csv").open("w", newline="") as handle:
                writer = csv.DictWriter(handle, rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    summary = []
    for gpu in GPUS:
        rows = [r for r in results["power_transfer"] if r["gpu"] == gpu]
        unseen = [r["frozen_mape_pct"] for r in rows if not r["in_fit"]]
        loo = [r["leave_one_out_mape_pct"] for r in rows]
        summary.append({"gpu": gpu, "boards": len(rows), "unseen boards": len(unseen), "frozen watts, unseen (%)": st.fmean(unseen),
                        "leave-one-out mean (%)": st.fmean(loo), "worst (%)": max(loo),
                        "own-board floor (%)": st.fmean(r["own_board_mape_pct"] for r in rows)})
    results["power_summary"] = summary
    columns = ["test", "gpu", "model", "phase", "boards", "mae_ms", "rmse_ms", "mape_pct", "board_mape_min", "board_mape_max"]
    report = ["# Results", "", "New boards: " + (", ".join(f"{g} {sum(b['gpu'] == g for b in new.values())}" for g in GPUS) if new else "none yet (November data only)"),
              "", "## Execution time", "", table(results["timing"], columns), "", "## Single 128-token prefill", "",
              table(results["single_short_prefill"], columns), ""]
    for name, title in (("own_overhead", "Held-out prefill with each board's own overhead (T2b, secondary)"),
                        ("hosts", "Hosts of the new boards"), ("excluded", "Excluded runs (data integrity only)")):
        if results[name]:
            report += [f"## {title}", "", table(results[name], list(results[name][0])), ""]
    if results["long_context"]:
        report += ["## Long-context decode (T3, leave one board out)", "", table(results["long_context"], list(results["long_context"][0])), ""]
    report += ["## Power on unseen boards", "", table(summary, list(summary[0])), "", "## Power spread", "",
               table(results["power_spread"], list(results["power_spread"][0])), "", "## Error against number of fit boards", "",
               table(results["power_learning_curve"], list(results["power_learning_curve"][0])), ""]
    (out / "REPORT.md").write_text("\n".join(report))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--november-only", action="store_true")
    args = parser.parse_args()
    runs, excluded = ({}, []) if args.november_only else new_runs(ROOT / "results")
    if not runs and not args.november_only:
        raise SystemExit("no usable runs in results/ (see analysis/collect.py); use --november-only")
    evaluate(runs, ROOT / "tables", excluded)
    print((ROOT / "tables/REPORT.md").read_text())
