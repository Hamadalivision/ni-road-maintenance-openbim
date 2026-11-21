# Robustness of regulating to centreline position (overlay samples, A and M)

Regulating as average extra thickness (mm). Base = OSM centreline, mid width.

| case              |   regulating_mm |   crossfall_median_pct |   resid_rms_cm |
|:------------------|----------------:|-----------------------:|---------------:|
| base              |           23.82 |                   1.99 |           2.79 |
| central 60% strip |           11.29 |                   2.02 |           1.89 |
| shift +1.5 m      |           24.5  |                   2.05 |           3.55 |
| shift -1.5 m      |           26.8  |                   2.12 |           3.26 |

Median ratio to base, per sample:

| case              |   ratio_to_base |
|:------------------|----------------:|
| central 60% strip |            0.6  |
| shift +1.5 m      |            1.09 |
| shift -1.5 m      |            1.39 |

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
| S13         |   58.7 |                17   |           48.4 |          138.3 |
| S14         |   24.5 |                15.3 |           37.2 |           55.1 |
| S15         |  228.9 |               119.5 |          135.6 |          256.6 |
| S16         |    9.9 |                 8.6 |           13.5 |           17.8 |
| S17         |   13.8 |                 7.9 |           12.5 |           22.8 |
| S18         |   24.9 |                15.8 |           32   |           25.1 |
| S20         |   23.8 |                15.5 |           28   |           25.6 |