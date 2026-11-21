# Data sources (Step 01)

Downloaded 16 November 2026. All open datasets are under the UK Open Government Licence v3 unless noted.

| File in `inputs/` | What it is | Source URL | Licence |
|---|---|---|---|
| `dfi_network/HIGHWAY_NETWORK.CSV` | DfI road section register, 72,843 sections, class, section type, length (m). No geometry. | https://dfi.highway-iams.uk/OpenData/HIGHWAY_NETWORK.CSV (listed at https://admin.opendatani.gov.uk/dataset/highway-network) | OGL v3 |
| `dfi_defects/Surface_Defects_2019.csv` to `_2025.csv` | Surface defects instructed per financial year, with easting/northing (Irish Grid) and section name | https://dfi.highway-iams.uk/OpenData/Surface_Defects_YYYY.CSV (2019-2022), `.csv` (2023-2024), https://dfi.highway-iams.uk/opendata/Surface_Defects_2025.csv | OGL v3 |
| `dfi_defects/Surface_Defects_Current_Year.csv` | Defects 2026/27 to date | https://dfi.highway-iams.uk/opendata/Surface_Defects_Current_Year.csv | OGL v3 |
| `traffic_counts/traffic_20XX_summary.csv` | DfI traffic counter summaries 2019, 2022, 2023 (AADT, %HGV, coordinates) | https://admin.opendatani.gov.uk/dataset/northern-ireland-traffic-count-data | OGL v3 |
| `osni_roads/osni_50k_transport_lines.geojson` | OSNI 1:50,000 road lines with class (TEMA). No road number. | https://admin.opendatani.gov.uk/dataset/osni-open-data-50k-transport-transport-lines | Catalogue: OGL; description mentions "LPS Open Government Data License". Cite both. |
| `lidar_index/RiverBasin_LIDAR_Extents.zip` | Extents of open River Basin LiDAR DTM/DSM | https://opendatani.blob.core.windows.net/dfiriverslidar/RiverBasin_LIDAR_Extents.zip | OGL v3 |
| `lidar_index/LoughNeagh_Extent_Grid.zip` | Lough Neagh LiDAR 2017 coverage and tile grid | https://opendatani.blob.core.windows.net/dfiriverslidar/LoughNeaghLIDAR_Extent_Grid_Index.zip | OGL v3 |

LiDAR tiles themselves are listed by catchment on Open Data NI (River Basin LiDAR 2004 to 2014 packages, Lough Neagh 2017). They will be downloaded on Day 6, only for the sample roads.

## Values in `outputs/data_clean.xlsx` (rebuilt 19 Nov 2026 from official files only)

| Sheet | Source | Status |
|---|---|---|
| condition | NISRA PxStat SCANNERLGD, Northern Ireland rows, A, B, C | official |
| motorway_residual_life | NISRA 2024/25 report, Figure 5 | official (no motorway G/A/P exists) |
| network_length | NISRA PxStat RDLENGLGD | official |
| expenditure | NISRA 2024/25 report, Figures 10-11 (outturn); DfI Roads annual reports to councils (opening SM capital, quoted per year) | official |
| benchmarks | NIAO (2019) paras 2.23, 3.14, 3.16; DfI (July 2026) Road Maintenance Strategy p.9; DfI reports to councils 2023, 2025, 2026 | official; PDFs in `inputs/official_docs/` and `inputs/dfi_council_reports/` |
| traffic_aadt | DfI permanent counters 2019/2022/2023, own aggregation (site medians) | official data; B (7 sites) and C (1 site) are weak class estimates |
| treatments_m2 | DfI council reports (surface dressing, resurfacing); North East Lincolnshire Council (2026), RSTA, Coventry, Staffordshire | verify before the paper. Structural overlay interpolated. |
| asphalt_epd | MPA sector reference EPDs, briefing 24MPA12 (19 Aug 2024) | official |
| use_phase | NCHRP 720 (Zaabar and Chatti); Trupia et al. (2017) Int J LCA | peer reviewed |

Nothing is taken from the earlier dissertation. Its compiled values were checked: A, B, C condition and spend matched NISRA; the motorway G/A/P series and some opening budgets did not and were replaced or dropped.

## Known gaps

- No open carriageway width. Width will be assumed by DfI section type (Step 03).
- No open section-level SCANNER condition. Requested from DfI (draft email in `email_drafts.md`).
- OSNI lines have no road number, so they cannot be joined to DfI sections by key. The workaround is to locate each DfI section from the coordinates of its own defects (Step 03).
- DfI 2025/26 condition statistics are due 2 December 2026.

## Added during the audit (16 Nov 2026)

| File in `inputs/` | What it is | Source | Licence |
|---|---|---|---|
| `nisra/SCANNERLGD.json/.csv` | SCANNER Good/Average/Poor by council area, class (A, B, C) and year 2019/20-2024/25 | https://ws-data.nisra.gov.uk/public/api.restful/PxStat.Data.Cube_API.ReadDataset/SCANNERLGD/JSON-stat/2.0/en | OGL v3 |
| `nisra/RDLENGLGD`, `nisra/SDILGDCLASS` | Road length and defects by council area | NISRA PxStat API, same pattern | OGL v3 |
| `nisra/figure-*.csv` | Chart data from the NISRA 2024/25 Road Network and Condition report | https://datavis.nisra.gov.uk/infrastructure/northern-ireland-road-network-and-condition-statistics-2425.html | OGL v3 |
| `osni_boundaries/lgd_2012.geojson` | OSNI council (LGD 2012) boundaries | https://admin.opendatani.gov.uk/dataset/osni-open-data-largescale-boundaries-local-government-districts-2012 | OGL v3 |

The verification against these tables is in `verification.md`. A, B, C condition and SM spend match exactly. **The motorway Good/Average/Poor series is unverified:** NISRA publishes motorway condition only as residual life.

## Added on Day 5 (17 Nov 2026)

| File | What it is | Source | Licence |
|---|---|---|---|
| `inputs/dfi_council_reports/*.pdf` (plus `index.csv`) | DfI Roads annual reports to the 11 councils, 2019/20-2024/25 reports: completed resurfacing, surface dressing and micro surfacing (km, £, road lists) | Northern Ireland Official Publications Archive (NIOPA, DSpace REST API), items listed in `scripts/get_council_reports.py` | Crown copyright, OGL |
| `outputs/council_works_totals.csv`, `council_works_roads.csv` | Parsed totals and road lists. Only the standard (Northern Division, 2023+) layout parses so far: 3 council-years. | `scripts/parse_council_reports.py` | |

Used for: classified-road share of the budget (0.38), surface dressing unit cost (£3/m²), and checking resurfacing cost (£30/m²). The other layouts (Southern, Eastern, Western divisions and older years) are not parsed yet. This is an optional extension.

## Added on Day 6 (17 Nov 2026)

| Data | Source | Licence |
|---|---|---|
| LiDAR 1 m DTM: Ballymena 2009, Lurgan 2012, Lough Neagh South West 2017 (`05_Civil3D_Sample_Roads/inputs/lidar/`) | Open Data NI (DfI Rivers / OSNI river basin and Lough Neagh LiDAR) | OGL v3 |
| OpenStreetMap road centrelines (`05_Civil3D_Sample_Roads/inputs/osm/`) | Overpass API, downloaded 17 Nov 2026 | ODbL; attribute "(c) OpenStreetMap contributors" |
