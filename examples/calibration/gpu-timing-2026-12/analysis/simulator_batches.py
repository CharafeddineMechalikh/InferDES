"""Run InferDES on whole batches and compare the end of prefill with the new boards (exploratory).

    python analysis/simulator_batches.py --inferdes <InferDES checkout> --classpath <jar or classes> [--java java]

All requests arrive together. InferDES prefills them one after another, vLLM in one step.
Corrected coefficients (M1). Writes tables/SIMULATOR_BATCHES.md.
"""
import argparse
import csv
import statistics as st
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import roofline
from common import FIT_SET, GPUS, ROOT, new_runs, november, timing_rows
from corrected import remove_step
from evaluate import table
from followup import fit_context
from simulator import SCENARIO


def simulate(args, folder, case):
    gpu, k, batch, prompt, settings = case
    name = f"{gpu}-{batch}-{prompt}-{len(settings)}"
    changes = {"experiment.name": name, "experiment.outputDir": folder / name, "device.achievedTFLOPS.fp16": k["phi"] / 1e12,
               "device.memoryBandwidthGBs": k["beta"] / 1e9, "device.memoryGiB": 141 if gpu == "H200" else 80,
               "replica.maxBatchSize": batch, "replica.maxPrefillChunkTokens": prompt, "workload.maxRequests": batch,
               "workload.intervalSeconds": 1e-6, "workload.inputDistribution.value": prompt,
               "cost.supportedMaxBatchSize": batch, "cost.supportedMaxStepTokens": prompt}
    lines = (args.inferdes / SCENARIO).read_text().splitlines()
    assert set(changes) <= {line.split("=")[0] for line in lines}
    lines = [f"{key}={changes[key]}" if (key := line.split("=")[0]) in changes else line for line in lines]
    path = folder / f"{name}.properties"
    path.write_text("\n".join(lines + [f"{key}={value}" for key, value in settings.items()]))
    subprocess.run([args.java, "-cp", args.classpath, "com.mechalikh.inferdes.cli.Main", path], check=True, capture_output=True)
    rows = list(csv.DictReader(next((folder / name).rglob("requests.csv")).open()))
    assert len(rows) == batch and all(int(r["output_tokens_generated"]) == 512 for r in rows)
    last = max(rows, key=lambda r: float(r["first_token_time_s"]))
    return float(last["ttft_s"]), float(last["tpot_s"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inferdes", type=Path, required=True)
    parser.add_argument("--classpath", required=True)
    parser.add_argument("--java", default="java")
    args = parser.parse_args()
    old, (new, _) = november(), new_runs(ROOT / "results")
    cases, prefill, decode = [], [], []
    for gpu in GPUS:
        fit = [remove_step(b["cells"]) for b in old.values() if b["gpu"] == gpu and b["set"] == FIT_SET]
        k = roofline.fit("M1", [r for c in fit for r in timing_rows(c)])
        fraction, extra = fit_context(fit, k["beta"])
        keys = sorted({key for b in new.values() for key in b["grid"] if key[0] > 1}, key=lambda key: key[::-1])
        cases += [(gpu, k, *key, {}) for key in keys]
        cases += [(gpu, k, b, 8192, s) for b in (8, 16)
                  for s in ({}, {"cost.kvReadFraction": fraction, "model.activationTrafficBytesPerSequence": extra})]
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda case: simulate(args, Path(folder), case), cases))
    for (gpu, k, batch, prompt, settings), (first, step) in zip(cases, results):
        boards = [b for b in new.values() if b["gpu"] == gpu]
        if prompt < 8192:
            measured = [b["grid"][batch, prompt]["ps"] - b["grid"][batch, prompt]["ds"] for b in boards]
            one_step = roofline.predict(k, "prefill", batch, prompt)
            prefill.append({"gpu": gpu, "batch": batch, "prompt_tokens": prompt, "measured_ms": 1e3 * st.fmean(measured),
                            "InferDES_ms": 1e3 * first, "InferDES error_pct": 100 * st.fmean(first / m - 1 for m in measured),
                            "one step error_pct": 100 * st.fmean(one_step / m - 1 for m in measured)})
        else:
            measured = [b["long"][batch, prompt]["ds"] for b in boards]
            decode.append({"gpu": gpu, "batch": batch, "prompt_tokens": prompt, "context settings": "fitted" if settings else "default",
                           "measured_ms": 1e3 * st.fmean(measured), "InferDES_ms": 1e3 * step,
                           "error_pct": 100 * st.fmean(step / m - 1 for m in measured)})
    (ROOT / "tables/SIMULATOR_BATCHES.md").write_text("\n".join(
        ["# InferDES on whole batches (exploratory)", "", "Means of four new boards per GPU. Measured prefill has the extra decode step removed.", "",
         "## Time until every request in the batch has its first token", "", table(prefill, list(prefill[0])), "",
         "`one step` is our extension, which treats the batch as one step. The two agree from 512 tokens up. With 128-token prompts "
         "InferDES reads the weights once per request, so it is much too slow.", "",
         "## Decode step with 8,192-token prompts", "", table(decode, list(decode[0])), "",
         "The fitted settings are `cost.kvReadFraction` and `model.activationTrafficBytesPerSequence`, see FOLLOWUP.md.", ""]))


if __name__ == "__main__":
    main()
