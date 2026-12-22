# Step 07: carbon of the maintenance scenarios (Day 9)

Embodied A1-A3 per planned treatment (Step 04 plan, representative realisation), simple vs LiDAR-geometry quantities.

| scenario             |   treatments |   asphalt_t_simple |   asphalt_t_geometry |   tco2e_simple_mid |   tco2e_geometry_mid |   tco2e_geometry_lo |   tco2e_geometry_hi |   geometry_uplift_pct |   share_overlay_pct |   tco2e_per_yr_geometry |   kgco2e_per_m2_treated |
|:---------------------|-------------:|-------------------:|---------------------:|-------------------:|---------------------:|--------------------:|--------------------:|----------------------:|--------------------:|------------------------:|------------------------:|
| S1 Stable 143        |         5049 |        1.49483e+06 |          1.56723e+06 |           124320   |             128099   |            114181   |            141130   |                   3   |                24.6 |                  8539.9 |                     2.8 |
| S1b Stable 190       |         5411 |        1.42189e+06 |          1.48656e+06 |           123136   |             126512   |            112696   |            140025   |                   2.7 |                21.8 |                  8434.1 |                     2.5 |
| S2 Historical 115.8  |         3412 |        1.6076e+06  |          1.69628e+06 |           115808   |             120437   |            107517   |            130175   |                   4   |                32.5 |                  8029.1 |                     4.4 |
| S5 Optimised 115.8   |         3504 |        1.57513e+06 |          1.66087e+06 |           114836   |             119311   |            106480   |            129097   |                   3.9 |                30.9 |                  7954.1 |                     4.2 |
| S4 Needs-based 115.8 |         3292 |        1.59664e+06 |          1.68299e+06 |           114673   |             119181   |            106355   |            128674   |                   3.9 |                31.3 |                  7945.4 |                     4.4 |
| S3 Constrained 87.3  |         2810 |        1.20592e+06 |          1.26486e+06 |            87752.9 |              90829.6 |             80941.1 |             98150.7 |                   3.5 |                27.6 |                  6055.3 |                     4.2 |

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
| Geometry factor dual (IQR)                      | 1.103441486522322   | -              | Step 05, IQR 1.06-1.16                                                                            |
| Geometry factor motorway (IQR)                  | 1.106926915777926   | -              | Step 05, IQR 1.09-2.49                                                                            |
| Geometry factor roundabout_slip (IQR)           | 1.2116824872984302  | -              | Step 05, IQR 1.13-1.30                                                                            |
| Geometry factor single (IQR)                    | 1.1474859323711517  | -              | Step 05, IQR 1.11-1.19                                                                            |
| Car emission factor                             | 0.17                | kgCO2e/veh-km  | DESNZ 2025 GHG conversion factors, average car, tank-to-wheel (diesel 0.173, fleet average 0.177) |
| HGV emission factor                             | 0.89                | kgCO2e/veh-km  | DESNZ 2025, HGV all diesel, average laden, tank-to-wheel (0.891)                                  |
| Fuel sensitivity car / HGV                      | 2 (2-3) / 1.5 (1-2) | % per m/km IRI | NCHRP 720 (Zaabar and Chatti); Chatti and Zaabar 2014                                             |
| Roughness gap Poor vs Good                      | 3 (2-4)             | m/km IRI       | assumption: SCANNER condition is not reported as IRI                                              |