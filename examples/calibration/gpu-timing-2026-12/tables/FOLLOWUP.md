# Follow-up checks (exploratory)

Written after the results were seen. Prefill has the extra decode step removed. Errors are in %. Fits use the four November boards per GPU, and beta stays at its M1 value.

## All 14 configurations on the new boards, no overhead

| gpu | prefill | decode | request energy, measured time | request energy, predicted time | prefill_w | decode_w |
|---|---|---|---|---|---|---|
| A100 | 7.63 | 1.36 | 2.64 | 3.25 | 390.40 | 322.61 |
| H100 | 5.86 | 2.61 | 4.41 | 4.43 | 695.69 | 490.15 |
| H200 | 6.59 | 2.38 | 4.44 | 4.79 | 687.77 | 532.69 |

MAPE over the six original and eight held-out configurations, 512 output tokens. The last energy column uses predicted time and predicted power together.

## Idle power once settled

| gpu | boards | whole window_w | whole window CV | last second_w | last second CV |
|---|---|---|---|---|---|
| A100 | 13 | 93.33 | 11.47 | 81.26 | 9.78 |
| H100 | 14 | 138.48 | 7.38 | 133.92 | 7.53 |
| H200 | 12 | 133.13 | 3.89 | 128.30 | 4.01 |

The five-second idle window starts right after load, so its mean includes some cooling down. The last second is sampled power. The model is loaded and the clocks stay high, so this is not the power of an unused GPU.

## Prefill overhead and the single 128-token prompt

| gpu | overhead | phi_tflops | overhead_ms | held-out, new boards | held-out, timed step | other November boards, without 1 x 128 | 1 x 128, new boards |
|---|---|---|---|---|---|---|---|
| A100 | none | 235.99 | 0.00 | 7.14 | 5.82 | 4.93 | -25.10 |
| A100 | fitted on all six | 247.97 | 5.83 | 2.85 | 1.22 | 2.30 | 11.54 |
| A100 | fitted without 1 x 128 | 255.16 | 10.62 | 4.61 | 3.61 | 1.33 | 41.67 |
| H100 | none | 613.78 | 0.00 | 5.16 | 5.74 | 2.48 | -29.18 |
| H100 | fitted on all six | 664.36 | 4.68 | 5.60 | 7.02 | 3.53 | 15.08 |
| H100 | fitted without 1 x 128 | 636.37 | 1.80 | 2.29 | 2.72 | 1.02 | -12.15 |
| H200 | none | 615.72 | 0.00 | 4.90 | 4.74 | 2.04 | -44.01 |
| H200 | fitted on all six | 680.68 | 6.32 | 9.09 | 10.93 | 5.91 | 14.08 |
| H200 | fitted without 1 x 128 | 631.09 | 1.18 | 2.46 | 2.52 | 0.87 | -33.18 |

Without 1 x 128 in the fit, an overhead helps on all three GPUs. It does not fix 1 x 128 itself.

## Leaving one configuration out of the overhead fit

| gpu | left out of the fit | overhead_ms | held-out, new boards |
|---|---|---|---|
| A100 | 1 x 128 | 10.62 | 4.61 |
| A100 | 1 x 2048 | 5.82 | 2.70 |
| A100 | 8 x 128 | 5.71 | 2.26 |
| A100 | 8 x 2048 | 5.76 | 3.53 |
| A100 | 16 x 128 | 5.82 | 2.61 |
| A100 | 16 x 2048 | 5.79 | 3.24 |
| H100 | 1 x 128 | 1.80 | 2.29 |
| H100 | 1 x 2048 | 4.68 | 5.59 |
| H100 | 8 x 128 | 4.89 | 6.02 |
| H100 | 8 x 2048 | 4.75 | 5.86 |
| H100 | 16 x 128 | 4.70 | 5.58 |
| H100 | 16 x 2048 | 4.78 | 5.93 |
| H200 | 1 x 128 | 1.18 | 2.46 |
| H200 | 1 x 2048 | 6.34 | 9.11 |
| H200 | 8 x 128 | 6.71 | 10.07 |
| H200 | 8 x 2048 | 6.46 | 9.45 |
| H200 | 16 x 128 | 6.36 | 9.15 |
| H200 | 16 x 2048 | 6.49 | 9.53 |

On H100 and H200 only 1 x 128 changes the result much. On A100 it moves the overhead from about 6 to 11 ms.

## Boards that are slow at 1 x 128

| gpu | boards | 1 x 128, fastest_ms | slowest_ms | extra ms at 8 x 128 per extra ms | at 1 x 2048 | watts during the extra time | low | high | idle_w | prefill_w at 1 x 2048 | own overhead, all six | without 1 x 128 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A100 | 15 | 15.78 | 27.85 | 0.21 | 0.19 | 104.38 | -9.46 | 157.22 | 92.91 | 393.90 | 4.4 to 15.7 ms | 6.3 to 12.6 ms |
| H100 | 16 | 9.34 | 21.77 | 0.10 | 0.04 | 119.02 | 96.76 | 145.53 | 137.46 | 711.15 | 1.8 to 11.7 ms | 1.2 to 3.2 ms |
| H200 | 14 | 9.63 | 18.97 | 0.10 | 0.11 | 162.73 | 71.11 | 177.58 | 129.83 | 702.95 | 3.0 to 10.7 ms | 1.0 to 2.7 ms |

Boards that are slow at 1 x 128 are nearly as fast as the others on larger prefills, and their extra time adds little more than idle power, so the GPU is mostly waiting. The cause was not measured. All five November H100 boards recorded on AWS took 26 to 30 ms per one-token request; the five others with a run record took 17 to 20 ms (four of them name no provider). Most H200 boards on AWS were not slow. Low and high are a 95% bootstrap interval over boards.

## Spread of the compute coefficient

| gpu | phi_tflops, fit boards | 95% t interval, 4 boards | all boards | mean | min | max | timed step, 1 board |
|---|---|---|---|---|---|---|---|
| A100 | 235.99 | +-3.5 | 15 | 237.60 | 233.17 | 243.27 | 229.46 |
| H100 | 613.78 | +-16.3 | 16 | 612.44 | 587.86 | 625.90 | 641.50 |
| H200 | 615.72 | +-16.4 | 14 | 616.69 | 602.38 | 627.53 | 634.93 |

From the 2,048-token prompt at batch 1, one value per board.

## Power without the extra decode step

| gpu | prefill CV at 1 x 128 | largest other prefill CV | request energy error, unseen boards | new boards alone |
|---|---|---|---|---|
| A100 | 9.33 | 0.78 | 3.51 | 2.08 |
| H100 | 21.29 | 1.62 | 3.72 | 4.11 |
| H200 | 10.01 | 0.93 | 4.49 | 4.22 |

Between-board CV over boards at the standard power limit. Request energy uses measured durations. Subtracting a mean decode step leaves up to 746 W for some short H100 and H200 prefills, above the 700 W limit, so prefill power for single prompts up to 1,024 tokens and small batches is only approximate.

## Decode with long prompts

| gpu | decode | cost.kvReadFraction | model.activationTrafficBytesPerSequence, MB | held-out MAPE | other November boards MAPE | 8 x 8192 | 16 x 8192 |
|---|---|---|---|---|---|---|---|
| A100 | current | 1.00 | 0.00 | 1.24 | 3.01 | 5.44 | 7.11 |
| A100 | two settings fitted | 0.86 | 77.45 | 1.58 | 1.90 | 2.92 | 3.33 |
| H100 | current | 1.00 | 0.00 | 2.46 | 3.55 | 9.83 | 14.27 |
| H100 | two settings fitted | 0.69 | 105.56 | 4.40 | 1.79 | 1.56 | 1.58 |
| H200 | current | 1.00 | 0.00 | 1.99 | 2.38 | 10.36 | 16.88 |
| H200 | two settings fitted | 0.66 | 99.04 | 2.93 | 0.95 | 0.54 | 1.53 |

InferDES charges cache reads at the same rate as the weights. Both settings already exist in InferDES. Fitted on November prompts up to 2,048 tokens, they remove most of the error at 8,192 but make the shorter held-out decode worse.
