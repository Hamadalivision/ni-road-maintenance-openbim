# Geometry-derived quantities vs simple method (Day 7)

Samples analysed: 85 (excluded, centreline not reliable: S19, S23, S62, S74, S76, S77, S88, S89).

Design rule: 2.5% cross-fall (DMRB CD 109 cl. 4.1.1); base corrects only outside 2-3%; on curves the band is widened to the superelevation required by CD 109 Eq. 4.2 (S = V^2/2.828R, max 7% rural, 5% urban).

## Existing road shape from LiDAR (mid width)

|                          |   real_crossfall_median_pct |   real_crossfall_p10_pct |   real_crossfall_p90_pct |   real_resid_rms_m |   real_grade_mean_pct |   real_stretch |
|:-------------------------|----------------------------:|-------------------------:|-------------------------:|-------------------:|----------------------:|---------------:|
| ('A', 'dual')            |                       2.322 |                    1.248 |                    3.245 |              0.028 |                 1.764 |          1.001 |
| ('A', 'roundabout_slip') |                       1.858 |                    0.491 |                    3.268 |              0.021 |                 4.716 |          1.008 |
| ('A', 'single')          |                       2.062 |                    0.564 |                    3.963 |              0.021 |                 1.555 |          1.001 |
| ('B', 'single')          |                       2.411 |                    0.746 |                    4.929 |              0.021 |                 1.688 |          1.001 |
| ('C', 'single')          |                       2.237 |                    0.386 |                    5.425 |              0.028 |                 2.116 |          1.001 |
| ('M', 'motorway')        |                       2.896 |                    2.35  |                    3.575 |              0.03  |                 2.64  |          1.001 |
| ('M', 'roundabout_slip') |                       2.191 |                    1.375 |                    3.832 |              0.017 |                 2.302 |          1.001 |

## Regulating course for overlays (A and M, mid width), m3 per metre of road

Base: correct cross-fall only outside 2.0-3.0%. Upper: correct everything to 2.5%. Net = minus LiDAR-noise floor.

| type_group      |   real_regulating_m3_per_m |   noise_regulating_m3_per_m |   net_regulating_m3_per_m |   net_regulating_full_m3_per_m |
|:----------------|---------------------------:|----------------------------:|--------------------------:|-------------------------------:|
| dual            |                      0.094 |                       0     |                     0.093 |                          0.152 |
| motorway        |                      0.127 |                       0     |                     0.127 |                          0.284 |
| roundabout_slip |                      0.123 |                       0     |                     0.123 |                          0.147 |
| single          |                      0.151 |                       0.007 |                     0.141 |                          0.162 |

## Ratio geometry / simple, tonnes (median by stratum, mid width)

|                          |   n |   ratio_area |   ratio_tonnes |   ratio_tonnes_full |   ratio_tonnes_nocurve |   superelevated_share |
|:-------------------------|----:|-------------:|---------------:|--------------------:|-----------------------:|----------------------:|
| ('A', 'dual')            |  30 |        1.001 |          1.131 |               1.21  |                  1.14  |                 0.394 |
| ('A', 'roundabout_slip') |   3 |        1.008 |          1.397 |               1.516 |                  1.403 |                 0.723 |
| ('A', 'single')          |  26 |        1.001 |          1.194 |               1.222 |                  1.2   |                 0.223 |
| ('B', 'single')          |   7 |        1.001 |          1.001 |               1.001 |                  1.001 |                 0.324 |
| ('C', 'single')          |   8 |        1.001 |          1.001 |               1.001 |                  1.001 |                 0.347 |
| ('M', 'motorway')        |   7 |        1.001 |          1.12  |               1.268 |                  1.159 |                 0.249 |
| ('M', 'roundabout_slip') |   4 |        1.001 |          1.159 |               1.197 |                  1.186 |                 0.448 |

## Overlay ratio by sample batch (base rule, mid width)

|                                     |   n |   median |   p25 |   p75 |
|:------------------------------------|----:|---------:|------:|------:|
| ('dual', 'A: Day 6')                |   5 |    1.177 | 1.138 | 1.28  |
| ('dual', 'B: extension')            |  25 |    1.11  | 1.06  | 1.188 |
| ('motorway', 'A: Day 6')            |   4 |    1.164 | 1.077 | 1.862 |
| ('motorway', 'B: extension')        |   3 |    1.12  | 1.111 | 2.462 |
| ('roundabout_slip', 'A: Day 6')     |   3 |    1.397 | 1.331 | 1.407 |
| ('roundabout_slip', 'B: extension') |   4 |    1.159 | 1.061 | 1.259 |
| ('single', 'A: Day 6')              |   7 |    1.221 | 1.156 | 1.387 |
| ('single', 'B: extension')          |  19 |    1.192 | 1.135 | 1.21  |

Complex-geometry samples (residual > 10 cm: bridges, junctions): S03, S09, S38, S85

## Width sensitivity: ratio of tonnes, overlay samples

| type_group      |    hi |    lo |   mid |
|:----------------|------:|------:|------:|
| dual            | 1.169 | 1.124 | 1.131 |
| motorway        | 1.13  | 1.125 | 1.12  |
| roundabout_slip | 1.305 | 1.207 | 1.265 |
| single          | 1.235 | 1.176 | 1.194 |