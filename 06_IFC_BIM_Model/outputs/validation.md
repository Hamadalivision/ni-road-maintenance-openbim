# IFC 4.3 validation (Day 8)

## 1. Schema and EXPRESS rules (IfcOpenShell validate)

| File | Schema | Entities | Issues |
|---|---|---|---|
| NI_road_network.ifc | IFC4X3_ADD2 | 1071898 | 0 |
| NI_sample_roads.ifc | IFC4X3_ADD2 | 39462 | 0 |

## 2. Information requirements (IDS 1.0, IfcTester)

`property_sets_spec.ids` defines what every object must carry. Result per specification:

| File | Specification | Applicable | Passed | Failed |
|---|---|---|---|---|
| NI_road_network.ifc | Road section inventory | 6828 | 6828 | 0 |
| NI_road_network.ifc | Pavement condition, size and geometry factor | 6828 | 6828 | 0 |
| NI_road_network.ifc | Maintenance task quantities | 23478 | 23478 | 0 |
| NI_road_network.ifc | Maintenance task carbon | 23478 | 23478 | 0 |
| NI_sample_roads.ifc | Sample road inventory | 85 | 85 | 0 |
| NI_sample_roads.ifc | Overlay course quantities | 210 | 210 | 0 |
| NI_sample_roads.ifc | Course carbon | 210 | 210 | 0 |

`property_sets_spec.ids` covers the network model and `sample_roads_spec.ids` the sample model. Each specification requires
at least one matching object, and values are checked against ranges and lists, not only for presence.

Position check: 6796 pavements compared with the section register, largest distance 0.0000 m. Currency: GBP.

## 3. Round trip: quantities read back from the IFC

### Network model: maintenance tasks per scenario (2025/26-2039/40, representative realisation)

| scenario             |   tasks_ifc |   tasks_plan |   tonnes_ifc |   tonnes_plan |   area_ifc_m2 |   area_plan_m2 |   cost_ifc_gbp_m |   cost_plan_gbp_m |   tonnes_geometry_ifc |   tco2e_practice_ifc |   tonnes_practice_ifc |   geometry_uplift_pct |   tco2e_geometry_ifc |   tco2e_geometry_step07 |
|:---------------------|------------:|-------------:|-------------:|--------------:|--------------:|---------------:|-----------------:|------------------:|----------------------:|---------------------:|----------------------:|----------------------:|---------------------:|------------------------:|
| S1 Stable 143        |        5049 |         5049 |  1.49483e+06 |   1.49483e+06 |   4.60445e+07 |    4.60445e+07 |            544.3 |             544.3 |           1.56723e+06 |             125184   |           1.51139e+06 |                   4.8 |             128099   |                128099   |
| S1b Stable 190       |        5411 |         5411 |  1.42189e+06 |   1.42189e+06 |   4.96831e+07 |    4.96831e+07 |            537   |             537   |           1.48656e+06 |             123908   |           1.43668e+06 |                   4.5 |             126512   |                126512   |
| S2 Historical 115.8  |        3412 |         3412 |  1.6076e+06  |   1.6076e+06  |   2.76461e+07 |    2.76461e+07 |            516.1 |             516.1 |           1.69628e+06 |             116866   |           1.62787e+06 |                   5.5 |             120437   |                120437   |
| S3 Constrained 87.3  |        2810 |         2810 |  1.20592e+06 |   1.20592e+06 |   2.14307e+07 |    2.14307e+07 |            392.3 |             392.3 |           1.26486e+06 |              88457.1 |           1.21941e+06 |                   4.9 |              90829.6 |                 90829.6 |
| S4 Needs-based 115.8 |        3292 |         3292 |  1.59664e+06 |   1.59664e+06 |   2.68788e+07 |    2.68788e+07 |            511.9 |             511.9 |           1.68299e+06 |             115705   |           1.61639e+06 |                   5.4 |             119181   |                119181   |
| S5 Optimised 115.8   |        3504 |         3504 |  1.57513e+06 |   1.57513e+06 |   2.86547e+07 |    2.86547e+07 |            511.4 |             511.4 |           1.66087e+06 |             115860   |           1.59475e+06 |                   5.4 |             119311   |                119311   |

Largest difference IFC vs plan: tasks 0, tonnes 0.000 t, cost GBP0.00, carbon 0.044 tCO2e.

### Sample model: overlay courses

Courses: 210 in 70 overlay samples. Total weight from IFC Qto_CourseBaseQuantities: 143,068.4 t; Step 05 geometry tonnes: 143,068.4 t (difference -0.000 t).

## 4. Geometry: IFC solids of the showcase roads

Volumes of the tessellated IfcCourse solids (IfcOpenShell geometry kernel) per metre of mesh, against the Qto per metre. Binder and surface should match closely (constant thickness). The regulating Qto is net of the LiDAR-noise floor and refers to the whole section, while the mesh is gross and covers the longest valid run, and the mesh run can be longer or shorter than the section length in the register, so the two differ.

| course                     |   mesh_volume_m3 |   mesh_length_m |   mesh_m3_per_m |   qto_m3_per_m |   mesh_over_qto |
|:---------------------------|-----------------:|----------------:|----------------:|---------------:|----------------:|
| S01 regulating course      |          278.981 |            1064 |           0.262 |          0.252 |           1.041 |
| S01 binder course AC 60 mm |          676.699 |            1064 |           0.636 |          0.638 |           0.997 |
| S01 surface course 40 mm   |          451.133 |            1064 |           0.424 |          0.425 |           0.997 |
| S12 regulating course      |           54.182 |             264 |           0.205 |          0.193 |           1.066 |
| S12 binder course AC 60 mm |          126.459 |             264 |           0.479 |          0.48  |           0.998 |
| S12 surface course 40 mm   |           84.306 |             264 |           0.319 |          0.32  |           0.998 |
| S13 regulating course      |          800.543 |            1994 |           0.401 |          0.295 |           1.363 |
| S13 binder course AC 60 mm |          873.37  |            1994 |           0.438 |          0.438 |           0.999 |
| S13 surface course 40 mm   |          582.247 |            1994 |           0.292 |          0.292 |           0.999 |
