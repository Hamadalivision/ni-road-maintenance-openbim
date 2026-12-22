# Step 06: IFC BIM Model (Day 8, done 19 Nov 2026)

**Goal:** an IFC 4.3 model in which every road section is an object holding its condition, treatment plan, quantities and (Day 9) carbon, generated entirely in code.

## Scripts (`scripts/`)
| Script | What it does |
|---|---|
| `ifc_common.py` | Shared set-up: IFC4X3_ADD2, SI units in metres, georeferencing to EPSG:29902 (IfcMapConversion, local origin E 300000, N 370000) |
| `make_ifc_network.py` | Network model: 783 IfcRoad, 6,828 IfcRoadPart, 6,828 IfcPavement, 6 IfcWorkSchedule, 23,478 IfcTask |
| `make_ifc_samples.py` | Sample model: 85 IfcAlignment, 85 IfcRoadPart, 70 overlay IfcPavement with 210 IfcCourse; 3D solids for S12, S01, S13 |
| `validate_ifc.py` | Schema and EXPRESS rules; IDS 1.0 file and audit (IfcTester); quantity round trip; geometry volume check |
| `fig_ifc_structure.py`, `ifc_render.py`, `ifc_render_blender.py` | Paper figures |

Run with `uv run --with ifcopenshell ...` (IfcOpenShell 0.9.0). Network build about 2 minutes.

## Outputs (`outputs/`)
- `NI_road_network.ifc` (64 MB): each section is an IfcRoadPart (ROADSEGMENT or ROUNDABOUT) under its road. Its IfcPavement carries Pset_PavementCommon, Qto_PavementBaseQuantities, Pset_Condition (2024/25 state), NIRM_ConditionModel (P Good/Average/Poor) and NIRM_GeometryFactor (Day 7 overlay factor for its stratum). Each budget scenario is an IfcWorkSchedule. Each planned treatment is an IfcTask (MAINTENANCE or RENOVATION) with IfcTaskTime for its financial year, assigned to the pavement, with NIRM_TreatmentQuantities (area, depth, mass simple and geometry-adjusted, cost).
- `NI_sample_roads.ifc` (12 MB): IFC 4.3 alignments, built by the PI method with a vertical layout from LiDAR (75) or as polylines where the PI layout is not continuous (10). Overlays are split into regulating, binder (60 mm) and surface (40 mm) IfcCourse elements with Qto_CourseBaseQuantities.
- `property_sets_spec.ids` (network file, 4 specifications) and `sample_roads_spec.ids` (sample file, 3 specifications): the information requirements (IDS 1.0), written by `scripts/ids_spec.py`.
- `validation.md`, `roundtrip_network.csv`, `roundtrip_geometry.csv`.
- `fig_ifc_structure.png`, `fig_ifc_courses.png`.

## Results
- **Schema and EXPRESS rules:** 0 issues in both files.
- **IDS:** 7 specifications (4 network, 3 sample) with value ranges; `scripts/fault_tests.py` corrupts a small model in eight ways and all eight are caught; all applicable objects pass (6,828 sections, 6,828 pavements, 23,478 tasks, 85 sample sections, 210 courses). Task count after the 20 Nov review fix in Step 04.
- **Round trip:** task counts, asphalt tonnes, area and cost summed from the IFC equal the Step 04 treatment plan exactly in all six scenarios. Course weights equal Step 05 geometry tonnes (143,068 t).
- **Geometry factor carried into the plan:** overlay mass rises across the network plans by the road-type factors (no planing 1.10-1.21; recorded practice 1.02-1.05). Overlays are part of the treated area, while inlays and surface dressing have factor 1.00.
- **3D solids:** binder and surface volumes from the IFC geometry kernel match the quantities within 0.3%. Regulating solids are 4-36% larger (the mesh is gross and covers the longest valid run, the quantity is net of LiDAR noise).

## Notes
- Custom property sets use the prefix NIRM_. Standard sets are used where IFC 4.3 has one.
- Bugs found and fixed while building: the default units were millimetres; shared placement objects; discontinuous alignment layouts (now checked in a scratch model first).
- **Opened in a BIM tool:** both files load unchanged in Blender 5.3 with Bonsai 0.9.0 (`scripts/open_in_bonsai.py`). Paper screenshots are captured by Blender itself at full window resolution with UI scale 1.35 (`scripts/bonsai_shot.py`): `sample_overview.png`, `sample_course_qto.png`, `net_pavement_psets_1/2.png`, `net_schedule_S2.png` in `outputs/screenshots/`; figure `fig_ifc_bonsai.png` (`scripts/fig_bonsai.py`). The earlier low-resolution .jpg captures are superseded. Bonsai shows the spatial tree, IfcCourse quantities, the IfcPavement property sets and the 6 work schedules with their tasks.
- **Carbon (Day 9):** `add_carbon_ifc.py` adds NIRM_CarbonA1A3 to IfcTask and IfcCourse, and NIRM_ScheduleCarbon to IfcWorkSchedule. Run order: make_ifc_network, make_ifc_samples, 07 carbon.py, add_carbon_ifc, validate_ifc. The IDS now has 7 specifications, and all pass.
