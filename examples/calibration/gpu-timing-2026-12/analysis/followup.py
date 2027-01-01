"""Follow-up checks on the corrected data, all made after the results were seen (exploratory).

    python analysis/followup.py

The prefill overhead without the single 128-token prompt, where the slow boards spend their extra time, the spread of
the compute coefficient, power without the extra decode step, and the decode error with long prompts.
Writes tables/FOLLOWUP.md.
"""
import csv
import statistics as st

import numpy as np

import roofline
from common import FIT_SET, GPUS, LIMIT_W, ROOT, new_runs, november, timing_rows
from corrected import remove_step
from evaluate import table

HELD_OUT = [(b, p) for b in (1, 4, 16) for p in (512, 1024)] + [(4, 128), (4, 2048)]
ANCHORS = [(b, p) for b in (1, 8, 16) for p in (128, 2048)]
SHORT = (1, 128)


def fit_overhead(boards, beta, skip=None):
    return roofline.fit_log([r for c in boards for r in timing_rows(c) if r["phase"] == "prefill" and (r["batch"], r["prompt"]) != skip],
                            prefill_overhead=True, beta=beta)


def prefill_mape(k, boards, keys):
    return 100 * st.fmean(abs(roofline.predict(k, "prefill", *key) / c[key]["ps"] - 1) for c in boards for key in keys)


def decode_seconds(beta, fraction, extra_bytes, batch, prompt):
    """InferDES's decode bytes with cost.kvReadFraction and model.activationTrafficBytesPerSequence."""
    moved = roofline.WEIGHT_BYTES + roofline.KV_BYTES * (fraction * batch * (prompt + 256) + batch) + extra_bytes * batch
    return moved / beta


def fit_context(boards, beta):
    """Least squares on relative error for the two settings, with beta held."""
    rows = [(b, b * (p + 256), c["ds"]) for board in boards for (b, p), c in board.items()]
    a = np.array([[roofline.KV_BYTES * context / beta / d, b / beta / d] for b, context, d in rows])
    y = np.array([1 - (roofline.WEIGHT_BYTES + roofline.KV_BYTES * b) / beta / d for b, _, d in rows])
    return [float(x) for x in np.linalg.lstsq(a, y, rcond=None)[0]]


def main():
    old, (new, _) = november(), new_runs(ROOT / "results")
    timed = list(csv.DictReader((ROOT / "tables/direct_prefill.csv").open()))
    overhead, influence, slow, spread, power, context, whole = [], [], [], [], [], [], []
    idle = []
    settled = list(csv.DictReader((ROOT / "data/idle_settled.csv").open()))
    for gpu in GPUS:
        nov = {u: remove_step(b["cells"]) for u, b in old.items() if b["gpu"] == gpu and b["limit"] == LIMIT_W[gpu]}
        fit = [c for u, c in nov.items() if old[u]["set"] == FIT_SET]
        others = [c for u, c in nov.items() if old[u]["set"] != FIT_SET]
        test = [remove_step(b["grid"]) for b in new.values() if b["gpu"] == gpu]
        direct = [{(int(r["batch"]), int(r["prompt_tokens"])): {"ps": float(r["timed_step_ms"]) / 1e3} for r in timed if r["gpu"] == gpu}]
        every = list(nov.values()) + test
        m1 = roofline.fit("M1", [r for c in fit for r in timing_rows(c)])
        beta = m1["beta"]

        for name, k in (("none", m1), ("fitted on all six", fit_overhead(fit, beta)), ("fitted without 1 x 128", fit_overhead(fit, beta, SHORT))):
            overhead.append({"gpu": gpu, "overhead": name, "phi_tflops": k["phi"] / 1e12, "overhead_ms": 1e3 * k["overhead_prefill"],
                             "held-out, new boards": prefill_mape(k, test, HELD_OUT), "held-out, timed step": prefill_mape(k, direct, HELD_OUT),
                             "other November boards, without 1 x 128": prefill_mape(k, others, [a for a in ANCHORS if a != SHORT]),
                             "1 x 128, new boards": 100 * st.fmean(roofline.predict(k, "prefill", *SHORT) / c[SHORT]["ps"] - 1 for c in test)})
        for skip in ANCHORS:
            k = fit_overhead(fit, beta, skip)
            influence.append({"gpu": gpu, "left out of the fit": f"{skip[0]} x {skip[1]}", "overhead_ms": 1e3 * k["overhead_prefill"],
                              "held-out, new boards": prefill_mape(k, test, HELD_OUT)})
        own = {skip: [1e3 * fit_overhead([c], beta, skip)["overhead_prefill"] for c in every] for skip in (None, SHORT)}

        x, y = (np.array([c[SHORT][key] for c in every]) for key in ("ps", "pj"))
        rng = np.random.default_rng(0)
        draws = [np.polyfit(x[i], y[i], 1)[0] for i in rng.integers(0, len(x), (4000, len(x))) if np.ptp(x[i]) > 0]
        slope = lambda key: float(np.polyfit(x, [c[key]["ps"] for c in every], 1)[0])
        slow.append({"gpu": gpu, "boards": len(every), "1 x 128, fastest_ms": 1e3 * x.min(), "slowest_ms": 1e3 * x.max(),
                     "extra ms at 8 x 128 per extra ms": slope((8, 128)), "at 1 x 2048": slope((1, 2048)),
                     "watts during the extra time": float(np.polyfit(x, y, 1)[0]), "low": float(np.percentile(draws, 2.5)),
                     "high": float(np.percentile(draws, 97.5)), "idle_w": st.fmean(c[SHORT]["idle_w"] for c in every if "idle_w" in c[SHORT]),
                     "prefill_w at 1 x 2048": st.fmean(c[1, 2048]["pj"] / c[1, 2048]["ps"] for c in every),
                     "own overhead, all six": f"{min(own[None]):.1f} to {max(own[None]):.1f} ms",
                     "without 1 x 128": f"{min(own[SHORT]):.1f} to {max(own[SHORT]):.1f} ms"})

        flops = roofline.work("prefill", 1, 2048)[0] / 1e12
        phi = [flops / c[1, 2048]["ps"] for c in every]
        four = [flops / c[1, 2048]["ps"] for c in fit]
        spread.append({"gpu": gpu, "phi_tflops, fit boards": m1["phi"] / 1e12, "95% t interval, 4 boards": f"+-{3.182 * st.stdev(four) / 2:.1f}",
                       "all boards": len(phi), "mean": st.fmean(phi), "min": min(phi), "max": max(phi),
                       "timed step, 1 board": flops / direct[0][1, 2048]["ps"]})

        cv = {key: 100 * st.stdev(w) / st.fmean(w) for key in ANCHORS for w in [[c[key]["pj"] / c[key]["ps"] for c in every]]}
        watts = roofline.fit_power(fit)
        # A request of n tokens is one prefill and n decode steps here: n - 1 useful ones and the extra one.
        energy = lambda boards: 100 * st.fmean(abs((watts[0] * c["ps"] + watts[1] * n * c["ds"]) / (c["pj"] + n * c["dj"]) - 1)
                                               for b in boards for c in b.values() for n in (16, 128, 512))
        anchors = [{key: c[key] for key in ANCHORS} for c in test]
        power.append({"gpu": gpu, "prefill CV at 1 x 128": cv[SHORT], "largest other prefill CV": max(v for key, v in cv.items() if key != SHORT),
                      "request energy error, unseen boards": energy(others + anchors), "new boards alone": energy(anchors)})

        def request_error(c, key, predicted):
            seconds = [roofline.predict(m1, phase, *key) if predicted else c[key][column] for phase, column in (("prefill", "ps"), ("decode", "ds"))]
            return 100 * abs((watts[0] * seconds[0] + watts[1] * 512 * seconds[1]) / (c[key]["pj"] + 512 * c[key]["dj"]) - 1)
        everything = HELD_OUT + ANCHORS
        whole.append({"gpu": gpu, "prefill": prefill_mape(m1, test, everything),
                      "decode": 100 * st.fmean(abs(roofline.predict(m1, "decode", *key) / c[key]["ds"] - 1) for c in test for key in everything),
                      "request energy, measured time": st.fmean(request_error(c, key, False) for c in test for key in everything),
                      "request energy, predicted time": st.fmean(request_error(c, key, True) for c in test for key in everything),
                      "prefill_w": watts[0], "decode_w": watts[1]})
        rows = [r for r in settled if r["gpu"] == gpu and int(r["power_limit_w"]) == LIMIT_W[gpu]]
        spread_of = lambda column: [float(r[column]) for r in rows]
        idle.append({"gpu": gpu, "boards": len(rows), "whole window_w": st.fmean(spread_of("counter_w")),
                     "whole window CV": 100 * st.stdev(spread_of("counter_w")) / st.fmean(spread_of("counter_w")),
                     "last second_w": st.fmean(spread_of("last_second_w")),
                     "last second CV": 100 * st.stdev(spread_of("last_second_w")) / st.fmean(spread_of("last_second_w"))})

        fraction, extra = fit_context(fit, beta)
        long = [b["long"] for b in new.values() if b["gpu"] == gpu]
        for name, f, e in (("current", 1.0, 0.0), ("two settings fitted", fraction, extra)):
            error = lambda boards, keys: [100 * (decode_seconds(beta, f, e, *key) / c[key]["ds"] - 1) for c in boards for key in keys]
            context.append({"gpu": gpu, "decode": name, "cost.kvReadFraction": f, "model.activationTrafficBytesPerSequence, MB": e / 1e6,
                            "held-out MAPE": st.fmean(map(abs, error(test, HELD_OUT))), "other November boards MAPE": st.fmean(map(abs, error(others, ANCHORS))),
                            "8 x 8192": st.fmean(error(long, [(8, 8192)])), "16 x 8192": st.fmean(error(long, [(16, 8192)]))})
    show = lambda title, rows, note: [f"## {title}", "", table(rows, list(rows[0])), "", note, ""]
    (ROOT / "tables/FOLLOWUP.md").write_text("\n".join(
        ["# Follow-up checks (exploratory)", "", "Written after the results were seen. Prefill has the extra decode step removed. Errors are in %. "
         "Fits use the four November boards per GPU, and beta stays at its M1 value.", ""]
        + show("All 14 configurations on the new boards, no overhead", whole,
               "MAPE over the six original and eight held-out configurations, 512 output tokens. The last energy column uses predicted time and "
               "predicted power together.")
        + show("Idle power once settled", idle,
               "The five-second idle window starts right after load, so its mean includes some cooling down. The last second is sampled power. "
               "The model is loaded and the clocks stay high, so this is not the power of an unused GPU.")
        + show("Prefill overhead and the single 128-token prompt", overhead,
               "Without 1 x 128 in the fit, an overhead helps on all three GPUs. It does not fix 1 x 128 itself.")
        + show("Leaving one configuration out of the overhead fit", influence, "On H100 and H200 only 1 x 128 changes the result much. On A100 it moves the overhead from about 6 to 11 ms.")
        + show("Boards that are slow at 1 x 128", slow,
               "Boards that are slow at 1 x 128 are nearly as fast as the others on larger prefills, and their extra time adds little more than idle "
               "power, so the GPU is mostly waiting. The cause was not measured. All five November H100 boards recorded on AWS took 26 to 30 ms per "
               "one-token request; the five others with a run record took 17 to 20 ms (four of them name no provider). Most H200 boards on AWS were not slow. Low and high are a 95% bootstrap interval over boards.")
        + show("Spread of the compute coefficient", spread, "From the 2,048-token prompt at batch 1, one value per board.")
        + show("Power without the extra decode step", power, "Between-board CV over boards at the standard power limit. Request energy uses measured durations. Subtracting a mean decode step leaves up to 746 W for some "
                                                            "short H100 and H200 prefills, above the 700 W limit, so prefill power for single prompts up to 1,024 tokens and small batches is only approximate.")
        + show("Decode with long prompts", context,
               "InferDES charges cache reads at the same rate as the weights. Both settings already exist in InferDES. Fitted on November prompts up to "
               "2,048 tokens, they remove most of the error at 8,192 but make the shorter held-out decode worse.")))


if __name__ == "__main__":
    main()
