# Exploratory correction: prefill without the extra decode step

All 207 counted warm-up trials show one extra decode step per one-token request. The step is removed by subtracting each board's own mean decode step, so corrected prefill is an estimate, not a direct measurement. Written after the results were seen.

## Held-out configurations, new boards

| gpu | prefill data | model | phase | mae_ms | rmse_ms | mape_pct | board_mape_min | board_mape_max |
|---|---|---|---|---|---|---|---|---|
| A100 | as measured | M1 | prefill | 49.66 | 74.80 | 14.75 | 14.52 | 14.99 |
| A100 | as measured | M1 | decode | 0.16 | 0.24 | 1.24 | 1.10 | 1.33 |
| A100 | as measured | M1b | prefill | 41.32 | 61.62 | 13.91 | 13.70 | 14.10 |
| A100 | as measured | M1b | decode | 1.95 | 1.96 | 15.57 | 15.36 | 15.70 |
| A100 | as measured | M2 | prefill | 12.64 | 19.87 | 2.65 | 1.96 | 2.99 |
| A100 | as measured | M2 | decode | 0.28 | 0.30 | 2.27 | 2.11 | 2.40 |
| A100 | corrected | M1 | prefill | 26.53 | 40.90 | 7.14 | 6.94 | 7.35 |
| A100 | corrected | M1 | decode | 0.16 | 0.24 | 1.24 | 1.10 | 1.33 |
| A100 | corrected | M1b | prefill | 22.24 | 34.23 | 6.71 | 6.51 | 6.92 |
| A100 | corrected | M1b | decode | 0.90 | 0.92 | 7.27 | 7.08 | 7.39 |
| A100 | corrected | M2 | prefill | 13.14 | 20.78 | 2.82 | 2.15 | 3.18 |
| A100 | corrected | M2 | decode | 0.28 | 0.30 | 2.26 | 2.10 | 2.39 |
| H100 | as measured | M1 | prefill | 18.28 | 27.24 | 15.79 | 15.16 | 16.10 |
| H100 | as measured | M1 | decode | 0.18 | 0.22 | 2.46 | 1.36 | 3.67 |
| H100 | as measured | M1b | prefill | 15.12 | 22.36 | 15.00 | 14.81 | 15.14 |
| H100 | as measured | M1b | decode | 1.58 | 1.59 | 20.57 | 18.87 | 22.34 |
| H100 | as measured | M2 | prefill | 3.67 | 5.21 | 4.31 | 3.88 | 4.69 |
| H100 | as measured | M2 | decode | 0.40 | 0.42 | 5.22 | 3.74 | 6.77 |
| H100 | corrected | M1 | prefill | 4.03 | 6.47 | 5.16 | 4.75 | 5.60 |
| H100 | corrected | M1 | decode | 0.18 | 0.22 | 2.46 | 1.36 | 3.67 |
| H100 | corrected | M1b | prefill | 3.37 | 5.30 | 5.13 | 4.51 | 6.15 |
| H100 | corrected | M1b | decode | 0.97 | 0.97 | 12.61 | 11.02 | 14.26 |
| H100 | corrected | M2 | prefill | 4.71 | 6.88 | 5.16 | 4.60 | 5.81 |
| H100 | corrected | M2 | decode | 0.41 | 0.43 | 5.35 | 3.87 | 6.90 |
| H200 | as measured | M1 | prefill | 15.90 | 23.17 | 14.33 | 13.69 | 15.03 |
| H200 | as measured | M1 | decode | 0.13 | 0.16 | 1.99 | 1.65 | 2.61 |
| H200 | as measured | M1b | prefill | 13.44 | 19.31 | 13.74 | 13.08 | 14.75 |
| H200 | as measured | M1b | decode | 1.30 | 1.31 | 20.42 | 18.42 | 22.05 |
| H200 | as measured | M2 | prefill | 5.07 | 6.73 | 6.65 | 5.22 | 7.17 |
| H200 | as measured | M2 | decode | 0.21 | 0.23 | 3.30 | 2.58 | 4.09 |
| H200 | corrected | M1 | prefill | 4.01 | 5.94 | 4.90 | 4.36 | 5.60 |
| H200 | corrected | M1 | decode | 0.13 | 0.16 | 1.99 | 1.65 | 2.61 |
| H200 | corrected | M1b | prefill | 3.32 | 4.85 | 4.77 | 4.27 | 5.57 |
| H200 | corrected | M1b | decode | 0.88 | 0.90 | 13.89 | 12.00 | 15.43 |
| H200 | corrected | M2 | prefill | 6.47 | 9.04 | 8.82 | 7.32 | 9.39 |
| H200 | corrected | M2 | decode | 0.21 | 0.24 | 3.40 | 2.71 | 4.22 |

## Coefficients

| gpu | prefill data | model | phi_tflops | beta_gb_s | prefill_overhead_ms |
|---|---|---|---|---|---|
| A100 | as measured | M1 | 217.71 | 1349.70 | 0.00 |
| A100 | as measured | M1b | 223.22 | 1162.46 | 0.00 |
| A100 | as measured | M2 | 247.68 | 1320.77 | 17.85 |
| A100 | corrected | M1 | 235.99 | 1349.70 | 0.00 |
| A100 | corrected | M1b | 239.20 | 1252.38 | 0.00 |
| A100 | corrected | M2 | 247.65 | 1321.00 | 5.58 |
| H100 | as measured | M1 | 539.75 | 2148.87 | 0.00 |
| H100 | as measured | M1b | 552.62 | 1820.91 | 0.00 |
| H100 | as measured | M2 | 652.86 | 2086.47 | 11.96 |
| H100 | corrected | M1 | 613.78 | 2148.87 | 0.00 |
| H100 | corrected | M1b | 618.69 | 1949.66 | 0.00 |
| H100 | corrected | M2 | 662.31 | 2083.85 | 4.47 |
| H200 | as measured | M1 | 553.81 | 2637.03 | 0.00 |
| H200 | as measured | M1b | 564.36 | 2201.01 | 0.00 |
| H200 | as measured | M2 | 667.44 | 2580.81 | 12.09 |
| H200 | corrected | M1 | 615.72 | 2637.03 | 0.00 |
| H200 | corrected | M1b | 619.58 | 2327.19 | 0.00 |
| H200 | corrected | M2 | 679.34 | 2577.65 | 6.20 |

## Prefill error by configuration, new boards

| gpu | prefill data | model | block | batch | prompt_tokens | measured_ms | mean_signed_error_pct |
|---|---|---|---|---|---|---|---|
| A100 | as measured | M1 | A | 1 | 128 | 27.68 | -56.96 |
| A100 | as measured | M1 | B | 1 | 512 | 50.39 | -24.41 |
| A100 | as measured | M1 | B | 1 | 1024 | 86.31 | -11.01 |
| A100 | as measured | M1 | A | 1 | 2048 | 153.93 | 1.44 |
| A100 | as measured | M1 | B | 4 | 128 | 50.42 | -24.92 |
| A100 | as measured | M1 | B | 4 | 512 | 149.33 | 2.02 |
| A100 | as measured | M1 | B | 4 | 1024 | 277.83 | 10.58 |
| A100 | as measured | M1 | B | 4 | 2048 | 548.67 | 13.83 |
| A100 | as measured | M1 | A | 8 | 128 | 85.83 | -11.79 |
| A100 | as measured | M1 | A | 8 | 2048 | 1070.42 | 16.70 |
| A100 | as measured | M1 | A | 16 | 128 | 150.65 | 0.51 |
| A100 | as measured | M1 | B | 16 | 512 | 533.55 | 14.22 |
| A100 | as measured | M1 | B | 16 | 1024 | 1050.15 | 17.02 |
| A100 | as measured | M1 | A | 16 | 2048 | 2158.64 | 15.73 |
| A100 | as measured | M2 | A | 1 | 128 | 27.68 | 8.47 |
| A100 | as measured | M2 | B | 1 | 512 | 50.39 | 1.87 |
| A100 | as measured | M2 | B | 1 | 1024 | 86.31 | -1.09 |
| A100 | as measured | M2 | A | 1 | 2048 | 153.93 | 0.76 |
| A100 | as measured | M2 | B | 4 | 128 | 50.42 | 1.40 |
| A100 | as measured | M2 | B | 4 | 512 | 149.33 | 1.63 |
| A100 | as measured | M2 | B | 4 | 1024 | 277.83 | 3.63 |
| A100 | as measured | M2 | B | 4 | 2048 | 548.67 | 3.31 |
| A100 | as measured | M2 | A | 8 | 128 | 85.83 | -1.67 |
| A100 | as measured | M2 | A | 8 | 2048 | 1070.42 | 4.24 |
| A100 | as measured | M2 | A | 16 | 128 | 150.65 | 0.19 |
| A100 | as measured | M2 | B | 16 | 512 | 533.55 | 3.74 |
| A100 | as measured | M2 | B | 16 | 1024 | 1050.15 | 4.56 |
| A100 | as measured | M2 | A | 16 | 2048 | 2158.64 | 2.56 |
| A100 | corrected | M1 | A | 1 | 128 | 15.90 | -25.10 |
| A100 | corrected | M1 | B | 1 | 512 | 38.59 | -8.94 |
| A100 | corrected | M1 | B | 1 | 1024 | 74.41 | -4.77 |
| A100 | corrected | M1 | A | 1 | 2048 | 141.95 | 1.47 |
| A100 | corrected | M1 | B | 4 | 128 | 38.40 | -9.05 |
| A100 | corrected | M1 | B | 4 | 512 | 137.16 | 2.47 |
| A100 | corrected | M1 | B | 4 | 1024 | 265.44 | 6.78 |
| A100 | corrected | M1 | B | 4 | 2048 | 535.83 | 7.53 |
| A100 | corrected | M1 | A | 8 | 128 | 73.56 | -5.05 |
| A100 | corrected | M1 | A | 8 | 2048 | 1056.88 | 9.03 |
| A100 | corrected | M1 | A | 16 | 128 | 137.59 | 1.53 |
| A100 | corrected | M1 | B | 16 | 512 | 519.97 | 8.12 |
| A100 | corrected | M1 | B | 16 | 1024 | 1035.85 | 9.45 |
| A100 | corrected | M1 | A | 16 | 2048 | 2143.09 | 7.54 |
| A100 | corrected | M2 | A | 1 | 128 | 15.90 | 11.61 |
| A100 | corrected | M2 | B | 1 | 512 | 38.59 | 1.23 |
| A100 | corrected | M2 | B | 1 | 1024 | 74.41 | -1.76 |
| A100 | corrected | M2 | A | 1 | 2048 | 141.95 | 0.63 |
| A100 | corrected | M2 | B | 4 | 128 | 38.40 | 1.20 |
| A100 | corrected | M2 | B | 4 | 512 | 137.16 | 1.72 |
| A100 | corrected | M2 | B | 4 | 1024 | 265.44 | 3.85 |
| A100 | corrected | M2 | B | 4 | 2048 | 535.83 | 3.51 |
| A100 | corrected | M2 | A | 8 | 128 | 73.56 | -1.94 |
| A100 | corrected | M2 | A | 8 | 2048 | 1056.88 | 4.43 |
| A100 | corrected | M2 | A | 16 | 128 | 137.59 | 0.80 |
| A100 | corrected | M2 | B | 16 | 512 | 519.97 | 4.10 |
| A100 | corrected | M2 | B | 16 | 1024 | 1035.85 | 4.83 |
| A100 | corrected | M2 | A | 16 | 2048 | 2143.09 | 2.74 |
| H100 | as measured | M1 | A | 1 | 128 | 17.95 | -58.20 |
| H100 | as measured | M1 | B | 1 | 512 | 22.83 | -32.70 |
| H100 | as measured | M1 | B | 1 | 1024 | 35.56 | -12.84 |
| H100 | as measured | M1 | A | 1 | 2048 | 63.01 | -0.01 |
| H100 | as measured | M1 | B | 4 | 128 | 22.66 | -32.62 |
| H100 | as measured | M1 | B | 4 | 512 | 60.55 | 1.53 |
| H100 | as measured | M1 | B | 4 | 1024 | 114.91 | 7.86 |
| H100 | as measured | M1 | B | 4 | 2048 | 228.16 | 10.43 |
| H100 | as measured | M1 | A | 8 | 128 | 35.10 | -12.96 |
| H100 | as measured | M1 | A | 8 | 2048 | 441.28 | 14.19 |
| H100 | as measured | M1 | A | 16 | 128 | 61.14 | -0.10 |
| H100 | as measured | M1 | B | 16 | 512 | 219.86 | 11.82 |
| H100 | as measured | M1 | B | 16 | 1024 | 429.15 | 15.52 |
| H100 | as measured | M1 | A | 16 | 2048 | 870.62 | 15.76 |
| H100 | as measured | M2 | A | 1 | 128 | 17.95 | 9.89 |
| H100 | as measured | M2 | B | 1 | 512 | 22.83 | 8.05 |
| H100 | as measured | M2 | B | 1 | 1024 | 35.56 | 5.72 |
| H100 | as measured | M2 | A | 1 | 2048 | 63.01 | 1.66 |
| H100 | as measured | M2 | B | 4 | 128 | 22.66 | 8.51 |
| H100 | as measured | M2 | B | 4 | 512 | 60.55 | 3.70 |
| H100 | as measured | M2 | B | 4 | 1024 | 114.91 | -0.41 |
| H100 | as measured | M2 | B | 4 | 2048 | 228.16 | -3.45 |
| H100 | as measured | M2 | A | 8 | 128 | 35.10 | 6.07 |
| H100 | as measured | M2 | A | 8 | 2048 | 441.28 | -2.88 |
| H100 | as measured | M2 | A | 16 | 128 | 61.14 | 2.16 |
| H100 | as measured | M2 | B | 16 | 512 | 219.86 | -2.11 |
| H100 | as measured | M2 | B | 16 | 1024 | 429.15 | -1.70 |
| H100 | as measured | M2 | A | 16 | 2048 | 870.62 | -2.92 |
| H100 | corrected | M1 | A | 1 | 128 | 10.66 | -29.18 |
| H100 | corrected | M1 | B | 1 | 512 | 15.60 | -13.31 |
| H100 | corrected | M1 | B | 1 | 1024 | 28.29 | -3.63 |
| H100 | corrected | M1 | A | 1 | 2048 | 55.67 | -0.46 |
| H100 | corrected | M1 | B | 4 | 128 | 15.22 | -11.78 |
| H100 | corrected | M1 | B | 4 | 512 | 53.01 | 2.00 |
| H100 | corrected | M1 | B | 4 | 1024 | 107.33 | 1.56 |
| H100 | corrected | M1 | B | 4 | 2048 | 220.42 | 0.53 |
| H100 | corrected | M1 | A | 8 | 128 | 27.52 | -2.32 |
| H100 | corrected | M1 | A | 8 | 2048 | 432.98 | 2.35 |
| H100 | corrected | M1 | A | 16 | 128 | 53.10 | 1.17 |
| H100 | corrected | M1 | B | 16 | 512 | 211.58 | 2.18 |
| H100 | corrected | M1 | B | 16 | 1024 | 420.45 | 3.69 |
| H100 | corrected | M1 | A | 16 | 2048 | 861.14 | 2.92 |
| H100 | corrected | M2 | A | 1 | 128 | 10.66 | 15.31 |
| H100 | corrected | M2 | B | 1 | 512 | 15.60 | 9.01 |
| H100 | corrected | M2 | B | 1 | 1024 | 28.29 | 5.11 |
| H100 | corrected | M2 | A | 1 | 2048 | 55.67 | 0.28 |
| H100 | corrected | M2 | B | 4 | 128 | 15.22 | 11.11 |
| H100 | corrected | M2 | B | 4 | 512 | 53.01 | 2.96 |
| H100 | corrected | M2 | B | 4 | 1024 | 107.33 | -1.72 |
| H100 | corrected | M2 | B | 4 | 2048 | 220.42 | -4.81 |
| H100 | corrected | M2 | A | 8 | 128 | 27.52 | 6.77 |
| H100 | corrected | M2 | A | 8 | 2048 | 432.98 | -4.12 |
| H100 | corrected | M2 | A | 16 | 128 | 53.10 | 2.17 |
| H100 | corrected | M2 | B | 16 | 512 | 211.58 | -3.20 |
| H100 | corrected | M2 | B | 16 | 1024 | 420.45 | -2.84 |
| H100 | corrected | M2 | A | 16 | 2048 | 861.14 | -4.11 |
| H200 | as measured | M1 | A | 1 | 128 | 17.21 | -64.21 |
| H200 | as measured | M1 | B | 1 | 512 | 21.05 | -28.86 |
| H200 | as measured | M1 | B | 1 | 1024 | 34.11 | -11.47 |
| H200 | as measured | M1 | A | 1 | 2048 | 61.15 | 0.39 |
| H200 | as measured | M1 | B | 4 | 128 | 21.64 | -31.09 |
| H200 | as measured | M1 | B | 4 | 512 | 59.01 | 1.51 |
| H200 | as measured | M1 | B | 4 | 1024 | 112.19 | 7.65 |
| H200 | as measured | M1 | B | 4 | 2048 | 224.38 | 9.42 |
| H200 | as measured | M1 | A | 8 | 128 | 33.73 | -11.76 |
| H200 | as measured | M1 | A | 8 | 2048 | 439.78 | 11.66 |
| H200 | as measured | M1 | A | 16 | 128 | 59.27 | 0.43 |
| H200 | as measured | M1 | B | 16 | 512 | 215.39 | 11.23 |
| H200 | as measured | M1 | B | 16 | 1024 | 427.62 | 12.97 |
| H200 | as measured | M1 | A | 16 | 2048 | 875.06 | 12.23 |
| H200 | as measured | M2 | A | 1 | 128 | 17.21 | 7.51 |
| H200 | as measured | M2 | B | 1 | 512 | 21.05 | 16.45 |
| H200 | as measured | M2 | B | 1 | 1024 | 34.11 | 8.90 |
| H200 | as measured | M2 | A | 1 | 2048 | 61.15 | 3.07 |
| H200 | as measured | M2 | B | 4 | 128 | 21.64 | 13.16 |
| H200 | as measured | M2 | B | 4 | 512 | 59.01 | 4.72 |
| H200 | as measured | M2 | B | 4 | 1024 | 112.19 | 0.10 |
| H200 | as measured | M2 | B | 4 | 2048 | 224.38 | -3.82 |
| H200 | as measured | M2 | A | 8 | 128 | 33.73 | 9.06 |
| H200 | as measured | M2 | A | 8 | 2048 | 439.78 | -4.60 |
| H200 | as measured | M2 | A | 16 | 128 | 59.27 | 3.72 |
| H200 | as measured | M2 | B | 16 | 512 | 215.39 | -2.09 |
| H200 | as measured | M2 | B | 16 | 1024 | 427.62 | -3.43 |
| H200 | as measured | M2 | A | 16 | 2048 | 875.06 | -5.49 |
| H200 | corrected | M1 | A | 1 | 128 | 11.11 | -44.01 |
| H200 | corrected | M1 | B | 1 | 512 | 15.06 | -10.57 |
| H200 | corrected | M1 | B | 1 | 1024 | 28.03 | -3.11 |
| H200 | corrected | M1 | A | 1 | 2048 | 55.08 | 0.23 |
| H200 | corrected | M1 | B | 4 | 128 | 15.40 | -12.85 |
| H200 | corrected | M1 | B | 4 | 512 | 52.76 | 2.11 |
| H200 | corrected | M1 | B | 4 | 1024 | 105.93 | 2.55 |
| H200 | corrected | M1 | B | 4 | 2048 | 217.94 | 1.33 |
| H200 | corrected | M1 | A | 8 | 128 | 27.40 | -2.32 |
| H200 | corrected | M1 | A | 8 | 2048 | 432.92 | 2.02 |
| H200 | corrected | M1 | A | 16 | 128 | 52.47 | 2.02 |
| H200 | corrected | M1 | B | 16 | 512 | 208.55 | 3.32 |
| H200 | corrected | M1 | B | 16 | 1024 | 420.54 | 3.33 |
| H200 | corrected | M1 | A | 16 | 2048 | 867.20 | 1.86 |
| H200 | corrected | M2 | A | 1 | 128 | 11.11 | 14.21 |
| H200 | corrected | M2 | B | 1 | 512 | 15.06 | 22.21 |
| H200 | corrected | M2 | B | 1 | 1024 | 28.03 | 9.93 |
| H200 | corrected | M2 | A | 1 | 2048 | 55.08 | 2.10 |
| H200 | corrected | M2 | B | 4 | 128 | 15.40 | 19.35 |
| H200 | corrected | M2 | B | 4 | 512 | 52.76 | 4.30 |
| H200 | corrected | M2 | B | 4 | 1024 | 105.93 | -1.20 |
| H200 | corrected | M2 | B | 4 | 2048 | 217.94 | -5.32 |
| H200 | corrected | M2 | A | 8 | 128 | 27.40 | 11.15 |
| H200 | corrected | M2 | A | 8 | 2048 | 432.92 | -6.10 |
| H200 | corrected | M2 | A | 16 | 128 | 52.47 | 4.28 |
| H200 | corrected | M2 | B | 16 | 512 | 208.55 | -3.38 |
| H200 | corrected | M2 | B | 16 | 1024 | 420.54 | -4.88 |
| H200 | corrected | M2 | A | 16 | 2048 | 867.20 | -6.96 |

## Decode at 8,192 tokens with the frozen coefficients

| gpu | model | batch | prompt_tokens | mean_error_pct | min_error_pct | max_error_pct |
|---|---|---|---|---|---|---|
| A100 | M1 | 8 | 8192 | 5.44 | 5.18 | 5.66 |
| A100 | M1 | 16 | 8192 | 7.11 | 6.92 | 7.27 |
| A100 | M2 | 8 | 8192 | 7.75 | 7.49 | 7.97 |
| A100 | M2 | 16 | 8192 | 9.45 | 9.26 | 9.62 |
| H100 | M1 | 8 | 8192 | 9.83 | 7.79 | 10.62 |
| H100 | M1 | 16 | 8192 | 14.27 | 12.20 | 15.40 |
| H100 | M2 | 8 | 8192 | 13.11 | 11.01 | 13.93 |
| H100 | M2 | 16 | 8192 | 17.69 | 15.55 | 18.85 |
| H200 | M1 | 8 | 8192 | 10.36 | 7.20 | 12.71 |
| H200 | M1 | 16 | 8192 | 16.88 | 15.07 | 18.42 |
| H200 | M2 | 8 | 8192 | 12.76 | 9.54 | 15.17 |
| H200 | M2 | 16 | 8192 | 19.43 | 17.58 | 21.00 |

## Prefill power

| gpu | prefill data | fitted_prefill_w | boards | prefill_w_1x128 | between_board_cv_pct_1x128 |
|---|---|---|---|---|---|
| A100 | as measured | 388.93 | 15 | 354.87 | 7.10 |
| A100 | corrected | 390.40 | 15 | 386.93 | 9.33 |
| H100 | as measured | 688.73 | 16 | 427.30 | 15.41 |
| H100 | corrected | 695.69 | 16 | 412.42 | 21.29 |
| H200 | as measured | 683.54 | 14 | 452.17 | 7.18 |
| H200 | corrected | 687.77 | 14 | 435.22 | 10.01 |
