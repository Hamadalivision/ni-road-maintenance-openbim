"""
Step 05 (Day 7): geometry-derived treatment quantities from the LiDAR terrain.

This is the computation a Civil 3D corridor with Compute Materials performs, written in
Python so it is transparent and repeatable. Civil 3D (Dynamo graph) is used to confirm it.

Per sample section and width (low / mid / high):
  1. Cross-sections every 1 m along the centreline, offsets every 0.5 m across the carriageway.
  2. Fit the existing road shape per cross-section by robust least squares on the interior
     (outer 0.5 m each side excluded: mixed kerb/verge LiDAR cells), outliers trimmed at 2.5 sigma:
       single carriageway: crowned (two cross-falls meeting at the centreline)
       dual, motorway, slip, one-way, roundabout: one plane
     Smooth the fitted cross-falls along the road (11 m moving median) to suppress LiDAR noise.
  3. Design surface: standard 2.5% cross-fall (DMRB CD 109), same direction as existing,
     raised just enough to sit on or above the existing fitted surface (no cut).
     Regulating course = volume between design and existing fitted surfaces.
  4. 3D area = plan area x mean surface stretch factor sqrt(1 + gx^2 + gy^2).
  5. Residual roughness = RMS of LiDAR minus fitted shape (rutting, patches and survey noise).

Drainage rule: a single carriageway is designed as a crown (both sides falling outwards) or as one
plane. Where the fitted shape falls towards the middle from both sides (a valley, about 8% of stations)
the design takes the valid shape (crown, plane left, plane right) that needs the least regulating.

Noise floor: each sample has its own null road, which needs no regulating: its design surface (cross-falls
inside the 2-3% band, at the band edge where the real road is outside it) plus the sample's OWN residual
field (LiDAR minus fitted shape), shifted along the road by a random distance so that its spatial
correlation is kept. The null road goes through the same fitting and design steps. Whatever regulating
appears (mean of N_NULL shifts) is the noise floor, subtracted from the real estimate. A steady error
(for example a constant tilt of the terrain model) is not visible in the residuals and is not removed.

Quantities compared with the SIMPLE method of Step 04 (register length x width x depth):
  geometry tonnes = (3D area x layer depth + regulating volume, overlays only) x 2.35 t/m3
  Regulating applies to overlays (A, M resurfacing). 40 mm inlays are milled and replaced at
  constant depth, and surface dressing follows the existing shape, so they get none.

Outputs: ../outputs/geometry_quantities.csv, ../outputs/geometry_summary.md
Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with tabulate python geometry.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from scipy.ndimage import map_coordinates, median_filter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
C3D = OUT / "civil3d_inputs"
RNG = np.random.default_rng(20261121)
DENSITY = 2.35
XF = 0.025          # design cross-fall
DS, DO = 1.0, 0.5   # station and offset spacing (m)
SMOOTH = 11         # stations in moving median
EDGE = 0.5          # m excluded at each carriageway edge when fitting the shape

s = pd.read_csv(OUT / "samples.csv")
qa = pd.read_csv(OUT / "centreline_qa.csv").set_index("sample_id")
tm = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment")


def sample_dtm(ds, arr, xs, ys):
    inv = ~ds.transform
    cols, rows = inv * (xs, ys)
    z = map_coordinates(np.nan_to_num(arr, nan=-1e6), [rows - 0.5, cols - 0.5], order=1, mode="nearest")
    bad = map_coordinates(np.isnan(arr).astype(float), [rows - 0.5, cols - 0.5], order=1, mode="nearest") > 0.0
    z[bad] = np.nan
    return z


def offsets(width):
    """Offsets across the carriageway, symmetric, both edges included, spacing close to DO."""
    return np.linspace(-width / 2, width / 2, int(round(width / DO)) + 1)


def cross_weights(offs):
    """Trapezoid weights (m) to integrate across a cross-section."""
    d = offs[1] - offs[0]
    w = np.full(len(offs), d)
    w[0] = w[-1] = d / 2
    return w


def cross_sections(line, width, ds, arr):
    L = line.length
    st = np.arange(0.5, L - 0.5, DS)
    offs = offsets(width)
    pts = np.array([line.interpolate(v).coords[0] for v in st])
    ahead = np.array([line.interpolate(min(v + 0.5, L)).coords[0] for v in st])
    back = np.array([line.interpolate(max(v - 0.5, 0)).coords[0] for v in st])
    t = ahead - back
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.c_[-t[:, 1], t[:, 0]]
    X = pts[:, None, 0] + offs[None, :] * nrm[:, None, 0]
    Y = pts[:, None, 1] + offs[None, :] * nrm[:, None, 1]
    Z = sample_dtm(ds, arr, X.ravel(), Y.ravel()).reshape(X.shape)
    return st, offs, Z


CROWN_GRID = np.arange(-2.0, 2.001, 0.25)   # m, candidate crown positions relative to the OSM centreline


def basis(offs, crowned, c=0.0):
    if crowned:
        return np.c_[np.ones(len(offs)), np.minimum(offs - c, 0), np.maximum(offs - c, 0)]
    return np.c_[np.ones(len(offs)), offs]


def robust_lstsq(A, z, ok):
    """Least squares, then drop |residual| > 2.5 robust sigma (MAD, floor 2 cm) and refit."""
    if ok.sum() < A.shape[1] + 2:
        return None, np.inf
    c = np.linalg.lstsq(A[ok], z[ok], rcond=None)[0]
    res = z - A @ c
    sig = max(1.4826 * np.nanmedian(np.abs(res[ok] - np.nanmedian(res[ok]))), 0.02)
    ok2 = ok & (np.abs(res) <= 2.5 * sig)
    if ok2.sum() >= A.shape[1] + 2:
        c = np.linalg.lstsq(A[ok2], z[ok2], rcond=None)[0]
        res = z - A @ c
        return c, float(np.mean(res[ok2] ** 2))
    return c, float(np.mean(res[ok] ** 2))


def smooth_along(v):
    good = np.isfinite(v)
    if good.sum() > SMOOTH:
        sm = median_filter(np.where(good, v, np.nanmedian(v)), size=SMOOTH, mode="nearest")
        return np.where(good, sm, np.nan)
    return v


def lstsq_all(A, Z, ok):
    """robust_lstsq for all stations at once: A (stations or 1, offsets, k), Z and ok (stations, offsets)."""
    k = A.shape[2]; A = np.broadcast_to(A, Z.shape + (k,)); Z0 = np.where(np.isfinite(Z), Z, 0.0)
    ref = np.where(ok, Z0, 0).sum(1) / np.maximum(ok.sum(1), 1); Y = Z0 - ref[:, None]      # centred, for precision

    def solve(m):
        w = m.astype(float); N = np.einsum("so,soi,soj->sij", w, A, A); v = np.einsum("so,soi,so->si", w, A, Y)
        good = m.sum(1) >= k + 2
        N[~good] = np.eye(k)
        c = (np.linalg.pinv(N, rcond=1e-12, hermitian=True) @ v[..., None])[..., 0]      # least-norm solution where trimming leaves one side empty
        return c, Y - np.einsum("soi,si->so", A, c), good

    c, res, good = solve(ok)
    r = np.where(ok & good[:, None], res, np.nan)
    r[~good] = 0.0                                            # placeholder, masked below
    sig = np.maximum(1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r, axis=1, keepdims=True)), axis=1), 0.02)
    ok2 = ok & (np.abs(res) <= 2.5 * sig[:, None])
    c2, res2, good2 = solve(ok2)
    use2 = good & good2
    c = np.where(use2[:, None], c2, c); res = np.where(use2[:, None], res2, res)
    m = np.where(use2[:, None], ok2, ok)
    mse = np.where(m, res ** 2, 0).sum(1) / np.maximum(m.sum(1), 1)
    c[:, 0] += ref
    c[~good] = np.nan; mse[~good] = np.inf
    return c, mse


def fit_shape(offs, Z, crowned):
    """
    Existing road shape per cross-section.
      - Edge exclusion: the outer EDGE m each side (mixed kerb/channel/verge LiDAR cells) is not
        used for fitting; the fitted shape is evaluated across the full width.
      - Robust least squares (2.5 sigma trimming).
      - Crowned roads: the crown position is ESTIMATED (grid -2..+2 m around the OSM centreline,
        kept at least 0.5 m inside the fitted strip), because OSM centrelines can be offset from
        the true crown. Crown position and cross-falls are smoothed along the road (11 m median).
    Returns fitted surface (stations x offsets), coef [level, slopes..., crown] and interior RMS.
    """
    half = np.abs(offs).max()
    inner = np.abs(offs) <= (half - EDGE + 1e-6)
    ns = Z.shape[0]
    ok = np.isfinite(Z) & inner[None, :]
    crown = np.zeros(ns)
    if crowned:
        grid = CROWN_GRID[np.abs(CROWN_GRID) <= half - EDGE - 0.5]
        mse = np.stack([lstsq_all(basis(offs, True, c)[None], Z, ok)[1] for c in grid])
        best = mse.argmin(axis=0)
        crown = np.where(np.isfinite(mse.min(axis=0)), grid[best], np.nan)
        crown = smooth_along(crown)
        crown = np.where(np.isfinite(crown), crown, 0.0)
        o = offs[None, :] - crown[:, None]
        A = np.stack([np.ones_like(o), np.minimum(o, 0), np.maximum(o, 0)], axis=2)
    else:
        A = basis(offs, False)[None]
    k = A.shape[2]
    coef = lstsq_all(A, Z, ok)[0]
    for j in range(1, k):
        coef[:, j] = smooth_along(coef[:, j])
    # level with smoothed slopes, robust, interior only
    shape = np.einsum("soi,si->so", np.broadcast_to(A, Z.shape + (k,))[:, :, 1:], coef[:, 1:])
    lev = np.nanmedian((Z - shape)[:, inner], axis=1)
    coef[:, 0] = lev
    fit = lev[:, None] + shape
    resid = (Z - fit)[:, inner]
    coef = np.c_[coef, crown] if crowned else coef
    return fit, coef, float(np.sqrt(np.nanmean(resid ** 2)))


def design_surface(offs, fit, coef, crowned, band=(XF, XF)):
    """
    Design: cross-fall = existing clipped to band (same direction; crown kept at the fitted crown
    position), raised just enough to sit on or above the existing fitted surface everywhere.
    band=(0.025, 0.025): full correction to 2.5%. band=(0.02, 0.03): correct only outside 2-3%.
    """
    if crowned:
        c = coef[:, 3]
        sl = np.sign(coef[:, 1]) * np.clip(np.abs(coef[:, 1]), *band)   # left of crown
        sr = np.sign(coef[:, 2]) * np.clip(np.abs(coef[:, 2]), *band)   # right of crown
        sl[sl == 0] = band[0]
        sr[sr == 0] = -band[0]
        o = offs[None, :] - c[:, None]
        dshape = sl[:, None] * np.minimum(o, 0) + sr[:, None] * np.maximum(o, 0)
        val = (coef[:, 1] < 0) & (coef[:, 2] > 0)          # valley: not a valid drainage shape
        if val.any():
            up = np.broadcast_to(np.asarray(band[1], float), sl.shape)
            mag = np.clip((np.abs(coef[:, 1]) + np.abs(coef[:, 2])) / 2, band[0], up)
            best = np.full(len(sl), np.inf)
            for a, b in ((1, -1), (1, 1), (-1, -1)):       # crown, plane rising right, plane rising left
                ds = (a * mag)[:, None] * np.minimum(o, 0) + (b * mag)[:, None] * np.maximum(o, 0)
                vol = np.nansum((ds + np.nanmax(fit - ds, axis=1)[:, None] - fit) * cross_weights(offs)[None, :], axis=1)
                take = val & (vol < best)
                dshape[take] = ds[take]; best[take] = vol[take]
    else:
        sgn = np.where(coef[:, 1] >= 0, 1.0, -1.0)
        mag = np.clip(np.abs(coef[:, 1]), *band)
        dshape = (sgn * mag)[:, None] * offs[None, :]
    lift = np.nanmax(fit - dshape, axis=1)
    return dshape + lift[:, None]


def design_and_regulating(offs, fit, coef, crowned, band=(XF, XF)):
    design = design_surface(offs, fit, coef, crowned, band)
    return np.nansum(np.clip(design - fit, 0, None) * cross_weights(offs)[None, :], axis=1)   # regulating area per cross-section (m2)


# Superelevation allowance (DMRB CD 109 Rev 1, clauses 4.1-4.4, Equation 4.2): on curves the required
# cross-fall is S = V^2 / (2.828 R) %, max 7% (5% at roundabouts and slips). The register has no urban/rural flag, so the
# rural maximum is used on all links; capping S at 5% everywhere is a sensitivity test (geometry_checks.py). Where S exceeds the band, the design keeps
# the existing cross-fall up to S, so legitimate superelevation is not "corrected" into regulating.
DESIGN_SPEED = {"motorway": (120, 0.07), "dual": (100, 0.07), "single": (85, 0.07), "roundabout_slip": (50, 0.05)}
CHORD = 15.0     # m each side, for the radius estimate


def superelevation(line, stations, type_group):
    """Required superelevation (fraction) at each station from the centreline radius."""
    V, smax = DESIGN_SPEED.get(type_group, (85, 0.07))
    L = line.length
    p = lambda v: np.array(line.interpolate(float(np.clip(v, 0, L))).coords[0])
    S = np.zeros(len(stations))
    for i, v in enumerate(stations):
        a, b, c = p(v - CHORD), p(v), p(v + CHORD)
        h1 = np.arctan2(*(b - a)[::-1])
        h2 = np.arctan2(*(c - b)[::-1])
        dth = abs((h2 - h1 + np.pi) % (2 * np.pi) - np.pi)
        seg = 0.5 * (np.linalg.norm(b - a) + np.linalg.norm(c - b))
        R = seg / dth if dth > 1e-6 else np.inf
        S[i] = min(V ** 2 / (2.828 * R) / 100, smax) if np.isfinite(R) else 0.0
    return S


def bands(line, stations, type_group, curves=True):
    """(base band, full band) as (lower, upper) with per-station upper limits."""
    S = superelevation(line, stations, type_group) if curves else np.zeros(len(stations))
    return (0.02, np.maximum(0.03, S)), (XF, np.maximum(XF, S))


N_NULL = 5          # shifted-residual null roads per sample


def null_floor(offs, surf, resid, crowned, band, rng, regf=design_and_regulating, n=N_NULL):
    """Regulating (m3/m) that the method reports for a road that needs none: design surface + own residual field."""
    out = []
    ns = len(surf)
    for _ in range(n):
        k = int(rng.integers(min(SMOOTH, ns // 2), max(ns - SMOOTH, ns // 2 + 1)))
        f0, c0, _ = fit_shape(offs, surf + np.roll(resid, k, axis=0), crowned)
        out.append(np.nanmean(regf(offs, f0, c0, crowned, band)))
    return float(np.mean(out))


def run_one(line, width, crowned, ds, arr, type_group=None, null=True, seed=0):
    type_group = type_group or ("single" if crowned else "dual")
    rng = np.random.default_rng([20261222, seed])
    st, offs, Z = cross_sections(line, width, ds, arr)
    valid = np.isfinite(Z).mean(axis=1) > 0.8
    Zv = Z[valid]
    fit, coef, rms = fit_shape(offs, Zv, crowned)
    b_base, b_full = bands(line, st[valid], type_group)
    b_nc = (0.02, 0.03)
    reg = design_and_regulating(offs, fit, coef, crowned, band=b_base)              # base: 2-3% band + curves
    reg_full = design_and_regulating(offs, fit, coef, crowned, band=b_full)         # upper: full 2.5% + curves
    reg_nocurve = design_and_regulating(offs, fit, coef, crowned, band=b_nc)        # check: no curve allowance
    resid = Zv - fit
    fl = lambda b: null_floor(offs, design_surface(offs, fit, coef, crowned, b), resid, crowned, b, rng) if null else np.nan
    sup = superelevation(line, st[valid], type_group)
    # 3D stretch factor from fitted surface
    gy = np.gradient(fit, DS, axis=0)
    gx = np.gradient(fit, offs[1] - offs[0], axis=1)
    stretch = float(np.nanmean(np.sqrt(1 + gx ** 2 + gy ** 2)))
    xf = coef[:, 1:3] if crowned else coef[:, 1:2]
    return {"stations_valid": int(valid.sum()), "stations": len(st), "length_valid_m": valid.sum() * DS,
            "regulating_m3_per_m": float(np.nanmean(reg)), "regulating_full_m3_per_m": float(np.nanmean(reg_full)),
            "regulating_nocurve_m3_per_m": float(np.nanmean(reg_nocurve)),
            "floor_m3_per_m": fl(b_base), "floor_full_m3_per_m": fl(b_full), "floor_nocurve_m3_per_m": fl(b_nc),
            "share_stations_superelevated": float((sup > 0.03).mean()),
            "share_stations_valley": float(((coef[:, 1] < 0) & (coef[:, 2] > 0)).mean()) if crowned else 0.0,
            "stretch": stretch, "resid_rms_m": rms,
            "crossfall_median_pct": float(np.nanmedian(np.abs(xf)) * 100),
            "crossfall_p10_pct": float(np.nanpercentile(np.abs(xf), 10) * 100),
            "crossfall_p90_pct": float(np.nanpercentile(np.abs(xf), 90) * 100),
            "grade_mean_pct": float(np.nanmean(np.abs(np.gradient(np.nanmean(fit, axis=1), DS))) * 100),
            "crown_offset_median_m": float(np.nanmedian(coef[:, 3])) if crowned else np.nan}


def job(a):
    r, w, line = a
    with rasterio.open(C3D / r["sample_id"] / f"{r['sample_id']}_dtm.tif") as ds:
        return run_one(line, w, r["type_group"] == "single", ds, ds.read(1).astype(float), type_group=r["type_group"],
                       seed=int(r["sample_id"][1:]))


if __name__ == "__main__":
    cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
    rows = []
    from concurrent.futures import ProcessPoolExecutor
    todo = [r for _, r in s.iterrows() if not qa.loc[r["sample_id"], "use"].startswith("excluded")]
    args = [(r.to_dict(), float(r[f"width_{w}"]), cl.loc[r["sample_id"], "geometry"]) for r in todo for w in ("lo", "mid", "hi")]
    with ProcessPoolExecutor(12) as ex:
        res = iter(list(ex.map(job, args)))
    for r in todo:
            sid = r["sample_id"]; use = qa.loc[sid, "use"]
            for wlab in ["lo", "mid", "hi"]:
                w = float(r[f"width_{wlab}"]); real = next(res)
                reg_net, reg_net_full, reg_net_nc = (max(0.0, real[f"regulating{k}_m3_per_m"] - real[f"floor{k}_m3_per_m"])
                                                     for k in ("", "_full", "_nocurve"))
                L_reg = r["length_km"] * 1000
                for tkey in ["resurf", "prev"]:
                    trt = r[f"treat_{tkey}"]
                    depth = tm.loc[trt, "depth_mm"] / 1000
                    simple_area = L_reg * w
                    simple_t = simple_area * depth * DENSITY
                    # geometry: per metre from the valid stretch, scaled to the register length
                    area3d = L_reg * w * real["stretch"]
                    is_ov = trt == "structural_overlay_100mm"
                    reg_t = (reg_net * L_reg * DENSITY) if is_ov else 0.0
                    reg_t_full = (reg_net_full * L_reg * DENSITY) if is_ov else 0.0
                    reg_t_nc = (reg_net_nc * L_reg * DENSITY) if is_ov else 0.0
                    geo_t = area3d * depth * DENSITY + reg_t
                    geo_t_full = area3d * depth * DENSITY + reg_t_full
                    rows.append({"sample_id": sid, "use": use, "CLASS": r["CLASS"], "type_group": r["type_group"],
                                 "lidar_area": r["lidar_area"], "survey_year": r["survey_year"], "width_case": wlab,
                                 "width_m": w, "treatment_key": tkey, "treatment": trt, "register_length_m": L_reg,
                                 **{f"real_{k}": v for k, v in real.items()},
                                 "noise_regulating_m3_per_m": real["floor_m3_per_m"],
                                 "net_regulating_m3_per_m": reg_net, "net_regulating_full_m3_per_m": reg_net_full,
                                 "complex_geometry": real["resid_rms_m"] > 0.10,
                                 "simple_area_m2": simple_area, "geo_area3d_m2": area3d,
                                 "simple_tonnes": simple_t, "geo_layer_tonnes": area3d * depth * DENSITY,
                                 "geo_regulating_tonnes": reg_t, "geo_tonnes": geo_t,
                                 "geo_tonnes_full_correction": geo_t_full,
                                 "ratio_area": area3d / simple_area, "ratio_tonnes": geo_t / simple_t if simple_t > 0 else np.nan,
                                 "ratio_tonnes_full": geo_t_full / simple_t if simple_t > 0 else np.nan,
                                 "ratio_tonnes_nocurve": (area3d * depth * DENSITY + reg_t_nc) / simple_t if simple_t > 0 else np.nan,
                                 "batch": r.get("batch", "A: Day 6")})
            print(sid, r["type_group"], "hi width:", f"rms {real['resid_rms_m'] * 100:.1f} cm",
                  f"reg {real['regulating_m3_per_m']:.3f} floor {real['floor_m3_per_m']:.3f} m3/m", flush=True)

    g = pd.DataFrame(rows)
    g.to_csv(OUT / "geometry_quantities.csv", index=False)
    mid = g[g["width_case"] == "mid"]
    ov = mid[(mid["treatment"] == "structural_overlay_100mm")]
    md = ["# Geometry-derived quantities vs simple method (Day 7)", "",
          f"Samples analysed: {mid['sample_id'].nunique()} "
          f"(excluded, centreline not reliable: {', '.join(qa.index[qa['use'].str.startswith('excluded')])}).", "",
          "Design rule: 2.5% cross-fall (DMRB CD 109 cl. 4.1.1); base corrects only outside 2-3%; on curves the band "
          "is widened to the superelevation required by CD 109 Eq. 4.2 (S = V^2/2.828R, max 7%, 5% at roundabouts and slips).", "",
          "## Existing road shape from LiDAR (mid width)", "",
          mid[mid["treatment_key"] == "resurf"].groupby(["CLASS", "type_group"])[
              ["real_crossfall_median_pct", "real_crossfall_p10_pct", "real_crossfall_p90_pct", "real_resid_rms_m",
               "real_grade_mean_pct", "real_stretch"]].median().round(3).to_markdown(), "",
          "## Regulating course for overlays (A and M, mid width), m3 per metre of road", "",
          "Base: correct cross-fall only outside 2.0-3.0%. Upper: correct everything to 2.5%. Net = minus LiDAR-noise floor.", "",
          ov.groupby("type_group")[["real_regulating_m3_per_m", "noise_regulating_m3_per_m", "net_regulating_m3_per_m",
                                    "net_regulating_full_m3_per_m"]]
          .median().round(3).to_markdown(), "",
          "## Ratio geometry / simple, tonnes (median by stratum, mid width)", "",
          mid[mid["treatment_key"] == "resurf"].groupby(["CLASS", "type_group"]).agg(
              n=("sample_id", "nunique"), ratio_area=("ratio_area", "median"), ratio_tonnes=("ratio_tonnes", "median"),
              ratio_tonnes_full=("ratio_tonnes_full", "median"), ratio_tonnes_nocurve=("ratio_tonnes_nocurve", "median"),
              superelevated_share=("real_share_stations_superelevated", "median")).round(3).to_markdown(), "",
          "## Overlay ratio by sample batch (base rule, mid width)", "",
          ov[ov["treatment_key"] == "resurf"].groupby(["type_group", "batch"]).agg(
              n=("sample_id", "nunique"), median=("ratio_tonnes", "median"),
              p25=("ratio_tonnes", lambda x: x.quantile(0.25)), p75=("ratio_tonnes", lambda x: x.quantile(0.75))).round(3).to_markdown(), "",
          f"Complex-geometry samples (residual > 10 cm: bridges, junctions): "
          f"{', '.join(sorted(mid.loc[mid['complex_geometry'], 'sample_id'].unique()))}", "",
          "## Width sensitivity: ratio of tonnes, overlay samples", "",
          g[g["treatment"] == "structural_overlay_100mm"].pivot_table(index="type_group", columns="width_case",
                                                                       values="ratio_tonnes", aggfunc="median").round(3).to_markdown()]
    (OUT / "geometry_summary.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))
