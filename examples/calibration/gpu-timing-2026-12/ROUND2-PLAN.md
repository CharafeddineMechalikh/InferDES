# Second round: plan written before the runs

Four new boards per GPU (A100 SXM 80GB at 400 W, H100 SXM, H200 SXM) on RunPod. Same engine, versions and settings as the first round.

| Stage | What it measures |
|---|---|
| short | Llama-3.1-8B, eight configurations not measured before and the original six. Prefill is timed as one engine step. |
| sync | The same 14 configurations with the extra decode step switched off, for prefill power without subtraction |
| long | Prompts of 4,096 and 8,192 tokens. Five of these configurations were not measured before. |
| qwen | Qwen2.5-7B-Instruct on the same 14 configurations, predicted with the Llama-3.1-8B values unchanged |

Each configuration has one warm-up and three measured trials. The models, the four rules and the reasons for leaving out a board are in `analysis/round2.py`. Predictions, coefficients and file hashes are in `frozen2/`.

## What was already known

- The small overhead and the cache settings were found after seeing the first round. This round is their first real test.
- On the November runs of Llama-2-7B and 13B, the Llama-3.1-8B values miss prefill by 8 to 18% and decode by 4 to 9%. The 10% limit for the second model may therefore not be met.
- Four boards per GPU are too few for a formal significance test. The rules ask for the same direction on every board instead.

## Pilot

The first H100 is the pilot. It counts as one of the four boards if it completes and no locked file changes afterwards. If a locked file has to change, the pilot is discarded, the change is written in `RUN-LOG.md`, and new hashes are recorded before the next rental.
