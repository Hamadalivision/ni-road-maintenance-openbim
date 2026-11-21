# Verification of clean data against official NISRA tables

## 1. National condition: clean data vs NISRA SCANNERLGD (Northern Ireland rows)

Rows compared: 18 (A, B, C x 6 years). Max absolute difference: 0.00 pp

| year    | road_class   |   good_pct_clean |   good_pct_nisra |   poor_pct_clean |   poor_pct_nisra |   diff_good |   diff_poor |
|:--------|:-------------|-----------------:|-----------------:|-----------------:|-----------------:|------------:|------------:|
| 2019/20 | A            |             80.9 |             80.9 |              2.4 |              2.4 |           0 |           0 |
| 2019/20 | B            |             72.6 |             72.6 |              3.6 |              3.6 |           0 |           0 |
| 2019/20 | C            |             62.8 |             62.8 |              5.3 |              5.3 |           0 |           0 |
| 2020/21 | A            |             81.4 |             81.4 |              2.2 |              2.2 |           0 |           0 |
| 2020/21 | B            |             73.1 |             73.1 |              3.4 |              3.4 |           0 |           0 |
| 2020/21 | C            |             63   |             63   |              5.1 |              5.1 |           0 |           0 |
| 2021/22 | A            |             82.7 |             82.7 |              1.9 |              1.9 |           0 |           0 |
| 2021/22 | B            |             73.4 |             73.4 |              3.3 |              3.3 |           0 |           0 |
| 2021/22 | C            |             63.5 |             63.5 |              5   |              5   |           0 |           0 |
| 2022/23 | A            |             82.6 |             82.6 |              2   |              2   |           0 |           0 |
| 2022/23 | B            |             74.6 |             74.6 |              3.1 |              3.1 |           0 |           0 |
| 2022/23 | C            |             64.8 |             64.8 |              4.3 |              4.3 |           0 |           0 |
| 2023/24 | A            |             79.9 |             79.9 |              2.3 |              2.3 |           0 |           0 |
| 2023/24 | B            |             75.4 |             75.4 |              2.8 |              2.8 |           0 |           0 |
| 2023/24 | C            |             64.7 |             64.7 |              4.4 |              4.4 |           0 |           0 |
| 2024/25 | A            |             80   |             80   |              2.4 |              2.4 |           0 |           0 |
| 2024/25 | B            |             72.9 |             72.9 |              3.6 |              3.6 |           0 |           0 |
| 2024/25 | C            |             60.9 |             60.9 |              6.3 |              6.3 |           0 |           0 |

## 2. Structural maintenance spend (£m): clean data vs NISRA Figure 11

| year    |   sm_capital |   sm_resource |   cap_nisra |   res_nisra |   diff_cap |   diff_res |
|:--------|-------------:|--------------:|------------:|------------:|-----------:|-----------:|
| 2019/20 |       92.237 |        14.057 |      92.237 |      14.057 |          0 |          0 |
| 2020/21 |       82.153 |        18.253 |      82.153 |      18.253 |          0 |          0 |
| 2021/22 |       88.673 |        16.06  |      88.673 |      16.06  |          0 |          0 |
| 2022/23 |      110.993 |        16.244 |     110.993 |      16.244 |          0 |          0 |
| 2023/24 |       97.648 |        22.75  |      97.648 |      22.75  |          0 |          0 |
| 2024/25 |      107.356 |        28.415 |     107.356 |      28.415 |          0 |          0 |

## 3. Motorway condition

NISRA publishes motorway condition only as % of length with more than 5 years residual life (Deflectograph), not Good/Average/Poor. A motorway Good/Average/Poor series found in the earlier compiled workbook has no official source and does not match this measure, so it is NOT used. Motorways are excluded from the condition model; the official residual-life series is reported as context.

| Year | NISRA motorway residual life > 5 yrs |
|---|---|
| 2019/20 | 89.60% |
| 2020/21 | 89.70% |
| 2021/22 | 91.40% |
| 2022/23 | 90.60% |
| 2023/24 | 89.30% |
| 2024/25 | 88.50% |

## 4. Opening SM capital budgets (DfI Roads annual reports to councils)

These replace opening budgets in the earlier compiled workbook, which differed in 2022/23 (75 vs ~80) and 2024/25 (81 vs 89).

| year    |   opening_sm_capital |   sm_capital |   opening_pct_of_capital_outturn | opening_source                                                                                                   |
|:--------|---------------------:|-------------:|---------------------------------:|:-----------------------------------------------------------------------------------------------------------------|
| 2019/20 |                   75 |       92.237 |                             81.3 | DfI Roads reports to councils 2019/20 (e.g. Ards and North Down, p.6): allocate GBP75m to Structural Maintenance |
| 2020/21 |                   75 |       82.153 |                             91.3 | DfI Roads reports to councils 2021: a typical opening allocation of around GBP75m                                |
| 2021/22 |                   80 |       88.673 |                             90.2 | DfI Roads reports to councils 2022: opening allocation similar to last year at around GBP80m                     |
| 2022/23 |                   80 |      110.993 |                             72.1 | DfI Roads reports to councils 2022: opening Capital funding allocation around GBP80m                             |
| 2023/24 |                   85 |       97.648 |                             87   | DfI Roads reports to councils 2023: opening Capital budget in 2023/24 is GBP85m                                  |
| 2024/25 |                   89 |      107.356 |                             82.9 | DfI Roads reports to councils 2024: opening Capital budget in 2024/25 is GBP89m                                  |

## 5. Condition by council area 2024/25 (Poor %)

| lgd                                  |   A |   B |   C |
|:-------------------------------------|----:|----:|----:|
| Antrim and Newtownabbey              | 1.7 | 3   | 2.9 |
| Ards and North Down                  | 3.6 | 4.2 | 2.1 |
| Armagh City, Banbridge and Craigavon | 2.3 | 2.2 | 5.1 |
| Belfast                              | 2.9 | 2.2 | 2   |
| Causeway Coast and Glens             | 1.2 | 2.5 | 3.4 |
| Derry City and Strabane              | 1.8 | 4.4 | 8.8 |
| Fermanagh and Omagh                  | 1.9 | 4.4 | 8.8 |
| Lisburn and Castlereagh              | 3   | 3.1 | 3.6 |
| Mid Ulster                           | 1.4 | 4.1 | 5.6 |
| Mid and East Antrim                  | 2   | 2.1 | 3.5 |
| Newry, Mourne and Down               | 3.9 | 5.7 | 9.8 |
