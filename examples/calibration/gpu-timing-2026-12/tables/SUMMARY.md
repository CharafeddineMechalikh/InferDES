# InferDES calibration on A100, H100 and H200

First round only. The second round, with prefill timed directly, is in ROUND2.md.

Llama-3.1-8B, vLLM 0.6.4.post1, 512 output tokens. InferDES's own equations and recipe, with no added overhead. Batched prefill uses our extension of the prefill equation.

## Effective coefficients

Fitted on the four November boards per GPU: compute and bandwidth at batch 1, prefill power on all six configurations. Before and after removing the extra decode step.

| gpu | phi_tflops, before | phi_tflops | beta_gb_s | prefill_w, before | prefill_w |
|---|---|---|---|---|---|
| A100 | 217.71 | 235.99 | 1349.70 | 388.93 | 390.40 |
| H100 | 539.75 | 613.78 | 2148.87 | 688.73 | 695.69 |
| H200 | 553.81 | 615.72 | 2637.03 | 683.54 | 687.77 |

## Held-out configurations

Eight configurations on four new boards per GPU: batches 1, 4 and 16 with prompts of 512 and 1,024, and batch 4 with 128 and 2,048. Prefill has vLLM's extra decode step subtracted. InferDES prefills one request at a time, so the six batched configurations use our extension of its equation.

| gpu | phase | mae_ms | rmse_ms | mape_pct | board_mape_min | board_mape_max |
|---|---|---|---|---|---|---|
| A100 | prefill | 26.53 | 40.90 | 7.14 | 6.94 | 7.35 |
| A100 | decode | 0.16 | 0.24 | 1.24 | 1.10 | 1.33 |
| H100 | prefill | 4.03 | 6.47 | 5.16 | 4.75 | 5.60 |
| H100 | decode | 0.18 | 0.22 | 2.46 | 1.36 | 3.67 |
| H200 | prefill | 4.01 | 5.94 | 4.90 | 4.36 | 5.60 |
| H200 | decode | 0.13 | 0.16 | 1.99 | 1.65 | 2.61 |

## Prefill timed directly

One more new board per GPU, with the prefill engine step timed on its own.

| gpu | configurations | mae_ms | rmse_ms | mape_pct |
|---|---|---|---|---|
| A100 | held out | 14.65 | 21.84 | 5.82 |
| A100 | 1 x 128 | 3.92 | 3.92 | 24.74 |
| H100 | held out | 6.82 | 10.37 | 5.74 |
| H100 | 1 x 128 | 1.62 | 1.62 | 17.76 |
| H200 | held out | 5.82 | 8.38 | 4.74 |
| H200 | 1 x 128 | 3.92 | 3.92 | 39.14 |

## InferDES simulator, one request at a time

Mean of four new boards per GPU. One request at a time, the simulator repeats the equations above. Decode is about 98% of total time.

| gpu | prompt_tokens | first_token_ms | first_token_ms_simulated | first_token_ms_error_pct | total_s | total_s_simulated | total_s_error_pct | energy_j | energy_j_simulated | energy_j_error_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| A100 | 128 | 15.90 | 11.91 | -25.10 | 6.04 | 6.11 | 1.11 | 1943.25 | 1972.43 | 1.51 |
| A100 | 512 | 38.59 | 35.14 | -8.94 | 6.08 | 6.15 | 1.22 | 1922.13 | 1987.64 | 3.43 |
| A100 | 1024 | 74.41 | 70.85 | -4.77 | 6.17 | 6.21 | 0.80 | 1961.86 | 2009.79 | 2.48 |
| A100 | 2048 | 141.95 | 144.04 | 1.47 | 6.27 | 6.34 | 1.05 | 2008.61 | 2054.75 | 2.32 |
| H100 | 128 | 10.66 | 7.48 | -29.18 | 3.74 | 3.84 | 2.58 | 1783.63 | 1883.05 | 5.72 |
| H100 | 512 | 15.60 | 13.51 | -13.31 | 3.72 | 3.86 | 3.65 | 1806.85 | 1893.11 | 4.86 |
| H100 | 1024 | 28.29 | 27.24 | -3.63 | 3.75 | 3.89 | 3.63 | 1828.63 | 1910.49 | 4.59 |
| H100 | 2048 | 55.67 | 55.38 | -0.46 | 3.81 | 3.95 | 3.48 | 1861.42 | 1945.71 | 4.63 |
| H200 | 128 | 11.11 | 6.10 | -44.01 | 3.13 | 3.13 | -0.12 | 1538.09 | 1667.20 | 8.48 |
| H200 | 512 | 15.06 | 13.47 | -10.57 | 3.08 | 3.15 | 2.08 | 1559.25 | 1677.47 | 7.65 |
| H200 | 1024 | 28.03 | 27.16 | -3.11 | 3.14 | 3.17 | 1.10 | 1577.56 | 1693.81 | 7.43 |
| H200 | 2048 | 55.08 | 55.21 | 0.23 | 3.16 | 3.23 | 2.13 | 1615.05 | 1726.96 | 7.00 |

## Power between boards

Range over the six configurations. Idle is read right after load. The highest prefill value is a single 128-token prompt; the others are below 2%. Prefill includes the extra decode step. Without it, that value is 9% (A100), 21% (H100), 10% (H200).

| gpu | power | boards | mean_w | between_board_cv_min_pct | between_board_cv_max_pct |
|---|---|---|---|---|---|
| A100 | idle | 13 | 93.34 | 11.03 | 12.09 |
| A100 | prefill | 15 | 381.56 | 0.38 | 7.10 |
| A100 | decode | 15 | 321.10 | 4.04 | 4.54 |
| H100 | idle | 14 | 138.47 | 7.12 | 8.13 |
| H100 | prefill | 16 | 640.60 | 0.29 | 15.41 |
| H100 | decode | 16 | 494.55 | 3.62 | 4.61 |
| H200 | idle | 12 | 133.18 | 3.34 | 4.55 |
| H200 | prefill | 14 | 644.56 | 0.16 | 7.18 |
| H200 | decode | 14 | 526.58 | 2.76 | 3.69 |

## Request energy on unseen boards

Prefill and decode watts from the four fit boards, with measured durations, so timing error is not included. Boards at the standard power limit; most are November boards. With the extra decode step removed: see FOLLOWUP.md.

| gpu | unseen_boards | mean_mape_pct | worst_board_pct |
|---|---|---|---|
| A100 | 11 | 3.61 | 9.07 |
| H100 | 12 | 3.96 | 5.87 |
| H200 | 10 | 4.80 | 7.23 |
