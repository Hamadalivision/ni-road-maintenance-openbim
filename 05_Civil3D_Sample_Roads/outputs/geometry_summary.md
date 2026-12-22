# Geometry-derived quantities vs simple method (Day 7)

Samples analysed: 85 (excluded, centreline not reliable: S19, S23, S62, S74, S76, S77, S88, S89).

Design rule: 2.5% cross-fall (DMRB CD 109 cl. 4.1.1); base corrects only outside 2-3%; on curves the band is widened to the superelevation required by CD 109 Eq. 4.2 (S = V^2/2.828R, max 7%, 5% at roundabouts and slips).

## Existing road shape from LiDAR (mid width)

|                          |   real_crossfall_median_pct |   real_crossfall_p10_pct |   real_crossfall_p90_pct |   real_resid_rms_m |   real_grade_mean_pct |   real_stretch |
|:-------------------------|----------------------------:|-------------------------:|-------------------------:|-------------------:|----------------------:|---------------:|
| ('A', 'dual')            |                       2.31  |                    1.079 |                    3.193 |              0.025 |                 1.771 |          1     |
| ('A', 'roundabout_slip') |                       1.858 |                    0.491 |                    3.268 |              0.021 |                 4.716 |          1.008 |
| ('A', 'single')          |                       2.067 |                    0.571 |                    3.849 |              0.02  |                 1.601 |          1.001 |
| ('B', 'single')          |                       2.411 |                    0.746 |                    4.929 |              0.021 |                 1.688 |          1.001 |
| ('C', 'single')          |                       2.237 |                    0.386 |                    5.425 |              0.028 |                 2.116 |          1.001 |
| ('M', 'motorway')        |                       2.897 |                    2.352 |                    3.563 |              0.031 |                 2.64  |          1.001 |
| ('M', 'roundabout_slip') |                       2.191 |                    1.375 |                    3.832 |              0.017 |                 2.302 |          1.001 |

## Regulating course for overlays (A and M, mid width), m3 per metre of road

Base: correct cross-fall only outside 2.0-3.0%. Upper: correct everything to 2.5%. Net = minus LiDAR-noise floor.

| type_group      |   real_regulating_m3_per_m |   noise_regulating_m3_per_m |   net_regulating_m3_per_m |   net_regulating_full_m3_per_m |
|:----------------|---------------------------:|----------------------------:|--------------------------:|-------------------------------:|
| dual            |                      0.085 |                       0.01  |                     0.074 |                          0.146 |
| motorway        |                      0.12  |                       0.007 |                     0.113 |                          0.286 |
| roundabout_slip |                      0.111 |                       0.007 |                     0.095 |                          0.116 |
| single          |                      0.166 |                       0.064 |                     0.107 |                          0.154 |

## Ratio geometry / simple, tonnes (median by stratum, mid width)

|                          |   n |   ratio_area |   ratio_tonnes |   ratio_tonnes_full |   ratio_tonnes_nocurve |   superelevated_share |
|:-------------------------|----:|-------------:|---------------:|--------------------:|-----------------------:|----------------------:|
| ('A', 'dual')            |  30 |        1     |          1.103 |               1.201 |                  1.11  |                 0.394 |
| ('A', 'roundabout_slip') |   3 |        1.008 |          1.364 |               1.482 |                  1.37  |                 0.723 |
| ('A', 'single')          |  26 |        1.001 |          1.147 |               1.212 |                  1.157 |                 0.223 |
| ('B', 'single')          |   7 |        1.001 |          1.001 |               1.001 |                  1.001 |                 0.324 |
| ('C', 'single')          |   8 |        1.001 |          1.001 |               1.001 |                  1.001 |                 0.347 |
| ('M', 'motorway')        |   7 |        1.001 |          1.107 |               1.27  |                  1.142 |                 0.249 |
| ('M', 'roundabout_slip') |   4 |        1.001 |          1.13  |               1.184 |                  1.139 |                 0.448 |

## Overlay ratio by sample batch (base rule, mid width)

|                                     |   n |   median |   p25 |   p75 |
|:------------------------------------|----:|---------:|------:|------:|
| ('dual', 'A: Day 6')                |   5 |    1.166 | 1.15  | 1.22  |
| ('dual', 'B: extension')            |  25 |    1.093 | 1.055 | 1.136 |
| ('motorway', 'A: Day 6')            |   4 |    1.16  | 1.07  | 1.872 |
| ('motorway', 'B: extension')        |   3 |    1.107 | 1.1   | 2.424 |
| ('roundabout_slip', 'A: Day 6')     |   3 |    1.364 | 1.302 | 1.367 |
| ('roundabout_slip', 'B: extension') |   4 |    1.13  | 1.049 | 1.208 |
| ('single', 'A: Day 6')              |   7 |    1.157 | 1.126 | 1.284 |
| ('single', 'B: extension')          |  19 |    1.142 | 1.097 | 1.188 |

Complex-geometry samples (residual > 10 cm: bridges, junctions): S03, S09, S38, S85

## Width sensitivity: ratio of tonnes, overlay samples

| type_group      |    hi |    lo |   mid |
|:----------------|------:|------:|------:|
| dual            | 1.139 | 1.103 | 1.103 |
| motorway        | 1.121 | 1.111 | 1.107 |
| roundabout_slip | 1.269 | 1.187 | 1.212 |
| single          | 1.17  | 1.133 | 1.147 |