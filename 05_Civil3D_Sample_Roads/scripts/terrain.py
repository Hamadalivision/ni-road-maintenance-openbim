"""
Step 05 (Day 6): terrain and Civil 3D input files for each sample section.

For each sample:
  - mosaic the 1 m LiDAR DTM tiles under a corridor around the centreline
    (half-width 40 m; 60 m for motorway and dual), clip, save GeoTIFF and ESRI ASCII grid
    (Civil 3D: Surfaces > Create > Add DEM file)
  - sample the existing-ground profile along the centreline every 5 m
  - write LandXML 1.2 with the alignment (straight segments between OSM vertices) and the
    existing-ground profile (Civil 3D: Insert > LandXML)
  - record terrain QA: tile coverage, share of no-data cells inside the carriageway

Coordinates: TM65 Irish Grid (EPSG:29902), metres. LiDAR from OSNI/DfI Rivers (OGL).
Outputs: ../outputs/civil3d_inputs/<sample_id>/ and ../outputs/terrain_qa.csv
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with numpy python terrain.py
"""
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.merge import merge
from rasterio.mask import mask
from rasterio.transform import from_origin
from rasterio.io import MemoryFile
from shapely.geometry import box, mapping

ROOT = Path(__file__).resolve().parents[2]
LID = ROOT / "05_Civil3D_Sample_Roads" / "inputs" / "lidar"
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
C3D = OUT / "civil3d_inputs"
C3D.mkdir(parents=True, exist_ok=True)
CRS = "EPSG:29902"


def read_header(raw):
    h = {}
    for line in raw.splitlines()[:6]:
        k, v = line.split()[:2]
        h[k.lower()] = float(v)
    return h


UNIT_LOG = []

# ---------------------------------------------------------------- tile index
tiles = []
for zf in ["ballymena_2009_dtm_1m.zip", "lurgan_2012.zip", "loughneagh_sw_2017.zip"]:
    z = zipfile.ZipFile(LID / zf)
    for name in z.namelist():
        if not name.lower().endswith(".asc") or "dsm" in name.lower():
            continue
        with z.open(name) as f:
            head = f.read(400).decode("ascii", "ignore")
        h = read_header(head)
        x0, y0 = h["xllcorner"], h["yllcorner"]
        cs = h["cellsize"]
        tiles.append({"zip": zf, "name": name, "geometry": box(x0, y0, x0 + h["ncols"] * cs, y0 + h["nrows"] * cs),
                      "cellsize": cs})
tiles = gpd.GeoDataFrame(tiles, crs=29902)
print("DTM tiles indexed:", len(tiles), tiles.groupby("zip").size().to_dict())


def load_tile(row):
    z = zipfile.ZipFile(LID / row["zip"])
    raw = z.read(row["name"]).decode("ascii", "ignore")
    lines = raw.splitlines()
    h = read_header("\n".join(lines[:6]))
    nskip = sum(1 for l in lines[:7] if l.split() and l.split()[0].lower() in
                {"ncols", "nrows", "xllcorner", "yllcorner", "xllcenter", "yllcenter", "cellsize", "nodata_value"})
    arr = np.array(" ".join(lines[nskip:]).split(), dtype=np.float32).reshape(int(h["nrows"]), int(h["ncols"]))
    nod = h.get("nodata_value", -9999)
    arr[arr == nod] = np.nan
    # Some tiles store heights in millimetres (NI has no ground above ~850 m): convert per tile
    if np.isfinite(arr).any() and np.nanmedian(arr) > 1000:
        arr = arr / 1000.0
        UNIT_LOG.append((row["zip"], row["name"]))
    mem = MemoryFile()
    ds = mem.open(driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1, dtype="float32", crs=CRS,
                  transform=from_origin(h["xllcorner"], h["yllcorner"] + h["nrows"] * h["cellsize"], h["cellsize"], h["cellsize"]),
                  nodata=np.nan)
    ds.write(arr, 1)
    return ds


def landxml(sid, line, prof_s, prof_z, name):
    xy = list(line.coords)
    segs, sta = [], 0.0
    for (x0, y0), (x1, y1) in zip(xy[:-1], xy[1:]):
        L = float(np.hypot(x1 - x0, y1 - y0))
        if L < 0.01:
            continue
        # LandXML points are "northing easting"
        segs.append(f'        <Line staStart="{sta:.3f}" length="{L:.3f}"><Start>{y0:.3f} {x0:.3f}</Start><End>{y1:.3f} {x1:.3f}</End></Line>')
        sta += L
    pvi = " ".join(f"{s_:.2f} {z_:.3f}" for s_, z_ in zip(prof_s, prof_z) if np.isfinite(z_))
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<LandXML xmlns="http://www.landxml.org/schema/LandXML-1.2" version="1.2" date="2026-11-17" time="12:00:00">
  <Units><Metric areaUnit="squareMeter" linearUnit="meter" volumeUnit="cubicMeter" temperatureUnit="celsius" pressureUnit="milliBars" angularUnit="decimal degrees" directionUnit="decimal degrees"/></Units>
  <CoordinateSystem epsgCode="29902" name="TM65 / Irish Grid"/>
  <Project name="NI road maintenance sample {sid}"/>
  <Alignments name="{sid}">
    <Alignment name="{sid} {name}" length="{sta:.3f}" staStart="0">
      <CoordGeom>
{chr(10).join(segs)}
      </CoordGeom>
      <Profile name="{sid} EG">
        <ProfSurf name="Existing ground (LiDAR DTM)">
          <PntList2D>{pvi}</PntList2D>
        </ProfSurf>
      </Profile>
    </Alignment>
  </Alignments>
</LandXML>
'''


cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902)
qa = []
for _, r in cl.iterrows():
    sid = r["sample_id"]
    half = 60 if r["type_group"] in ("motorway", "dual") else 40
    corridor = r.geometry.buffer(half, cap_style=2)
    hits = tiles[tiles.intersects(corridor)]
    if len(hits) == 0:
        qa.append({"sample_id": sid, "status": "no DTM tiles"})
        continue
    dss = [load_tile(t) for _, t in hits.iterrows()]
    mos, tr = merge(dss, nodata=np.nan)
    for d in dss:
        d.close()
    prof = {"driver": "GTiff", "height": mos.shape[1], "width": mos.shape[2], "count": 1, "dtype": "float32",
            "crs": CRS, "transform": tr, "nodata": np.nan}
    with MemoryFile() as mf:
        with mf.open(**prof) as ds:
            ds.write(mos)
            clip, ctr = mask(ds, [mapping(corridor)], crop=True, nodata=np.nan)
            # profile every 5 m
            stations = np.arange(0, r.geometry.length + 0.01, 5.0)
            xy = [r.geometry.interpolate(s_).coords[0] for s_ in stations]
            z = np.array([v[0] for v in ds.sample(xy)], dtype=float)
            # carriageway no-data share: sample a 5 m x 1 m grid inside the carriageway
            offs = np.arange(-r["width_mid"] / 2, r["width_mid"] / 2 + 0.01, 1.0)
            grid = []
            for s_ in stations:
                a_ = max(s_ - 0.5, 0); b_ = min(s_ + 0.5, r.geometry.length)
                p0, p1 = r.geometry.interpolate(a_), r.geometry.interpolate(b_)
                dx, dy = p1.x - p0.x, p1.y - p0.y
                nrm = np.hypot(dx, dy) or 1.0
                px, py = -dy / nrm, dx / nrm
                c0 = r.geometry.interpolate(s_)
                grid += [(c0.x + o * px, c0.y + o * py) for o in offs]
            zc = np.array([v[0] for v in ds.sample(grid)], dtype=float)
            nodata_cw = float(np.isnan(zc).mean())
    d = C3D / sid
    d.mkdir(exist_ok=True)
    cp = dict(prof, height=clip.shape[1], width=clip.shape[2], transform=ctr)
    with rasterio.open(d / f"{sid}_dtm.tif", "w", **cp) as dst:
        dst.write(clip)
    asc_prof = dict(cp, driver="AAIGrid", nodata=-9999.0)
    arr = np.where(np.isfinite(clip), clip, -9999.0).astype("float32")
    with rasterio.open(d / f"{sid}_dtm.asc", "w", **asc_prof) as dst:
        dst.write(arr)
    pd.DataFrame({"station_m": stations, "easting": [p[0] for p in xy], "northing": [p[1] for p in xy],
                  "z_dtm_m": z}).to_csv(d / f"{sid}_profile.csv", index=False)
    (d / f"{sid}.xml").write_text(landxml(sid, r.geometry, stations, z, r["SECTION_NAME"].split(" ", 1)[1][:60]),
                                  encoding="utf8")
    gpd.GeoDataFrame([{"sample_id": sid}], geometry=[r.geometry], crs=29902).to_file(d / f"{sid}_centreline.gpkg")
    grade = np.diff(z) / 5.0
    qa.append({"sample_id": sid, "status": "ok", "tiles": len(hits), "lidar_zip": ",".join(sorted(hits["zip"].unique())),
               "corridor_half_width_m": half, "nodata_in_carriageway_pct": 100 * nodata_cw,
               "profile_points": len(z), "profile_nan_pct": 100 * np.isnan(z).mean(),
               "z_min": np.nanmin(z), "z_max": np.nanmax(z),
               "mean_abs_grade_pct": 100 * np.nanmean(np.abs(grade)), "max_abs_grade_pct": 100 * np.nanmax(np.abs(grade))})
    print(sid, qa[-1]["tiles"], "tiles", f"no-data in carriageway {qa[-1]['nodata_in_carriageway_pct']:.1f}%",
          f"grade {qa[-1]['mean_abs_grade_pct']:.1f}%")
pd.DataFrame(qa).round(2).to_csv(OUT / "terrain_qa.csv", index=False)
pd.DataFrame(UNIT_LOG, columns=["zip", "tile"]).drop_duplicates().to_csv(OUT / "terrain_tiles_in_mm.csv", index=False)
print("tiles converted from mm:", len(set(UNIT_LOG)))
