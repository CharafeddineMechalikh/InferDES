# Run log, 31 December 2026 (UTC)

- 01:10: SHA-256 of `frozen/SHA256SUMS` (`cc13dca4...`) recorded by email, after the pilot (01:01 to 01:08) and before the first scored run (01:11). The plan said to record it before the pilot. It was not shared outside the project at the time.
- Pilot: one H100, 1x128, 16x2048 and 16x8192. None in block B, never scored. Its board was then used for the first full H100 run.
- 12 scored runs, 4 boards per GPU, all RunPod Secure Cloud, on demand, single GPU, 12 different UUIDs. 11 of them ran in parallel on separate instances.
- 1,224 of 1,224 trials valid (1,020 scored, 204 warm-up). No run excluded, retried or replaced.
- Changed after the freeze, outside the frozen files: the disk check in `preflight.py` (it ignored files already downloaded), the pilot configurations in `pod_run.sh`, and `rent_run.sh` (new).
- All instances deleted.
- Held-out errors were recomputed from the raw timestamps with separate code and match `tables/timing.csv`.
- After the runs, two automated (AI) reviews found that each one-token request includes an extra decode step. `analysis/corrected.py` and `tests/test_corrected.py` were added for this. The frozen files and the scored results were not changed.
- 02:13 to 02:32: direct prefill check on one more new board per GPU (`harness/direct_prefill.py`, data in `direct/`). The 5% rule was written into `analysis/direct_check.py` before the runs. All three passed. All instances deleted.
- InferDES (commit cfdac77) was run on the batch-1 cases with `analysis/simulator.py`. It was built from source against PureEdgeSim 6.1 source, with placeholder classes for the chart and graph libraries, which these runs do not use. This build reproduced the published `h100-vllm-llama31-8b/summary.csv` exactly.
- Two more automated (AI) reviews reproduced the numbers. They led to a weaker conclusion on the prefill overhead, a fix to the simulator averages (errors are now absolute per board), and extra checks in `analysis/direct_check.py`.
- Follow-up checks on the same data (`analysis/followup.py`, `analysis/simulator_batches.py`): the November overhead fit was skewed by the single 128-token prompt. No new runs.

## Second round, 31 December 2026 (UTC)

- 03:21:10: `frozen2/SHA256SUMS` hashed (`acfea69c...`) and recorded. The first rental started at 03:21:37. The hash was not shared outside the project at the time. The raw files do not store it, so the order rests on this log.
- Pilot: one H100, 29 minutes, all four stages. No locked file changed, so it counts as one of the 12 boards, as the plan allowed. The other boards were started after its first three stages passed the data checks, before any score was computed.
- 12 boards, 4 per GPU, all RunPod Secure Cloud. No board was left out.
- Two machines stalled while installing packages, before measuring. Setup was restarted on both. One H100 then ran normally. One H200 stalled again while downloading weights, was deleted without any data, and was replaced.
- The locked rules were scored once, at 04:27. `analysis/round2_checks.py` was written after that.
- All machines deleted.
- Three automated (AI) reviews recomputed the main numbers from the raw files with separate code and matched them. They led to the extra tables in `ROUND2_CHECKS.md`, including the one-request-at-a-time errors.
