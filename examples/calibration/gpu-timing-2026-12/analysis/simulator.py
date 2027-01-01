"""Run InferDES itself on the single-request configurations and compare it with the new boards.

    python analysis/simulator.py --inferdes <InferDES checkout> --classpath <jar or classes> [--java java]

One request at a time, prompts of 128 to 2,048 tokens, 512 output tokens. Two sets of coefficients, both fitted on
the November fit boards with InferDES's recipe (M1): prefill as measured, and with the extra decode step removed.
- First token is compared with corrected prefill.
- Total time and energy are compared with the measured full generation, which includes vLLM's extra step.
Writes tables/SIMULATOR.md and simulator.csv.
"""
import argparse
import csv
import statistics as st
import subprocess
import tempfile
from pathlib import Path

import roofline
from common import FIT_SET, GPUS, ROOT, new_runs, november, timing_rows
from corrected import remove_step
from evaluate import table

PROMPTS = (128, 512, 1024, 2048)
REQUESTS, DURATION = 3, 90
SCENARIO = "examples/calibration/scenarios/h100-vllm-llama31-8b.properties"


def simulate(args, folder, name, changes):
    lines = (args.inferdes / SCENARIO).read_text().splitlines()
    keys = {line.split("=")[0] for line in lines if "=" in line and not line.startswith("#")}
    assert set(changes) <= keys, set(changes) - keys
    path = folder / f"{name}.properties"
    path.write_text("\n".join(f"{k}={changes[k]}" if (k := line.split("=")[0]) in changes else line for line in lines))
    subprocess.run([args.java, "-cp", args.classpath, "com.mechalikh.inferdes.cli.Main", path], check=True, capture_output=True)
    summary = next((folder / name).rglob("summary.csv"))
    row = next(csv.DictReader(summary.open()))
    assert int(row["requests_completed"]) == REQUESTS
    busy = float(row["e2e_s_mean"]) * REQUESTS
    active = float(row["energy_j"]) - float(changes["device.idlePowerWatts"]) * (DURATION - busy)
    return float(row["ttft_s_mean"]), float(row["e2e_s_mean"]), active / REQUESTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inferdes", type=Path, required=True)
    parser.add_argument("--classpath", required=True)
    parser.add_argument("--java", default="java")
    args = parser.parse_args()
    old, (new, _) = november(), new_runs(ROOT / "results")
    rows = []
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for gpu in GPUS:
            fit = [b["cells"] for b in old.values() if b["gpu"] == gpu and b["set"] == FIT_SET]
            boards = [b["grid"] for b in new.values() if b["gpu"] == gpu]
            for data, change in (("as measured", lambda c: c), ("corrected", remove_step)):
                cells = [change(c) for c in fit]
                k = roofline.fit("M1", [r for c in cells for r in timing_rows(c)])
                watts = roofline.fit_power(cells)
                for prompt in PROMPTS:
                    name = f"{gpu}-{data.replace(' ', '-')}-{prompt}"
                    first, total, joules = simulate(args, folder, name, {
                        "experiment.name": name, "experiment.outputDir": folder / name,
                        "device.achievedTFLOPS.fp16": k["phi"] / 1e12, "device.memoryBandwidthGBs": k["beta"] / 1e9,
                        "device.idlePowerWatts": st.fmean(c["idle_w"] for b in fit for c in b.values()),
                        "device.prefillPowerWatts": watts[0], "device.decodePowerWatts": watts[1],
                        "device.memoryGiB": 141 if gpu == "H200" else 80, "workload.inputDistribution.value": prompt})
                    measured = [(c[1, prompt]["ps"] - c[1, prompt]["ds"], c[1, prompt]["ps"] + 511 * c[1, prompt]["ds"],
                                 c[1, prompt]["pj"] + 511 * c[1, prompt]["dj"]) for c in boards]
                    row = {"gpu": gpu, "prefill data": data, "prompt_tokens": prompt}
                    for i, (label, value, scale) in enumerate((("first_token_ms", first, 1e3), ("total_s", total, 1), ("energy_j", joules, 1))):
                        row |= {f"{label}": scale * st.fmean(m[i] for m in measured), f"{label}_simulated": scale * value,
                                f"{label}_error_pct": 100 * st.fmean(value / m[i] - 1 for m in measured),
                                f"{label}_mape_pct": 100 * st.fmean(abs(value / m[i] - 1) for m in measured)}
                    rows.append(row)
    summary = [{"gpu": gpu, "prefill data": data, **{f"{q}_mape_pct": st.fmean(r[f"{q}_mape_pct"] for r in rows
                if (r["gpu"], r["prefill data"]) == (gpu, data)) for q in ("first_token_ms", "total_s", "energy_j")}}
               for gpu in GPUS for data in ("as measured", "corrected")]
    with (ROOT / "tables/simulator.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / "tables/SIMULATOR.md").write_text("\n".join(
        ["# InferDES against the new boards, one request at a time", "",
         "Coefficients come from the November fit boards. Measured values are means of four new boards per GPU. "
         "`prefill data` says which prefill times the compute coefficient was fitted on. First token is compared with "
         "corrected prefill in both cases.", "",
         "With one request at a time the simulator returns the same step times as the equations, so this checks the "
         "implementation and is not independent evidence for the fit. Decode is about 98% of total time, so total time "
         "says little about prefill.", "", "## MAPE over four prompt lengths and four boards", "",
         table(summary, list(summary[0])), "", "## By prompt length", "", table(rows, list(rows[0])), ""]))
    print((ROOT / "tables/SIMULATOR.md").read_text())


if __name__ == "__main__":
    main()
