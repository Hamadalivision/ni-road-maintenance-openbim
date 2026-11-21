# Pre-registered prediction: A, B, C road condition in 2025/26 (Northern Ireland)

Locked: 2026-11-21 05:56 UTC. Inputs end at 2024/25; the 2025/26 statistics had not been published (latest NISRA SCANNERLGD year: 2024/25).

Driver: 2024/25 structural maintenance spend GBP135.8m (funding ratio 0.949).

Shares in % of class length. Markov: one-step predictive mean and 5-95% range (parameters and observation error). Section model: mean and 5-95% range of 50 realisations (S2, proportional allocation). Baselines: no change and linear trend.

| road_class   | state   |   markov_mean |   markov_p05 |   markov_p95 |   no_change |   linear_trend |   section_mean |   section_p05 |   section_p95 |
|:-------------|:--------|--------------:|-------------:|-------------:|------------:|---------------:|---------------:|--------------:|--------------:|
| A            | good    |         80.14 |        78.01 |        82.34 |       79.92 |          80.28 |          80.45 |         79.01 |         81.79 |
| A            | average |         17.23 |        14.95 |        19.45 |       17.68 |          17.48 |         nan    |        nan    |        nan    |
| A            | poor    |          2.65 |         0.6  |         4.72 |        2.4  |           2.24 |           2.37 |          1.74 |          2.99 |
| B            | good    |         73.47 |        71.31 |        75.57 |       72.83 |          74.56 |          73.92 |         71.71 |         75.85 |
| B            | average |         22.88 |        20.69 |        25.11 |       23.58 |          22.34 |         nan    |        nan    |        nan    |
| B            | poor    |          3.68 |         1.68 |         5.73 |        3.6  |           3.1  |           2.78 |          2.27 |          3.74 |
| C            | good    |         61.61 |        58.68 |        64.59 |       60.9  |          62.96 |          61.86 |         59.83 |         63.62 |
| C            | average |         32.03 |        29.01 |        34.99 |       32.8  |          31.76 |         nan    |        nan    |        nan    |
| C            | poor    |          6.38 |         3.62 |         9.11 |        6.3  |           5.29 |           5.95 |          5.1  |          6.97 |

SHA-256 of prediction_2025_26_LOCKED.csv: `65e53e8b3ebef1430052a747d6e10b6feecd95d7e0c4277b80f40a5e8c79bce7`

Test after release: compare each column with the published 2025/26 shares (mean absolute deviation over Good and Poor, A, B, C) and report whether the observed values fall inside the 5-95% ranges. Do not change this file after the release.