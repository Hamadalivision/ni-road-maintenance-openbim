# Step 04: budget-constrained treatment allocation (Day 5)

## 1. Calibration on history (2019/20 -> 2024/25)

- Capital share of SM: 0.834 (2019/20-2024/25 mean).
- **Classified-road share of SM capital: 0.38, assumed, from scheme counts in three DfI council reports** (A/B/C = 38-39% of listed resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: 0.44. Treatment budget for classified roads at £115.8m: £39.9m/yr.
- **Fitted behaviour:** gross deterioration multiplier 1.25 on Step 02 rates (which are net of assumed treatment), preventive share 0.10, targeting efficiency 0.60 (share of resurfacing money reaching Poor sections).
- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges 0-193 km. Six years of history cannot pin the long-run response; this range is reported with the projections.
- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.

- History fit of the chosen set: RMSE Poor 0.82 pp, Good 1.28 pp (A, B, C, 2020/21-2024/25).

Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start 458 km):

|   det_multiplier |   alpha_preventive |   tau_targeting |   rmse_poor_pp |   rmse_good_pp |   rmse_combined |   poor_km_2039_40_at_143 |
|-----------------:|-------------------:|----------------:|---------------:|---------------:|----------------:|-------------------------:|
|             1.25 |                0.1 |             0.6 |           0.82 |           1.28 |            1.08 |                    18.82 |
|             1.25 |                0.1 |             0.7 |           0.88 |           1.28 |            1.1  |                     0.27 |
|             1.25 |                0.1 |             0.5 |           0.98 |           1.35 |            1.18 |                    82.26 |
|             1    |                0.1 |             0.4 |           0.8  |           1.49 |            1.19 |                    51.65 |
|             1    |                0.1 |             0.3 |           1.09 |           1.34 |            1.22 |                   193.4  |

## 2. Back-test at the calibrated share

| year    | road_class   |   poor_sim |   poor_obs |   good_sim |   good_obs |
|:--------|:-------------|-----------:|-----------:|-----------:|-----------:|
| 2020/21 | A            |       2.42 |        2.2 |      80.58 |       81.4 |
| 2020/21 | B            |       3.21 |        3.4 |      72.91 |       73.1 |
| 2020/21 | C            |       5.46 |        5.1 |      62.65 |       63   |
| 2021/22 | A            |       2.55 |        1.9 |      80.1  |       82.7 |
| 2021/22 | B            |       2.98 |        3.3 |      73.17 |       73.4 |
| 2021/22 | C            |       5.65 |        5   |      62.38 |       63.5 |
| 2022/23 | A            |       2.73 |        2   |      79.68 |       82.6 |
| 2022/23 | B            |       2.71 |        3.1 |      73.5  |       74.6 |
| 2022/23 | C            |       5.81 |        4.3 |      62.18 |       64.8 |
| 2023/24 | A            |       2.86 |        2.3 |      79.32 |       79.9 |
| 2023/24 | B            |       2.36 |        2.8 |      73.97 |       75.4 |
| 2023/24 | C            |       5.88 |        4.4 |      62.24 |       64.7 |
| 2024/25 | A            |       2.95 |        2.4 |      78.9  |       80   |
| 2024/25 | B            |       2.22 |        3.6 |      74.05 |       72.9 |
| 2024/25 | C            |       6.05 |        6.3 |      62.06 |       60.9 |

- National Poor MAD (A, B, C): 0.64 pp. Good MAD (also fitted): 1.32 pp.
- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD 1.25 pp vs 0.56 pp if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: 0.62.

## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)

Poor km on classified roads (register km) at start (2024/25): 458

| scenario             |   poor_km_classified_mean |   poor_km_p05 |   poor_km_p95 |   markov_poor_km_register_basis |
|:---------------------|--------------------------:|--------------:|--------------:|--------------------------------:|
| S1 Stable 143        |                        40 |             0 |           276 |                             436 |
| S1b Stable 190       |                        41 |             0 |           278 |                             436 |
| S2 Historical 115.8  |                       476 |             3 |          1052 |                             643 |
| S3 Constrained 87.3  |                      1029 |           480 |          1660 |                             882 |
| S4 Needs-based 115.8 |                       407 |            12 |          1042 |                             615 |
| S5 Optimised 115.8   |                       391 |             3 |           823 |                             638 |

Markov column: Step 02 class Poor % applied to register km, for comparison.

### Average annual quantities

| scenario             |   spend_£m_yr |   km_treated_yr |   surface_dressing_000m2_yr |   inlay40_000m2_yr |   overlay100_000m2_yr |   asphalt_t_yr |
|:---------------------|--------------:|----------------:|----------------------------:|-------------------:|----------------------:|---------------:|
| S1 Stable 143        |          47.7 |           555.8 |                      2228.9 |              952.5 |                 181.2 |       138121   |
| S1b Stable 190       |          47.6 |           554.2 |                      2219.5 |              952   |                 181.4 |       138138   |
| S2 Historical 115.8  |          36.9 |           339.3 |                      1127.6 |              783.3 |                 145.8 |       112803   |
| S3 Constrained 87.3  |          25.6 |           227.5 |                       724.7 |              558.5 |                  96.7 |        78488.6 |
| S4 Needs-based 115.8 |          36.8 |           345.1 |                      1130   |              800.6 |                 137.5 |       112172   |
| S5 Optimised 115.8   |          36.9 |           363.4 |                      1184.8 |              851.4 |                 113.5 |       110556   |

## 4. Sensitivity

Preventive share of the budget (S2, same money):

|   preventive_share | calibrated   |   poor_km_2039_40_mean |   p05 |    p95 |   good_km_2039_40_mean |   km_treated_per_yr |   asphalt_t_per_yr |
|-------------------:|:-------------|-----------------------:|------:|-------:|-----------------------:|--------------------:|-------------------:|
|                0   | False        |                  842   | 135.6 | 1550.2 |                 5471.2 |               175.8 |           123903   |
|                0.1 | True         |                  475.6 |   2.9 | 1051.6 |                 7283.8 |               339.3 |           112803   |
|                0.3 | False        |                   14.3 |   0   |  133.2 |                 9673.3 |               575.6 |            86175.5 |
|                0.5 | False        |                    0   |   0   |    0   |                 9782.9 |               601.7 |            63509.3 |
|                0.7 | False        |                    0   |   0   |    0   |                 9782.3 |               596.2 |            49691   |

Classified budget share 0.30 / 0.38 / 0.45 (S2):

|   classified_share |   poor_km_2039_40 |
|-------------------:|------------------:|
|               0.30 |            857.00 |
|               0.38 |            475.60 |
|               0.45 |            208.10 |

Plan exported: `treatment_plan.csv`, 25,078 section-year treatments (representative realisation 48, all scenarios).