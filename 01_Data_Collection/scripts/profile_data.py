"""
Step 01: profile the open datasets and test how well they join.

Checks:
  1. DfI Highway Network register: km by class vs official statistics.
  2. DfI surface defects 2019-2025: counts, match rate to network sections.
  3. Traffic counters 2023: sites per road class, match to network road numbers.
  4. OSNI 50k road lines: km by class.
  5. Open LiDAR coverage: share of classified OSNI road km inside LiDAR extents.

Run:
  uv run --with pandas --with geopandas --with pyogrio --with openpyxl python profile_data.py
"""
from pathlib import Path
import re
import zipfile
import pandas as pd
import geopandas as gpd

BASE = Path(__file__).resolve().parents[1]
INP, OUT = BASE / "inputs", BASE / "outputs"
OUT.mkdir(exist_ok=True)
report = []


def say(s=""):
    print(s)
    report.append(s)


# ------------------------------------------------------------ 1. network
net = pd.read_csv(INP / "dfi_network" / "HIGHWAY_NETWORK.CSV", encoding="latin-1")
net["length_km"] = pd.to_numeric(net["DIGITAL_LENGTH"], errors="coerce") / 1000
net["road_number"] = net["SECTION_CODE"].str.extract(r"^\d{4}([A-Z]\d{4})")[0]
say("## 1. DfI Highway Network register")
say(f"Sections: {len(net):,}   Total km: {net['length_km'].sum():,.1f}")
say(f"Adoption status: {net['ADOPTION_STATUS_NAME'].value_counts().to_dict()}")
by_class = net.groupby("CLASS")["length_km"].agg(["count", "sum"]).round(1)
say("km by CLASS:\n" + by_class.to_string())
official = {"M": 114.68, "A": 270.10 + 2029, "B": 2942, "C": 4729, "U": 15886}
cmp = pd.DataFrame({"register_km": by_class["sum"]}).join(pd.Series(official, name="official_km_2024_25"))
cmp["ratio"] = (cmp["register_km"] / cmp["official_km_2024_25"]).round(3)
say("Register vs official 2024/25:\n" + cmp.to_string())
say("Note: register measures each carriageway of dual roads separately, so M and dual A can exceed route km.")
types = net.groupby(["CLASS", "SECTION_TYPE_NAME"])["length_km"].sum().round(1).unstack(fill_value=0)
types.to_csv(OUT / "network_km_by_class_and_type.csv")
say("Section types (all classes): " + ", ".join(sorted(net["SECTION_TYPE_NAME"].dropna().unique())))
net.to_csv(OUT / "network_sections.csv", index=False)

# ------------------------------------------------------------ 2. defects
say("\n## 2. DfI surface defects")
codes = set(net["SECTION_CODE"])
rows = []
per_section = []
for f in sorted((INP / "dfi_defects").glob("Surface_Defects_20*.csv")):
    year = re.search(r"(20\d\d)", f.name).group(1)
    d = pd.read_csv(f, encoding="latin-1", usecols=lambda c: c in
                    {"SECTION_NAME", "EASTING", "NORTHING", "DEFECT_DETAIL", "CLASS_NAME", "RECORDED_DATE"},
                    low_memory=False)
    d["SECTION_CODE"] = d["SECTION_NAME"].astype(str).str.split(" ").str[0]
    matched = d["SECTION_CODE"].isin(codes)
    rows.append({"file_year": year, "defects": len(d), "matched_to_section_pct": round(100 * matched.mean(), 1),
                 "has_coords_pct": round(100 * d["EASTING"].notna().mean(), 1)})
    c = d.loc[matched].groupby("SECTION_CODE").size().rename(f"defects_{year}")
    per_section.append(c)
    if year == "2024":
        top = d["DEFECT_DETAIL"].value_counts().head(8)
say(pd.DataFrame(rows).to_string(index=False))
say("Most common defect types (2024/25):\n" + top.to_string())
dps = pd.concat(per_section, axis=1).fillna(0).astype(int)
dps["defects_total"] = dps.sum(axis=1)
dps = net.set_index("SECTION_CODE")[["CLASS", "length_km"]].join(dps, how="left").fillna(0)
dps["defects_per_km_per_year"] = (dps["defects_total"] / len(per_section) / dps["length_km"].clip(lower=0.01)).round(2)
dps.to_csv(OUT / "defects_per_section.csv")
dens = dps.groupby("CLASS").apply(lambda g: g["defects_total"].sum() / len(per_section) / g["length_km"].sum()).round(1)
say("Mean defects per km per year by class:\n" + dens.to_string())
zero = dps.groupby("CLASS").apply(lambda g: round(100 * (g["defects_total"] == 0).mean(), 1))
say("Share of sections with zero defects in all years (%):\n" + zero.to_string())

# ------------------------------------------------------------ 3. traffic
say("\n## 3. Traffic counters (2023 summary)")
t = pd.read_csv(INP / "traffic_counts" / "traffic_2023_summary.csv", encoding="latin-1")
aadt_col = "24 Hour AADT (7 day flow)"
t["aadt"] = pd.to_numeric(t[aadt_col].astype(str).str.replace(",", ""), errors="coerce")
t["route"] = t["Route"].astype(str).str.strip().str.upper()
t["road_class"] = t["route"].str[0].where(t["route"].str[0].isin(list("MABC")), "other")
t["road_number"] = t["route"].str.extract(r"^([MABC])(\d+)").apply(
    lambda r: f"{r[0]}{int(r[1]):04d}" if pd.notna(r[0]) else None, axis=1)
say(f"Counter sites: {len(t)}   with valid 2023 AADT: {t['aadt'].notna().sum()}")
say("Sites with AADT by class:\n" + t[t["aadt"].notna()].groupby("road_class")["aadt"].agg(["count", "median", "mean"]).round(0).to_string())
roads_with_counter = set(t.loc[t["aadt"].notna(), "road_number"].dropna())
net["has_counter_on_road"] = net["road_number"].isin(roads_with_counter)
cov = net[net["CLASS"].isin(list("MABC"))].groupby("CLASS").apply(
    lambda g: round(100 * g.loc[g["has_counter_on_road"], "length_km"].sum() / g["length_km"].sum(), 1))
say("Share of class km on a road number that has a 2023 counter (%):\n" + cov.to_string())
t.to_csv(OUT / "traffic_sites_2023.csv", index=False)

# ------------------------------------------------------------ 4. OSNI lines
say("\n## 4. OSNI 50k transport lines")
osni = gpd.read_file(INP / "osni_roads" / "osni_50k_transport_lines.geojson").to_crs(29902)
osni["km"] = osni.length / 1000
say("km by TEMA:\n" + osni.groupby("TEMA")["km"].agg(["count", "sum"]).round(1).to_string())

# ------------------------------------------------------------ 5. LiDAR
say("\n## 5. Open LiDAR coverage of classified roads")
ext_dir = INP / "lidar_index" / "extracted"
for z in (INP / "lidar_index").glob("*.zip"):
    zipfile.ZipFile(z).extractall(ext_dir / z.stem)
polys = []
for shp in ext_dir.rglob("*.shp"):
    if "Grid_Index" in shp.name:
        continue
    g = gpd.read_file(shp)
    g = g.set_crs(29902, allow_override=True) if g.crs is None else g.to_crs(29902)
    polys.append(g[["geometry"]])
lidar = pd.concat(polys).union_all() if hasattr(pd.concat(polys), "union_all") else pd.concat(polys).unary_union
say(f"LiDAR extent area: {lidar.area / 1e6:,.0f} km2 (NI land area ~13,843 km2)")
classified = osni[osni["TEMA"].str.contains("MOTORWAY|A_CLASS|B_CLASS|A CLASS|B CLASS|^A|^B", case=False, regex=True)]
inside = osni.copy()
inside["km_in_lidar"] = inside.geometry.intersection(lidar).length / 1000
cov2 = inside.groupby("TEMA")[["km", "km_in_lidar"]].sum()
cov2["pct"] = (100 * cov2["km_in_lidar"] / cov2["km"]).round(1)
say("Road km inside open LiDAR extents:\n" + cov2.round(1).to_string())

(OUT / "data_profile.md").write_text("# Data profile (Step 01)\n\n```\n" + "\n".join(report) + "\n```\n", encoding="utf8")
print("\nSaved", OUT / "data_profile.md")
