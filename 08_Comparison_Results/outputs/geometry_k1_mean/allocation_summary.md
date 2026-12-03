# Step 04: budget-constrained treatment allocation (Day 5)

## 1. Calibration on history (2019/20 -> 2024/25)

- Capital share of SM: 0.834 (2019/20-2024/25 mean).
- **Classified-road share of SM capital: 0.38, fixed from DfI council reports** (A/B/C = 38-39% of listed resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: 0.44. Treatment budget for classified roads at £115.8m: £36.7m/yr.
- **Fitted behaviour:** gross deterioration multiplier 1.00 on Step 02 rates (which are net of assumed treatment), preventive share 0.10, targeting efficiency 0.70 (share of resurfacing money reaching Poor sections).
- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges 53-330 km. Six years of history cannot pin the long-run response; this range is reported with the projections.
- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.

- History fit of the chosen set: RMSE Poor 0.85 pp, Good 1.48 pp (A, B, C, 2020/21-2024/25).

Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start 458 km):

|   det_multiplier |   alpha_preventive |   tau_targeting |   rmse_poor_pp |   rmse_good_pp |   rmse_combined |   poor_km_2039_40_at_143 |
|-----------------:|-------------------:|----------------:|---------------:|---------------:|----------------:|-------------------------:|
|             1    |                0.1 |             0.7 |           0.85 |           1.48 |            1.2  |                    95.51 |
|             1    |                0.1 |             0.6 |           0.87 |           1.54 |            1.25 |                   167.72 |
|             1    |                0.1 |             0.8 |           1.01 |           1.51 |            1.28 |                    52.57 |
|             0.75 |                0.1 |             0.4 |           0.77 |           1.66 |            1.29 |                   161.96 |
|             0.75 |                0.1 |             0.3 |           1.01 |           1.53 |            1.3  |                   329.98 |

## 2. Back-test at the calibrated share

| year    | road_class   |   poor_sim |   poor_obs |   good_sim |   good_obs |
|:--------|:-------------|-----------:|-----------:|-----------:|-----------:|
| 2020/21 | A            |       2.51 |        2.2 |      80.66 |       81.4 |
| 2020/21 | B            |       3.19 |        3.4 |      72.72 |       73.1 |
| 2020/21 | C            |       5.34 |        5.1 |      62.7  |       63   |
| 2021/22 | A            |       2.66 |        1.9 |      80.36 |       82.7 |
| 2021/22 | B            |       2.86 |        3.3 |      72.71 |       73.4 |
| 2021/22 | C            |       5.4  |        5   |      62.43 |       63.5 |
| 2022/23 | A            |       2.82 |        2   |      80.14 |       82.6 |
| 2022/23 | B            |       2.5  |        3.1 |      72.94 |       74.6 |
| 2022/23 | C            |       5.42 |        4.3 |      62.34 |       64.8 |
| 2023/24 | A            |       2.9  |        2.3 |      80.17 |       79.9 |
| 2023/24 | B            |       1.97 |        2.8 |      73.68 |       75.4 |
| 2023/24 | C            |       5.21 |        4.4 |      62.95 |       64.7 |
| 2024/25 | A            |       2.9  |        2.4 |      80.14 |       80   |
| 2024/25 | B            |       1.69 |        3.6 |      73.97 |       72.9 |
| 2024/25 | C            |       4.98 |        6.3 |      63.39 |       60.9 |

- National Poor MAD (A, B, C): 0.72 pp. Good MAD (not fitted): 1.30 pp.
- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD 1.40 pp vs 0.56 pp if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: 0.55.

## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)

Poor km on classified roads (register km) at start (2024/25): 458

| scenario             |   poor_km_classified_mean |   poor_km_p05 |   poor_km_p95 |   markov_poor_km_register_basis |
|:---------------------|--------------------------:|--------------:|--------------:|--------------------------------:|
| S1 Stable 143        |                       108 |             0 |           408 |                             483 |
| S1b Stable 190       |                         5 |             0 |             0 |                             345 |
| S2 Historical 115.8  |                       333 |             0 |           782 |                             602 |
| S3 Constrained 87.3  |                       689 |            95 |          1213 |                             777 |
| S4 Needs-based 115.8 |                       274 |             0 |           676 |                             577 |
| S5 Optimised 115.8   |                       279 |             0 |           569 |                             599 |

Markov column: Step 02 class Poor % applied to register km, for comparison.

### Average annual quantities

| scenario             |   spend_£m_yr |   km_treated_yr |   surface_dressing_000m2_yr |   inlay40_000m2_yr |   overlay100_000m2_yr |   asphalt_t_yr |
|:---------------------|--------------:|----------------:|----------------------------:|-------------------:|----------------------:|---------------:|
| S1 Stable 143        |          38.7 |           441   |                      1777   |              746.1 |                 146.9 |       113294   |
| S1b Stable 190       |          40.1 |           548.9 |                      2423.9 |              759.9 |                 133.2 |       110546   |
| S2 Historical 115.8  |          33.7 |           328.1 |                      1184.6 |              670.8 |                 134.1 |       102492   |
| S3 Constrained 87.3  |          25.9 |           229.6 |                       749.8 |              546.5 |                  96.5 |        79801.3 |
| S4 Needs-based 115.8 |          33.7 |           336.2 |                      1215.6 |              680.5 |                 128.9 |       101855   |
| S5 Optimised 115.8   |          33.7 |           342   |                      1202.8 |              717   |                 113.6 |       100835   |

## 4. Sensitivity

Preventive share of the budget (S2, same money):

|   preventive_share | calibrated   |   poor_km_2039_40_mean |   p05 |    p95 |   good_km_2039_40_mean |   km_treated_per_yr |   asphalt_t_per_yr |
|-------------------:|:-------------|-----------------------:|------:|-------:|-----------------------:|--------------------:|-------------------:|
|                0   | False        |                  611.9 |     0 | 1181.4 |                 6047.6 |               178.8 |           113522   |
|                0.1 | True         |                  333.3 |     0 |  781.7 |                 7754.4 |               328.1 |           102492   |
|                0.3 | False        |                   15.4 |     0 |   55.3 |                 9795.1 |               524.8 |            74188.8 |
|                0.5 | False        |                    0   |     0 |    0   |                 9842.1 |               542.8 |            54687.3 |
|                0.7 | False        |                    0   |     0 |    0   |                 9841.7 |               540.1 |            44266.7 |

Classified budget share 0.30 / 0.38 / 0.45 (S2):

|   classified_share |   poor_km_2039_40 |
|-------------------:|------------------:|
|               0.30 |            661.80 |
|               0.38 |            333.30 |
|               0.45 |            132.10 |

Plan exported: `treatment_plan.csv`, 23,024 section-year treatments (representative realisation 13, all scenarios).