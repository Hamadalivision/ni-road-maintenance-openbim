"""
Step 05, part B (19 Nov 2026): extend the overlay sample to every eligible A and M section.

The first 36 samples (S01-S36, Day 6) are kept unchanged. All other A-road and motorway sections that
meet the same rules (own defect location, 0.3-3.0 km, inside the three open LiDAR DTMs) are appended as
S37 onwards. Overlays (A and M) carry the geometry result; B and C inlays already show a ratio of 1.00,
so they are not extended.

Also writes the bounding box of every cached OSM area file so centrelines.py can be told to refetch
an area whose cached extent does not cover the new sections.

Output: ../outputs/samples.csv (extended; previous copy kept as samples_v1_36.csv),
        ../outputs/sample_extension.md
"""
from pathlib import Path
import json
import shutil
import numpy as np
import pandas as pd
import geopandas as gpd
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
RAW = ROOT / "05_Civil3D_Sample_Roads" / "inputs" / "osm"
DENSITY = 2.35

old = pd.read_csv(OUT / "samples.csv")
if not (OUT / "samples_v1_36.csv").exists():
    shutil.copy2(OUT / "samples.csv", OUT / "samples_v1_36.csv")
old = pd.read_csv(OUT / "samples_v1_36.csv")

sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
tm = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment")
base = ROOT / "01_Data_Collection" / "inputs" / "lidar_index" / "extracted"
ln = gpd.read_file(base / "LoughNeagh_Extent_Grid" / "LoughNeaghLIDAR_Coverage.shp").to_crs(29902)
rb = gpd.read_file(base / "RiverBasin_LIDAR_Extents" / "RiverBasin_LIDAR_Extents.shp").to_crs(29902)
rb["NAME"] = rb["NAME"].str.strip()
areas = gpd.GeoDataFrame(pd.concat([
    ln[ln["NAME"] == "Lough Neagh South West"][["NAME", "geometry"]].assign(survey_year=2017, lidar_file="loughneagh_sw_2017.zip"),
    rb[rb["NAME"] == "Ballymena"][["NAME", "geometry"]].assign(survey_year=2009, lidar_file="ballymena_2009_dtm_1m.zip"),
    rb[rb["NAME"] == "Lurgan"][["NAME", "geometry"]].assign(survey_year=2012, lidar_file="lurgan_2012.zip"),
]), crs=29902)

c = sec[(sec["location_source"] == "own defects") & sec["length_km"].between(0.3, 3.0)
        & sec["CLASS"].isin(["A", "M"]) & ~sec["SECTION_CODE"].isin(old["SECTION_CODE"])].copy()
g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c["easting"], c["northing"]), crs=29902)
j = gpd.sjoin(g, areas, predicate="within", how="inner")
j = j[~j.index.duplicated()].rename(columns={"NAME": "lidar_area"}).drop(columns=["index_right", "geometry"])
j["type_group"] = np.select(
    [j["SECTION_TYPE_NAME"].str.startswith("MOTORWAY"), j["SECTION_TYPE_NAME"].str.startswith("DUAL"),
     j["SECTION_TYPE_NAME"].str.startswith(("ROUNDABOUT", "SLIP"))],
    ["motorway", "dual", "roundabout_slip"], default="single")
j = j.sort_values(["CLASS", "type_group", "lidar_area", "SECTION_CODE"]).reset_index(drop=True)
j["sample_id"] = [f"S{37 + i:03d}" if 37 + i > 99 else f"S{37 + i:02d}" for i in range(len(j))]

wide = j["type_group"].isin(["motorway", "dual", "roundabout_slip"]) | (j["CLASS"] == "M")
j["treat_resurf"] = "structural_overlay_100mm"
j["treat_prev"] = np.where(wide, "resurfacing_40mm", "surface_dressing")
for k in ["resurf", "prev"]:
    d = tm.loc[j[f"treat_{k}"], "depth_mm"].values / 1000
    j[f"simple_area_m2_{k}"] = j["area_m2_mid"]
    j[f"simple_tonnes_{k}"] = j["area_m2_mid"] * d * DENSITY
    j[f"simple_cost_gbp_{k}"] = j["area_m2_mid"] * tm.loc[j[f"treat_{k}"], "cost_gbp_m2"].values
j["batch"] = "B: extension"
old["batch"] = "A: Day 6"
s = pd.concat([old, j[[c for c in old.columns if c in j.columns]]], ignore_index=True)
s.to_csv(OUT / "samples.csv", index=False)

# does each cached OSM area file cover the new sections?
TO_WGS = Transformer.from_crs(29902, 4326, always_xy=True)
cov = []
for area, sub in s.groupby("lidar_area"):
    f = RAW / ("area_" + area.replace(" ", "_") + ".json")
    if f.exists():
        el = json.loads(f.read_text(encoding="utf8", errors="replace"))["elements"]
        b = [e["bounds"] for e in el if "bounds" in e]
        lat0, lat1 = min(x["minlat"] for x in b), max(x["maxlat"] for x in b)
        lon0, lon1 = min(x["minlon"] for x in b), max(x["maxlon"] for x in b)
        lo, la = TO_WGS.transform(sub["easting"].values, sub["northing"].values)
        inside = (la > lat0) & (la < lat1) & (lo > lon0) & (lo < lon1)
        cov.append({"lidar_area": area, "sections": len(sub), "inside_cached_osm": int(inside.sum())})
cov = pd.DataFrame(cov)

md = ["# Sample extension (part B, 19 Nov 2026)", "",
      f"Kept: {len(old)} Day 6 samples (S01-S36). Added: {len(j)} A and M sections (S37-{j['sample_id'].iloc[-1]}).", "",
      pd.crosstab([j["CLASS"], j["type_group"]], j["lidar_area"], margins=True).to_markdown(), "",
      "Cached OSM area coverage (sections whose centre point lies inside the cached extent):", "",
      cov.to_markdown(index=False)]
(OUT / "sample_extension.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
