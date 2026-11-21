# Civil 3D steps for the sample roads (Civil 3D 2026)

Everything Civil 3D needs is prepared in `outputs/civil3d_inputs/<sample_id>/`. Each sample folder holds:

| File | What it is | How to use it |
|---|---|---|
| `Sxx.xml` | LandXML: the alignment (from OpenStreetMap) and its existing-ground profile (from LiDAR) | Insert > Import > LandXML |
| `Sxx_dtm.asc` | 1 m LiDAR terrain clipped to a 40-60 m corridor (ESRI ASCII grid) | Surfaces > Create Surface > Add DEM file |
| `Sxx_dtm.tif` | The same terrain as GeoTIFF | Backup or for checking in Blender or QGIS |
| `Sxx_profile.csv` | Ground level every 5 m along the centreline | Checking only |
| `Sxx_centreline.gpkg` | Centreline as GIS layer | Checking only |

`outputs/samples.csv` lists every sample with its class, assumed width (low, mid, high), the two treatments to test, and the simple-method area and tonnes.

Coordinates are TM65 Irish Grid (EPSG:29902) in metres. Set the drawing to this before importing. In Civil 3D: Settings > Drawing Settings > Units and Zone > Categories "UK" > "TM65 / Irish Grid" (or search for code 29902).

## One-time template set-up (about 20 minutes)

1. Start a new drawing from `_AutoCAD Civil 3D (Metric) NCS.dwt`.
2. Set the coordinate zone as above and save it as `NI_maintenance_template.dwt` in `outputs/civil3d_files/`.
3. Create one **assembly** per road layout, using the stock subassembly `LaneOutsideSuper` (or `BasicLane`) on each side:

| Assembly | Use for | Lane width each side | Layers |
|---|---|---|---|
| `ASM_Overlay100` | A roads and motorway, resurfacing | half of the sample width | 40 mm surface + 60 mm binder |
| `ASM_Inlay40` | B and C roads, resurfacing; wide roads, preventive | half of the sample width | 40 mm surface |
| `ASM_SurfaceDressing` | B and C roads, preventive | half of the sample width | 10 mm nominal (area only) |

   Set the cross-fall to -2.5% each side. The corridor is placed **on the existing surface** (profile = existing ground), so the layers sit on today's road.
4. Create a **quantity takeoff criteria** set with one material per layer (surface course, binder course), computed against the corridor's top and datum surfaces. Save it in the template.

## Per sample (Dynamo does this in batch on Day 7)

1. Import `Sxx.xml` (alignment and existing-ground profile).
2. Create surface `Sxx_EG` from `Sxx_dtm.asc`.
3. Create a corridor on the alignment, using the existing-ground profile, the assembly for that sample's treatment, and the sample's width.
4. Run Analyze > Compute Materials for the corridor. Export the volume report as CSV.
5. Record: corridor top-surface 3D area (m²), surface course volume (m³), binder volume (m³).

## What we compare (Day 8 and Day 10)

For each sample and treatment:

- **Simple method (Step 04):** area = register length x assumed width; tonnes = area x depth x 2.35.
- **Civil 3D:** 3D area of the corridor top on the real terrain; layer volumes from Compute Materials x 2.35 t/m³.
- **Also from the terrain (Python, Day 7):** regulating course needed to restore a uniform cross-fall on the existing surface, which the simple method ignores.

The ratio Civil 3D / simple, by class and section type, is the correction factor used for the whole network.

## Dynamo batch: the Civil 3D check (Day 7, about 10 minutes of your time)

Python has already computed the geometry quantities for all 34 usable samples (`outputs/geometry_quantities.csv`). Civil 3D now recomputes the key number, the regulating volume of the 19 overlay samples (A roads and motorway), with its own surface engine. This is the independent check the paper needs.

1. Open Civil 3D 2026 and start a new drawing (`_AutoCAD Civil 3D (Metric) NCS.dwt`).
2. Set the coordinate zone to TM65 Irish Grid (see the top of this file). Save it as `outputs/civil3d_files/regulating_check.dwg`.
3. Manage tab > Visual Programming > Dynamo. Open `scripts/batch_regulating_check.dyn`.
4. Check that the **Folder** node shows the path to `outputs/civil3d_inputs`.
5. Check the Python node engine. If Dynamo shows a warning, right-click the Python node and choose the engine on offer (CPython3 or PythonNet3).
6. Press **Run**. It builds three surfaces per sample (EG, DESIGN, VOL) plus an alignment and EG profile. This takes a few minutes.
7. When it finishes, `outputs/civil3d_inputs/c3d_results.csv` appears. Tell me, and I compare it with the Python numbers on Day 8.
8. Save the drawing. Its surfaces and alignments give the paper's Civil 3D figures.

**If a sample fails,** its row in `c3d_results.csv` says why. The others still run.

**What is compared:** Civil 3D's net volume (design minus raw LiDAR over the carriageway) against the Python value `py_net_design_minus_raw_m3`, which is the same quantity. If they agree within a few per cent, the Python regulating figures are confirmed by Civil 3D.

**Fallback:** if the .dyn will not open, add a Python Script node to an empty graph, paste the contents of `scripts/c3d_regulating_check.py` into it, and connect a Code Block containing the folder path in quotes to IN[0].

## Optional: full corridors for figures

The manual corridor steps above (template, assemblies, Compute Materials) remain useful for one or two show-case samples in the paper, such as S13 (A single) and S01 (M2). They are not needed for the numbers.
