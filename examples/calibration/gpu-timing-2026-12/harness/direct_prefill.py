#!/usr/bin/env python3
"""Time prefill without vLLM's extra decode step, in two independent ways.

    python harness/direct_prefill.py --device H100 --engine async --out results/<run>/async.jsonl
    python harness/direct_prefill.py --device H100 --engine sync  --out results/<run>/sync.jsonl

async: the engine of the scored runs. Times a one-token request as before, then its engine steps one by one
       (the first is the prefill), then a full generation for the decode time.
sync:  the same engine with disable_async_output_proc, where a one-token request has no extra decode step.
       Its longer phase also gives prefill energy.
Configurations are the 14 of plans/grid.json, with one warm-up and three measured trials each.
"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_gpu_energy as runner  # noqa: E402

PLAN = json.loads((Path(__file__).resolve().parents[1] / "plans/grid.json").read_text())
TRIALS = 3


def repeat(work, seconds):
    count, end = 0, time.perf_counter() + seconds
    while count == 0 or time.perf_counter() < end:
        work()
        count += 1
    return count


def timed_steps(workload):
    """Seconds to add the requests, for the first engine step, and for the steps after it."""
    llm, clock = workload.llm, time.perf_counter
    workload.sync()
    start = clock()
    llm._validate_and_add_requests(workload.prompts, workload.params["prefill"], None, None)
    added = clock()
    llm.llm_engine.step()
    workload.sync()
    first, later = clock(), 0
    while llm.llm_engine.has_unfinished_requests():
        llm.llm_engine.step()
        later += 1
    workload.sync()
    return [added - start, first - added, clock() - first, later]


def trial(workload, meter, engine):
    record = {"phases": {}, "steps": []}
    request = lambda: workload.llm.generate(workload.prompts, workload.params["prefill"], use_tqdm=False)
    with meter.phase(record, "request", workload.sync) as phase:
        phase["units"] = repeat(request, 5.0 if engine == "sync" else 2.0)
    if engine == "async":
        repeat(lambda: record["steps"].append(timed_steps(workload)), 2.0)
        with meter.phase(record, "generate", workload.sync) as phase:
            workload.llm.generate(workload.prompts, workload.params["generate"], use_tqdm=False)
            phase["units"] = 1
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", required=True, choices=("A100", "H100", "H200"))
    parser.add_argument("--engine", required=True, choices=("async", "sync"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    meter = runner.Meter(0, 0.05)
    device = meter.identity()
    configs = [c for c in PLAN["configs"] if c["device"] == args.device]
    random.Random(device["uuid"]).shuffle(configs)
    spec = json.loads(json.dumps(PLAN["workloads"]["llama31_8b"]))
    if args.engine == "sync":
        spec["vllm"]["disable_async_output_proc"] = True
    with args.out.open("w") as handle:
        handle.write(json.dumps({"device_key": args.device, "device": device, "engine": args.engine,
                                 "engine_args": spec["vllm"], "environment": runner.environment()}) + "\n")
        for config in configs:
            workload = runner.GenerateWorkload(spec, config, PLAN["seed"])
            for i in range(1 + TRIALS):
                counts = {}
                if i == 0:
                    with runner.graph_counter(counts):
                        record = trial(workload, meter, args.engine)
                else:
                    record = trial(workload, meter, args.engine)
                record.update(batch=config["batch"], prompt=config["prompt_tokens"], warmup=i == 0, graph_steps=counts)
                handle.write(json.dumps(record) + "\n")
                handle.flush()
            print(args.engine, config["id"], "done", flush=True)
        handle.write(json.dumps({"finished": True}) + "\n")


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)  # vLLM sometimes hangs at interpreter exit
