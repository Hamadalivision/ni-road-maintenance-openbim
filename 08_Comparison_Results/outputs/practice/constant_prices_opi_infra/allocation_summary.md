# Step 04: budget-constrained treatment allocation (Day 5)

## 1. Calibration on history (2019/20 -> 2024/25)

- Capital share of SM: 0.834 (2019/20-2024/25 mean).
- **Classified-road share of SM capital: 0.38, fixed from DfI council reports** (A/B/C = 38-39% of listed resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: 0.44. Treatment budget for classified roads at £115.8m: £39.9m/yr.
- **Fitted behaviour:** gross deterioration multiplier 1.00 on Step 02 rates (which are net of assumed treatment), preventive share 0.10, targeting efficiency 0.50 (share of resurfacing money reaching Poor sections).
- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges 4-117 km. Six years of history cannot pin the long-run response; this range is reported with the projections.
- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.

- History fit of the chosen set: RMSE Poor 0.73 pp, Good 1.28 pp (A, B, C, 2020/21-2024/25).

Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start 458 km):

|   det_multiplier |   alpha_preventive |   tau_targeting |   rmse_poor_pp |   rmse_good_pp |   rmse_combined |   poor_km_2039_40_at_143 |
|-----------------:|-------------------:|----------------:|---------------:|---------------:|----------------:|-------------------------:|
|                1 |                0.1 |             0.5 |           0.73 |           1.28 |            1.04 |                    34.64 |
|                1 |                0.1 |             0.4 |           0.87 |           1.26 |            1.08 |                   117.31 |
|                1 |                0.1 |             0.6 |           0.85 |           1.38 |            1.15 |                     4.39 |

## 2. Back-test at the calibrated share

| year    | road_class   |   poor_sim |   poor_obs |   good_sim |   good_obs |
|:--------|:-------------|-----------:|-----------:|-----------:|-----------:|
| 2020/21 | A            |       2.45 |        2.2 |      80.85 |       81.4 |
| 2020/21 | B            |       3.25 |        3.4 |      73.21 |       73.1 |
| 2020/21 | C            |       5.34 |        5.1 |      62.97 |       63   |
| 2021/22 | A            |       2.52 |        1.9 |      80.65 |       82.7 |
| 2021/22 | B            |       3.01 |        3.3 |      73.72 |       73.4 |
| 2021/22 | C            |       5.38 |        5   |      62.96 |       63.5 |
| 2022/23 | A            |       2.65 |        2   |      80.45 |       82.6 |
| 2022/23 | B            |       2.78 |        3.1 |      74.29 |       74.6 |
| 2022/23 | C            |       5.43 |        4.3 |      63.05 |       64.8 |
| 2023/24 | A            |       2.76 |        2.3 |      80.34 |       79.9 |
| 2023/24 | B            |       2.47 |        2.8 |      75    |       75.4 |
| 2023/24 | C            |       5.45 |        4.4 |      63.38 |       64.7 |
| 2024/25 | A            |       2.84 |        2.4 |      80.13 |       80   |
| 2024/25 | B            |       2.26 |        3.6 |      75.38 |       72.9 |
| 2024/25 | C            |       5.51 |        6.3 |      63.35 |       60.9 |

- National Poor MAD (A, B, C): 0.56 pp. Good MAD (not fitted): 1.00 pp.
- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD 1.16 pp vs 0.56 pp if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: 0.63.

## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)

Poor km on classified roads (register km) at start (2024/25): 458

| scenario             |   poor_km_classified_mean |   poor_km_p05 |   poor_km_p95 |   markov_poor_km_register_basis |
|:---------------------|--------------------------:|--------------:|--------------:|--------------------------------:|
| S1 Stable 143        |                        42 |             0 |           245 |                             434 |
| S1b Stable 190       |                        23 |             0 |           135 |                             413 |
| S2 Historical 115.8  |                       360 |            11 |           927 |                             617 |
| S3 Constrained 87.3  |                       835 |           370 |          1524 |                             858 |
| S4 Needs-based 115.8 |                       298 |             5 |           831 |                             591 |
| S5 Optimised 115.8   |                       291 |            18 |           804 |                             614 |

Markov column: Step 02 class Poor % applied to register km, for comparison.

### Average annual quantities

| scenario             |   spend_£m_yr |   km_treated_yr |   surface_dressing_000m2_yr |   inlay40_000m2_yr |   overlay100_000m2_yr |   asphalt_t_yr |
|:---------------------|--------------:|----------------:|----------------------------:|-------------------:|----------------------:|---------------:|
| S1 Stable 143        |          47.6 |           524.5 |                      2003.4 |              976.8 |                 196.6 |       139803   |
| S1b Stable 190       |          48.4 |           543   |                      2096.4 |              993.2 |                 197.1 |       141457   |
| S2 Historical 115.8  |          37   |           340.6 |                      1120.3 |              787.1 |                 161.3 |       113378   |
| S3 Constrained 87.3  |          25.6 |           229.2 |                       728.2 |              557   |                 107.5 |        78618.4 |
| S4 Needs-based 115.8 |          37   |           348   |                      1132.7 |              798.8 |                 154.5 |       112821   |
| S5 Optimised 115.8   |          37   |           364.8 |                      1175.9 |              864.5 |                 120.1 |       110605   |

## 4. Sensitivity

Preventive share of the budget (S2, same money):

|   preventive_share | calibrated   |   poor_km_2039_40_mean |   p05 |    p95 |   good_km_2039_40_mean |   km_treated_per_yr |   asphalt_t_per_yr |
|-------------------:|:-------------|-----------------------:|------:|-------:|-----------------------:|--------------------:|-------------------:|
|                0   | False        |                  672.9 | 119.9 | 1429.5 |                 5667.5 |               173.9 |           124260   |
|                0.1 | True         |                  360   |  11.5 |  926.6 |                 7584.5 |               340.6 |           113378   |
|                0.3 | False        |                    5.5 |   0   |   41.9 |                 9790.1 |               551.7 |            87553.7 |
|                0.5 | False        |                    0   |   0   |    0   |                 9839.7 |               563   |            65882.8 |
|                0.7 | False        |                    0   |   0   |    0   |                 9838.8 |               552.5 |            50606.1 |

Classified budget share 0.30 / 0.38 / 0.45 (S2):

|   classified_share |   poor_km_2039_40 |
|-------------------:|------------------:|
|               0.30 |            694.80 |
|               0.38 |            360.00 |
|               0.45 |            146.80 |

Plan exported: `treatment_plan.csv`, 24,982 section-year treatments (representative realisation 19, all scenarios).