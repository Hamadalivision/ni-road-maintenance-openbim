# Step 03: Section Disaggregation (Day 4)

**Goal:** Give every one of the 72,842 DfI road sections a condition (Good, Average or Poor), so the totals still match the official class figures.

**Why:** This is the bridge from the whole network to real road sections. It is the core new method of the paper.

## Tasks
- [x] Load the DfI Highway Network register.
- [x] Give each section an assumed width from its section type (for example SINGLE 1-LANE, DUAL 2-LANE). Keep a low, mid and high width.
- [x] Use defect density to score how likely each section is to be Poor (traffic is used later for risk and fuel carbon).
- [x] Assign conditions so the km in each state per class matches the official SCANNER figures.
- [x] Repeat many times with random draws to show the uncertainty.
- [x] Locate DfI sections from the coordinates of their own defects (replaces the OSNI join, which has no shared key). OSNI lines will be used for sample-road geometry on Day 6.

## Inputs
- `../01_Data_Collection/inputs/HIGHWAY_NETWORK.CSV`
- Defect and traffic data
- `../02_Markov_Model/outputs/scenario_results.csv`

## Outputs
- `outputs/sections_with_condition.csv`
- `outputs/width_assumptions.csv`

## Done when
- Class totals match the official figures within rounding, and each section has a condition and a width.

## Day 4 result (corrected 17 Nov 2026, see ../00_AUDIT_Days1-4.md)
Scripts: `scripts/section_model.py`, `scripts/disaggregate.py`. Summary: `outputs/disaggregation_summary.md`.

- 6,828 classified sections, 10,483 km, 66.1 million m² paved at mid width. One section with no length was dropped.
- **Width:** by section type, or by class for generic single carriageway (A 7.3, B 6.5, C 5.5 m mid), with low and high values.
- **Defect score:** empirical-Bayes rate from 2019/20 to 2024/25 only. Reliability 0.78 to 0.90. It predicts held-out 2025/26 defects (rank correlation 0.52 to 0.74).
- **Council area:** 91% of sections placed by their own location, the rest by DfI section office (99% agreement).
- **Condition:** assigned within 34 council-by-class cells to match NISRA SCANNERLGD 2024/25 (mean error 0.03 points). Defects rank sections only inside a cell, because between areas they reflect reporting practice, not condition. Motorway uses the national (unverified) shares.
- **Uncertainty:** rho = 0.5 base, tested at 0.3, 0.8 and 1.0.
- **LiDAR:** counted only for own-location sections: M 14%, A 39%, B 23%, C 16% of km.

Outputs for Step 04: `outputs/sections_with_condition.csv`, `outputs/state_realisations_baseline.npy`.
