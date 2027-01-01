# Results

New boards: A100 4, H100 4, H200 4

## Execution time

| test | gpu | model | phase | boards | mae_ms | rmse_ms | mape_pct | board_mape_min | board_mape_max |
|---|---|---|---|---|---|---|---|---|---|
| T0 fit boards | A100 | M1 | prefill | 4 | 88.17 | 150.49 | 17.69 | 17.14 | 18.05 |
| T0 fit boards | A100 | M1 | decode | 4 | 0.33 | 0.48 | 2.42 | 1.57 | 3.93 |
| T0 fit boards | A100 | M1b | prefill | 4 | 73.84 | 122.45 | 16.72 | 16.25 | 17.03 |
| T0 fit boards | A100 | M1b | decode | 4 | 1.78 | 1.82 | 13.52 | 11.72 | 14.62 |
| T0 fit boards | A100 | M2 | prefill | 4 | 14.51 | 23.45 | 2.63 | 2.42 | 2.99 |
| T0 fit boards | A100 | M2 | decode | 4 | 0.30 | 0.36 | 2.25 | 1.69 | 3.26 |
| T1 other November boards | A100 | M1 | prefill | 8 | 96.33 | 166.76 | 18.48 | 17.25 | 21.49 |
| T1 other November boards | A100 | M1 | decode | 8 | 0.40 | 0.60 | 2.86 | 1.59 | 9.22 |
| T1 other November boards | A100 | M1b | prefill | 8 | 81.44 | 139.14 | 17.16 | 16.09 | 19.74 |
| T1 other November boards | A100 | M1b | decode | 8 | 1.77 | 1.84 | 13.47 | 5.46 | 16.48 |
| T1 other November boards | A100 | M2 | prefill | 8 | 22.66 | 46.06 | 3.82 | 1.82 | 7.97 |
| T1 other November boards | A100 | M2 | decode | 8 | 0.38 | 0.50 | 2.81 | 1.67 | 7.23 |
| T1 new boards | A100 | M1 | prefill | 4 | 91.30 | 156.93 | 17.27 | 17.07 | 17.51 |
| T1 new boards | A100 | M1 | decode | 4 | 0.19 | 0.26 | 1.51 | 1.32 | 1.72 |
| T1 new boards | A100 | M1b | prefill | 4 | 76.04 | 128.84 | 15.62 | 15.16 | 15.95 |
| T1 new boards | A100 | M1b | decode | 4 | 2.05 | 2.08 | 15.80 | 15.45 | 16.03 |
| T1 new boards | A100 | M2 | prefill | 4 | 17.79 | 29.64 | 3.09 | 2.93 | 3.28 |
| T1 new boards | A100 | M2 | decode | 4 | 0.34 | 0.36 | 2.66 | 2.49 | 2.89 |
| T2 HELD OUT, new boards | A100 | M1 | prefill | 4 | 49.66 | 74.80 | 14.75 | 14.52 | 14.99 |
| T2 HELD OUT, new boards | A100 | M1 | decode | 4 | 0.16 | 0.24 | 1.24 | 1.10 | 1.33 |
| T2 HELD OUT, new boards | A100 | M1b | prefill | 4 | 41.32 | 61.62 | 13.91 | 13.70 | 14.10 |
| T2 HELD OUT, new boards | A100 | M1b | decode | 4 | 1.95 | 1.96 | 15.57 | 15.36 | 15.70 |
| T2 HELD OUT, new boards | A100 | M2 | prefill | 4 | 12.64 | 19.87 | 2.65 | 1.96 | 2.99 |
| T2 HELD OUT, new boards | A100 | M2 | decode | 4 | 0.28 | 0.30 | 2.27 | 2.11 | 2.40 |
| T0 fit boards | H100 | M1 | prefill | 4 | 37.48 | 63.03 | 18.49 | 17.22 | 21.91 |
| T0 fit boards | H100 | M1 | decode | 4 | 0.43 | 0.61 | 4.98 | 2.54 | 11.19 |
| T0 fit boards | H100 | M1b | prefill | 4 | 31.76 | 52.37 | 17.19 | 15.12 | 21.33 |
| T0 fit boards | H100 | M1b | decode | 4 | 1.25 | 1.36 | 15.30 | 5.89 | 21.25 |
| T0 fit boards | H100 | M2 | prefill | 4 | 6.99 | 11.47 | 5.17 | 3.04 | 7.35 |
| T0 fit boards | H100 | M2 | decode | 4 | 0.45 | 0.56 | 5.36 | 2.76 | 8.53 |
| T1 other November boards | H100 | M1 | prefill | 8 | 37.48 | 62.49 | 19.30 | 17.57 | 20.53 |
| T1 other November boards | H100 | M1 | decode | 8 | 0.30 | 0.39 | 3.55 | 2.09 | 5.34 |
| T1 other November boards | H100 | M1b | prefill | 8 | 31.86 | 51.86 | 18.36 | 16.38 | 19.93 |
| T1 other November boards | H100 | M1b | decode | 8 | 1.21 | 1.25 | 14.55 | 11.71 | 18.08 |
| T1 other November boards | H100 | M2 | prefill | 8 | 7.54 | 12.28 | 5.31 | 2.62 | 7.34 |
| T1 other November boards | H100 | M2 | decode | 8 | 0.24 | 0.30 | 2.88 | 2.49 | 3.96 |
| T1 new boards | H100 | M1 | prefill | 4 | 36.05 | 61.90 | 17.30 | 16.91 | 17.56 |
| T1 new boards | H100 | M1 | decode | 4 | 0.22 | 0.26 | 2.82 | 1.58 | 3.52 |
| T1 new boards | H100 | M1b | prefill | 4 | 30.29 | 51.26 | 15.84 | 14.79 | 16.56 |
| T1 new boards | H100 | M1b | decode | 4 | 1.62 | 1.65 | 20.28 | 17.92 | 21.71 |
| T1 new boards | H100 | M2 | prefill | 4 | 7.52 | 12.93 | 4.42 | 2.81 | 6.08 |
| T1 new boards | H100 | M2 | decode | 4 | 0.41 | 0.45 | 5.13 | 3.33 | 6.22 |
| T2 HELD OUT, new boards | H100 | M1 | prefill | 4 | 18.28 | 27.24 | 15.79 | 15.16 | 16.10 |
| T2 HELD OUT, new boards | H100 | M1 | decode | 4 | 0.18 | 0.22 | 2.46 | 1.36 | 3.67 |
| T2 HELD OUT, new boards | H100 | M1b | prefill | 4 | 15.12 | 22.36 | 15.00 | 14.81 | 15.14 |
| T2 HELD OUT, new boards | H100 | M1b | decode | 4 | 1.58 | 1.59 | 20.57 | 18.87 | 22.34 |
| T2 HELD OUT, new boards | H100 | M2 | prefill | 4 | 3.67 | 5.21 | 4.31 | 3.88 | 4.69 |
| T2 HELD OUT, new boards | H100 | M2 | decode | 4 | 0.40 | 0.42 | 5.22 | 3.74 | 6.77 |
| T0 fit boards | H200 | M1 | prefill | 4 | 29.58 | 49.21 | 17.74 | 16.95 | 19.05 |
| T0 fit boards | H200 | M1 | decode | 4 | 0.20 | 0.27 | 2.86 | 2.28 | 4.50 |
| T0 fit boards | H200 | M1b | prefill | 4 | 25.05 | 40.90 | 16.53 | 15.67 | 18.45 |
| T0 fit boards | H200 | M1b | decode | 4 | 1.20 | 1.23 | 17.70 | 14.42 | 20.03 |
| T0 fit boards | H200 | M2 | prefill | 4 | 12.78 | 21.64 | 5.64 | 4.68 | 8.02 |
| T0 fit boards | H200 | M2 | decode | 4 | 0.20 | 0.25 | 2.94 | 2.35 | 3.35 |
| T1 other November boards | H200 | M1 | prefill | 6 | 30.00 | 50.49 | 17.28 | 16.45 | 17.75 |
| T1 other November boards | H200 | M1 | decode | 6 | 0.16 | 0.24 | 2.38 | 1.95 | 3.18 |
| T1 other November boards | H200 | M1b | prefill | 6 | 25.52 | 42.13 | 16.04 | 15.00 | 16.67 |
| T1 other November boards | H200 | M1b | decode | 6 | 1.20 | 1.23 | 17.72 | 16.00 | 19.36 |
| T1 other November boards | H200 | M2 | prefill | 6 | 11.74 | 19.67 | 4.85 | 3.88 | 7.02 |
| T1 other November boards | H200 | M2 | decode | 6 | 0.18 | 0.21 | 2.65 | 2.37 | 3.04 |
| T1 new boards | H200 | M1 | prefill | 4 | 29.04 | 48.73 | 16.90 | 16.27 | 18.24 |
| T1 new boards | H200 | M1 | decode | 4 | 0.20 | 0.27 | 2.89 | 1.71 | 4.79 |
| T1 new boards | H200 | M1b | prefill | 4 | 24.49 | 40.37 | 15.53 | 14.79 | 17.05 |
| T1 new boards | H200 | M1b | decode | 4 | 1.30 | 1.34 | 19.57 | 15.75 | 22.18 |
| T1 new boards | H200 | M2 | prefill | 4 | 12.93 | 21.51 | 6.39 | 5.51 | 7.31 |
| T1 new boards | H200 | M2 | decode | 4 | 0.25 | 0.30 | 3.68 | 2.64 | 4.64 |
| T2 HELD OUT, new boards | H200 | M1 | prefill | 4 | 15.90 | 23.17 | 14.33 | 13.69 | 15.03 |
| T2 HELD OUT, new boards | H200 | M1 | decode | 4 | 0.13 | 0.16 | 1.99 | 1.65 | 2.61 |
| T2 HELD OUT, new boards | H200 | M1b | prefill | 4 | 13.44 | 19.31 | 13.74 | 13.08 | 14.75 |
| T2 HELD OUT, new boards | H200 | M1b | decode | 4 | 1.30 | 1.31 | 20.42 | 18.42 | 22.05 |
| T2 HELD OUT, new boards | H200 | M2 | prefill | 4 | 5.07 | 6.73 | 6.65 | 5.22 | 7.17 |
| T2 HELD OUT, new boards | H200 | M2 | decode | 4 | 0.21 | 0.23 | 3.30 | 2.58 | 4.09 |

## Single 128-token prefill

| test | gpu | model | phase | boards | mae_ms | rmse_ms | mape_pct | board_mape_min | board_mape_max |
|---|---|---|---|---|---|---|---|---|---|
| T0 fit boards | A100 | M1 | prefill | 4 | 17.63 | 17.66 | 59.62 | 58.28 | 62.08 |
| T0 fit boards | A100 | M1b | prefill | 4 | 15.71 | 15.75 | 53.12 | 51.56 | 55.97 |
| T0 fit boards | A100 | M2 | prefill | 4 | 1.18 | 1.21 | 3.98 | 2.82 | 5.14 |
| T1 other November boards | A100 | M1 | prefill | 8 | 18.53 | 18.95 | 60.32 | 56.72 | 70.64 |
| T1 other November boards | A100 | M1b | prefill | 8 | 16.61 | 17.08 | 53.93 | 49.74 | 65.91 |
| T1 other November boards | A100 | M2 | prefill | 8 | 2.56 | 4.00 | 7.61 | 0.90 | 25.99 |
| T1 new boards | A100 | M1 | prefill | 4 | 15.77 | 15.77 | 56.96 | 56.68 | 57.41 |
| T1 new boards | A100 | M1b | prefill | 4 | 13.85 | 13.85 | 50.03 | 49.70 | 50.55 |
| T1 new boards | A100 | M2 | prefill | 4 | 2.34 | 2.35 | 8.47 | 7.34 | 9.18 |
| T0 fit boards | H100 | M1 | prefill | 4 | 13.31 | 14.35 | 62.03 | 54.87 | 75.06 |
| T0 fit boards | H100 | M1b | prefill | 4 | 11.97 | 13.11 | 55.19 | 46.75 | 70.56 |
| T0 fit boards | H100 | M2 | prefill | 4 | 4.04 | 5.48 | 17.03 | 5.06 | 34.42 |
| T1 other November boards | H100 | M1 | prefill | 8 | 16.76 | 17.23 | 68.20 | 59.35 | 73.65 |
| T1 other November boards | H100 | M1b | prefill | 8 | 15.42 | 15.92 | 62.47 | 52.03 | 68.91 |
| T1 other November boards | H100 | M2 | prefill | 8 | 5.11 | 6.07 | 19.27 | 3.39 | 30.74 |
| T1 new boards | H100 | M1 | prefill | 4 | 10.47 | 10.52 | 58.20 | 55.53 | 61.23 |
| T1 new boards | H100 | M1b | prefill | 4 | 9.12 | 9.18 | 50.67 | 47.52 | 54.24 |
| T1 new boards | H100 | M2 | prefill | 4 | 1.72 | 1.98 | 9.89 | 1.93 | 16.91 |
| T0 fit boards | H200 | M1 | prefill | 4 | 13.47 | 13.86 | 68.12 | 65.48 | 75.78 |
| T0 fit boards | H200 | M1b | prefill | 4 | 12.27 | 12.69 | 61.80 | 58.64 | 70.98 |
| T0 fit boards | H200 | M2 | prefill | 4 | 2.17 | 3.47 | 9.40 | 3.33 | 27.24 |
| T1 other November boards | H200 | M1 | prefill | 6 | 11.28 | 11.31 | 64.83 | 61.21 | 66.43 |
| T1 other November boards | H200 | M1b | prefill | 6 | 10.07 | 10.10 | 57.87 | 53.53 | 59.77 |
| T1 other November boards | H200 | M2 | prefill | 6 | 0.94 | 1.23 | 5.65 | 0.87 | 16.53 |
| T1 new boards | H200 | M1 | prefill | 4 | 11.11 | 11.26 | 64.21 | 61.18 | 69.95 |
| T1 new boards | H200 | M1b | prefill | 4 | 9.90 | 10.07 | 57.12 | 53.49 | 64.00 |
| T1 new boards | H200 | M2 | prefill | 4 | 2.10 | 2.12 | 12.38 | 9.73 | 16.62 |

## Held-out prefill with each board's own overhead (T2b, secondary)

| gpu | boards | mae_ms | rmse_ms | mape_pct | board_mape_min | board_mape_max | frozen_overhead_ms | own_overhead_min_ms | own_overhead_max_ms |
|---|---|---|---|---|---|---|---|---|---|
| A100 | 4 | 11.78 | 18.73 | 2.73 | 2.63 | 2.94 | 17.85 | 15.65 | 16.14 |
| H100 | 4 | 3.85 | 5.96 | 2.67 | 1.97 | 3.56 | 11.96 | 9.23 | 11.20 |
| H200 | 4 | 5.05 | 7.45 | 4.30 | 2.90 | 6.35 | 12.09 | 9.40 | 12.76 |

## Hosts of the new boards

| gpu | run | board | provider | cpu | cpu_cores | platform | driver | max_temp_c | slowdowns | anchor_prefill_mape_pct | anchor_decode_mape_pct | held_out_prefill_mape_pct | held_out_decode_mape_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A100 | a100-20261231T011832Z | GPU-d9fc48fa-3033-d1d4-89b0-c8c5cabb8dab | runpod | AMD EPYC 7742 64-Core Processor | 27.20 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.13 | 59 | none | 3.02 | 2.89 | 2.99 | 2.39 |
| A100 | a100-20261231T012117Z | GPU-17cbc220-ba5f-a9b8-c369-a43542b7c9d9 | runpod | AMD EPYC 7763 64-Core Processor | 27.20 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.13 | 52 | none | 2.93 | 2.53 | 2.76 | 2.17 |
| A100 | a100-20261231T012152Z | GPU-856e60cb-29f2-92c2-26db-a2a0da75b723 | runpod | AMD EPYC 7742 64-Core Processor | 13.60 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 64 | none | 3.28 | 2.49 | 2.91 | 2.11 |
| A100 | a100-20261231T012157Z | GPU-fad52006-339e-ea5d-9e6c-9e0c13669e8c | runpod | AMD EPYC 7742 64-Core Processor | 13.60 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.13 | 66 | none | 3.14 | 2.74 | 1.96 | 2.40 |
| H100 | h100-20261231T011126Z | GPU-21f128d3-67ab-7b61-e535-d6b67a64e844 | runpod | Intel(R) Xeon(R) Platinum 8480C | 27.20 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 75 | none | 2.81 | 5.14 | 4.01 | 4.80 |
| H100 | h100-20261231T012103Z | GPU-2e128032-0052-331b-cdfd-11544b16c80d | runpod | AMD EPYC 9554 64-Core Processor | 23.80 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 67 | none | 4.06 | 6.22 | 4.69 | 6.77 |
| H100 | h100-20261231T012128Z | GPU-2b0bb5e1-6d94-0523-4001-a6377affb5d6 | runpod | Intel(R) Xeon(R) Platinum 8462Y+ | 15.30 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 57 | none | 6.08 | 3.33 | 4.65 | 3.74 |
| H100 | h100-20261231T012429Z | GPU-8e0c98cc-7d03-1b27-d24b-a92489fdd92f | runpod | Intel(R) Xeon(R) Platinum 8470 | 34.85 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.13 | 58 | none | 4.71 | 5.84 | 3.88 | 5.57 |
| H200 | h200-20261231T011741Z | GPU-e246a635-ea23-918f-f145-54ca13ac48fb | runpod | INTEL(R) XEON(R) PLATINUM 8568Y+ | 20.40 | Linux-7.0.0-44-generic-x86_64-with-glibc2.35 | 595.112.07 | 60 | none | 6.38 | 2.64 | 7.17 | 2.58 |
| H200 | h200-20261231T012115Z | GPU-7ded057c-b6fe-a251-0bd6-b6911759f078 | runpod | INTEL(R) XEON(R) PLATINUM 8568Y+ | 20.40 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 58 | none | 6.35 | 3.25 | 7.09 | 3.49 |
| H200 | h200-20261231T012134Z | GPU-e590faac-7d71-7e67-6c36-a73b6db7d402 | runpod | INTEL(R) XEON(R) PLATINUM 8570 | 23.80 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 61 | none | 5.51 | 4.17 | 5.22 | 3.03 |
| H200 | h200-20261231T012827Z | GPU-51e6afbc-8015-91c9-af4e-997422458763 | runpod | INTEL(R) XEON(R) PLATINUM 8558 | 17.00 | Linux-6.8.0-149-generic-x86_64-with-glibc2.35 | 595.112.07 | 70 | none | 7.31 | 4.64 | 7.11 | 4.09 |

## Long-context decode (T3, leave one board out)

| gpu | left_out_board | beta_gb_s | decode_overhead_ms | measured_ms | predicted_ms | error_pct | bridge_shift_pct |
|---|---|---|---|---|---|---|---|
| A100 | GPU-d9fc48fa-3033-d1d4-89b0-c8c5cabb8dab | 1485.74 | 1.20 | 17.48 | 17.97 | 2.82 | 0.49 |
| A100 | GPU-17cbc220-ba5f-a9b8-c369-a43542b7c9d9 | 1485.14 | 1.18 | 17.49 | 17.96 | 2.69 | 0.32 |
| A100 | GPU-856e60cb-29f2-92c2-26db-a2a0da75b723 | 1486.19 | 1.18 | 17.52 | 17.95 | 2.44 | -0.27 |
| A100 | GPU-fad52006-339e-ea5d-9e6c-9e0c13669e8c | 1487.05 | 1.21 | 17.55 | 17.96 | 2.34 | -0.30 |
| H100 | GPU-21f128d3-67ab-7b61-e535-d6b67a64e844 | 2632.90 | 1.28 | 10.50 | 10.75 | 2.34 | 1.55 |
| H100 | GPU-2e128032-0052-331b-cdfd-11544b16c80d | 2638.59 | 1.34 | 10.48 | 10.78 | 2.88 | 0.20 |
| H100 | GPU-2b0bb5e1-6d94-0523-4001-a6377affb5d6 | 2655.65 | 1.30 | 10.76 | 10.69 | -0.66 | 0.69 |
| H100 | GPU-8e0c98cc-7d03-1b27-d24b-a92489fdd92f | 2632.55 | 1.30 | 10.50 | 10.77 | 2.62 | -0.08 |
| H200 | GPU-e246a635-ea23-918f-f145-54ca13ac48fb | 3505.00 | 1.59 | 8.56 | 8.70 | 1.58 | -0.54 |
| H200 | GPU-7ded057c-b6fe-a251-0bd6-b6911759f078 | 3527.29 | 1.63 | 8.50 | 8.69 | 2.24 | 0.20 |
| H200 | GPU-e590faac-7d71-7e67-6c36-a73b6db7d402 | 3427.99 | 1.42 | 8.82 | 8.69 | -1.37 | -5.77 |
| H200 | GPU-51e6afbc-8015-91c9-af4e-997422458763 | 3462.88 | 1.56 | 8.38 | 8.76 | 4.45 | 2.36 |

## Power on unseen boards

| gpu | boards | unseen boards | frozen watts, unseen (%) | leave-one-out mean (%) | worst (%) | own-board floor (%) |
|---|---|---|---|---|---|---|
| A100 | 15 | 11 | 3.61 | 3.40 | 9.53 | 2.40 |
| H100 | 16 | 12 | 3.96 | 4.25 | 10.42 | 3.29 |
| H200 | 14 | 10 | 4.80 | 4.59 | 7.73 | 4.26 |

## Power spread

| gpu | batch | prompt_tokens | power | boards | mean_w | min_w | max_w | between_board_cv_pct | within_run_cv_pct |
|---|---|---|---|---|---|---|---|---|---|
| A100 | 1 | 128 | idle | 13 | 92.91 | 77.86 | 109.01 | 11.69 | 2.32 |
| A100 | 1 | 128 | prefill | 15 | 354.87 | 288.08 | 377.59 | 7.10 | 1.07 |
| A100 | 1 | 128 | decode | 15 | 309.66 | 279.84 | 331.29 | 4.54 | 1.14 |
| A100 | 1 | 2048 | idle | 13 | 93.20 | 78.39 | 109.52 | 11.11 | 2.08 |
| A100 | 1 | 2048 | prefill | 15 | 387.51 | 383.84 | 391.17 | 0.48 | 0.54 |
| A100 | 1 | 2048 | decode | 15 | 312.19 | 284.47 | 334.62 | 4.14 | 0.93 |
| A100 | 8 | 128 | idle | 13 | 92.57 | 78.03 | 108.75 | 11.13 | 2.42 |
| A100 | 8 | 128 | prefill | 15 | 382.65 | 376.13 | 385.75 | 0.72 | 0.79 |
| A100 | 8 | 128 | decode | 15 | 312.89 | 284.81 | 332.33 | 4.04 | 1.19 |
| A100 | 8 | 2048 | idle | 13 | 93.69 | 78.12 | 108.97 | 11.41 | 2.27 |
| A100 | 8 | 2048 | prefill | 15 | 390.08 | 387.41 | 391.54 | 0.38 | 0.58 |
| A100 | 8 | 2048 | decode | 15 | 327.22 | 295.70 | 345.33 | 4.13 | 1.26 |
| A100 | 16 | 128 | idle | 13 | 93.26 | 77.20 | 110.29 | 12.09 | 2.30 |
| A100 | 16 | 128 | prefill | 15 | 384.40 | 377.26 | 389.59 | 0.90 | 1.39 |
| A100 | 16 | 128 | decode | 15 | 320.79 | 289.60 | 343.01 | 4.41 | 1.17 |
| A100 | 16 | 2048 | idle | 13 | 94.42 | 78.94 | 109.78 | 11.03 | 2.34 |
| A100 | 16 | 2048 | prefill | 15 | 389.87 | 387.32 | 392.57 | 0.40 | 0.50 |
| A100 | 16 | 2048 | decode | 15 | 343.83 | 309.84 | 364.47 | 4.28 | 1.00 |
| H100 | 1 | 128 | idle | 14 | 137.46 | 124.01 | 165.18 | 8.13 | 1.77 |
| H100 | 1 | 128 | prefill | 16 | 427.30 | 326.70 | 524.94 | 15.41 | 1.28 |
| H100 | 1 | 128 | decode | 16 | 467.73 | 426.93 | 510.41 | 4.55 | 0.81 |
| H100 | 1 | 2048 | idle | 14 | 139.17 | 127.60 | 166.28 | 7.65 | 1.87 |
| H100 | 1 | 2048 | prefill | 16 | 683.24 | 678.56 | 687.68 | 0.33 | 0.68 |
| H100 | 1 | 2048 | decode | 16 | 477.92 | 434.93 | 511.36 | 3.72 | 0.86 |
| H100 | 8 | 128 | idle | 14 | 138.66 | 127.14 | 164.60 | 7.27 | 1.98 |
| H100 | 8 | 128 | prefill | 16 | 669.39 | 632.78 | 681.08 | 1.66 | 1.42 |
| H100 | 8 | 128 | decode | 16 | 490.13 | 439.84 | 538.64 | 4.61 | 1.00 |
| H100 | 8 | 2048 | idle | 14 | 138.87 | 128.68 | 165.11 | 7.12 | 1.98 |
| H100 | 8 | 2048 | prefill | 16 | 694.30 | 691.46 | 698.87 | 0.29 | 0.49 |
| H100 | 8 | 2048 | decode | 16 | 517.50 | 464.63 | 563.44 | 4.31 | 1.41 |
| H100 | 16 | 128 | idle | 14 | 138.84 | 127.18 | 165.31 | 7.45 | 1.90 |
| H100 | 16 | 128 | prefill | 16 | 675.39 | 666.54 | 685.82 | 0.93 | 1.72 |
| H100 | 16 | 128 | decode | 16 | 498.41 | 446.86 | 539.05 | 4.35 | 1.13 |
| H100 | 16 | 2048 | idle | 14 | 137.81 | 126.44 | 163.39 | 7.15 | 2.25 |
| H100 | 16 | 2048 | prefill | 16 | 693.96 | 688.39 | 699.44 | 0.41 | 0.69 |
| H100 | 16 | 2048 | decode | 16 | 515.60 | 488.45 | 560.04 | 3.62 | 1.49 |
| H200 | 1 | 128 | idle | 12 | 129.83 | 123.74 | 136.59 | 3.34 | 1.76 |
| H200 | 1 | 128 | prefill | 14 | 452.17 | 377.08 | 490.67 | 7.18 | 1.00 |
| H200 | 1 | 128 | decode | 14 | 488.67 | 451.71 | 510.56 | 3.69 | 0.63 |
| H200 | 1 | 2048 | idle | 12 | 131.93 | 124.29 | 143.27 | 4.55 | 2.23 |
| H200 | 1 | 2048 | prefill | 14 | 682.67 | 671.53 | 686.68 | 0.62 | 0.66 |
| H200 | 1 | 2048 | decode | 14 | 501.21 | 468.14 | 522.44 | 3.35 | 1.02 |
| H200 | 8 | 128 | idle | 12 | 133.55 | 125.80 | 142.84 | 4.16 | 2.13 |
| H200 | 8 | 128 | prefill | 14 | 679.71 | 669.88 | 688.85 | 0.88 | 0.91 |
| H200 | 8 | 128 | decode | 14 | 516.20 | 489.80 | 537.11 | 2.76 | 1.32 |
| H200 | 8 | 2048 | idle | 12 | 134.46 | 126.78 | 143.10 | 3.93 | 1.97 |
| H200 | 8 | 2048 | prefill | 14 | 688.28 | 686.51 | 689.80 | 0.16 | 0.61 |
| H200 | 8 | 2048 | decode | 14 | 551.50 | 524.43 | 570.02 | 2.76 | 1.08 |
| H200 | 16 | 128 | idle | 12 | 133.73 | 126.34 | 142.78 | 4.32 | 2.08 |
| H200 | 16 | 128 | prefill | 14 | 677.18 | 670.23 | 683.67 | 0.46 | 1.48 |
| H200 | 16 | 128 | decode | 14 | 523.46 | 499.29 | 556.28 | 3.14 | 1.53 |
| H200 | 16 | 2048 | idle | 12 | 135.59 | 129.14 | 144.95 | 4.11 | 2.72 |
| H200 | 16 | 2048 | prefill | 14 | 687.38 | 684.61 | 690.48 | 0.23 | 0.64 |
| H200 | 16 | 2048 | decode | 14 | 578.46 | 548.69 | 603.81 | 3.08 | 1.82 |

## Error against number of fit boards

| gpu | fit_boards | mean_mape_pct | p90_mape_pct |
|---|---|---|---|
| A100 | 1 | 4.27 | 7.66 |
| A100 | 2 | 3.83 | 6.95 |
| A100 | 3 | 3.64 | 6.63 |
| A100 | 4 | 3.62 | 6.45 |
| A100 | 5 | 3.64 | 6.54 |
| A100 | 6 | 3.52 | 6.03 |
| A100 | 7 | 3.44 | 5.78 |
| A100 | 8 | 3.45 | 5.92 |
| A100 | 9 | 3.44 | 5.83 |
| A100 | 10 | 3.45 | 5.94 |
| A100 | 11 | 3.43 | 5.76 |
| A100 | 12 | 3.42 | 5.71 |
| A100 | 13 | 3.41 | 5.70 |
| A100 | 14 | 3.40 | 5.76 |
| H100 | 1 | 4.97 | 8.22 |
| H100 | 2 | 4.61 | 7.35 |
| H100 | 3 | 4.50 | 6.76 |
| H100 | 4 | 4.41 | 6.71 |
| H100 | 5 | 4.37 | 6.64 |
| H100 | 6 | 4.33 | 6.44 |
| H100 | 7 | 4.32 | 6.34 |
| H100 | 8 | 4.28 | 6.23 |
| H100 | 9 | 4.29 | 6.26 |
| H100 | 10 | 4.28 | 6.17 |
| H100 | 11 | 4.27 | 6.19 |
| H100 | 12 | 4.26 | 6.06 |
| H100 | 13 | 4.26 | 6.17 |
| H100 | 14 | 4.26 | 6.20 |
| H100 | 15 | 4.25 | 6.27 |
| H200 | 1 | 4.93 | 7.09 |
| H200 | 2 | 4.74 | 6.99 |
| H200 | 3 | 4.66 | 7.02 |
| H200 | 4 | 4.63 | 7.00 |
| H200 | 5 | 4.59 | 6.97 |
| H200 | 6 | 4.63 | 7.16 |
| H200 | 7 | 4.64 | 7.14 |
| H200 | 8 | 4.60 | 7.10 |
| H200 | 9 | 4.59 | 7.10 |
| H200 | 10 | 4.60 | 7.11 |
| H200 | 11 | 4.60 | 7.08 |
| H200 | 12 | 4.60 | 7.07 |
| H200 | 13 | 4.59 | 7.05 |
