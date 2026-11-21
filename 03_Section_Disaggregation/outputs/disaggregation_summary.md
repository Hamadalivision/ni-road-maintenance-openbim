# Step 03: section disaggregation (baseline 2024/25)

Dropped 1 section(s) with no length in the DfI register: COPIED 19008942

Sections: 6,828  km: 10,483  paved area (mid): 66.1 million m2

## Defect signal stability (sections >= 0.2 km)

Rank correlation of each section's defect rate in 2019/20-2021/22 against 2022/23-2024/25, and of the 2019/20-2024/25 score against the held-out 2025/26 rate. High values mean defects mark persistent weak sections, not random events.

| road_class   |   sections |   spearman_2019_21_vs_2022_24 |   spearman_brown_reliability |   score_vs_held_out_2025_26 |
|:-------------|-----------:|------------------------------:|-----------------------------:|----------------------------:|
| M            |        190 |                         0.785 |                        0.88  |                       0.739 |
| A            |       1725 |                         0.824 |                        0.903 |                       0.724 |
| B            |       1662 |                         0.636 |                        0.777 |                       0.559 |
| C            |       2386 |                         0.666 |                        0.799 |                       0.516 |

## Location coverage (% of class km)

| CLASS   |   none |   own defects |   road median |
|:--------|-------:|--------------:|--------------:|
| A       |    0.1 |          89.7 |          10.3 |
| B       |    0   |          99.3 |           0.7 |
| C       |    0   |          99.2 |           0.8 |
| M       |   11   |          16.5 |          72.5 |

## Share of class km whose location falls inside open LiDAR (%)

| CLASS   |   pct |
|:--------|------:|
| A       |  39   |
| B       |  23.4 |
| C       |  15.6 |
| M       |  13.7 |

## Council area (LGD) assignment

Sections placed by their own location: 91.1%. Others use their DfI section office. Where both exist they agree for 99.0% of sections (DfI notes office and LGD boundaries differ slightly).
Sections with no LGD: 0

## Totals: official vs assigned

National totals by class. LGD targets are matched cell by cell, so national shares can differ slightly from the official national figure (NISRA LGD and national figures use different weighting).

| road_class   | state   |   official_national_pct |   assigned_pct |
|:-------------|:--------|------------------------:|---------------:|
| A            | Good    |                   79.92 |          80.07 |
| A            | Average |                   17.68 |          17.61 |
| A            | Poor    |                    2.4  |           2.32 |
| B            | Good    |                   72.83 |          73.14 |
| B            | Average |                   23.58 |          23.33 |
| B            | Poor    |                    3.6  |           3.52 |
| C            | Good    |                   60.9  |          61.09 |
| C            | Average |                   32.8  |          32.66 |
| C            | Poor    |                    6.3  |           6.25 |

LGD x class cells: 33. Mean |Poor error| per cell: 0.03 pp, max 0.38 pp (section granularity).

## Does defect density predict official condition between council areas?

Rank correlation across the 11 LGDs of defects per km-year against official Poor %: A 0.41, B -0.07, C -0.13.
Low or negative values mean defect counts reflect local inspection and reporting as much as condition (NISRA notes staff vacancies differ by office). Defects are therefore used only to rank sections within a council area and class, never between areas.

## How sure is each section's condition? (km by probability of Poor)

rho is the assumed correlation between defect score and true condition within an LGD and class. Base case 0.5. Section-level SCANNER data from DfI would replace this assumption.

|   rho | road_class   |   km_with_p_poor_over_0.8 |   km_with_p_poor_0.2_to_0.8 |   poor_km_expected |
|------:|:-------------|--------------------------:|----------------------------:|-------------------:|
|   0.5 | A            |                       0   |                        20.2 |               59.8 |
|   0.5 | B            |                       0   |                        49.8 |              103   |
|   0.5 | C            |                       0   |                       318   |              294.6 |
|   0.3 | A            |                       0   |                         1.2 |               59.7 |
|   0.3 | B            |                       0   |                         5.6 |              103.6 |
|   0.3 | C            |                       0   |                       156.9 |              294.6 |
|   0.8 | A            |                       0.6 |                        86.7 |               59.6 |
|   0.8 | B            |                       2.9 |                       148   |              103   |
|   0.8 | C            |                      11.8 |                       496.1 |              294.7 |
|   1   | A            |                      62.3 |                         0   |               62.3 |
|   1   | B            |                     102.2 |                         0   |              102.2 |
|   1   | C            |                     295.2 |                         0   |              295.2 |
