# Step 05: Civil 3D Sample Roads (Days 6 and 7)

**Goal:** Build 20 to 40 real sample roads in Civil 3D and measure the true asphalt quantities from their geometry.

**Why:** This shows how far the simple estimate is from real geometry. It is the main result of the paper.

## Tasks
- [x] Day 6: Pick 20 to 40 sample roads. Mix M, A, B and C roads, urban and rural, in areas where terrain data (LiDAR or DTM) exists.
- [x] Day 6: Set up a Civil 3D template: surface from the DTM, alignment from the road centreline, one assembly per section type, layer thicknesses per treatment.
- [x] Day 7: Dynamo graph written (`scripts/batch_regulating_check.dyn`). It still needs one run in Civil 3D by you.
- [x] Day 7: Quantities per section and treatment: `outputs/sample_quantities.csv` (same as `geometry_quantities.csv`).
- [x] Save the Dynamo graph in `scripts/` so the work can be repeated.

## Tools
- Civil 3D with Dynamo for Civil 3D

## Inputs
- Sample road list (from Step 03)
- Terrain data and road lines (from Step 01)
- Treatment depths (from Step 04)

## Outputs
- `outputs/sample_quantities.csv`
- `outputs/civil3d_files/` (.dwg files)
- `outputs/screenshots/` (for paper figures)

## Done when
- Every sample road has quantities, and the same roads exist in the simple method so we can compare them.

## Day 6 result (17 Nov 2026)
Scripts: `scripts/select_samples.py`, `scripts/centrelines.py`, `scripts/terrain.py`. Civil 3D guide: `CIVIL3D_STEPS.md`.

- **Software found:** Civil 3D 2026 with Dynamo, Subassembly Composer 2026, Revit 2025, Blender 5.3.
- **Samples:** 36 sections, 46.9 km, in three open LiDAR areas: Ballymena 2009, Lurgan 2012 and Lough Neagh South West 2017.

  | Stratum | Count |
  |---|---|
  | Motorway (M1, M2) | 4 |
  | A dual | 5 |
  | A roundabout or slip | 3 |
  | A single | 8 |
  | B | 8 |
  | C | 8 |

  Each sample carries both of its class treatments, resurfacing and preventive, with simple-method area, tonnes and cost.
- **Why not only plan-treated sections:** that rule left only 31 B and C candidates. The geometry comparison applies to any section.
- **Centrelines:** from OpenStreetMap (ODbL), matched by road number and name, and checked against each section's own defect points. The median length ratio is 1.00 and the median distance from point to line is 2.8 m.
- **Usable samples (`outputs/centreline_qa.csv`):** 25 full length, 9 partial (compared per metre), and 2 excluded (S19 and S23, centreline not reliable).
- **Terrain:** 1 m DTM clipped to a 40-60 m corridor. 9 tiles stored heights in millimetres and were converted. Grades are 0.8-5.2%, which is realistic.
- **Files per sample in `outputs/civil3d_inputs/Sxx/`:** LandXML (alignment and existing-ground profile), DEM (.asc and .tif), profile CSV and centreline GPKG.
- **Check figure:** `outputs/fig_sample_check.png`.

**Problems solved:**
1. The public OSM servers throttled per-sample requests, so there is now one request per area.
2. The OSM query dropped geometry, and the distance test rejected split road pieces. Both were fixed.
3. Some LiDAR tiles were in millimetres. They are detected and converted.
4. The no-data check counted cells outside the road. It now samples only inside the carriageway.

## Day 7 result (17 Nov 2026)
Scripts: `scripts/geometry.py`, `scripts/robustness.py`, `scripts/export_c3d.py`, `scripts/c3d_regulating_check.py` (inside `batch_regulating_check.dyn`).
Summaries: `outputs/geometry_summary.md`, `outputs/robustness_summary.md`.

**Method (final, after the audit on 17 Nov 2026).**
- Cross-sections every 1 m along each of 85 usable samples (70 overlay samples; 34 in the first audit round), with points every 0.5 m across the carriageway.
- The existing shape is fitted by robust least squares (2.5 sigma trimming) on the interior only; the outer 0.5 m each side (kerb, channel, verge cells) is excluded from the fit.
- Single carriageways are crowned, and the **crown position is estimated from the LiDAR** (grid -2 to +2 m around the OSM centreline), because OSM centrelines can sit off the true crown. Crown position and cross-falls are smoothed over 11 m. Other types are one plane.
- The design rule is a 2.5% cross-fall, corrected only outside a 2-3% band (upper bound: full correction to 2.5%). The design keeps the fitted crown and sits on or above the existing surface. One shared function (`geometry.design_surface`) is used for quantities, the Civil 3D export and the figures.
- Regulating course is the volume between the design and the existing surface. The LiDAR-noise floor, estimated on synthetic perfect roads, is subtracted.

**Existing roads measured from LiDAR.**
- Median cross-fall is 1.9-2.8% by stratum. On non-motorway roads 10% of cross-sections are below 0.4-0.7% (motorways: 2.3%).
- Residual roughness is 1.7-3.0 cm (median by stratum). The 3D area is only 0.1-0.8% above plan area, which is negligible.

**Main result after part B (19 Nov 2026): geometry tonnes / simple tonnes (median, mid width).**

Part B extended the overlay sample from 19 to 70 usable A and M sections: every eligible section inside the three
LiDAR areas (`scripts/extend_samples.py`, S37-S93; S01-S36 unchanged). Centreline quality is now a coded rule
(`scripts/qa_flags.py`); 8 of 93 sections are excluded. On curves the design keeps the superelevation required by
DMRB CD 109 Eq. 4.2 (S = V^2/2.828R, max 7% rural, 5% urban).

| Stratum | n | Treatment | Ratio (base: 2-3% band + curves) | Ratio (upper: full 2.5%) |
|---|---|---|---|---|
| Motorway | 7 | 100 mm overlay | 1.11 | 1.26 |
| A dual | 30 | 100 mm overlay | 1.11 | 1.20 |
| Roundabout / slip (A and M) | 7 | 100 mm overlay | 1.25 | 1.30 |
| A single | 26 | 100 mm overlay | 1.19 | 1.21 |
| **All overlays** | **70** | 100 mm overlay | **1.14 (IQR 1.09-1.23)** | 1.21 |
| B, C single | 15 | 40 mm inlay | 1.00 | 1.00 |

- **Overlays need about 14% more asphalt** than length x width x depth (93% of samples need more than 5% extra; tonnage-weighted 1.18 excluding 4 bridge/junction samples). Inlays and surface dressing are unchanged.
- **Integration fix (Day 8):** cross-sections now use symmetric offsets with both edges and trapezoid integration. The earlier point sum counted half a cell beyond each edge and overstated regulating by a few per cent (pooled factor 1.15 -> 1.14). Previous outputs are in `outputs/v4_before_trapezoid/`.
- The Day 6 subset (19 samples) gave 1.17-1.40 by stratum; the larger sample is lower and tighter, so the first estimate was slightly high.
- **Standards:** DMRB CD 109 Rev 1 cl. 4.1.1 (2.5% cross-fall from the centre or central reserve to the channels); MCHW Series 700 clause 702NI, Table 7/1NI (road surface and binder levels within +-6 mm of design; cumulative tolerances may not thin the surface course by more than 5 mm), which is why an overlay on an out-of-shape surface needs regulating. PDFs in `01_Data_Collection/inputs/official_docs/`.
- **Curves:** the superelevation allowance lowers the factor by 0.01-0.04 by stratum (pooled without allowance: 1.16).
- **Width:** low/high width gives 1.13-1.17.
- **Centreline position:** median regulating 15 mm; a 1.5 m shift gives 20-26 mm (factor about 1.20-1.26). This is the largest geometric uncertainty.
- **LiDAR age:** 23 overlay samples have DfI-listed resurfacing or surface dressing after their LiDAR survey (2022/23-2025/26, `outputs/lidar_age_check.md`). Their factor (1.16) does not differ from the rest (1.13; Mann-Whitney p = 0.83).
- **External check:** DfI council reports give only total km and cost, not scheme tonnage. Trunk resurfacing cost GBP241k-595k/km (about GBP24-81/m2) brackets the simple rate (GBP60/m2) and the geometry-adjusted rate (about GBP68/m2). Plausibility only; a scheme tonnage request is in the DfI email draft.
- S03, S15, S38, S85 (bridges, junctions, village street) are outliers; medians are used.
- **Median vs mean (checked 20 Nov 2026).**
  - Without the 4 outliers, the mean by road type is almost the same as the median: dual 1.14 vs 1.11, single 1.18 vs 1.19, roundabout/slip 1.23 vs 1.25 (pooled 1.16).
  - Only including the bridge/junction samples raises the mean: dual 1.20, single 1.26, roundabout/slip 1.23.
  - So the median is the central estimate, and the mean of all 70 samples is the upper estimate. It assumes complex sections occur on the network at the sample rate.
  - Step 08 runs both and reports the result as a range.

**Civil 3D check (final run 17 Nov 2026, run by Claude through desktop control).**
- Civil 3D 2026 (Education licence) ran `batch_regulating_check.dyn` through Dynamo (CPython3) in a new drawing, `outputs/civil3d_files/regulating_check_v3.dwg`. For all 19 overlay samples it built the EG surface (LiDAR DEM), the DESIGN surface and a TIN volume surface. `display_roads.dyn` then drew the 19 carriageway outlines and `alignments.dyn` created 19 stationed alignments with existing-ground profiles.
- **Agreement (same quantity, design minus raw LiDAR):** Civil 3D 5,705 m³ against Python 6,000 m³, total ratio 0.951, median per-sample ratio 0.944, r = 0.9999, mean absolute difference 3.2 mm of thickness. Against the Python regulating volume used for quantities: ratio 0.962, r = 0.9997. Civil 3D is about 5% lower, because of its TIN triangulation and the thinned boundary.
- **Files:** `outputs/civil3d_inputs/c3d_results.csv`, `outputs/civil3d_check_summary.md` (from `scripts/c3d_summary.py`). Earlier drawings are kept as `regulating_check_v1_before_edge_fix.dwg` and `regulating_check_final.dwg` (edge fix, fixed crown).
- **Screenshots (`outputs/screenshots/`, retaken from v3):** S13 full alignment, S13 close-up with the volume surface, S12 roundabout.
- **Not done:** surface styles are still the template default, because pythonnet could not read style names. Full corridors (assemblies and Compute Materials) were not built, since volumes come from TIN volume surfaces.

**Paper figures (`outputs/figures/`).**
- `fig_geometry_ratio.png`: ratio by stratum, base and upper rule.
- `fig_cross_section.png`: S16 (crowned, fitted crown shown) and S01 (M2, one-way), a typical clean cross-section with LiDAR points, fitted surface, regulating wedge and overlay.
- `fig_civil3d_vs_python.png`: Civil 3D against Python, 19 samples.
- `fig_robustness.png`: centreline position and strip width.
- `fig_render_3d.png`: Blender renders of S12, S01 and S13, LiDAR terrain with the carriageway coloured by regulating thickness (`scripts/render_prep.py`, `render_blender.py`, `render_compose.py`).

**Bugs fixed today.**
1. Bilinear sampling let the -1e6 no-data fill leak into cross-sections, giving roughness of up to 87 m.
2. Full 2.5% correction overstated regulating, so a tolerance band is now the base case.
3. Audit: kerb and verge cells at the carriageway edges were inflating the fit, so the outer 0.5 m is excluded and the fit is robust.
4. Audit: a crown fixed at the OSM centreline created spurious regulating on offset centrelines, so the crown position is now fitted.
