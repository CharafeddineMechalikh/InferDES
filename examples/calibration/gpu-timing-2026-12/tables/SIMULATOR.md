# InferDES against the new boards, one request at a time

Coefficients come from the November fit boards. Measured values are means of four new boards per GPU. `prefill data` says which prefill times the compute coefficient was fitted on. First token is compared with corrected prefill in both cases.

With one request at a time the simulator returns the same step times as the equations, so this checks the implementation and is not independent evidence for the fit. Decode is about 98% of total time, so total time says little about prefill.

## MAPE over four prompt lengths and four boards

| gpu | prefill data | first_token_ms_mape_pct | total_s_mape_pct | energy_j_mape_pct |
|---|---|---|---|---|
| A100 | as measured | 9.90 | 1.13 | 2.53 |
| A100 | corrected | 10.07 | 1.04 | 2.43 |
| H100 | as measured | 13.70 | 3.42 | 5.13 |
| H100 | corrected | 11.97 | 3.33 | 5.05 |
| H200 | as measured | 16.05 | 1.91 | 7.75 |
| H200 | corrected | 14.63 | 1.84 | 7.64 |

## By prompt length

| gpu | prefill data | prompt_tokens | first_token_ms | first_token_ms_simulated | first_token_ms_error_pct | first_token_ms_mape_pct | total_s | total_s_simulated | total_s_error_pct | total_s_mape_pct | energy_j | energy_j_simulated | energy_j_error_pct | energy_j_mape_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A100 | as measured | 128 | 15.90 | 11.91 | -25.10 | 25.10 | 6.04 | 6.11 | 1.11 | 1.11 | 1943.25 | 1972.41 | 1.51 | 1.51 |
| A100 | as measured | 512 | 38.59 | 38.09 | -1.29 | 1.29 | 6.08 | 6.16 | 1.27 | 1.27 | 1922.13 | 1988.74 | 3.49 | 3.49 |
| A100 | as measured | 1024 | 74.41 | 76.81 | 3.22 | 3.22 | 6.17 | 6.22 | 0.89 | 0.89 | 1961.86 | 2012.00 | 2.59 | 2.59 |
| A100 | as measured | 2048 | 141.95 | 156.14 | 10.00 | 10.00 | 6.27 | 6.35 | 1.25 | 1.25 | 2008.61 | 2059.24 | 2.54 | 2.54 |
| A100 | corrected | 128 | 15.90 | 11.91 | -25.10 | 25.10 | 6.04 | 6.11 | 1.11 | 1.11 | 1943.25 | 1972.43 | 1.51 | 1.51 |
| A100 | corrected | 512 | 38.59 | 35.14 | -8.94 | 8.94 | 6.08 | 6.15 | 1.22 | 1.22 | 1922.13 | 1987.64 | 3.43 | 3.43 |
| A100 | corrected | 1024 | 74.41 | 70.85 | -4.77 | 4.77 | 6.17 | 6.21 | 0.80 | 0.80 | 1961.86 | 2009.79 | 2.48 | 2.48 |
| A100 | corrected | 2048 | 141.95 | 144.04 | 1.47 | 1.47 | 6.27 | 6.34 | 1.05 | 1.05 | 2008.61 | 2054.75 | 2.32 | 2.32 |
| H100 | as measured | 128 | 10.66 | 7.48 | -29.18 | 29.18 | 3.74 | 3.84 | 2.58 | 2.58 | 1783.63 | 1883.00 | 5.72 | 5.72 |
| H100 | as measured | 512 | 15.60 | 15.36 | -1.42 | 2.84 | 3.72 | 3.86 | 3.70 | 3.70 | 1806.85 | 1894.29 | 4.93 | 4.93 |
| H100 | as measured | 1024 | 28.29 | 30.98 | 9.59 | 9.59 | 3.75 | 3.89 | 3.73 | 3.73 | 1828.63 | 1912.87 | 4.72 | 4.98 |
| H100 | as measured | 2048 | 55.67 | 62.98 | 13.20 | 13.20 | 3.81 | 3.95 | 3.68 | 3.68 | 1861.42 | 1950.55 | 4.89 | 4.89 |
| H100 | corrected | 128 | 10.66 | 7.48 | -29.18 | 29.18 | 3.74 | 3.84 | 2.58 | 2.58 | 1783.63 | 1883.05 | 5.72 | 5.72 |
| H100 | corrected | 512 | 15.60 | 13.51 | -13.31 | 13.31 | 3.72 | 3.86 | 3.65 | 3.65 | 1806.85 | 1893.11 | 4.86 | 4.86 |
| H100 | corrected | 1024 | 28.29 | 27.24 | -3.63 | 3.63 | 3.75 | 3.89 | 3.63 | 3.63 | 1828.63 | 1910.49 | 4.59 | 4.91 |
| H100 | corrected | 2048 | 55.67 | 55.38 | -0.46 | 1.74 | 3.81 | 3.95 | 3.48 | 3.48 | 1861.42 | 1945.71 | 4.63 | 4.72 |
| H200 | as measured | 128 | 11.11 | 6.10 | -44.01 | 44.01 | 3.13 | 3.13 | -0.12 | 1.60 | 1538.09 | 1667.18 | 8.48 | 8.48 |
| H200 | as measured | 512 | 15.06 | 14.97 | -0.57 | 1.03 | 3.08 | 3.15 | 2.13 | 2.13 | 1559.25 | 1678.44 | 7.71 | 7.71 |
| H200 | as measured | 1024 | 28.03 | 30.19 | 7.72 | 7.72 | 3.14 | 3.17 | 1.20 | 1.59 | 1577.56 | 1695.77 | 7.55 | 7.55 |
| H200 | as measured | 2048 | 55.08 | 61.38 | 11.44 | 11.44 | 3.16 | 3.23 | 2.32 | 2.32 | 1615.05 | 1730.94 | 7.25 | 7.25 |
| H200 | corrected | 128 | 11.11 | 6.10 | -44.01 | 44.01 | 3.13 | 3.13 | -0.12 | 1.60 | 1538.09 | 1667.20 | 8.48 | 8.48 |
| H200 | corrected | 512 | 15.06 | 13.47 | -10.57 | 10.57 | 3.08 | 3.15 | 2.08 | 2.08 | 1559.25 | 1677.47 | 7.65 | 7.65 |
| H200 | corrected | 1024 | 28.03 | 27.16 | -3.11 | 3.11 | 3.14 | 3.17 | 1.10 | 1.54 | 1577.56 | 1693.81 | 7.43 | 7.43 |
| H200 | corrected | 2048 | 55.08 | 55.21 | 0.23 | 0.82 | 3.16 | 3.23 | 2.13 | 2.13 | 1615.05 | 1726.96 | 7.00 | 7.00 |
