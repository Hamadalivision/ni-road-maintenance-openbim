"""
Step 05 (Day 7): export inputs for the Civil 3D check of the regulating volumes.

For each overlay sample (A and M roads, not excluded) writes to civil3d_inputs/<sid>/:
  <sid>_design_points.csv   x, y, z of the design surface (2.5% cross-fall within the
                            2-3% tolerance band, on or above the existing shape), 1 m x 0.5 m grid
  <sid>_boundary.csv        carriageway outline (left edge forward, right edge back)
  <sid>_alignment_xy.csv    centreline vertices, for the Civil 3D alignment
and a batch list civil3d_inputs/c3d_batch.csv with the Python regulating volume to compare.

Civil 3D then builds: EG surface from <sid>_dtm.asc clipped to the boundary, design surface from
the points, a TIN volume surface between them, and reports fill and cut volumes. Civil 3D's net
volume (fill - cut) over the carriageway should match the Python regulating volume.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import geometry as G

OUT = G.OUT
s = pd.read_csv(OUT / "samples.csv")
qa = pd.read_csv(OUT / "centreline_qa.csv").set_index("sample_id")
cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
batch = []
for _, r in s[s["CLASS"].isin(["A", "M"])].iterrows():
    sid = r["sample_id"]
    if qa.loc[sid, "use"].startswith("excluded"):
        continue
    line = cl.loc[sid, "geometry"]
    w = float(r["width_mid"])
    crowned = r["type_group"] == "single"
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
        arr = ds.read(1).astype(float)
        L = line.length
        st = np.arange(0.5, L - 0.5, G.DS)
        offs = np.arange(-w / 2, w / 2 + 1e-6, G.DO)
        pts = np.array([line.interpolate(v).coords[0] for v in st])
        ah = np.array([line.interpolate(min(v + 0.5, L)).coords[0] for v in st])
        bk = np.array([line.interpolate(max(v - 0.5, 0)).coords[0] for v in st])
        t = ah - bk
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        nrm = np.c_[-t[:, 1], t[:, 0]]
        X = pts[:, None, 0] + offs[None, :] * nrm[:, None, 0]
        Y = pts[:, None, 1] + offs[None, :] * nrm[:, None, 1]
        Z = G.sample_dtm(ds, arr, X.ravel(), Y.ravel()).reshape(X.shape)
    valid = np.isfinite(Z).mean(axis=1) > 0.8
    X, Y, Z = X[valid], Y[valid], Z[valid]
    fit, coef, rms = G.fit_shape(offs, Z, crowned)
    design = G.design_surface(offs, fit, coef, crowned, band=(0.02, 0.03))
    reg_py = float(np.nansum(np.clip(design - fit, 0, None)) * G.DO * G.DS)
    net_vs_raw = float(np.nansum(design - Z) * G.DO * G.DS)     # what Civil 3D's net volume measures
    d = G.C3D / sid
    pd.DataFrame({"x": X.ravel(), "y": Y.ravel(), "z": design.ravel()}).dropna().round(3).to_csv(
        d / f"{sid}_design_points.csv", index=False)
    left = np.c_[X[:, 0], Y[:, 0]]
    right = np.c_[X[:, -1], Y[:, -1]]
    ring = np.vstack([left, right[::-1], left[:1]])
    pd.DataFrame(ring, columns=["x", "y"]).round(3).to_csv(d / f"{sid}_boundary.csv", index=False)
    pd.DataFrame(list(line.coords), columns=["x", "y"]).round(3).to_csv(d / f"{sid}_alignment_xy.csv", index=False)
    batch.append({"sample_id": sid, "class": r["CLASS"], "type_group": r["type_group"], "width_m": w,
                  "valid_length_m": valid.sum() * G.DS, "py_regulating_m3": reg_py,
                  "py_net_design_minus_raw_m3": net_vs_raw, "folder": str(d)})
    print(sid, f"{reg_py:.0f} m3 regulating over {valid.sum()} m")
pd.DataFrame(batch).round(2).to_csv(G.C3D / "c3d_batch.csv", index=False)
print("batch rows:", len(batch))
