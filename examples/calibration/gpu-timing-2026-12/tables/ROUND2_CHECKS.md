# Second round: checks added after seeing the results (exploratory)

## Prefill error in %, median trial

| gpu | configurations | no overhead | small overhead | boards where the overhead is better |
|---|---|---|---|---|
| A100 | eight new configurations | 8.22 | 7.16 | 4 of 4 |
| A100 | single prompts of 128 and 256 | 21.45 | 34.19 | 0 of 4 |
| A100 | up to 2,048 tokens, without those two | 5.99 | 3.92 | 4 of 4 |
| A100 | 4,096 and 8,192 tokens | 6.16 | 1.23 | 4 of 4 |
| A100 | all 18 | 7.75 | 6.69 | 4 of 4 |
| H100 | eight new configurations | 7.37 | 3.25 | 4 of 4 |
| H100 | single prompts of 128 and 256 | 25.96 | 8.73 | 4 of 4 |
| H100 | up to 2,048 tokens, without those two | 3.99 | 2.44 | 4 of 4 |
| H100 | 4,096 and 8,192 tokens | 2.95 | 5.16 | 0 of 4 |
| H100 | all 18 | 6.20 | 3.75 | 4 of 4 |
| H200 | eight new configurations | 8.24 | 5.44 | 4 of 4 |
| H200 | single prompts of 128 and 256 | 34.32 | 23.03 | 4 of 4 |
| H200 | up to 2,048 tokens, without those two | 4.33 | 3.07 | 4 of 4 |
| H200 | 4,096 and 8,192 tokens | 2.50 | 3.94 | 0 of 4 |
| H200 | all 18 | 7.26 | 5.48 | 4 of 4 |

## Request energy error in %, 512 output tokens, 14 configurations

| gpu | measured time | predicted time |
|---|---|---|
| A100 | 2.67 | 3.26 |
| H100 | 4.92 | 5.02 |
| H200 | 5.05 | 5.58 |

## Prefill error in % if a batch is prefilled one request at a time, as InferDES does (calculated, not simulated)

| gpu | eight new, one step | eight new, one request at a time | original six, one step | original six, one request at a time |
|---|---|---|---|---|
| A100 | 8.85 | 8.85 | 8.22 | 19.23 |
| H100 | 7.38 | 9.60 | 6.74 | 49.59 |
| H200 | 8.26 | 8.26 | 9.10 | 37.91 |

## Second model, all 14 configurations, in %

| gpu | prefill error with 1 x 128 included |
|---|---|
| A100 | 10.34 |
| H100 | 8.82 |
| H200 | 10.35 |

## Power differences between the four boards, coefficient of variation in %

| gpu | decode, lowest | decode, highest | prefill without 1 x 128, highest | idle | idle_w per board |
|---|---|---|---|---|---|
| A100 | 1.21 | 2.70 | 1.06 | 1.56 | 87, 90, 87, 88 |
| H100 | 3.46 | 7.24 | 1.98 | 14.18 | 132, 127, 121, 164 |
| H200 | 1.60 | 5.63 | 1.77 | 2.07 | 124, 118, 119, 119 |
