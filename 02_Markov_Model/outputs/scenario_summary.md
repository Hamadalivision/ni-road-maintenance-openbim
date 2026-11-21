# Step 02 Day 3: scenarios, allocation, Monte Carlo

Start: observed 2024/25. Horizon 2025/26 to 2039/40. 1000 posterior draws per scenario.

Risk = Poor share of A, B and C km (%). Traffic-weighted share uses class median AADT from DfI counters.

## Headline results (means; 90% range)

| scenario             | horizon     |   budget_gbp_m |   C_good_pct |   C_poor_pct |   A_poor_pct |   poor_km_abc |   poor_km_p05 |   poor_km_p95 |   poor_share_pct |   poor_share_p05 |   poor_share_p95 |   poor_share_traffic_pct |   backlog_added_vs143_gbp_m |   backlog_added_vs190_gbp_m |
|:---------------------|:------------|---------------:|-------------:|-------------:|-------------:|--------------:|--------------:|--------------:|-----------------:|-----------------:|-----------------:|-------------------------:|----------------------------:|----------------------------:|
| S1 Stable 143        | Y5 2029/30  |          143   |        63.83 |         6.32 |         3.06 |        477.9  |        312.53 |        679.78 |             4.79 |             3.13 |             6.82 |                     4.1  |                        0    |                      235    |
| S1 Stable 143        | Y15 2039/40 |          143   |        65.32 |         6.21 |         3.3  |        475.58 |        245.89 |        820.09 |             4.77 |             2.47 |             8.23 |                     4.2  |                        0    |                      705    |
| S1b Stable 190       | Y5 2029/30  |          190   |        67.35 |         5.26 |         2.56 |        397.23 |        243.22 |        598.6  |             3.98 |             2.44 |             6    |                     3.42 |                        0    |                        0    |
| S1b Stable 190       | Y15 2039/40 |          190   |        70.37 |         4.46 |         2.36 |        339.51 |        163.4  |        636.5  |             3.41 |             1.64 |             6.38 |                     3    |                        0    |                        0    |
| S2 Historical 115.8  | Y5 2029/30  |          115.8 |        61.55 |         7.04 |         3.4  |        532.69 |        361.59 |        737.58 |             5.34 |             3.63 |             7.4  |                     4.57 |                      135.97 |                      370.97 |
| S2 Historical 115.8  | Y15 2039/40 |          115.8 |        61.54 |         7.71 |         4.12 |        592.9  |        316.22 |        959.02 |             5.95 |             3.17 |             9.62 |                     5.23 |                      407.9  |                     1112.9  |
| S3 Constrained 87.3  | Y5 2029/30  |           87.3 |        58.96 |         7.89 |         3.79 |        597.41 |        415.53 |        797.52 |             5.99 |             4.17 |             8    |                     5.11 |                      278.52 |                      513.52 |
| S3 Constrained 87.3  | Y15 2039/40 |           87.3 |        56.6  |         9.9  |         5.31 |        764.77 |        432.64 |       1183.62 |             7.67 |             4.34 |            11.87 |                     6.74 |                      835.55 |                     1540.55 |
| S4 Needs-based 115.8 | Y5 2029/30  |          115.8 |        64.3  |         6.1  |         4.02 |        513.7  |        344.05 |        721.68 |             5.15 |             3.45 |             7.24 |                     4.7  |                      135.97 |                      370.97 |
| S4 Needs-based 115.8 | Y15 2039/40 |          115.8 |        63.87 |         6.49 |         4.83 |        565.48 |        298.69 |        938.56 |             5.67 |             3    |             9.41 |                     5.34 |                      407.9  |                     1112.9  |
| S5 Optimised 115.8   | Y5 2029/30  |          115.8 |        64.89 |         5.96 |         4.21 |        513.73 |        344.58 |        724.97 |             5.15 |             3.46 |             7.27 |                     4.78 |                      135.97 |                      370.97 |
| S5 Optimised 115.8   | Y15 2039/40 |          115.8 |        66.31 |         5.82 |         6.33 |        583.71 |        324.97 |        958.31 |             5.85 |             3.26 |             9.61 |                     6.07 |                      407.9  |                     1112.9  |

## Allocation across classes at £115.8m

| road_class   |   km_share_pct |   optimised_share_pct |   needs_based_share_y1_pct |
|:-------------|---------------:|----------------------:|---------------------------:|
| A            |           23.1 |                  14   |                       12   |
| B            |           29.5 |                  24.3 |                       23.1 |
| C            |           47.4 |                  61.6 |                       64.9 |

- Probability needs-based (S4) ends with a higher Poor share than proportional (S2) in year 15: 0.16
- Probability optimised (S5) ends with a lower Poor share than proportional (S2) in year 15: 0.59

## Monte Carlo budget uncertainty (year 15)

Opening SM capital (DfI) GBP m: [75.0, 75.0, 80.0, 80.0, 85.0, 89.0]; in-year capital uplift GBP m: [17.2, 7.2, 8.7, 31.0, 12.6, 18.4]; SM resource GBP m: [14.1, 18.3, 16.1, 16.2, 22.8, 28.4]

| run                                    |   mean_budget_gbp_m |   risk_y15_p10 |   risk_y15_p50 |   risk_y15_p90 |   poor_km_y15_p10 |   poor_km_y15_p50 |   poor_km_y15_p90 |
|:---------------------------------------|--------------------:|---------------:|---------------:|---------------:|------------------:|------------------:|------------------:|
| MC bootstrap                           |             115.646 |          3.74  |          5.594 |          8.706 |           372.825 |           557.677 |           867.967 |
| MC normal                              |             115.996 |          3.746 |          5.585 |          8.614 |           373.485 |           556.774 |           858.761 |
| MC bootstrap, late money 75% effective |             111.715 |          3.909 |          5.77  |          8.917 |           389.728 |           575.278 |           888.992 |

## Cost of budget volatility and of the budget process (same mean budget)

| test            | pattern                             |   uplift_efficiency |   mean_budget |   risk_y15_mean |   poor_km_y15_mean |   extra_poor_km_vs_settled |
|:----------------|:------------------------------------|--------------------:|--------------:|----------------:|-------------------:|---------------------------:|
| pure volatility | constant                            |                1    |       115.646 |          5.9552 |            593.714 |                     0      |
| pure volatility | observed volatility                 |                1    |       115.646 |          5.9459 |            592.79  |                    -0.923  |
| pure volatility | double volatility                   |                1    |       115.646 |          5.9299 |            591.197 |                    -2.517  |
| budget process  | settled multi-year budget           |                1    |       115.646 |          5.9552 |            593.714 |                     0      |
| budget process  | opening + in-year uplift (observed) |                1    |       115.646 |          5.9497 |            593.163 |                    -0.5503 |
| budget process  | opening + in-year uplift (observed) |                0.9  |       115.646 |          6.0301 |            601.182 |                     7.4679 |
| budget process  | opening + in-year uplift (observed) |                0.75 |       115.646 |          6.1536 |            613.497 |                    19.7832 |
| budget process  | opening + in-year uplift (observed) |                0.5  |       115.646 |          6.3675 |            634.821 |                    41.1069 |

## Where the uncertainty comes from (year 15, poor km on classified roads)

| source                                     |   poor_km_y15_p10 |   poor_km_y15_p50 |   poor_km_y15_p90 |   p90_minus_p10 |   risk_y15_sd |
|:-------------------------------------------|------------------:|------------------:|------------------:|----------------:|--------------:|
| budget uncertainty only (parameters fixed) |             535.2 |             562.3 |             590.3 |            55.1 |        0.2159 |
| parameter uncertainty only (budget fixed)  |             374.3 |             559.4 |             860.2 |           485.9 |        2.013  |
| both                                       |             372.8 |             557.7 |             868   |           495.1 |        2.0233 |
