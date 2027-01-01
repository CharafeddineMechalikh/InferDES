# InferDES timing and board-variability runs

Prefill and decode timing for Llama-3.1-8B on vLLM 0.6.4.post1, on A100 SXM 80GB, H100 SXM and H200 SXM. Four boards per GPU, measured on 31 December 2026 (UTC), are scored against predictions fitted on November data and frozen beforehand. **Start with `tables/ROUND2.md` and `tables/SUMMARY.md`.**

## Second round

Twelve more boards, with prefill timed directly and new predictions fixed beforehand (`ROUND2-PLAN.md`, `frozen2/`, data in `round2/`).

- The subtraction holds on all three GPUs (median gap 0.8% to 1.9%, largest 7.2% apart from the stalled step described below).
- With no overhead, prefill error on eight new configurations is 8.9%, 7.4% and 8.3% (A100, H100, H200), and decode error 1.9%, 2.3% and 1.8%.
- The small overhead met its rule on H100 and H200, but it raises the prefill error at 4,096 and 8,192 tokens there. It did not meet the rule on A100. One A100 prefill step took 4.3 s instead of 1.55 s. The locked score keeps it, which also raises the A100 RMSE. With the median trial, A100 would just meet the rule (8.2% to 7.2%), but single short prompts get worse.
- The cache settings met their rule on A100 and H200, not on H100, where short decode gets 1.3 points worse.
- The Llama-3.1-8B values stay within 10% for Qwen2.5-7B, leaving out the single 128-token prompt as planned. With it, prefill error is 10.3%, 8.8% and 10.4%.
- `tables/ROUND2_CHECKS.md` holds the checks added afterwards.

## Known problem: "prefill" includes one decode step

Prefill was timed as a one-token request. vLLM runs one more decode step after the last token and discards it, so every measured prefill, November's fit data included, is a prefill plus one decode step. All 207 counted warm-up trials show it. November did not count steps, but the vLLM startup lines of all 12 fit boards show asynchronous output processing on, with the same version and settings (`data/november_engine_log.txt`), and its times match (`tables/ROBUSTNESS.md`).

- `tables/REPORT.md` holds the frozen test, scored as planned. Read its prefill rows as one-token request time.
- `tables/CORRECTED.md` subtracts the step and refits. It was written after the results were seen, so it is exploratory.
- `tables/DIRECT.md` checks that subtraction on one more new board per GPU, by timing the prefill step on its own and by switching the extra step off (`sync`, 1% to 4% above the timed step at the median). The median gap to the timed step is 0.9% (A100), 2.1% (H100) and 2.1% (H200), against a 5% limit set before the runs.
- Decode time and total request time are not affected.
- With the step removed, M2 predicts prefill better than M1 only on the A100, and decode worse on all three GPUs. The step explains 69% (A100), 63% (H100) and 49% (H200) of its fitted prefill overhead. M2 is worse on decode because it also refits the bandwidth, not because of the overhead.
- A smaller prefill overhead may still be real. In the November fit a single 128-token prompt skews it. Without that configuration, an overhead of 1.8 ms (H100), 1.2 ms (H200) and 10.6 ms (A100) lowers held-out prefill error on all three GPUs (5.2 to 2.3%, 4.9 to 2.5%, 7.1 to 4.6%). This was found after the results were seen. See `tables/FOLLOWUP.md`.
- `tables/SIMULATOR_BATCHES.md` runs InferDES on whole batches. It is 24% to 125% too slow for batches of 128-token prompts and agrees with the one-step equation from 512 tokens up.

## Reading the results

- **M1** is InferDES's current H100 recipe (`fit_power.py`, batch 1, no overhead), applied here to all three GPUs. **M1b** fits the same two coefficients on all six configurations. **M2** adds a prefill overhead.
- Batched prefill uses our own extension of the InferDES equations. The simulator prefills one request at a time.
- Compute and bandwidth coefficients are effective values for this model and engine, not hardware properties. The bandwidth value changes when 8,192-token prompts are added.
- `tables/SIMULATOR.md` runs InferDES itself on single requests. There it repeats the equations, so it checks the implementation and not the fit. `tables/ROBUSTNESS.md` has intervals over boards.
- Idle power is the mean of a five-second window right after load, which includes some cooling down. Once settled it is 81, 134 and 128 W, and varies by 10%, 8% and 4% between boards. See `tables/FOLLOWUP.md`. The second round waits 15 s first and gives 88, 136 and 120 W.
- The held-out configurations lie inside the fitted range, so the test covers interpolation.
- "T1 other November boards" includes one A100 with a 500 W limit. Without it, M2 prefill error there is 3.2%, not 3.8%.
- One H200 (`GPU-e590faac...`) switches between two decode speeds with no slowdown flag. It is kept.
- November ran on Modal and these runs on RunPod. Board, host, driver and provider changed together.

## Commands

Python 3.12, after `pip install -r analysis/requirements.txt pytest`:

| Command | Does |
|---|---|
| `python analysis/collect.py` | Unpacks and checks each run |
| `python analysis/freeze.py --check` | Confirms the frozen files are unchanged |
| `python analysis/evaluate.py` | Scores the frozen predictions |
| `python analysis/corrected.py` | Scores again without the extra decode step |
| `python analysis/direct_check.py` | Checks the subtraction against the direct timings |
| `python analysis/simulator.py --inferdes ... --classpath ...` | Runs InferDES on the single-request cases |
| `python analysis/robustness.py` | Intervals and unusual boards |
| `python analysis/followup.py` | Overhead without the shortest prompt, coefficient spread, long-prompt decode |
| `python analysis/simulator_batches.py --inferdes ... --classpath ...` | Runs InferDES on whole batches |
| `python analysis/round2.py` | Scores the second round (`--check` confirms its locked files) |
| `python analysis/round2_checks.py` | Second-round checks added after the results |
| `python analysis/summary.py` | Collects the results for the paper |
| `python -m pytest tests -q` | Tests, on a simulated GPU |

The simulated GPU takes its timings from M2, so the tests check the code and not whether M2 is right. The simulation did not include vLLM's extra step, which is why they missed it.

`rent_run.sh` rents one RunPod GPU, runs `pod_run.sh` on it, copies the results back and deletes it. `MODE=direct` runs the direct prefill check instead, and `MODE=round2` the second round.

## Files

- `inferdes-experiment-design.md`, next to this folder: the plan as written before the runs
- `RUN-LOG.md`: what was run, and what differed from the plan
- `ROUND2-PLAN.md`: the plan of the second round
- `frozen/`, `frozen2/`: coefficients, predictions and hashes of every file that must not change

## Source and license

`harness/measure_gpu_energy.py` and `harness/gpu_energy_protocol.py` are modified from MLSys·im, and `data/november_boards.csv`, `data/known_boards.json` and `data/november_engine_log.txt` come from its measurements. Copyright 2026 Vijay Janapa Reddi and MLSys·im contributors, Apache License 2.0 (`harness/LICENSE.md`).
