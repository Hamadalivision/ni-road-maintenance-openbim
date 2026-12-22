"""Review v2 (C1): two sensitivity tests on the 70 overlay samples (mid width, base design rule), reusing geometry.py.

1. Variable-depth milling. The base rule raises the design surface until it sits on or above the fitted existing
   surface everywhere (fill only, no milling). Here the design may cut into the existing surface by up to d mm
   (planing the high side before the overlay): d = 20, 40 mm, and a balanced case where the design level is set
   so that cut equals fill in each cross-section (planing depth unlimited). Planed material is removed, not added;
   the overlay tonnage is layer + fill. The noise floor is recomputed for each rule in the same way as the base.
2. Spatially correlated DTM error. The noise floor of the base method adds independent noise to a perfect road.
   Here the synthetic road gets a Gaussian random field with the same standard deviation (the sample's residual
   RMS) and a correlation length of 2, 5 or 10 m (station and offset), which keeps tilts across the carriageway
   that independent noise averages out. Reported: spurious regulating (noise floor) and the resulting factor.

Outputs: ../outputs/milling_noise_sensitivity.csv (per sample) and ../outputs/milling_noise_sensitivity.md
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with tabulate python milling_noise_sensitivity.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from scipy.ndimage import gaussian_filter
import geometry as G

OUT = G.OUT
RNG = np.random.default_rng(20261204)
MILL = {"no milling (base)": 0.0, "milling up to 20 mm": 0.020, "milling up to 40 mm": 0.040, "cut = fill (balanced)": None}
CORR = [2.0, 5.0, 10.0]


def regulating(offs, fit, coef, crowned, band, d):
    design = G.design_surface(offs, fit, coef, crowned, band)
    w = G.cross_weights(offs)[None, :]
    if d is None:   # level chosen so that cut volume equals fill volume in each cross-section
        design = design - (np.nansum((design - fit) * w, axis=1) / np.nansum(w * np.isfinite(fit), axis=1))[:, None]
    else:
        design = design - d
    return np.nansum(np.clip(design - fit, 0, None) * w, axis=1), np.nansum(np.clip(fit - design, 0, None) * w, axis=1)


def grf(shape, sigma, corr_m):
    """Gaussian random field on the station (1 m) x offset (0.5 m) grid with the given sd and correlation length."""
    z = gaussian_filter(RNG.normal(0, 1, shape), sigma=(corr_m / G.DS, corr_m / G.DO), mode="wrap")
    return z / z.std() * sigma


def run(line, width, crowned, ds, arr, type_group, noise=None, sigma=None):
    st, offs, Z = G.cross_sections(line, width, ds, arr)
    if noise is not None:
        zc = pd.Series(Z[:, np.argmin(np.abs(offs))]).interpolate(limit_direction="both").values
        shape = (-G.XF * np.abs(offs)) if crowned else (G.XF * offs)
        eps = RNG.normal(0, sigma, Z.shape) if noise == "iid" else grf(Z.shape, sigma, noise)
        Z = zc[:, None] + shape[None, :] + eps
    valid = np.isfinite(Z).mean(axis=1) > 0.8
    fit, coef, rms = G.fit_shape(offs, Z[valid], crowned)
    b_base, _ = G.bands(line, st[valid], type_group)
    out = {"rms": rms}
    for lab, d in MILL.items():
        fill, cut = regulating(offs, fit, coef, crowned, b_base, d)
        out[lab] = (float(np.nanmean(fill)), float(np.nanmean(cut)))
    return out


if __name__ == "__main__":
    s = G.s.set_index("sample_id")
    ov = pd.read_csv(OUT / "geometry_vs_simple.csv") if (OUT / "geometry_vs_simple.csv").exists() else \
        pd.read_csv(G.ROOT / "08_Comparison_Results" / "outputs" / "geometry_vs_simple.csv")
    gq = pd.read_csv(OUT / "geometry_quantities.csv")
    gq = gq[(gq["width_case"] == "mid") & (gq["treatment_key"] == "resurf")].set_index("sample_id")
    cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
    rows = []
    for sid in ov["sample_id"]:
        r = s.loc[sid]; q = gq.loc[sid]
        crowned = r["type_group"] == "single"
        w = float(r["width_mid"]); L = float(q["register_length_m"])
        with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
            arr = ds.read(1).astype(float)
            real = run(cl.loc[sid, "geometry"], w, crowned, ds, arr, r["type_group"])
            iid = run(cl.loc[sid, "geometry"], w, crowned, ds, arr, r["type_group"], noise="iid", sigma=real["rms"])
            cor = {c: run(cl.loc[sid, "geometry"], w, crowned, ds, arr, r["type_group"], noise=c, sigma=real["rms"]) for c in CORR}
        layer_t = float(q["geo_layer_tonnes"]); simple_t = float(q["simple_tonnes"])
        row = {"sample_id": sid, "type_group": r["type_group"], "width_m": w, "resid_rms_m": real["rms"],
               "ratio_tonnes_published": float(q["ratio_tonnes"])}
        for lab in MILL:
            net = max(0.0, real[lab][0] - iid[lab][0])
            row[f"factor | {lab}"] = (layer_t + net * L * G.DENSITY) / simple_t
            row[f"planing_mm | {lab}"] = 1000 * real[lab][1] / w
        base = "no milling (base)"
        row["floor_mm | iid"] = 1000 * iid[base][0] / w
        for c in CORR:
            row[f"floor_mm | corr {c:g} m"] = 1000 * cor[c][base][0] / w
            net = max(0.0, real[base][0] - cor[c][base][0])
            row[f"factor | corr floor {c:g} m"] = (layer_t + net * L * G.DENSITY) / simple_t
        rows.append(row)
        print(sid, r["type_group"], {k: round(v, 3) for k, v in row.items() if k.startswith("factor")})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "milling_noise_sensitivity.csv", index=False)
    fcols = [c for c in d.columns if c.startswith("factor")]
    med = d.groupby("type_group")[fcols].median().T
    med["all (median)"] = d[fcols].median()
    med["all (IQR)"] = [f"{d[c].quantile(0.25):.3f}-{d[c].quantile(0.75):.3f}" for c in fcols]
    extra = d[[c for c in d.columns if c.startswith("planing_mm") or c.startswith("floor_mm")]].median()
    md = ["# Review v2: milling and correlated-noise sensitivity (70 overlay samples, mid width, base rule)", "",
          f"Check: base-rule factor recomputed here vs published, max abs difference "
          f"{(d['factor | no milling (base)'] - d['ratio_tonnes_published']).abs().max():.3f} (noise floor redrawn with a new seed).", "",
          "## Geometry factor (overlay tonnes / length x width x depth), median by road type", "",
          med.round(3).to_markdown(), "",
          "## Median planing depth (mm, average over the carriageway) and noise floors (mm)", "",
          extra.round(1).to_frame("median").to_markdown()]
    (OUT / "milling_noise_sensitivity.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))
