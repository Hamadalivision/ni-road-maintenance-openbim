# Geometry-derived quantities vs simple method (Day 7)

Samples analysed: 34 (excluded: S19, S23).

## Existing road shape from LiDAR (mid width)

|                          |   real_crossfall_median_pct |   real_crossfall_p10_pct |   real_crossfall_p90_pct |   real_resid_rms_m |   real_grade_mean_pct |   real_stretch |
|:-------------------------|----------------------------:|-------------------------:|-------------------------:|-------------------:|----------------------:|---------------:|
| ('A', 'dual')            |                       2.517 |                    0.716 |                    3.321 |              0.029 |                 2.622 |          1.001 |
| ('A', 'roundabout_slip') |                       1.858 |                    0.491 |                    3.268 |              0.021 |                 4.716 |          1.008 |
| ('A', 'single')          |                       1.863 |                    0.506 |                    4.259 |              0.017 |                 1.861 |          1.001 |
| ('B', 'single')          |                       2.411 |                    0.746 |                    4.929 |              0.021 |                 1.688 |          1.001 |
| ('C', 'single')          |                       2.237 |                    0.386 |                    5.425 |              0.028 |                 2.116 |          1.001 |
| ('M', 'motorway')        |                       2.753 |                    2.312 |                    3.46  |              0.03  |                 2.976 |          1.002 |

## Regulating course for overlays (A and M, mid width), m3 per metre of road

Base: correct cross-fall only outside 2.0-3.0%. Upper: correct everything to 2.5%. Net = minus LiDAR-noise floor.

| type_group      |   real_regulating_m3_per_m |   noise_regulating_m3_per_m |   net_regulating_m3_per_m |   net_regulating_full_m3_per_m |
|:----------------|---------------------------:|----------------------------:|--------------------------:|-------------------------------:|
| dual            |                      0.165 |                       0     |                     0.13  |                          0.206 |
| motorway        |                      0.175 |                       0     |                     0.175 |                          0.367 |
| roundabout_slip |                      0.237 |                       0     |                     0.237 |                          0.332 |
| single          |                      0.179 |                       0.003 |                     0.171 |                          0.216 |

## Ratio geometry / simple, tonnes (median by stratum, mid width)

|                          |   ratio_area |   ratio_tonnes |   ratio_tonnes_full |
|:-------------------------|-------------:|---------------:|--------------------:|
| ('A', 'dual')            |        1.001 |          1.179 |               1.283 |
| ('A', 'roundabout_slip') |        1.008 |          1.403 |               1.53  |
| ('A', 'single')          |        1.001 |          1.234 |               1.296 |
| ('B', 'single')          |        1.001 |          1.001 |               1.001 |
| ('C', 'single')          |        1.001 |          1.001 |               1.001 |
| ('M', 'motorway')        |        1.002 |          1.167 |               1.348 |

Complex-geometry samples (residual > 10 cm: bridges, junctions): S03, S09

## Width sensitivity: ratio of tonnes, overlay samples

| type_group      |    hi |    lo |   mid |
|:----------------|------:|------:|------:|
| dual            | 1.241 | 1.178 | 1.179 |
| motorway        | 1.31  | 1.122 | 1.167 |
| roundabout_slip | 1.466 | 1.338 | 1.403 |
| single          | 1.269 | 1.227 | 1.234 |