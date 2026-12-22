# Step 04: budget-constrained treatment allocation (Day 5)

## 1. Calibration on history (2019/20 -> 2024/25)

- Capital share of SM: 0.834 (2019/20-2024/25 mean).
- **Classified-road share of SM capital: 0.38, assumed, from scheme counts in three DfI council reports** (A/B/C = 38-39% of listed resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: 0.44. Treatment budget for classified roads at £115.8m: £39.3m/yr.
- **Fitted behaviour:** gross deterioration multiplier 1.00 on Step 02 rates (which are net of assumed treatment), preventive share 0.10, targeting efficiency 0.50 (share of resurfacing money reaching Poor sections).
- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges 0-92 km. Six years of history cannot pin the long-run response; this range is reported with the projections.
- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.

- History fit of the chosen set: RMSE Poor 0.73 pp, Good 1.35 pp (A, B, C, 2020/21-2024/25).

Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start 458 km):

|   det_multiplier |   alpha_preventive |   tau_targeting |   rmse_poor_pp |   rmse_good_pp |   rmse_combined |   poor_km_2039_40_at_143 |
|-----------------:|-------------------:|----------------:|---------------:|---------------:|----------------:|-------------------------:|
|                1 |                0.1 |             0.5 |           0.73 |           1.35 |            1.08 |                     8.8  |
|                1 |                0.1 |             0.4 |           0.87 |           1.33 |            1.12 |                    92.24 |
|                1 |                0.1 |             0.6 |           0.83 |           1.41 |            1.16 |                     0    |

## 2. Back-test at the calibrated share

| year    | road_class   |   poor_sim |   poor_obs |   good_sim |   good_obs |
|:--------|:-------------|-----------:|-----------:|-----------:|-----------:|
| 2020/21 | A            |       2.43 |        2.2 |      80.8  |       81.4 |
| 2020/21 | B            |       3.27 |        3.4 |      73.1  |       73.1 |
| 2020/21 | C            |       5.37 |        5.1 |      63.03 |       63   |
| 2021/22 | A            |       2.5  |        1.9 |      80.48 |       82.7 |
| 2021/22 | B            |       3.08 |        3.3 |      73.43 |       73.4 |
| 2021/22 | C            |       5.45 |        5   |      62.95 |       63.5 |
| 2022/23 | A            |       2.65 |        2   |      80.25 |       82.6 |
| 2022/23 | B            |       2.85 |        3.1 |      73.87 |       74.6 |
| 2022/23 | C            |       5.54 |        4.3 |      63.06 |       64.8 |
| 2023/24 | A            |       2.75 |        2.3 |      80.15 |       79.9 |
| 2023/24 | B            |       2.49 |        2.8 |      74.57 |       75.4 |
| 2023/24 | C            |       5.54 |        4.4 |      63.59 |       64.7 |
| 2024/25 | A            |       2.85 |        2.4 |      79.93 |       80   |
| 2024/25 | B            |       2.25 |        3.6 |      74.94 |       72.9 |
| 2024/25 | C            |       5.56 |        6.3 |      63.73 |       60.9 |

- National Poor MAD (A, B, C): 0.57 pp. Good MAD (also fitted): 1.02 pp.
- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD 1.18 pp vs 0.56 pp if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: 0.63.

## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)

Poor km on classified roads (register km) at start (2024/25): 458

| scenario             |   poor_km_classified_mean |   poor_km_p05 |   poor_km_p95 |   markov_poor_km_register_basis |
|:---------------------|--------------------------:|--------------:|--------------:|--------------------------------:|
| S1 Stable 143        |                        28 |             0 |           119 |                             447 |
| S1b Stable 190       |                        23 |             0 |            90 |                             440 |
| S2 Historical 115.8  |                       375 |             4 |           778 |                             642 |
| S3 Constrained 87.3  |                       834 |           285 |          1317 |                             888 |
| S4 Needs-based 115.8 |                       318 |             1 |           787 |                             614 |
| S5 Optimised 115.8   |                       304 |             6 |           624 |                             636 |

Markov column: Step 02 class Poor % applied to register km, for comparison.

### Average annual quantities

| scenario             |   spend_£m_yr |   km_treated_yr |   surface_dressing_000m2_yr |   inlay40_000m2_yr |   overlay100_000m2_yr |   asphalt_t_yr |
|:---------------------|--------------:|----------------:|----------------------------:|-------------------:|----------------------:|---------------:|
| S1 Stable 143        |          47.6 |           528   |                      2021.5 |              977.9 |                 197.7 |         139867 |
| S1b Stable 190       |          47.9 |           535.3 |                      2059.9 |              983.3 |                 197.7 |         140394 |
| S2 Historical 115.8  |          36.4 |           337.3 |                      1116   |              774   |                 159.1 |         111368 |
| S3 Constrained 87.3  |          25   |           224   |                       710   |              546.7 |                 104.4 |          76728 |
| S4 Needs-based 115.8 |          36.4 |           347.3 |                      1144.6 |              789   |                 150.5 |         110681 |
| S5 Optimised 115.8   |          36.4 |           361.7 |                      1172.9 |              852.2 |                 117.4 |         108597 |

## 4. Sensitivity

Preventive share of the budget (S2, same money):

|   preventive_share | calibrated   |   poor_km_2039_40_mean |   p05 |    p95 |   good_km_2039_40_mean |   km_treated_per_yr |   asphalt_t_per_yr |
|-------------------:|:-------------|-----------------------:|------:|-------:|-----------------------:|--------------------:|-------------------:|
|                0   | False        |                  676   |    57 | 1241.3 |                 5792.6 |               179.2 |           121789   |
|                0.1 | True         |                  375.4 |     4 |  778.2 |                 7595.6 |               337.3 |           111368   |
|                0.3 | False        |                    5.6 |     0 |   11   |                 9819.6 |               548.4 |            86444   |
|                0.5 | False        |                    0   |     0 |    0   |                 9848.1 |               557.4 |            65417.2 |
|                0.7 | False        |                    0   |     0 |    0   |                 9847.3 |               547.2 |            50430.4 |

Classified budget share 0.30 / 0.38 / 0.45 (S2):

|   classified_share |   poor_km_2039_40 |
|-------------------:|------------------:|
|               0.30 |            688.70 |
|               0.38 |            375.40 |
|               0.45 |            147.60 |

Plan exported: `treatment_plan.csv`, 23,479 section-year treatments (representative realisation 2, all scenarios).