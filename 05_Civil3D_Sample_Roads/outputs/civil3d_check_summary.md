# Civil 3D check of regulating volumes (19 overlay samples)

Civil 3D 2026 built EG (1 m LiDAR DEM), DESIGN and TIN volume surfaces per sample via Dynamo (drawing `civil3d_files/regulating_check_v3.dwg`, 17 Nov 2026, after the edge-exclusion and fitted-crown fixes).
Like-for-like comparison: Civil 3D net volume (design minus raw LiDAR over the carriageway) vs Python design minus raw LiDAR (`py_net_design_minus_raw_m3`). Python regulating (design minus fitted existing surface) is shown too.

- Total, same quantity: Civil 3D 5,705 m3 vs Python 6,000 m3 (ratio 0.951).
- Median per-sample ratio: 0.944 (IQR 0.916-1.043).
- Correlation per sample: r = 0.9999. Mean absolute difference 3.2 mm of average thickness.
- Against the Python regulating volume used for quantities: total ratio 0.962, r = 0.9997.

Earlier runs are kept: `c3d_results_v1_before_edge_fix.csv` (ratio 0.948, r = 0.9998) and the edge-fix run (ratio 0.951, r = 0.9999, drawing `regulating_check_final.dwg`).

| sample_id   | class   | type_group      |   net_m3 |   py_net_design_minus_raw_m3 |   py_regulating_m3 |   ratio_same_quantity |   c3d_mm |   py_mm |
|:------------|:--------|:----------------|---------:|-----------------------------:|-------------------:|----------------------:|---------:|--------:|
| S01         | M       | motorway        |   302.76 |                       341.64 |             268.75 |                  0.89 |    26.82 |   30.26 |
| S02         | M       | motorway        |    52.83 |                        44.66 |              60.8  |                  1.18 |     4.69 |    3.97 |
| S03         | M       | motorway        |  2797.25 |                      2950.93 |            2830.71 |                  0.95 |   289.35 |  305.25 |
| S04         | M       | motorway        |   175.48 |                       192.55 |             168.86 |                  0.91 |     9.61 |   10.55 |
| S05         | A       | dual            |   107.56 |                        86.08 |             131.41 |                  1.25 |     5.65 |    4.52 |
| S06         | A       | dual            |    48.69 |                        46.04 |              66.88 |                  1.06 |    21.38 |   20.21 |
| S07         | A       | dual            |    34.88 |                        25.86 |              45.06 |                  1.35 |    13.85 |   10.27 |
| S08         | A       | dual            |    90.93 |                        88.4  |             114.89 |                  1.03 |    22.48 |   21.86 |
| S09         | A       | dual            |    62.14 |                        57.27 |              89.07 |                  1.09 |    15.79 |   14.56 |
| S10         | A       | roundabout_slip |   248.8  |                       271.31 |             257.99 |                  0.92 |    43.62 |   47.56 |
| S11         | A       | roundabout_slip |    64.85 |                        72.63 |              72.69 |                  0.89 |    35.21 |   39.43 |
| S12         | A       | roundabout_slip |    51.52 |                        55.25 |              56.13 |                  0.93 |    24.3  |   26.06 |
| S13         | A       | single          |   807.72 |                       855.38 |             855.08 |                  0.94 |    55.46 |   58.73 |
| S14         | A       | single          |   106    |                       105.24 |             109.21 |                  1.01 |    23.77 |   23.59 |
| S15         | A       | single          |   490.59 |                       518.53 |             518.11 |                  0.95 |   216.79 |  229.13 |
| S16         | A       | single          |   125.88 |                       139.96 |             134.53 |                  0.9  |     9.27 |   10.3  |
| S17         | A       | single          |    30.93 |                        33.09 |              33.98 |                  0.93 |    12.54 |   13.41 |
| S18         | A       | single          |    50.59 |                        55.32 |              54.11 |                  0.91 |    23.26 |   25.43 |
| S20         | A       | single          |    56.06 |                        59.94 |              59.84 |                  0.94 |    22.32 |   23.87 |