#!/usr/bin/env python3
"""Second round: time prefill directly on new boards, with more prompts, longer prompts and a second model.

    python harness/round2.py --device H100 --stage short --out results/<run>/short.jsonl

Stages are listed in plans/round2.json. Each is one process with one engine. A trial is the same as in direct_prefill.py.
Prompts that do not fit into one prefill step (batch x prompt above max_num_batched_tokens) are used for decode only.
The short stage ends with an idle window that starts 15 s after the last load.
"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_gpu_energy as runner  # noqa: E402
from direct_prefill import repeat, timed_steps  # noqa: E402

PLAN = json.loads((ROOT / "plans/round2.json").read_text())


def workload_spec(stage):
    source = PLAN if stage["from"] == "round2" else json.loads((ROOT / f"plans/{stage['from']}.json").read_text())
    spec = json.loads(json.dumps(source["workloads"][stage["workload"]]))
    if stage["engine"] == "sync":
        spec["vllm"]["disable_async_output_proc"] = True
    return spec


def trial(workload, meter, engine, one_step):
    record = {"phases": {}, "steps": []}

    def generate(name):
        outputs = workload.llm.generate(workload.prompts, workload.params[name], use_tqdm=False)
        lengths = {len(o.outputs[0].token_ids) for o in outputs}
        if len(outputs) != workload.batch or lengths != {workload.params[name].max_tokens}:
            raise RuntimeError(f"{name}: {len(outputs)} outputs of lengths {lengths}")

    with meter.phase(record, "request", workload.sync) as phase:
        phase["units"] = repeat(lambda: generate("prefill"), 5.0 if engine == "sync" else 2.0)
    if engine == "async":
        if one_step:
            repeat(lambda: record["steps"].append(timed_steps(workload)), 2.0)
        with meter.phase(record, "generate", workload.sync) as phase:
            generate("generate")
            phase["units"] = 1
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", required=True, choices=("A100", "H100", "H200"))
    parser.add_argument("--stage", required=True, choices=PLAN["stages"])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stage, meter = PLAN["stages"][args.stage], runner.Meter(0, 0.05)
    spec, device = workload_spec(stage), meter.identity()
    configs = list(stage["configs"])
    random.Random(device["uuid"] + args.stage).shuffle(configs)
    with args.out.open("w") as handle:
        def write(record):
            handle.write(json.dumps(record) + "\n")
            handle.flush()

        write({"device_key": args.device, "device": device, "stage": args.stage, "engine": stage["engine"], "model": spec["hf_model"],
               "engine_args": spec["vllm"], "seed": PLAN["seed"], "environment": runner.environment()})
        for batch, prompt in configs:
            config = {"batch": batch, "prompt_tokens": prompt, "output_tokens": PLAN["output_tokens"]}
            workload = runner.GenerateWorkload(spec, config, PLAN["seed"])
            one_step = batch * prompt <= spec["vllm"]["max_num_batched_tokens"]
            for i in range(1 + PLAN["trials"]):
                counts = {}
                if i == 0:
                    with runner.graph_counter(counts):
                        record = trial(workload, meter, stage["engine"], one_step)
                else:
                    record = trial(workload, meter, stage["engine"], one_step)
                record.update(batch=batch, prompt=prompt, warmup=i == 0, one_step=one_step, graph_steps=counts)
                write(record)
            print(args.stage, f"{batch}x{prompt} done", flush=True)
        if args.stage == "short":
            time.sleep(15)
            record = {"phases": {}}
            with meter.phase(record, "idle", workload.sync):
                time.sleep(10)
            write({"idle": record["phases"]["idle"]})
        write({"finished": True})


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)  # vLLM sometimes hangs at interpreter exit
