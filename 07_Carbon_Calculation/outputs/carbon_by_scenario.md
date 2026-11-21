# Step 07: carbon of the maintenance scenarios (Day 9)

Embodied A1-A3 per planned treatment (Step 04 plan, representative realisation), simple vs LiDAR-geometry quantities.

| scenario             |   treatments |   asphalt_t_simple |   asphalt_t_geometry |   tco2e_simple_mid |   tco2e_geometry_mid |   tco2e_geometry_lo |   tco2e_geometry_hi |   geometry_uplift_pct |   share_overlay_pct |   tco2e_per_yr_geometry |   kgco2e_per_m2_treated |
|:---------------------|-------------:|-------------------:|---------------------:|-------------------:|---------------------:|--------------------:|--------------------:|----------------------:|--------------------:|------------------------:|------------------------:|
| S1 Stable 143        |         5049 |        1.49483e+06 |          1.58395e+06 |           124320   |             128972   |            114696   |            141766   |                   3.7 |                24.6 |                  8598.1 |                     2.8 |
| S1b Stable 190       |         5411 |        1.42189e+06 |          1.50187e+06 |           123136   |             127311   |            113163   |            140605   |                   3.4 |                21.8 |                  8487.4 |                     2.6 |
| S2 Historical 115.8  |         3412 |        1.6076e+06  |          1.71658e+06 |           115808   |             121497   |            108146   |            130950   |                   4.9 |                32.5 |                  8099.8 |                     4.4 |
| S5 Optimised 115.8   |         3504 |        1.57513e+06 |          1.68136e+06 |           114836   |             120381   |            107102   |            129872   |                   4.8 |                30.9 |                  8025.4 |                     4.2 |
| S4 Needs-based 115.8 |         3292 |        1.59664e+06 |          1.70347e+06 |           114673   |             120250   |            106978   |            129451   |                   4.9 |                31.3 |                  8016.7 |                     4.5 |
| S3 Constrained 87.3  |         2810 |        1.20592e+06 |          1.27921e+06 |            87752.9 |              91578.6 |             81374.1 |             98693.9 |                   4.4 |                27.6 |                  6105.2 |                     4.3 |

## Use-phase bound: extra vehicle CO2e from rougher roads, relative to S1b (GBP190m), 15 years (tCO2e)

| scenario             |   low |    mid |   high |
|:---------------------|------:|-------:|-------:|
| S1 Stable 143        | 22546 |  36146 |  70741 |
| S1b Stable 190       |     0 |      0 |      0 |
| S2 Historical 115.8  | 52278 |  83816 | 164033 |
| S3 Constrained 87.3  | 95028 | 152446 | 298290 |
| S4 Needs-based 115.8 | 52861 |  85508 | 166871 |
| S5 Optimised 115.8   | 59751 |  96771 | 188779 |

## Factors

| factor                                          | value               | unit           | source                                                                                            |
|:------------------------------------------------|:--------------------|:---------------|:--------------------------------------------------------------------------------------------------|
| Surface course, mid (HRA)                       | 68.7                | kgCO2e/t       | MPA sector reference EPDs, briefing 24MPA12 (2024)                                                |
| Surface course, low (SMA)                       | 60.3                | kgCO2e/t       | MPA 24MPA12                                                                                       |
| Surface course, high (thin surface course, PMB) | 73.0                | kgCO2e/t       | MPA 24MPA12                                                                                       |
| AC binder (also regulating course)              | 52.2                | kgCO2e/t       | MPA 24MPA12                                                                                       |
| Surface dressing, mid (low-high)                | 0.8                 | kgCO2e/m2      | NELC (2026); RSTA; range 0.715-1.0                                                                |
| Overlay 100 mm, mid                             | 13.818000000000001  | kgCO2e/m2      | derived: 40 mm surface + 60 mm binder, 2.35 t/m3                                                  |
| Geometry factor dual (IQR)                      | 1.113407946312617   | -              | Step 05, IQR 1.07-1.17                                                                            |
| Geometry factor motorway (IQR)                  | 1.1139234307403374  | -              | Step 05, IQR 1.09-2.47                                                                            |
| Geometry factor roundabout_slip (IQR)           | 1.2493899104712667  | -              | Step 05, IQR 1.14-1.31                                                                            |
| Geometry factor single (IQR)                    | 1.1860380558020147  | -              | Step 05, IQR 1.13-1.22                                                                            |
| Car emission factor                             | 0.17                | kgCO2e/veh-km  | DESNZ 2025 GHG conversion factors, average car, tank-to-wheel (diesel 0.173, fleet average 0.177) |
| HGV emission factor                             | 0.89                | kgCO2e/veh-km  | DESNZ 2025, HGV all diesel, average laden, tank-to-wheel (0.891)                                  |
| Fuel sensitivity car / HGV                      | 2 (2-3) / 1.5 (1-2) | % per m/km IRI | NCHRP 720 (Zaabar and Chatti); Chatti and Zaabar 2014                                             |
| Roughness gap Poor vs Good                      | 3 (2-4)             | m/km IRI       | assumption: SCANNER condition is not reported as IRI                                              |