# Revision: sampling uncertainty of the geometry factor and the screened high case

Bootstrap: 5000 resamples of the 70 overlay samples within road type; median factor by type.
Pooled median factor 1.14, bootstrap 90% interval 1.127 to 1.176.
Bootstrap 90% interval of the median by type: dual 1.077-1.133; motorway 1.085-3.691; roundabout_slip 1.060-1.367; single 1.139-1.204.
Screened mean (without S03, S15, S38, S85): dual 1.139, motorway 1.118, roundabout_slip 1.227, single 1.180.
Reproducibility of the forced-parameter simple run: max abs difference 0.00e+00.

Factor sets used in the section-model runs (K = 1):

|               |   dual |   motorway |   roundabout_slip |   single |   S2 gap % |
|:--------------|-------:|-----------:|------------------:|---------:|-----------:|
| boot_p05      |  1.127 |      1.25  |             1.227 |    1.134 |      4.25  |
| boot_p95      |  1.094 |      1.085 |             1.253 |    1.213 |      5.883 |
| screened_mean |  1.139 |      1.118 |             1.227 |    1.18  |    nan     |

Results by scenario (costing gap %, extra Poor km on A, B, C roads in 2039/40, 90% CI of the paired mean):

| scenario             |   gap_pct_central |   gap_pct_boot_p05 |   gap_pct_boot_p95 |   gap_pct_screened_mean |   extra_poor_km_central |   ci90_central_lo |   ci90_central_hi |   extra_poor_km_boot_p05 |   ci90_boot_p05_lo |   ci90_boot_p05_hi |   extra_poor_km_boot_p95 |   ci90_boot_p95_lo |   ci90_boot_p95_hi |   extra_poor_km_screened_mean |   ci90_screened_mean_lo |   ci90_screened_mean_hi |   combined_lo |   combined_hi |
|:---------------------|------------------:|-------------------:|-------------------:|------------------------:|------------------------:|------------------:|------------------:|-------------------------:|-------------------:|-------------------:|-------------------------:|-------------------:|-------------------:|------------------------------:|------------------------:|------------------------:|--------------:|--------------:|
| S1b Stable 190       |               3.8 |                3   |                4.1 |                     3.8 |                     2.6 |              -0.6 |               5.8 |                      1.8 |               -0.8 |                4.4 |                      3   |               -0.7 |                6.6 |                           2.6 |                    -0.6 |                     5.9 |          -0.8 |           6.6 |
| S1 Stable 143        |               4.2 |                3.3 |                4.6 |                     4.2 |                    24   |              14.9 |              33   |                     17.4 |               10.6 |               24.1 |                     27   |               17.2 |               36.9 |                          23.5 |                    14.7 |                    32.4 |          10.6 |          36.9 |
| S2 Historical 115.8  |               5.4 |                4.3 |                5.9 |                     5.4 |                    48.8 |              41   |              56.6 |                     39.6 |               32.9 |               46.2 |                     55   |               46.2 |               63.9 |                          47.9 |                    40.2 |                    55.6 |          32.9 |          63.9 |
| S4 Needs-based 115.8 |               5.3 |                4.2 |                5.8 |                     5.3 |                    32.8 |              19.5 |              46   |                     26.9 |               16.1 |               37.7 |                     39.3 |               26.9 |               51.6 |                          31.8 |                    18.7 |                    44.9 |          16.1 |          51.6 |
| S5 Optimised 115.8   |               5.3 |                4.1 |                5.8 |                     5.3 |                    37.4 |              31.6 |              43.2 |                     28   |               23.6 |               32.4 |                     40.9 |               34.8 |               46.9 |                          36.7 |                    31   |                    42.4 |          23.6 |          46.9 |
| S3 Constrained 87.3  |               4.8 |                3.7 |                5.2 |                     4.7 |                    40.7 |              36.8 |              44.6 |                     30.9 |               27.5 |               34.4 |                     45.6 |               41   |               50.2 |                          39.8 |                    36   |                    43.6 |          27.5 |          50.2 |
