"""Review v2 (C1): two sensitivity tests on the 70 overlay samples (mid width, base design rule), reusing geometry.py.

1. Variable-depth milling. The base rule raises the design surface until it sits on or above the fitted existing
   surface everywhere (fill only, no milling). Here the design may cut into the existing surface by up to d mm
   (planing the high side before the overlay): d = 20, 40 mm, and a balanced case where the design level is set
   so that cut equals fill in each cross-section (planing depth unlimited). Planed material is removed, not added;
   the overlay tonnage is layer + fill. The noise floor is recomputed for each rule in the same way as the base.
2. Noise floor. Every rule has its own floor, found with the null road of geometry.py (design surface plus the sample's
   own shifted residual field). For comparison, the floor of the first version (independent noise on a uniform 2.5% road)
   is kept as `factor | iid floor`.

Outputs: ../outputs/milling_noise_sensitivity.csv (per sample) and ../outputs/milling_noise_sensitivity.md
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with tabulate python milling_noise_sensitivity.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import geometry as G

OUT = G.OUT
MILL = {"no milling (base)": 0.0, "milling up to 20 mm": 0.020, "milling up to 40 mm": 0.040, "cut = fill (balanced)": None}


def regulating(offs, fit, coef, crowned, band, d):
    design = G.design_surface(offs, fit, coef, crowned, band)
    w = G.cross_weights(offs)[None, :]
    if d is None:   # level chosen so that cut volume equals fill volume in each cross-section
        design = design - (np.nansum((design - fit) * w, axis=1) / np.nansum(w * np.isfinite(fit), axis=1))[:, None]
    else:           # lower the design by up to d, but never further than needed to remove all filling
        design = design - np.minimum(d, np.nanmax(design - fit, axis=1))[:, None]
    return np.nansum(np.clip(design - fit, 0, None) * w, axis=1), np.nansum(np.clip(fit - design, 0, None) * w, axis=1)


def one(a):
    r, L, layer_t, simple_t, pub, line = a
    sid = r["sample_id"]; crowned = r["type_group"] == "single"; w = float(r["width_mid"]); rng = np.random.default_rng([20261204, int(sid[1:])])
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
        st, offs, Z = G.cross_sections(line, w, ds, ds.read(1).astype(float))
    ok = np.isfinite(Z).mean(axis=1) > 0.8; Z = Z[ok]; band, _ = G.bands(line, st[ok], r["type_group"])
    fit, coef, rms = G.fit_shape(offs, Z, crowned)
    surf = G.design_surface(offs, fit, coef, crowned, band)
    f = lambda net: (layer_t + max(0.0, net) * L * G.DENSITY) / simple_t
    row = {"sample_id": sid, "type_group": r["type_group"], "width_m": w, "resid_rms_m": rms, "ratio_tonnes_published": pub}
    for lab, d in MILL.items():
        fill, cut = regulating(offs, fit, coef, crowned, band, d)
        fl = G.null_floor(offs, surf, Z - fit, crowned, band, rng, regf=lambda o, s0, c0, cr, b: regulating(o, s0, c0, cr, b, d)[0])
        row[f"factor | {lab}"] = f(np.nanmean(fill) - fl); row[f"planing_mm | {lab}"] = 1000 * np.nanmean(cut) / w; row[f"floor_mm | {lab}"] = 1000 * fl / w
    zc = pd.Series(Z[:, np.argmin(np.abs(offs))]).interpolate(limit_direction="both").values
    Zi = zc[:, None] + ((-G.XF * np.abs(offs)) if crowned else (G.XF * offs))[None, :] + rng.normal(0, rms, Z.shape)
    fi, ci, _ = G.fit_shape(offs, Zi, crowned); fl = np.nanmean(G.design_and_regulating(offs, fi, ci, crowned, band))
    row["factor | iid floor"] = f(np.nanmean(regulating(offs, fit, coef, crowned, band, 0.0)[0]) - fl)
    return row


if __name__ == "__main__":
    s = G.s.set_index("sample_id")
    ov = pd.read_csv(OUT / "geometry_vs_simple.csv") if (OUT / "geometry_vs_simple.csv").exists() else \
        pd.read_csv(G.ROOT / "08_Comparison_Results" / "outputs" / "geometry_vs_simple.csv")
    gq = pd.read_csv(OUT / "geometry_quantities.csv")
    gq = gq[(gq["width_case"] == "mid") & (gq["treatment_key"] == "resurf")].set_index("sample_id")
    cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
    from concurrent.futures import ProcessPoolExecutor
    args = [(s.loc[i].to_dict() | {"sample_id": i}, float(gq.loc[i, "register_length_m"]), float(gq.loc[i, "geo_layer_tonnes"]), float(gq.loc[i, "simple_tonnes"]),
             float(gq.loc[i, "ratio_tonnes"]), cl.loc[i, "geometry"]) for i in ov["sample_id"]]
    with ProcessPoolExecutor(12) as ex:
        d = pd.DataFrame(ex.map(one, args))
    d.to_csv(OUT / "milling_noise_sensitivity.csv", index=False)
    fcols = [c for c in d.columns if c.startswith("factor")]
    med = d.groupby("type_group")[fcols].median().T
    med["all (median)"] = d[fcols].median()
    med["all (IQR)"] = [f"{d[c].quantile(0.25):.3f}-{d[c].quantile(0.75):.3f}" for c in fcols]
    extra = d[[c for c in d.columns if c.startswith("planing_mm") or c.startswith("floor_mm")]].median()
    md = ["# Milling and noise-floor sensitivity (70 overlay samples, mid width, base rule)", "",
          f"Check: base-rule factor recomputed here vs published, max abs difference "
          f"{(d['factor | no milling (base)'] - d['ratio_tonnes_published']).abs().max():.3f} (floor redrawn with a new seed).", "",
          "## Geometry factor (overlay tonnes / length x width x depth), median by road type", "",
          med.round(3).to_markdown(), "",
          "## Median planing depth (mm, average over the carriageway) and noise floors (mm)", "",
          extra.round(1).to_frame("median").to_markdown()]
    (OUT / "milling_noise_sensitivity.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))
