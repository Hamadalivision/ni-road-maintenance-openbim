# Step 04: budget-constrained treatment allocation (Day 5)

## 1. Calibration on history (2019/20 -> 2024/25)

- Capital share of SM: 0.834 (2019/20-2024/25 mean).
- **Classified-road share of SM capital: 0.38, fixed from DfI council reports** (A/B/C = 38-39% of listed resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: 0.44. Treatment budget for classified roads at £115.8m: £39.3m/yr.
- **Fitted behaviour:** gross deterioration multiplier 1.00 on Step 02 rates (which are net of assumed treatment), preventive share 0.10, targeting efficiency 0.40 (share of resurfacing money reaching Poor sections).
- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges 2-276 km. Six years of history cannot pin the long-run response; this range is reported with the projections.
- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.

- History fit of the chosen set: RMSE Poor 0.83 pp, Good 1.42 pp (A, B, C, 2020/21-2024/25).

Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start 458 km):

|   det_multiplier |   alpha_preventive |   tau_targeting |   rmse_poor_pp |   rmse_good_pp |   rmse_combined |   poor_km_2039_40_at_143 |
|-----------------:|-------------------:|----------------:|---------------:|---------------:|----------------:|-------------------------:|
|             1    |                0.1 |             0.4 |           0.83 |           1.42 |            1.16 |                   105.9  |
|             1    |                0.1 |             0.5 |           0.75 |           1.48 |            1.18 |                    28.8  |
|             2    |                0.2 |             1   |           1.05 |           1.43 |            1.26 |                    13.06 |
|             1    |                0.1 |             0.3 |           1.11 |           1.43 |            1.28 |                   276.05 |
|             1.25 |                0.1 |             0.7 |           0.9  |           1.6  |            1.3  |                    23.54 |
|             1    |                0.1 |             0.6 |           0.91 |           1.6  |            1.3  |                     2.23 |

## 2. Back-test at the calibrated share

| year    | road_class   |   poor_sim |   poor_obs |   good_sim |   good_obs |
|:--------|:-------------|-----------:|-----------:|-----------:|-----------:|
| 2020/21 | A            |       2.54 |        2.2 |      80.74 |       81.4 |
| 2020/21 | B            |       3.45 |        3.4 |      72.85 |       73.1 |
| 2020/21 | C            |       5.49 |        5.1 |      62.94 |       63   |
| 2021/22 | A            |       2.74 |        1.9 |      80.46 |       82.7 |
| 2021/22 | B            |       3.4  |        3.3 |      72.91 |       73.4 |
| 2021/22 | C            |       5.67 |        5   |      62.79 |       63.5 |
| 2022/23 | A            |       2.99 |        2   |      80.15 |       82.6 |
| 2022/23 | B            |       3.28 |        3.1 |      73.09 |       74.6 |
| 2022/23 | C            |       5.83 |        4.3 |      62.81 |       64.8 |
| 2023/24 | A            |       3.18 |        2.3 |      79.97 |       79.9 |
| 2023/24 | B            |       3.07 |        2.8 |      73.62 |       75.4 |
| 2023/24 | C            |       5.91 |        4.4 |      63.25 |       64.7 |
| 2024/25 | A            |       3.34 |        2.4 |      79.7  |       80   |
| 2024/25 | B            |       2.99 |        3.6 |      73.79 |       72.9 |
| 2024/25 | C            |       6.05 |        6.3 |      63.23 |       60.9 |

- National Poor MAD (A, B, C): 0.64 pp. Good MAD (not fitted): 1.14 pp.
- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD 1.11 pp vs 0.56 pp if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: 0.66.

## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)

Poor km on classified roads (register km) at start (2024/25): 458

| scenario             |   poor_km_classified_mean |   poor_km_p05 |   poor_km_p95 |   markov_poor_km_register_basis |
|:---------------------|--------------------------:|--------------:|--------------:|--------------------------------:|
| S1 Stable 143        |                       118 |             0 |           438 |                             445 |
| S1b Stable 190       |                        85 |             0 |           369 |                             425 |
| S2 Historical 115.8  |                       501 |            56 |           975 |                             623 |
| S3 Constrained 87.3  |                       924 |           386 |          1455 |                             867 |
| S4 Needs-based 115.8 |                       431 |            44 |           883 |                             596 |
| S5 Optimised 115.8   |                       423 |            85 |           833 |                             618 |

Markov column: Step 02 class Poor % applied to register km, for comparison.

### Average annual quantities

| scenario             |   spend_£m_yr |   km_treated_yr |   surface_dressing_000m2_yr |   inlay40_000m2_yr |   overlay100_000m2_yr |   asphalt_t_yr |
|:---------------------|--------------:|----------------:|----------------------------:|-------------------:|----------------------:|---------------:|
| S1 Stable 143        |          48.9 |           476   |                      1637.7 |             1028.8 |                 218.2 |       147979   |
| S1b Stable 190       |          50.5 |           501.9 |                      1758.4 |             1055.6 |                 226.2 |       152386   |
| S2 Historical 115.8  |          36.4 |           328   |                      1043.8 |              789   |                 160.5 |       111887   |
| S3 Constrained 87.3  |          25   |           224.1 |                       706.6 |              546.9 |                 108.4 |        76876.2 |
| S4 Needs-based 115.8 |          36.4 |           337.8 |                      1062.5 |              813.3 |                 147.3 |       111052   |
| S5 Optimised 115.8   |          36.4 |           353.9 |                      1101.8 |              877.3 |                 113.3 |       109088   |

## 4. Sensitivity

Preventive share of the budget (S2, same money):

|   preventive_share | calibrated   |   poor_km_2039_40_mean |   p05 |    p95 |   good_km_2039_40_mean |   km_treated_per_yr |   asphalt_t_per_yr |
|-------------------:|:-------------|-----------------------:|------:|-------:|-----------------------:|--------------------:|-------------------:|
|                0   | False        |                  809.8 | 185.9 | 1389.6 |                 5534.6 |               171.2 |           122597   |
|                0.1 | True         |                  501.3 |  55.7 |  974.7 |                 7317   |               328   |           111887   |
|                0.3 | False        |                   28.2 |   0   |  135.7 |                 9721.2 |               552.7 |            92325.3 |
|                0.5 | False        |                    0.1 |   0   |    0   |                 9837.1 |               568   |            71198.8 |
|                0.7 | False        |                    0   |   0   |    0   |                 9839.1 |               555.3 |            53931.4 |

Classified budget share 0.30 / 0.38 / 0.45 (S2):

|   classified_share |   poor_km_2039_40 |
|-------------------:|------------------:|
|               0.30 |            790.50 |
|               0.38 |            501.30 |
|               0.45 |            269.20 |

Plan exported: `treatment_plan.csv`, 23,070 section-year treatments (representative realisation 46, all scenarios).