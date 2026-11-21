# Robustness of regulating to centreline position (overlay samples, A and M)

Regulating as average extra thickness (mm). Base = OSM centreline, mid width.

| case              |   regulating_mm |   crossfall_median_pct |   resid_rms_cm |
|:------------------|----------------:|-----------------------:|---------------:|
| base              |           23.22 |                   1.95 |           2.79 |
| central 60% strip |           12.17 |                   2.18 |           1.89 |
| shift +1.5 m      |           25.77 |                   1.84 |           3.79 |
| shift -1.5 m      |           28.72 |                   2.18 |           3.26 |

Median ratio to base, per sample:

| case              |   ratio_to_base |
|:------------------|----------------:|
| central 60% strip |            0.65 |
| shift +1.5 m      |            1.03 |
| shift -1.5 m      |            1.35 |

| sample_id   |   base |   central 60% strip |   shift +1.5 m |   shift -1.5 m |
|:------------|-------:|--------------------:|---------------:|---------------:|
| S01         |   23.8 |                 5.2 |           59.6 |            9.2 |
| S02         |    5.4 |                 3.8 |            2.6 |            3.2 |
| S03         |  292.8 |               267.6 |          329.9 |          240.3 |
| S04         |    9.3 |                 3.9 |            7.6 |            3.5 |
| S05         |    6.9 |                 7.7 |            9   |           28   |
| S06         |   29.4 |                 8.2 |           36.1 |            6.7 |
| S07         |   17.9 |                13.3 |           18.9 |           40.9 |
| S08         |   28.4 |                13.5 |           21   |           57.6 |
| S09         |   22.6 |                 9.3 |           18.9 |           62   |
| S13         |   39.8 |                15.2 |           40.8 |          115.9 |
| S14         |   24.6 |                16.5 |           25.7 |           32.3 |
| S15         |  206.5 |               105.5 |           70.6 |          252.1 |
| S16         |   14.4 |                11.1 |           28.5 |           27.1 |
| S17         |   13.2 |                 8.3 |            9.6 |           26   |
| S18         |   21.2 |                15.1 |           36   |           29.4 |
| S20         |   26.4 |                17.5 |           25.8 |           26.8 |