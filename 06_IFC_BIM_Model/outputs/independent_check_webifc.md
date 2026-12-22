# Independent check of the IFC files with web-ifc 0.0.81

web-ifc (That Open Company) parses STEP files and builds geometry with its own C++ code, compiled to WebAssembly; it shares no code with IfcOpenShell, which wrote the files and ran the first validation.

## 1. NI_road_network.ifc

Schema read by web-ifc: IFC4X3_ADD2; opened in 1 s.

| Entity | Count |
|---|---|
| IfcRoad | 783 |
| IfcRoadPart | 6,828 |
| IfcPavement | 6,828 |
| IfcWorkSchedule | 6 |
| IfcTask | 23,478 |
| IfcTaskTime | 23,478 |
| IfcRelAssignsToProduct | 23,478 |

### Work schedules: totals summed by web-ifc against the treatment plan (Step 04 / IfcOpenShell round trip)

| Schedule | Tasks (web-ifc / plan) | On a pavement | Asphalt t, simple (web-ifc / plan) | Asphalt t, geometry (web-ifc / IfcOpenShell) | Cost £m (web-ifc / plan) | tCO2e geometry (web-ifc / Step 07) |
|---|---|---|---|---|---|---|
| S1 Stable 143 | 5049 / 5049 | 5049 | 1494833.77 / 1494833.77 | 1583954.48 / 1583954.48 | 544.30 / 544.30 | 128971.8 / 128971.8 |
| S1b Stable 190 | 5411 / 5411 | 5411 | 1421887.75 / 1421887.75 | 1501874.15 / 1501874.15 | 537.02 / 537.02 | 127311.2 / 127311.2 |
| S2 Historical 115.8 | 3412 / 3412 | 3412 | 1607599.29 / 1607599.29 | 1716582.51 / 1716582.51 | 516.08 / 516.08 | 121496.7 / 121496.7 |
| S3 Constrained 87.3 | 2810 / 2810 | 2810 | 1205924.46 / 1205924.46 | 1279213.75 / 1279213.75 | 392.26 / 392.26 | 91578.6 / 91578.6 |
| S4 Needs-based 115.8 | 3292 / 3292 | 3292 | 1596635.40 / 1596635.40 | 1703465.78 / 1703465.78 | 511.93 / 511.93 | 120250.0 / 120250.0 |
| S5 Optimised 115.8 | 3504 / 3504 | 3504 | 1575131.63 / 1575131.63 | 1681359.25 / 1681359.25 | 511.42 / 511.42 | 120381.0 / 120381.0 |

Largest difference: tasks 0, simple asphalt 0.004 t, geometry asphalt 0.005 t, cost £4988 (the plan figure is rounded to £0.01m), carbon 0.05 tCO2e (the Step 07 figure is rounded to 0.1 t).

### Geometry factors on the pavements (NIRM_GeometryFactor: OverlayTonnesFactor, no planing / OverlayTonnesFactor_RecordedPractice)

| Factors | Pavements |
|---|---|
| 1.1134 / 1.0258 | 439 |
| 1.1139 / 1.0257 | 100 |
| 1.1860 / 1.0409 | 5,780 |
| 1.2494 / 1.0573 | 509 |

## 2. NI_sample_roads.ifc

Schema read by web-ifc: IFC4X3_ADD2; opened in 0.1 s.

| Entity | Count |
|---|---|
| IfcAlignment | 85 |
| IfcRoadPart | 85 |
| IfcPavement | 85 |
| IfcCourse | 210 |
| IfcTriangulatedFaceSet | 9 |

Course weight summed from Qto_CourseBaseQuantities by web-ifc: 144,257 t (IfcOpenShell and Step 05: 144,257.0 t); course carbon 8,257.4 tCO2e.

### 3D course solids: volume from the web-ifc geometry engine against the IfcOpenShell geometry kernel

| Course | web-ifc m³ | IfcOpenShell m³ | Ratio |
|---|---|---|---|
| S01 regulating course | 278.98 | 278.98 | 1.0000 |
| S01 binder course AC 60 mm | 676.70 | 676.70 | 1.0000 |
| S01 surface course 40 mm | 451.13 | 451.13 | 1.0000 |
| S12 regulating course | 54.18 | 54.18 | 1.0000 |
| S12 binder course AC 60 mm | 126.46 | 126.46 | 1.0000 |
| S12 surface course 40 mm | 84.31 | 84.31 | 1.0000 |
| S13 regulating course | 766.09 | 766.09 | 1.0000 |
| S13 binder course AC 60 mm | 873.37 | 873.37 | 1.0000 |
| S13 surface course 40 mm | 582.25 | 582.25 | 1.0000 |

Largest volume difference between the two geometry engines: 0.00%. Course solids found: 9.
