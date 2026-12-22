# Representativeness of the overlay sample roads

## A-road samples vs the A-road network

| group                         |   sections |      km |   share dual (% km) |   share single (% km) |   share roundabout/slip (% km) |   median length (km) |   median AADT |   median defect score |   mean P(Poor) |
|:------------------------------|-----------:|--------:|--------------------:|----------------------:|-------------------------------:|---------------------:|--------------:|----------------------:|---------------:|
| A-road network (all sections) |       2188 | 2560.27 |               21.15 |                 76.38 |                           2.48 |                 0.69 |         14281 |                  4.25 |           0.04 |
| A-road overlay samples        |         59 |   50.13 |               40.12 |                 56.33 |                           3.55 |                 0.61 |         14281 |                  5.71 |           0.05 |

## Does the geometry factor depend on section attributes? (70 overlay samples)

| attribute      |   n |   Spearman rho with geometry factor |     p |
|:---------------|----:|------------------------------------:|------:|
| AADT           |  70 |                               0.103 | 0.396 |
| defect score   |  70 |                               0.037 | 0.763 |
| P(Poor)        |  63 |                               0.197 | 0.122 |
| section length |  70 |                               0.079 | 0.517 |

## Median factor reweighted to the network's defect-score terciles within each road type (A roads)

| road type       |   n |   median factor (sample) |   median factor (reweighted to network defect terciles) |
|:----------------|----:|-------------------------:|--------------------------------------------------------:|
| dual            |  30 |                    1.103 |                                                   1.15  |
| roundabout_slip |   3 |                    1.364 |                                                   1.364 |
| single          |  26 |                    1.147 |                                                   1.142 |