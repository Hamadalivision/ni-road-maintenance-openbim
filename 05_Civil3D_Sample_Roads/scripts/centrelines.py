"""
Step 05 (Day 6): build a centreline for each sample section.

The DfI register has no geometry, and OSNI 1:50k lines are too generalised for Civil 3D, so
centrelines come from OpenStreetMap (ODbL, (c) OpenStreetMap contributors) via the Overpass API.

Method per sample
  1. Collect the section's own defect points (2019/20-2025/26) - they lie on the road.
  2. Query OSM highway ways in a box around those points (+400 m).
  3. Score ways: road reference match (e.g. A26, M2), name match (section name), and
     median distance to the defect points. Keep ways within 30 m of the points.
  4. Merge kept ways, choose the merged line closest to the points.
  5. Cut the section: project the defect points onto the line, centre the cut on them and
     take the official register length (clipped to the line ends).
  QA: mean point-to-centreline distance, length ratio (cut / register), match type.

Outputs: ../outputs/centrelines.gpkg (EPSG:29902 Irish Grid), ../outputs/centreline_qa.csv
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with pyproj --with requests python centrelines.py
"""
from pathlib import Path
import re
import time
import numpy as np
import pandas as pd
import geopandas as gpd
import requests
from pyproj import Transformer
from shapely.geometry import LineString, Point, MultiLineString
from shapely.ops import linemerge, substring

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
RAW = ROOT / "05_Civil3D_Sample_Roads" / "inputs" / "osm"
RAW.mkdir(parents=True, exist_ok=True)
SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
TO_WGS = Transformer.from_crs(29902, 4326, always_xy=True)
TO_IG = Transformer.from_crs(4326, 29902, always_xy=True)
HW = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|service"

s = pd.read_csv(OUT / "samples.csv")
codes = set(s["SECTION_CODE"])
pts = []
for f in sorted((ROOT / "01_Data_Collection" / "inputs" / "dfi_defects").glob("Surface_Defects_20*.csv")):
    d = pd.read_csv(f, encoding="latin-1", usecols=["SECTION_NAME", "EASTING", "NORTHING"], low_memory=False)
    d["SECTION_CODE"] = d["SECTION_NAME"].astype(str).str.split(" ").str[0]
    pts.append(d[d["SECTION_CODE"].isin(codes)][["SECTION_CODE", "EASTING", "NORTHING"]])
pts = pd.concat(pts).drop_duplicates()


def osm_ref(road_number):
    m = re.match(r"([MABCU])0*(\d+)", str(road_number))
    return f"{m.group(1)}{m.group(2)}" if m else None


def name_tokens(section_name):
    nm = section_name.split(" ", 1)[1].split(":")[0]
    nm = re.sub(r"\d+$", "", nm.strip())
    nm = re.sub(r"\bRD\b", "ROAD", nm)
    nm = re.sub(r"\bST\b", "STREET", nm)
    nm = re.sub(r"\bRBT\b", "", nm)
    return [t for t in re.findall(r"[A-Z]{3,}", nm) if t not in {"ROAD", "STREET", "LINK", "DUAL", "WAY"}]


def fetch(bbox, sid):
    cache = RAW / f"{sid}.json"
    if cache.exists():
        import json
        return json.loads(cache.read_text(encoding="utf8", errors="replace"))
    s_, w_, n_, e_ = bbox
    q = f'[out:json][timeout:180];way["highway"~"^({HW})$"]({s_},{w_},{n_},{e_});out geom;'
    for attempt in range(6):
        url = SERVERS[attempt % len(SERVERS)]
        try:
            r = requests.post(url, data={"data": q}, timeout=240, headers={"User-Agent": "road-maintenance-research/1.0"})
            if r.status_code == 200 and r.text.lstrip().startswith("{"):
                cache.write_text(r.text, encoding="utf8")
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(8 * (attempt + 1))
    raise RuntimeError(f"Overpass failed for {sid}")


AREA_CACHE = {}


def area_data(area):
    """All OSM highways in the bounding box of the area's samples (+1 km), cached on disk."""
    if area in AREA_CACHE:
        return AREA_CACHE[area]
    sub = s[s["lidar_area"] == area]
    e0, n0 = sub["e_min"].min() - 3500, sub["n_min"].min() - 3500
    e1, n1 = sub["e_max"].max() + 3500, sub["n_max"].max() + 3500
    lon0, lat0 = TO_WGS.transform(e0, n0)
    lon1, lat1 = TO_WGS.transform(e1, n1)
    tag = "area_" + re.sub(r"\W+", "_", area)
    d = fetch((lat0, lon0, lat1, lon1), tag)
    AREA_CACHE[area] = d
    return d


rows, geoms = [], []
for _, r in s.iterrows():
    p = pts[pts["SECTION_CODE"] == r["SECTION_CODE"]]
    P = np.c_[p["EASTING"].values, p["NORTHING"].values]
    buf = max(400.0, r["length_km"] * 1000)        # defects may cluster; make room for the whole section
    e0, n0 = P.min(0) - buf
    e1, n1 = P.max(0) + buf
    lon0, lat0 = TO_WGS.transform(e0, n0)
    lon1, lat1 = TO_WGS.transform(e1, n1)
    if (RAW / f"{r['sample_id']}.json").exists():
        data = fetch((lat0, lon0, lat1, lon1), r["sample_id"])          # earlier per-sample cache
    else:
        data = area_data(r["lidar_area"])                              # one request per area
        data = {"elements": [el for el in data["elements"] if "bounds" in el and
                             el["bounds"]["maxlat"] >= lat0 and el["bounds"]["minlat"] <= lat1 and
                             el["bounds"]["maxlon"] >= lon0 and el["bounds"]["minlon"] <= lon1]}
    ref = osm_ref(r["road_number"])
    toks = name_tokens(r["SECTION_NAME"])
    cands = []
    for el in data.get("elements", []):
        if "geometry" not in el:
            continue
        xy = [TO_IG.transform(g["lon"], g["lat"]) for g in el["geometry"]]
        if len(xy) < 2:
            continue
        ln = LineString(xy)
        dd = np.array([ln.distance(Point(x, y)) for x, y in P[:: max(1, len(P) // 200)]])
        dist = float(np.percentile(dd, 10))          # close to at least some of the points
        tags = el.get("tags", {})
        refs = re.split(r"[;\s]+", tags.get("ref", "").upper())
        nm = tags.get("name", "").upper()
        ref_hit = ref is not None and ref in refs
        name_hit = any(t in nm for t in toks) if toks else False
        cands.append({"line": ln, "dist": dist, "ref_hit": ref_hit, "name_hit": name_hit,
                      "highway": tags.get("highway"), "oneway": tags.get("oneway", "no"),
                      "osm_name": tags.get("name", ""), "osm_ref": tags.get("ref", ""),
                      "lanes": tags.get("lanes"), "width": tags.get("width")})
    cdf = pd.DataFrame(cands)
    keep = cdf[(cdf["dist"] <= 30) & (cdf["ref_hit"] | cdf["name_hit"])] if len(cdf) else cdf
    match = "ref/name"
    if len(keep) == 0 and len(cdf):
        keep = cdf[cdf["dist"] <= 15]
        match = "proximity only"
    if len(keep) == 0:
        rows.append({"sample_id": r["sample_id"], "status": "no OSM match"})
        continue
    def support(ln):
        return sum(ln.distance(Point(x, y)) < 20 for x, y in P)

    def best_part(kp):
        merged = linemerge(MultiLineString(list(kp["line"])))
        parts = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
        return max(parts, key=support)       # merged part with the most defect points within 20 m

    best = best_part(keep)
    L_reg = r["length_km"] * 1000
    if best.length < 0.8 * L_reg and len(cdf):
        # OSM often splits a road at bridges or junctions into unnamed pieces; add pieces
        # within 15 m of the section's own defects and merge again
        wider = pd.concat([keep, cdf[cdf["dist"] <= 15]]).drop_duplicates(subset=["dist", "highway", "osm_name"])
        alt = best_part(wider)
        if alt.length > best.length and support(alt) >= support(best):
            best, keep, match = alt, wider, "ref/name + nearby unnamed pieces"
    proj = np.array([best.project(Point(x, y)) for x, y in P])
    near = np.array([best.distance(Point(x, y)) for x, y in P]) < 20
    proj = proj[near] if near.any() else proj
    L = r["length_km"] * 1000
    mid = 0.5 * (np.percentile(proj, 5) + np.percentile(proj, 95))
    a, b = max(0.0, mid - L / 2), min(best.length, mid + L / 2)
    if b - a < L and best.length >= L:            # shift window back inside the line
        a, b = (0.0, L) if a == 0 else (best.length - L, best.length)
    cl = substring(best, a, b)
    d_all = np.array([cl.distance(Point(x, y)) for x, y in P])
    k = keep.iloc[0]
    rows.append({"sample_id": r["sample_id"], "status": "ok", "match": match, "osm_ways_used": len(keep),
                 "osm_highway": ",".join(sorted(set(keep["highway"].dropna()))),
                 "osm_name": "; ".join(sorted(set(keep["osm_name"]) - {""}))[:80],
                 "osm_ref": "; ".join(sorted(set(keep["osm_ref"]) - {""})),
                 "osm_lanes": "; ".join(sorted(set(keep["lanes"].dropna().astype(str)))),
                 "osm_width": "; ".join(sorted(set(keep["width"].dropna().astype(str)))),
                 "register_length_m": L, "centreline_length_m": cl.length, "length_ratio": cl.length / L,
                 "defect_points": len(P), "pts_within_20m_pct": 100 * (d_all < 20).mean(),
                 "median_pt_dist_m": float(np.median(d_all))})
    geoms.append({"sample_id": r["sample_id"], "geometry": cl})
    print(r["sample_id"], rows[-1]["match"], f"{cl.length:.0f}/{L:.0f} m", f"{rows[-1]['pts_within_20m_pct']:.0f}% pts<20m")

qa = pd.DataFrame(rows)
qa.to_csv(OUT / "centreline_qa.csv", index=False)
g = gpd.GeoDataFrame(pd.DataFrame(geoms).merge(s, on="sample_id"), crs=29902)
g.to_file(OUT / "centrelines.gpkg", layer="centrelines", driver="GPKG")
print(qa[["status"]].value_counts().to_string())
print(qa.describe().round(2).to_string())
