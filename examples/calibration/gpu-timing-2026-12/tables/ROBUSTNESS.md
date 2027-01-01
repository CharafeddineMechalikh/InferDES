# Robustness checks (exploratory)

95% t intervals over boards. Held-out error: % over the eight held-out configurations, prefill corrected for the extra decode step. Request energy: the six original configurations, prefill as measured. The 500 W A100: the six original configurations, prefill corrected.

## Held-out error

| gpu | phase | quantity | boards | mean | low | high |
|---|---|---|---|---|---|---|
| A100 | prefill | M1 | 4 | 7.14 | 6.86 | 7.42 |
| A100 | prefill | M2 | 4 | 2.82 | 2.09 | 3.55 |
| A100 | prefill | M2 minus M1 | 4 | -4.32 | -5.07 | -3.56 |
| A100 | decode | M1 | 4 | 1.24 | 1.08 | 1.40 |
| A100 | decode | M2 | 4 | 2.26 | 2.02 | 2.49 |
| A100 | decode | M2 minus M1 | 4 | 1.02 | 0.82 | 1.22 |
| H100 | prefill | M1 | 4 | 5.16 | 4.58 | 5.74 |
| H100 | prefill | M2 | 4 | 5.16 | 4.29 | 6.04 |
| H100 | prefill | M2 minus M1 | 4 | 0.00 | -1.44 | 1.45 |
| H100 | decode | M1 | 4 | 2.46 | 0.90 | 4.02 |
| H100 | decode | M2 | 4 | 5.35 | 3.32 | 7.39 |
| H100 | decode | M2 minus M1 | 4 | 2.89 | 2.42 | 3.37 |
| H200 | prefill | M1 | 4 | 4.90 | 4.06 | 5.73 |
| H200 | prefill | M2 | 4 | 8.82 | 7.22 | 10.42 |
| H200 | prefill | M2 minus M1 | 4 | 3.92 | 1.56 | 6.29 |
| H200 | prefill | M1 without GPU-e590faac | 3 | 4.66 | 3.95 | 5.37 |
| H200 | decode | M1 | 4 | 1.99 | 1.32 | 2.66 |
| H200 | decode | M2 | 4 | 3.40 | 2.36 | 4.44 |
| H200 | decode | M2 minus M1 | 4 | 1.41 | 0.12 | 2.70 |
| H200 | decode | M1 without GPU-e590faac | 3 | 1.78 | 1.47 | 2.10 |

## Is the extra step in the November data?

| gpu | November boards | November request_ms | new boards request_ms | extra step off_ms | November excess in decode steps, median | min | max |
|---|---|---|---|---|---|---|---|
| A100 | 12 | 28.92 | 27.68 | 16.46 | 1.05 | 0.95 | 1.90 |
| H100 | 12 | 23.39 | 17.95 | 9.24 | 1.91 | 1.01 | 2.52 |
| H200 | 10 | 17.70 | 17.21 | 10.22 | 1.23 | 0.90 | 2.41 |

One-token requests with a single 128-token prompt. The time with the extra step off comes from one new board per GPU. An excess above one step is other request time, which varies between boards.

## Does a prefill overhead help once the extra step is removed?

| gpu | November overhead_ms | held-out prefill, none | with | held-out decode, none | with  | refitted on new boards, none | with   | own overhead, November boards_ms | own overhead, new boards_ms |
|---|---|---|---|---|---|---|---|---|---|
| A100 | 5.58 | 7.14 | 2.82 | 1.24 | 1.24 | 7.46 | 3.73 | 4.2 to 15.7 | 4.4 to 4.9 |
| H100 | 4.47 | 5.16 | 5.16 | 2.46 | 2.46 | 6.54 | 2.94 | 1.8 to 11.7 | 1.9 to 3.6 |
| H200 | 6.20 | 4.90 | 8.82 | 1.99 | 1.99 | 7.22 | 5.62 | 3.4 to 10.7 | 3.0 to 5.5 |

Beta stays at its M1 value here, so decode does not change. The refitted columns fit phi, and the overhead where used, on the new boards and predict each of the 14 configurations with that configuration left out.

## Request energy on the new boards alone, frozen watts

| gpu | boards | mean | low | high |
|---|---|---|---|---|
| A100 | 4 | 2.09 | 1.75 | 2.42 |
| H100 | 4 | 4.16 | 2.29 | 6.03 |
| H200 | 4 | 4.48 | 2.94 | 6.01 |

## The 500 W A100, reported separately

| gpu | board | power_limit_w | phase | M1 error_pct |
|---|---|---|---|---|
| A100 | GPU-6a3ca0ff | 500 | prefill | 12.39 |
| A100 | GPU-6a3ca0ff | 500 | decode | 1.78 |
