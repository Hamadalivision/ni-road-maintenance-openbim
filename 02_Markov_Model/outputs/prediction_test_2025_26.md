# Out-of-sample test of the pre-registered 2025/26 prediction

Locked prediction: `prediction_2025_26_LOCKED.csv`, SHA-256 `65e53e8b3ebef1430052a747d6e10b6feecd95d7e0c4277b80f40a5e8c79bce7` (unchanged since 2026-11-21).
Published data: NISRA SCANNERLGD, updated 2026-12-02T9:30:00.000Z. Earlier years 2019/20-2024/25: 18 class-year rows, largest revision 0.0 pp.

## Scores (Good and Poor shares of A, B and C roads, percentage points)

| method               |   MAD_good_poor_pp |   MAD_poor_pp |   MAD_good_poor_B_C_pp |
|:---------------------|-------------------:|--------------:|-----------------------:|
| Network Markov chain |               1.46 |          0.65 |                   0.91 |
| Section model        |               1.6  |          0.88 |                   1.26 |
| No change            |               1.44 |          0.57 |                   0.89 |
| Linear trend         |               1.95 |          0.95 |                   1.78 |

Observed values inside the 90% range: network chain 7 of 9 (Good, Average, Poor); section model 2 of 6 (Good, Poor).

## Values

| road_class   | state   |   markov_mean |   markov_p05 |   markov_p95 |   no_change |   linear_trend |   section_mean |   section_p05 |   section_p95 |   observed | in_markov_90   |   in_section_90 |
|:-------------|:--------|--------------:|-------------:|-------------:|------------:|---------------:|---------------:|--------------:|--------------:|-----------:|:---------------|----------------:|
| A            | good    |         80.14 |        78.01 |        82.34 |       79.92 |          80.28 |          80.45 |         79.01 |         81.79 |       84.3 | False          |               0 |
| A            | average |         17.23 |        14.95 |        19.45 |       17.68 |          17.48 |         nan    |        nan    |        nan    |       14   | False          |             nan |
| A            | poor    |          2.65 |         0.6  |         4.72 |        2.4  |           2.24 |           2.37 |          1.74 |          2.99 |        1.7 | True           |               0 |
| B            | good    |         73.47 |        71.31 |        75.57 |       72.83 |          74.56 |          73.92 |         71.71 |         75.85 |       73.6 | True           |               1 |
| B            | average |         22.88 |        20.69 |        25.11 |       23.58 |          22.34 |         nan    |        nan    |        nan    |       23   | True           |             nan |
| B            | poor    |          3.68 |         1.68 |         5.73 |        3.6  |           3.1  |           2.78 |          2.27 |          3.74 |        3.5 | True           |               1 |
| C            | good    |         61.61 |        58.68 |        64.59 |       60.9  |          62.96 |          61.86 |         59.83 |         63.62 |       59.1 | True           |               0 |
| C            | average |         32.03 |        29.01 |        34.99 |       32.8  |          31.76 |         nan    |        nan    |        nan    |       33.7 | True           |             nan |
| C            | poor    |          6.38 |         3.62 |         9.11 |        6.3  |           5.29 |           5.95 |          5.1  |          6.97 |        7.2 | True           |               0 |