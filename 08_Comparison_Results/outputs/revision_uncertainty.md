# Revision: sampling uncertainty of the geometry factor and the screened high case

Bootstrap: 5000 resamples of the 70 overlay samples within road type; median factor by type.
Pooled median factor 1.14, bootstrap 90% interval 1.108 to 1.154.
Bootstrap 90% interval of the median by type: dual 1.071-1.132; motorway 1.081-3.741; roundabout_slip 1.053-1.364; single 1.124-1.167.
Screened mean (without S03, S15, S38, S85): dual 1.126, motorway 1.112, roundabout_slip 1.211, single 1.160.
Reproducibility of the forced-parameter simple run: max abs difference 0.00e+00.

Factor sets used in the section-model runs (K = 1):

|               |   dual |   motorway |   roundabout_slip |   single |   S2 gap % |
|:--------------|-------:|-----------:|------------------:|---------:|-----------:|
| boot_p05      |  1.099 |      1.107 |             1.241 |    1.124 |      3.359 |
| boot_p95      |  1.142 |      1.24  |             1.369 |    1.158 |      4.363 |
| screened_mean |  1.126 |      1.112 |             1.211 |    1.16  |    nan     |

Results by scenario (costing gap %, extra Poor km on A, B, C roads in 2039/40, 90% CI of the paired mean):

| scenario             |   gap_pct_central |   gap_pct_boot_p05 |   gap_pct_boot_p95 |   gap_pct_screened_mean |   extra_poor_km_central |   ci90_central_lo |   ci90_central_hi |   extra_poor_km_boot_p05 |   ci90_boot_p05_lo |   ci90_boot_p05_hi |   extra_poor_km_boot_p95 |   ci90_boot_p95_lo |   ci90_boot_p95_hi |   extra_poor_km_screened_mean |   ci90_screened_mean_lo |   ci90_screened_mean_hi |   combined_lo |   combined_hi |
|:---------------------|------------------:|-------------------:|-------------------:|------------------------:|------------------------:|------------------:|------------------:|-------------------------:|-------------------:|-------------------:|-------------------------:|-------------------:|-------------------:|------------------------------:|------------------------:|------------------------:|--------------:|--------------:|
| S1b Stable 190       |               3.1 |                2.7 |                3.5 |                     3.4 |                     1.9 |              -0.8 |               4.6 |                      1.5 |               -1   |                4.1 |                      2.3 |               -0.8 |                5.4 |                           2.3 |                    -0.8 |                     5.3 |          -1   |           5.4 |
| S1 Stable 143        |               3.5 |                3.1 |                4   |                     3.9 |                    19.4 |              11.7 |              27.1 |                     16.7 |               10.1 |               23.3 |                     21.4 |               13.2 |               29.7 |                          21   |                    12.9 |                    29.1 |          10.1 |          29.7 |
| S2 Historical 115.8  |               3.9 |                3.4 |                4.4 |                     4.3 |                    42.3 |              35.1 |              49.5 |                     36   |               29.9 |               42.2 |                     44.6 |               37.1 |               52   |                          44.2 |                    36.8 |                    51.5 |          29.9 |          52   |
| S4 Needs-based 115.8 |               3.8 |                3.3 |                4.3 |                     4.2 |                    24   |              11.5 |              36.5 |                     28.9 |               20.1 |               37.8 |                     32.7 |               20.7 |               44.7 |                          30.7 |                    19.3 |                    42.1 |          11.5 |          44.7 |
| S5 Optimised 115.8   |               3.4 |                2.9 |                3.8 |                     3.7 |                    30   |              25.2 |              34.8 |                     25.7 |               21.4 |               29.9 |                     32.8 |               27.6 |               38   |                          32.4 |                    27.1 |                    37.6 |          21.4 |          38   |
| S3 Constrained 87.3  |               4   |                3.4 |                4.5 |                     4.3 |                    32.2 |              28.5 |              35.9 |                     28.5 |               25.3 |               31.8 |                     35.6 |               31.7 |               39.5 |                          34.6 |                    30.7 |                    38.5 |          25.3 |          39.5 |
