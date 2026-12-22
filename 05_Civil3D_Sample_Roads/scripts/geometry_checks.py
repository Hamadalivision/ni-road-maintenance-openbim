"""Tests of the geometry factor on the 70 overlay samples (mid width, base rule).

1. Null test: uniform roads at 2.0, 2.5 and 3.0% cross-fall (they need no regulating) with each sample's own residual
   field. The full method, floor included, should return 1.00. The column `raw` shows the factor without the floor.
2. Known-truth test: the sample's fitted shape smoothed over 101 m is taken as the true road, its own residual field is
   added back, and the recovered factor is compared with the true one.
3. Steady errors that the residuals cannot show: a constant tilt of the terrain model (+-0.25, +-0.5% cross-fall) and
   flattening of the crown by averaging the surface over 1 or 2 m across the road.
4. Other choices: superelevation capped at 5%, 51 m smoothing, samples with at least 85% LiDAR cover, no floor.
Outputs: ../outputs/geometry_checks.csv, geometry_checks_samples.csv, geometry_checks.md
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with tabulate python geometry_checks.py
"""
import warnings; warnings.filterwarnings("ignore")
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from scipy.ndimage import median_filter, uniform_filter1d
import geometry as G
D = 0.10


def f_of(offs, Z, crowned, b, W, rng, floor=True, stretch=1.0):
    fit, coef, _ = G.fit_shape(offs, Z, crowned)
    r = float(np.nanmean(G.design_and_regulating(offs, fit, coef, crowned, b)))
    fl = G.null_floor(offs, G.design_surface(offs, fit, coef, crowned, b), Z - fit, crowned, b, rng, n=3) if floor else 0.0
    return stretch + max(0.0, r - fl) / (W * D), stretch + r / (W * D)


def one(a):
    r, line = a; sid = r["sample_id"]; cr = r["type_group"] == "single"; W = float(r["width_mid"]); rng = np.random.default_rng([7, int(sid[1:])])
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds: st, o, Z = G.cross_sections(line, W, ds, ds.read(1).astype(float))
    ok = np.isfinite(Z).mean(1) > .8; Z = Z[ok]; b, _ = G.bands(line, st[ok], r["type_group"])
    fit, coef, _ = G.fit_shape(o, Z, cr); E = Z - fit; ns = len(Z); out = {"sample_id": sid, "type_group": r["type_group"], "CLASS": r["CLASS"], "cover": ok.sum() / (r["length_km"] * 1000)}
    sh = lambda: np.roll(E, int(rng.integers(min(11, ns // 2), max(ns - 11, ns // 2 + 1))), axis=0)
    out["base"], out["no floor"] = f_of(o, Z, cr, b, W, rng)
    shape = lambda x: (-x * np.abs(o) if cr else x * o)[None, :]
    for x in (.02, .025, .03): out[f"null {x:.1%}"], out[f"null {x:.1%} raw"] = f_of(o, shape(x) + sh(), cr, b, W, rng)
    # known truth
    c = coef.copy()
    for j in range(1, 3 if cr else 2): c[:, j] = median_filter(np.where(np.isfinite(c[:, j]), c[:, j], np.nanmedian(c[:, j])), 101, mode="nearest")
    ot = o[None, :] - (c[:, 3][:, None] if cr else 0)
    T = c[:, :1] + (c[:, 1:2] * np.minimum(ot, 0) + c[:, 2:3] * np.maximum(ot, 0) if cr else c[:, 1:2] * ot)
    out["truth"] = 1 + float(np.nanmean(G.design_and_regulating(o, T, c, cr, b))) / (W * D)
    out["recovered"], out["recovered raw"] = f_of(o, T + sh(), cr, b, W, rng)
    for t in (-.005, -.0025, .0025, .005): out[f"tilt {t:+.2%}"] = f_of(o, Z + t * o[None, :], cr, b, W, rng)[0]
    if cr:
        s = np.arange(-W / 2 - 2, W / 2 + 2.001, .05)
        for m in (1, 2): out[f"crown averaged over {m} m"] = f_of(o, np.interp(o, s, uniform_filter1d(-.025 * np.abs(s), int(m / .05)))[None, :] + 0 * E, True, (.02, np.full(ns, .03)), W, rng, floor=False)[0]
    S = G.superelevation(line, st[ok], r["type_group"]); out["superelevation cap 5%"] = f_of(o, Z, cr, (.02, np.clip(S, .03, .05)), W, rng)[0]
    G.SMOOTH = 51; out["51 m smoothing"] = f_of(o, Z, cr, b, W, rng)[0]; G.SMOOTH = 11
    return out


if __name__ == "__main__":
    ov = pd.read_csv(G.OUT / "geometry_quantities.csv"); ov = ov[(ov.width_case == "mid") & (ov.treatment_key == "resurf") & (ov.treatment == "structural_overlay_100mm")].sample_id
    cl = gpd.read_file(G.OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
    with ProcessPoolExecutor(12) as ex: d = pd.DataFrame(ex.map(one, [(r.to_dict(), cl.loc[r.sample_id, "geometry"]) for _, r in G.s[G.s.sample_id.isin(ov)].iterrows()]))
    d.round(5).to_csv(G.OUT / "geometry_checks_samples.csv", index=False)
    cols = [c for c in d.columns if c not in ("sample_id", "type_group", "CLASS", "cover")]
    t = d.groupby("type_group")[cols].median().T; t["pooled"] = d[cols].median()
    hi = d[d.cover >= .85]; row = hi.groupby("type_group")["base"].median(); row["pooled"] = hi["base"].median(); t.loc[f"cover >= 85% (n = {len(hi)})"] = row
    rb = d[(d.type_group == "roundabout_slip") & (d.CLASS == "A")]; t.loc["roundabouts and slips on A roads (n = 3)"] = pd.Series({"roundabout_slip": rb["base"].median()})
    t.round(4).to_csv(G.OUT / "geometry_checks.csv")
    e = d["recovered"] - d["truth"]; m = f"# Geometry checks ({len(d)} overlay samples)\n\nMedian factor by road type.\n\n{t.round(3).to_markdown()}\n\nKnown-truth test, recovered minus true: median {e.median():+.3f}, IQR {e.quantile(.25):+.3f} to {e.quantile(.75):+.3f}; without the floor {(d['recovered raw'] - d['truth']).median():+.3f}.\nLiDAR cover: median {d.cover.median():.1%}, minimum {d.cover.min():.1%}, {(d.cover < .8).sum()} samples below 80%.\n"
    (G.OUT / "geometry_checks.md").write_text(m, encoding="utf8"); print(m)
