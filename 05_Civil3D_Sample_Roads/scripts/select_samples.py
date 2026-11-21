"""
Step 05 (Day 6): choose the Civil 3D sample sections.

Why not only sections treated in the Step 04 plan: the geometry-versus-simple comparison
measures, for any section, the quantities of the treatment its class rule would apply. Being
treated in one simulation run is irrelevant, and that restriction left only 31 candidates.

Rules
  - Located by its own defects (not road median); length 0.3-3.0 km.
  - Inside one of three open LiDAR DTMs chosen for class mix and recency:
      Lough Neagh South West 2017 (1 m, rural B/C), Ballymena 2009 (M2, dual, roundabouts),
      Lurgan 2012 (M1, dual).
  - Quotas: M 4, A dual 5, A roundabout/slip 3, A single 8, B 8, C 8 (36 sections).
  - Within a stratum, spread over council areas and defect-score quartiles.
  - Each sample carries BOTH treatments of its class rule (Step 04):
      resurfacing (Poor rule): 100 mm overlay for A/M, 40 mm inlay for B/C
      preventive (Average rule): 40 mm inlay for M/dual/slip/roundabout, surface dressing otherwise
    and the SIMPLE-method area and tonnes for each, to compare with Civil 3D.

Output: ../outputs/samples.csv, ../outputs/sample_selection.md
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
OUT.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261120)
DENSITY = 2.35

sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
tm = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment")
base = ROOT / "01_Data_Collection" / "inputs" / "lidar_index" / "extracted"
ln = gpd.read_file(base / "LoughNeagh_Extent_Grid" / "LoughNeaghLIDAR_Coverage.shp").to_crs(29902)
rb = gpd.read_file(base / "RiverBasin_LIDAR_Extents" / "RiverBasin_LIDAR_Extents.shp").to_crs(29902)
rb["NAME"] = rb["NAME"].str.strip()
areas = pd.concat([
    ln[ln["NAME"] == "Lough Neagh South West"][["NAME", "geometry"]].assign(survey_year=2017, lidar_file="loughneagh_sw_2017.zip"),
    rb[rb["NAME"] == "Ballymena"][["NAME", "geometry"]].assign(survey_year=2009, lidar_file="ballymena_2009_dtm_1m.zip"),
    rb[rb["NAME"] == "Lurgan"][["NAME", "geometry"]].assign(survey_year=2012, lidar_file="lurgan_2012.zip"),
])
areas = gpd.GeoDataFrame(areas, crs=29902)

c = sec[(sec["location_source"] == "own defects") & sec["length_km"].between(0.3, 3.0)].copy()
g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c["easting"], c["northing"]), crs=29902)
j = gpd.sjoin(g, areas, predicate="within", how="inner")
j = j[~j.index.duplicated()].rename(columns={"NAME": "lidar_area"}).drop(columns="index_right")
j["type_group"] = np.select(
    [j["SECTION_TYPE_NAME"].str.startswith("MOTORWAY"), j["SECTION_TYPE_NAME"].str.startswith("DUAL"),
     j["SECTION_TYPE_NAME"].str.startswith(("ROUNDABOUT", "SLIP"))],
    ["motorway", "dual", "roundabout_slip"], default="single")
j["score_q"] = j.groupby("CLASS")["defect_score"].transform(lambda x: pd.qcut(x.rank(method="first"), 4, labels=False))

quota = {("M", "motorway"): 4, ("A", "dual"): 5, ("A", "roundabout_slip"): 3, ("A", "single"): 8,
         ("B", "single"): 8, ("C", "single"): 8}
picked = []
for (cls, tg), k in quota.items():
    pool = j[(j["CLASS"] == cls) & (j["type_group"] == tg)].sample(frac=1, random_state=int(RNG.integers(1e9)))
    groups = [gg for _, gg in pool.groupby(["lidar_area", "score_q"])]
    take, used, i = [], set(), 0
    while len(take) < min(k, len(pool)) and i < 50 * k:
        gg = groups[i % len(groups)]
        rest = gg[~gg["SECTION_CODE"].isin(used)]
        if len(rest):
            take.append(rest.iloc[0])
            used.add(rest.iloc[0]["SECTION_CODE"])
        i += 1
    picked += take
s = pd.DataFrame(picked).reset_index(drop=True)
s["sample_id"] = [f"S{i + 1:02d}" for i in range(len(s))]

wide = s["type_group"].isin(["motorway", "dual", "roundabout_slip"]) | (s["CLASS"] == "M")
s["treat_resurf"] = np.where(s["CLASS"].isin(["A", "M"]), "structural_overlay_100mm", "resurfacing_40mm")
s["treat_prev"] = np.where(wide, "resurfacing_40mm", "surface_dressing")
for k in ["resurf", "prev"]:
    d = tm.loc[s[f"treat_{k}"], "depth_mm"].values / 1000
    s[f"simple_area_m2_{k}"] = s["area_m2_mid"]
    s[f"simple_tonnes_{k}"] = s["area_m2_mid"] * d * DENSITY
    s[f"simple_cost_gbp_{k}"] = s["area_m2_mid"] * tm.loc[s[f"treat_{k}"], "cost_gbp_m2"].values

keep = ["sample_id", "SECTION_CODE", "SECTION_NAME", "CLASS", "road_number", "SECTION_TYPE_NAME", "type_group", "lgd",
        "lidar_area", "survey_year", "lidar_file", "length_km", "width_lo", "width_mid", "width_hi",
        "easting", "northing", "e_min", "e_max", "n_min", "n_max", "n_points", "aadt", "defect_score", "p_poor",
        "treat_resurf", "treat_prev", "simple_area_m2_resurf", "simple_tonnes_resurf", "simple_cost_gbp_resurf",
        "simple_tonnes_prev", "simple_cost_gbp_prev"]
s[keep].to_csv(OUT / "samples.csv", index=False)

md = ["# Sample sections for Civil 3D (Day 6)", "",
      f"Candidates (own location, 0.3-3.0 km, inside the three LiDAR areas): {len(j)}", "",
      pd.crosstab([j["lidar_area"]], [j["CLASS"], j["type_group"]]).to_markdown(), "",
      f"## Selected: {len(s)} sections, {s['length_km'].sum():.1f} km", "",
      pd.crosstab([s["CLASS"], s["type_group"]], s["lidar_area"]).to_markdown(), "",
      s.groupby("lgd").size().rename("n").to_frame().to_markdown(), "",
      s[["sample_id", "SECTION_NAME", "CLASS", "type_group", "lidar_area", "length_km", "width_mid",
         "treat_resurf", "simple_tonnes_resurf"]].round(1).to_markdown(index=False)]
(OUT / "sample_selection.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
