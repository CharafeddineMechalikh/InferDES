"""Collect the results for the paper from the other tables into tables/SUMMARY.md.

    python analysis/summary.py      after evaluate, corrected, direct_check and simulator
"""
import csv
import statistics as st

from common import GPUS, ROOT
from evaluate import table


def read(name):
    return list(csv.DictReader((ROOT / f"tables/{name}.csv").open()))


def show(title, note, rows):
    number = lambda v: float(v) if str(v).replace(".", "", 1).replace("-", "", 1).isdigit() and "." in str(v) else v
    return [f"## {title}", "", note, "", table([{k: number(v) for k, v in r.items()} for r in rows], list(rows[0])), ""]


def main():
    fixed = lambda r: r["prefill data"] == "corrected" and r["model"] == "M1"
    pick = lambda r, *keys: {k: r[k] for k in keys}
    fits = {(r["gpu"], r["prefill data"]): r for r in read("corrected_coefficients") if r["model"] == "M1"}
    watts = {(r["gpu"], r["prefill data"]): r for r in read("corrected_power")}
    coefficients = [{"gpu": g, "phi_tflops, before": fits[g, "as measured"]["phi_tflops"], "phi_tflops": fits[g, "corrected"]["phi_tflops"],
                     "beta_gb_s": fits[g, "corrected"]["beta_gb_s"], "prefill_w, before": watts[g, "as measured"]["fitted_prefill_w"],
                     "prefill_w": watts[g, "corrected"]["fitted_prefill_w"]} for g in GPUS]
    timing = [pick(r, "gpu", "phase", "mae_ms", "rmse_ms", "mape_pct", "board_mape_min", "board_mape_max")
              for r in read("corrected_timing") if fixed(r)]
    direct = [pick(r, "gpu", "configurations", "mae_ms", "rmse_ms", "mape_pct") for r in read("direct_scores") if r["model"] == "M1"]
    simulator = [pick(r, "gpu", "prompt_tokens", "first_token_ms", "first_token_ms_simulated", "first_token_ms_error_pct",
                      "total_s", "total_s_simulated", "total_s_error_pct", "energy_j", "energy_j_simulated", "energy_j_error_pct")
                 for r in read("simulator") if r["prefill data"] == "corrected"]
    spread = []
    for gpu in GPUS:
        for power in ("idle", "prefill", "decode"):
            rows = [r for r in read("power_spread") if (r["gpu"], r["power"]) == (gpu, power)]
            cv = [float(r["between_board_cv_pct"]) for r in rows]
            spread.append({"gpu": gpu, "power": power, "boards": rows[0]["boards"], "mean_w": st.fmean(float(r["mean_w"]) for r in rows),
                           "between_board_cv_min_pct": min(cv), "between_board_cv_max_pct": max(cv)})
    unseen = []
    for gpu in GPUS:
        errors = [float(r["frozen_mape_pct"]) for r in read("power_transfer") if r["gpu"] == gpu and r["in_fit"] == "False"]
        unseen.append({"gpu": gpu, "unseen_boards": len(errors), "mean_mape_pct": st.fmean(errors), "worst_board_pct": max(errors)})
    out = ["# InferDES calibration on A100, H100 and H200", "",
           "First round only. The second round, with prefill timed directly, is in ROUND2.md.", "",
           "Llama-3.1-8B, vLLM 0.6.4.post1, 512 output tokens. InferDES's own equations and recipe, with no added overhead. "
           "Batched prefill uses our extension of the prefill equation.", ""]
    out += show("Effective coefficients", "Fitted on the four November boards per GPU: compute and bandwidth at batch 1, prefill power on "
                "all six configurations. Before and after removing the extra decode step.", coefficients)
    out += show("Held-out configurations", "Eight configurations on four new boards per GPU: batches 1, 4 and 16 with prompts of 512 and 1,024, "
                "and batch 4 with 128 and 2,048. Prefill has vLLM's extra decode step subtracted. InferDES prefills one request at a time, so "
                "the six batched configurations use our extension of its equation.", timing)
    out += show("Prefill timed directly", "One more new board per GPU, with the prefill engine step timed on its own.", direct)
    out += show("InferDES simulator, one request at a time", "Mean of four new boards per GPU. One request at a time, the simulator repeats the equations above."
                " Decode is about 98% of total time.", simulator)
    out += show("Power between boards", "Range over the six configurations. Idle is read right after load. The highest prefill value is a "
                "single 128-token prompt; the others are below 2%. Prefill includes the extra decode step. Without it, that value is "
                + ", ".join(f"{float(watts[g, 'corrected']['between_board_cv_pct_1x128']):.0f}% ({g})" for g in GPUS) + ".", spread)
    out += show("Request energy on unseen boards", "Prefill and decode watts from the four fit boards, with measured durations, so timing error is not included. Boards at the standard "
                "power limit; most are November boards. With the extra decode step removed: see FOLLOWUP.md.", unseen)
    (ROOT / "tables/SUMMARY.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
