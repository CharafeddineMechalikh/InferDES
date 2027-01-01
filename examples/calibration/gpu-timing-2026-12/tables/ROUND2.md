# Second round

Predictions, scoring and rules were fixed before the runs (`frozen2/`). Prefill is the timed engine step. Errors are in %.

## Rules

| gpu | rule | result | met |
|---|---|---|---|
| A100 | 1. subtraction within 5% | 0.79% | yes |
| A100 | 2. small overhead | 8.85% to 8.18% | no |
| A100 | 3. cache settings | long 2.65% to 2.24%, short 1.85% to 2.50% | yes |
| A100 | 4. second model within 10% | prefill 9.4%, decode 3.7%, energy 2.2% | yes |
| H100 | 1. subtraction within 5% | 1.88% | yes |
| H100 | 2. small overhead | 7.38% to 3.29% | yes |
| H100 | 3. cache settings | long 4.66% to 2.04%, short 2.33% to 3.61% | no |
| H100 | 4. second model within 10% | prefill 8.0%, decode 3.5%, energy 5.0% | yes |
| H200 | 1. subtraction within 5% | 1.88% | yes |
| H200 | 2. small overhead | 8.26% to 5.43% | yes |
| H200 | 3. cache settings | long 5.54% to 2.62%, short 1.79% to 2.39% | yes |
| H200 | 4. second model within 10% | prefill 8.6%, decode 4.5%, energy 7.0% | yes |



## Direct prefill timing

| gpu | boards | subtracted vs timed step, median | largest | step switched off vs timed step, median | largest  |
|---|---|---|---|---|---|
| A100 | 4 | 0.79 | 37.07 | 1.72 | 36.95 |
| H100 | 4 | 1.88 | 6.62 | 3.32 | 9.23 |
| H200 | 4 | 1.88 | 7.16 | 3.33 | 8.37 |



## Scores

| gpu | test | phase | model | boards | mae_ms | rmse_ms | mape_pct | bias_pct | best board | worst board |
|---|---|---|---|---|---|---|---|---|---|---|
| A100 | new configurations | prefill | no overhead | 4 | 48.61 | 142.87 | 8.85 | 0.13 | 7.49 | 11.35 |
| A100 | new configurations | prefill | small overhead | 4 | 35.97 | 156.09 | 8.18 | 5.95 | 6.34 | 11.82 |
| A100 | original six | prefill | no overhead | 4 | 47.01 | 80.59 | 8.22 | -0.65 | 7.67 | 8.90 |
| A100 | long prompts | prefill | no overhead | 4 | 88.59 | 110.58 | 6.17 | 6.17 | 4.94 | 7.22 |
| A100 | original six | prefill | small overhead | 4 | 9.47 | 13.09 | 9.60 | 9.52 | 9.10 | 10.18 |
| A100 | long prompts | prefill | small overhead | 4 | 16.74 | 24.22 | 1.24 | -0.19 | 0.91 | 1.79 |
| A100 | long prompts, not measured before | decode | no overhead | 4 | 0.39 | 0.43 | 2.65 | 2.65 | 2.41 | 2.76 |
| A100 | long prompts, not measured before | decode | cache settings | 4 | 0.33 | 0.36 | 2.24 | 2.24 | 2.00 | 2.36 |
| A100 | new configurations | decode | no overhead | 4 | 0.23 | 0.29 | 1.85 | 0.30 | 1.65 | 2.02 |
| A100 | new configurations | decode | cache settings | 4 | 0.31 | 0.33 | 2.50 | 2.50 | 1.87 | 2.97 |
| A100 | long prompts, measured before | decode | no overhead | 4 | 1.38 | 1.42 | 6.64 | 6.64 | 6.36 | 7.03 |
| A100 | original six | decode | no overhead | 4 | 0.23 | 0.29 | 1.75 | -0.25 | 1.51 | 2.00 |
| A100 | long prompts, measured before | decode | cache settings | 4 | 0.71 | 0.73 | 3.49 | 3.49 | 3.21 | 3.86 |
| A100 | original six | decode | cache settings | 4 | 0.29 | 0.31 | 2.22 | 2.22 | 1.71 | 2.80 |
| A100 | second model, without 1 x 128 | prefill | no overhead | 4 | 55.47 | 99.14 | 9.38 | 5.71 | 8.70 | 10.23 |
| A100 | second model, without 1 x 128 | prefill | small overhead | 4 | 27.64 | 43.23 | 9.34 | 9.34 | 8.57 | 10.34 |
| A100 | second model, 1 x 128 | prefill | no overhead | 4 | 3.32 | 3.32 | 22.71 | -22.71 | 22.00 | 23.94 |
| A100 | second model | decode | no overhead | 4 | 0.46 | 0.52 | 3.75 | -2.11 | 3.53 | 3.95 |
| H100 | new configurations | prefill | no overhead | 4 | 5.59 | 9.12 | 7.38 | -2.11 | 6.36 | 8.17 |
| H100 | new configurations | prefill | small overhead | 4 | 2.12 | 2.96 | 3.29 | 0.03 | 2.23 | 4.10 |
| H100 | original six | prefill | no overhead | 4 | 8.92 | 14.82 | 6.74 | -0.78 | 5.32 | 8.91 |
| H100 | long prompts | prefill | no overhead | 4 | 16.06 | 22.13 | 2.97 | -2.38 | 2.11 | 3.87 |
| H100 | original six | prefill | small overhead | 4 | 2.99 | 4.43 | 3.38 | 1.66 | 2.07 | 5.57 |
| H100 | long prompts | prefill | small overhead | 4 | 29.14 | 39.13 | 5.19 | -5.19 | 3.59 | 6.64 |
| H100 | long prompts, not measured before | decode | no overhead | 4 | 0.43 | 0.49 | 4.66 | 4.66 | 3.02 | 6.57 |
| H100 | long prompts, not measured before | decode | cache settings | 4 | 0.18 | 0.22 | 2.04 | 1.82 | 0.65 | 3.67 |
| H100 | new configurations | decode | no overhead | 4 | 0.18 | 0.22 | 2.33 | 1.16 | 1.35 | 3.45 |
| H100 | new configurations | decode | cache settings | 4 | 0.28 | 0.33 | 3.61 | 3.57 | 1.45 | 5.50 |
| H100 | long prompts, measured before | decode | no overhead | 4 | 1.46 | 1.54 | 11.67 | 11.67 | 9.99 | 13.71 |
| H100 | original six | decode | no overhead | 4 | 0.22 | 0.27 | 2.82 | 1.29 | 1.63 | 3.70 |
| H100 | long prompts, measured before | decode | cache settings | 4 | 0.18 | 0.23 | 1.53 | 1.23 | 0.28 | 3.08 |
| H100 | original six | decode | cache settings | 4 | 0.30 | 0.34 | 3.76 | 3.76 | 1.69 | 5.66 |
| H100 | second model, without 1 x 128 | prefill | no overhead | 4 | 14.16 | 24.81 | 7.96 | 2.43 | 6.97 | 9.13 |
| H100 | second model, without 1 x 128 | prefill | small overhead | 4 | 8.71 | 14.64 | 5.19 | 3.67 | 3.97 | 6.42 |
| H100 | second model, 1 x 128 | prefill | no overhead | 4 | 1.82 | 1.96 | 19.99 | -19.99 | 16.22 | 30.12 |
| H100 | second model | decode | no overhead | 4 | 0.27 | 0.33 | 3.53 | -3.53 | 2.77 | 4.07 |
| H200 | new configurations | prefill | no overhead | 4 | 5.78 | 8.44 | 8.26 | -2.04 | 7.74 | 9.17 |
| H200 | new configurations | prefill | small overhead | 4 | 3.09 | 3.92 | 5.43 | -0.86 | 4.98 | 6.34 |
| H200 | original six | prefill | no overhead | 4 | 8.07 | 12.46 | 9.10 | -2.83 | 7.22 | 10.83 |
| H200 | long prompts | prefill | no overhead | 4 | 13.19 | 18.42 | 2.48 | -1.98 | 2.17 | 3.06 |
| H200 | original six | prefill | small overhead | 4 | 3.22 | 4.41 | 6.54 | -1.29 | 4.26 | 8.34 |
| H200 | long prompts | prefill | small overhead | 4 | 22.43 | 30.36 | 3.93 | -3.93 | 2.56 | 4.99 |
| H200 | long prompts, not measured before | decode | no overhead | 4 | 0.42 | 0.53 | 5.54 | 4.60 | 5.11 | 6.01 |
| H200 | long prompts, not measured before | decode | cache settings | 4 | 0.20 | 0.23 | 2.62 | 0.89 | 1.91 | 4.02 |
| H200 | new configurations | decode | no overhead | 4 | 0.12 | 0.14 | 1.79 | 0.22 | 1.28 | 2.33 |
| H200 | new configurations | decode | cache settings | 4 | 0.16 | 0.18 | 2.39 | 2.20 | 0.95 | 3.56 |
| H200 | long prompts, measured before | decode | no overhead | 4 | 1.40 | 1.49 | 14.31 | 14.31 | 10.27 | 16.94 |
| H200 | original six | decode | no overhead | 4 | 0.16 | 0.19 | 2.36 | 0.29 | 1.70 | 2.81 |
| H200 | long prompts, measured before | decode | cache settings | 4 | 0.34 | 0.40 | 3.38 | 1.69 | 1.90 | 4.97 |
| H200 | original six | decode | cache settings | 4 | 0.15 | 0.18 | 2.31 | 2.19 | 1.17 | 3.80 |
| H200 | second model, without 1 x 128 | prefill | no overhead | 4 | 14.52 | 25.00 | 8.63 | 2.87 | 7.40 | 9.75 |
| H200 | second model, without 1 x 128 | prefill | small overhead | 4 | 10.74 | 18.01 | 6.58 | 3.53 | 5.38 | 7.69 |
| H200 | second model, 1 x 128 | prefill | no overhead | 4 | 2.89 | 2.99 | 32.74 | -32.74 | 21.36 | 37.24 |
| H200 | second model | decode | no overhead | 4 | 0.29 | 0.34 | 4.48 | -4.44 | 3.31 | 5.41 |



## Power

| gpu | idle_w | idle CV | fitted prefill_w | measured prefill_w, 1 x 2048 | highest | 1 x 128 | 1 x 128 CV | largest other CV | request energy error | second model |
|---|---|---|---|---|---|---|---|---|---|---|
| A100 | 88.14 | 1.56 | 390.40 | 398.55 | 398.55 | 397.97 | 0.21 | 1.06 | 2.67 | 2.17 |
| H100 | 135.78 | 14.18 | 695.69 | 689.34 | 699.64 | 564.48 | 10.47 | 1.98 | 4.92 | 4.96 |
| H200 | 120.17 | 2.07 | 687.77 | 689.09 | 693.40 | 507.80 | 10.41 | 1.77 | 5.05 | 7.02 |

Prefill power here is measured with the extra step switched off, so nothing is subtracted.

Boards left out: none
