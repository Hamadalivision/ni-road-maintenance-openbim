"""
Step 05: prepare 3D scenes of sample roads for Blender renders (paper figures).

For each chosen sample (and a window along it) writes outputs/render/<name>.npz with
  terrain_v, terrain_f   LiDAR DTM (1 m) around the road, local coordinates (m)
  road_v, road_f, road_c carriageway surface (fitted existing shape, 1 m x 0.5 m) and per-vertex
                         regulating thickness (design minus existing, mm) under the band rule
Coordinates are shifted to a local origin; heights keep metres (exaggeration is applied in Blender).

Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy python render_prep.py
Then: blender -b --python render_blender.py
"""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import shapely
from shapely.ops import substring
import geometry as G

OUT = G.OUT / "render"
OUT.mkdir(exist_ok=True)
SCENES = [  # name, sample, start m, end m (None = whole), terrain margin m
    ("S12_roundabout", "S12", 0, None, 25),
    ("S01_M2_motorway", "S01", 300, 600, 25),
    ("S13_A_single", "S13", 900, 1200, 25),
]
s = pd.read_csv(G.OUT / "samples.csv").set_index("sample_id")
cl = gpd.read_file(G.OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")


def grid_faces(nr, nc, ok):
    """Quad faces for an nr x nc vertex grid, keeping quads whose 4 corners are valid."""
    idx = np.arange(nr * nc).reshape(nr, nc)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    q = np.stack([a, b, c, d], -1).reshape(-1, 4)
    okv = ok.ravel()
    return q[okv[q].all(1)]


for name, sid, a, b, margin in SCENES:
    r = s.loc[sid]
    crowned = r["type_group"] == "single"
    w = float(r["width_mid"])
    full = cl.loc[sid, "geometry"]
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
        arr = ds.read(1).astype(float)
        # quantities on the whole sample (so crown/cross-fall smoothing matches the paper numbers)
        st, offs, Z = G.cross_sections(full, w, ds, arr)
        L = full.length
        pts = np.array([full.interpolate(v).coords[0] for v in st])
        ah = np.array([full.interpolate(min(v + 0.5, L)).coords[0] for v in st])
        bk = np.array([full.interpolate(max(v - 0.5, 0)).coords[0] for v in st])
        t = ah - bk
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        nrm = np.c_[-t[:, 1], t[:, 0]]
        X = pts[:, None, 0] + offs[None, :] * nrm[:, None, 0]
        Y = pts[:, None, 1] + offs[None, :] * nrm[:, None, 1]
        valid = np.isfinite(Z).mean(axis=1) > 0.8
        fit, coef, _ = G.fit_shape(offs, Z[valid], crowned)
        design = G.design_surface(offs, fit, coef, crowned, band=G.bands(full, st[valid], r["type_group"])[0])
        F = np.full(Z.shape, np.nan); D = np.full(Z.shape, np.nan)
        F[valid] = fit; D[valid] = design
        reg = np.clip(D - F, 0, None) * 1000      # mm
        # window
        bb = b if b is not None else L
        win = (st >= a) & (st <= bb) & valid
        X, Y, F, reg = X[win], Y[win], F[win], reg[win]
        # terrain window: DTM cells within `margin` of the window centreline
        part = substring(full, a, bb)
        x0, y0, x1, y1 = part.buffer(margin).bounds
        r0, c0 = ds.index(x0, y1)
        r1, c1 = ds.index(x1, y0)
        r0, c0 = max(r0, 0), max(c0, 0)
        tz = arr[r0:r1 + 1, c0:c1 + 1].copy()
        nod = ds.nodata
        bad = ~np.isfinite(tz) | (tz < -100) | ((tz == nod) if nod is not None else False)
        if np.nanmedian(tz[~bad]) > 1000:       # some tiles are in mm
            tz = tz / 1000.0
        tz[bad] = np.nan
        rows, cols = np.mgrid[r0:r0 + tz.shape[0], c0:c0 + tz.shape[1]]
        tx, ty = rasterio.transform.xy(ds.transform, rows.ravel(), cols.ravel())
        tx = np.asarray(tx).reshape(tz.shape); ty = np.asarray(ty).reshape(tz.shape)
        # keep a clean corridor around the road and cut the terrain out under the carriageway
        keep = shapely.contains_xy(part.buffer(margin), tx, ty) & ~shapely.contains_xy(part.buffer(w / 2 - 0.25), tx, ty)
        tz[~keep] = np.nan
    ox, oy, oz = float(np.nanmean(X)), float(np.nanmean(Y)), float(np.nanmin(F))
    tv = np.c_[tx.ravel() - ox, ty.ravel() - oy, np.nan_to_num(tz.ravel() - oz)]
    tf = grid_faces(*tz.shape, np.isfinite(tz))
    rv = np.c_[X.ravel() - ox, Y.ravel() - oy, np.nan_to_num(F.ravel() - oz)]
    rf = grid_faces(*F.shape, np.isfinite(F))
    np.savez_compressed(OUT / f"{name}.npz", terrain_v=tv, terrain_f=tf, road_v=rv, road_f=rf,
                        road_c=np.nan_to_num(reg.ravel()), width=w, crowned=crowned)
    print(name, "terrain", tz.shape, len(tf), "faces; road", F.shape, len(rf), "faces;",
          f"regulating mean {np.nanmean(reg):.1f} mm, p95 {np.nanpercentile(reg, 95):.0f} mm")
