# Step 02 validation summary

Back-test: model calibrated on 2019/20-2022/23, started at observed 2022/23, run forward with observed spend.
Metric: mean absolute deviation (MAD) of Good and Poor shares, percentage points, 12 values (A, B, C x Good, Poor x 2 years).

| Model | MAD (pp) |
|---|---|
| Funding-dependent Markov chain (this step) | 1.77 |
| Linear trend 2019/20-2022/23 extended | 1.78 |
| No-change baseline (2022/23 held constant) | 1.29 |

Observed values inside the model's 90% band: 58% of 12.

## Error by class and state (pp)

|               |   2023/24 |   2024/25 |
|:--------------|----------:|----------:|
| ('A', 'Good') |      3.42 |      3.89 |
| ('A', 'Poor') |      0.25 |      0.29 |
| ('B', 'Good') |      0.07 |      3.3  |
| ('B', 'Poor') |      0.17 |      0.7  |
| ('C', 'Good') |      1.05 |      5.51 |
| ('C', 'Poor') |      0.28 |      2.33 |

## Leave-one-year-out cross-validation (one-year-ahead, pp)

Spend driver chosen by CV: **lag1** (lag0 = same-year spend, lag1 = previous year, ma2 = 2-year average).

| Driver | CV MAD (pp) |
|---|---|
| lag0 | 1.16 |
| lag1 | 1.12 |
| ma2 | 1.13 |
| No-change baseline | 0.72 |

| road_class   |   abs_err_good_pp |   abs_err_poor_pp |   naive_err_good_pp |   naive_err_poor_pp |
|:-------------|------------------:|------------------:|--------------------:|--------------------:|
| A            |              1.39 |              0.39 |                0.96 |                0.2  |
| B            |              1.41 |              0.63 |                1.07 |                0.32 |
| C            |              1.84 |              1.07 |                1.15 |                0.6  |

## In-sample one-step fit (full data, pp)

| road_class   | driver   |   in_sample_one_step_MAD_pp |
|:-------------|:---------|----------------------------:|
| A            | lag1     |                        0.71 |
| B            | lag1     |                        0.78 |
| C            | lag1     |                        1.14 |

## Funding needed to hold 2024/25 Poor share in the long run

| road_class   |   poor_2024_25_pct |   f_hold_median |   f_hold_p05 |   f_hold_p95 |   sm_gbp_m_median |   share_draws_unholdable |
|:-------------|-------------------:|----------------:|-------------:|-------------:|------------------:|-------------------------:|
| A            |                2.4 |            1.08 |         0.42 |         2.54 |            155.12 |                     0.01 |
| B            |                3.6 |            0.87 |         0.36 |         1.8  |            124.25 |                     0.01 |
| C            |                6.3 |            0.87 |         0.37 |         1.85 |            124.42 |                     0    |

## Convergence (R-hat, should be below 1.1)

|                              |     a |     b |    d1 |    d2 |   sigma |
|:-----------------------------|------:|------:|------:|------:|--------:|
| ('calibration_2019-23', 'A') | 1.017 | 1.004 | 1.009 | 1.005 |   1.001 |
| ('calibration_2019-23', 'B') | 1.02  | 1.017 | 1.012 | 1.003 |   1.001 |
| ('calibration_2019-23', 'C') | 1.013 | 1.011 | 1.019 | 1.003 |   1     |
| ('full_2019-25', 'A')        | 1.004 | 1     | 1.003 | 1.001 |   1     |
| ('full_2019-25', 'B')        | 1.002 | 1.002 | 1.001 | 1     |   1.002 |
| ('full_2019-25', 'C')        | 1     | 1.001 | 1     | 1.001 |   1     |