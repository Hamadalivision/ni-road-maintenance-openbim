# Step 01: Data Collection (Day 1)

**Goal:** Get all the open data in one place and build one clean, trusted data file.

**Why:** One correct, officially sourced dataset before modelling.

## Tasks
- [x] Build `outputs/data_clean.xlsx` from official files only (NISRA, NIAO, DfI); rebuilt 19 Nov 2026.
- [x] Download the DfI Highway Network register (72,842 sections, road class, section type) from https://dfi.highway-iams.uk/OpenData/HIGHWAY_NETWORK.CSV into `inputs/`.
- [x] Download the DfI open defect (pothole) data CSVs into `inputs/`.
- [x] Download DfI traffic count data (Open Data NI) into `inputs/`.
- [x] Download OSNI 50K Transport road lines (geometry) into `inputs/`.
- [x] Check open LiDAR and DTM coverage (OSNI, River Basin 1 m DTM) and note which areas are covered.
- [x] Record the source, URL, licence and download date of every file in `outputs/data_sources.md`.

## Inputs
- NISRA PxStat tables and report chart data; NIAO 2019; DfI Road Maintenance Strategy 2026; DfI reports to councils
- Open data listed above

## Outputs
- `outputs/data_clean.xlsx`
- `outputs/data_sources.md`
- Raw downloads in `inputs/`

## Done when
- One clean file exists and every number in it has a source.
