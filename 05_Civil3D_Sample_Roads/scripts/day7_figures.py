"""
Step 05: paper figures for the geometry result (Day 7).

  fig_geometry_ratio.png      geometry / simple tonnes by stratum (overlays) with sample points
  fig_civil3d_vs_python.png   Civil 3D TIN volume vs Python regulating volume, 19 overlay samples
  fig_cross_section.png       what regulating course is: LiDAR points, existing fit, design, wedge, overlay
  fig_robustness.png          regulating vs centreline position / strip width

Run: uv run --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with matplotlib python day7_figures.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
import geometry as G

OUT = G.OUT
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
C_BAND, C_FULL, C_PT = "#2b6cb0", "#c05621", "#4a5568"
LABEL = {"motorway": "Motorway", "dual": "A dual", "roundabout_slip": "Roundabout/slip", "single": "A single"}

g = pd.read_csv(OUT / "geometry_quantities.csv")
mid = g[(g["width_case"] == "mid") & (g["treatment_key"] == "resurf")]

# ------------------------------------------------------------ 1. ratio figure
ov = mid[mid["treatment"] == "structural_overlay_100mm"]
order = ["motorway", "dual", "roundabout_slip", "single"]
fig, ax = plt.subplots(figsize=(7.4, 4.0))
for i, tg in enumerate(order):
    d = ov[ov["type_group"] == tg]
    for col, off, c, lab in [("ratio_tonnes", -0.15, C_BAND, "Correct only outside 2-3% (base)"),
                             ("ratio_tonnes_full", 0.15, C_FULL, "Correct all to 2.5% (upper)")]:
        v = d[col].values
        ax.bar(i + off, np.median(v), width=0.28, color=c, alpha=0.25, edgecolor=c,
               label=lab if i == 0 else None)
        ax.scatter(np.full(len(v), i + off) + np.random.default_rng(1).uniform(-0.07, 0.07, len(v)),
                   np.clip(v, None, 3.0), s=10, color=c, zorder=3)
        ax.text(i + off, 0.83, f"{np.median(v):.2f}", ha="center", fontsize=6.8, color=c, fontweight="bold")
bc = mid[mid["CLASS"].isin(["B", "C"])]["ratio_tonnes"]
ax.bar(len(order), np.median(bc), width=0.4, color="#718096", alpha=0.3, edgecolor="#718096")
ax.text(len(order), 0.83, f"{np.median(bc):.2f}", ha="center", fontsize=7.5, fontweight="bold")
ax.axhline(1, color="k", lw=0.8)
ax.set_xticks(range(len(order) + 1), [f"{LABEL[t]}\n(n={(ov['type_group'] == t).sum()})" for t in order] +
              [f"B and C\n40 mm inlay\n(n={len(bc)})"], fontsize=7.5)
ax.set_ylabel("Geometry tonnes / simple tonnes")
ax.set_ylim(0.8, 2.2)
ax.set_title("Asphalt for resurfacing: LiDAR geometry vs length x width x depth", fontsize=9.5)
ax.legend(frameon=False, fontsize=7.5, loc="upper right")
hi_ids = ", ".join(sorted(ov.loc[ov["ratio_tonnes"] > 2.2, "sample_id"].unique()))
ax.text(0.0, -0.40, f"Overlays: 100 mm on A roads and motorways, {ov['sample_id'].nunique()} samples, pooled median "
        f"{ov['ratio_tonnes'].median():.2f}. Bars and bold numbers = median.\n"
        f"Above the axis (bridges, junctions): {hi_ids}.\n"
        "Mid widths; LiDAR-noise floor subtracted; DMRB CD 109 cross-fall with superelevation allowance on curves.",
        transform=ax.transAxes, fontsize=6.6, color="#4a5568")
fig.tight_layout()
fig.savefig(FIG / "fig_geometry_ratio.png", dpi=300)
plt.close(fig)

# ------------------------------------------------------- 2. Civil 3D vs Python
r = pd.read_csv(OUT / "civil3d_inputs" / "c3d_results.csv")
b = pd.read_csv(OUT / "civil3d_inputs" / "c3d_batch.csv")
d = r.drop(columns=["py_regulating_m3", "py_net_design_minus_raw_m3"]).merge(b, on="sample_id")
fig, ax = plt.subplots(figsize=(3.6, 3.6))
cols = {"motorway": "#2c5282", "dual": "#2f855a", "roundabout_slip": "#b7791f", "single": "#9b2c2c"}
for tg, dd in d.groupby("type_group"):
    ax.scatter(dd["py_net_design_minus_raw_m3"], dd["net_m3"], s=22, color=cols[tg], label=LABEL[tg], zorder=3)
lim = [20, 4000]
ax.plot(lim, lim, color="k", lw=0.8, ls="--", label="1:1")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("Python volume, design minus LiDAR (m$^3$)")
ax.set_ylabel("Civil 3D TIN volume (m$^3$)")
rr = pearsonr(d["py_net_design_minus_raw_m3"], d["net_m3"]).statistic
ax.text(0.04, 0.96, f"19 samples\nr = {rr:.4f}\nCivil 3D total / Python total = {d['net_m3'].sum() / d['py_net_design_minus_raw_m3'].sum():.3f}",
        transform=ax.transAxes, va="top", fontsize=7.5)
ax.legend(frameon=False, fontsize=7, loc="lower right")
ax.set_title("Civil 3D check of regulating volumes", fontsize=9.5)
fig.tight_layout()
fig.savefig(FIG / "fig_civil3d_vs_python.png", dpi=300)
plt.close(fig)

# ------------------------------------------------------------ 3. cross-section
s = pd.read_csv(OUT / "samples.csv").set_index("sample_id")
cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=False)
for ax, sid in zip(axes, ["S16", "S01"]):
    r_ = s.loc[sid]
    crowned = r_["type_group"] == "single"
    w = float(r_["width_mid"])
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
        arr = ds.read(1).astype(float)
        st, offs, Z = G.cross_sections(cl.loc[sid, "geometry"], w, ds, arr)
    valid = np.isfinite(Z).mean(axis=1) > 0.8
    Z = Z[valid]
    fit, coef, _ = G.fit_shape(offs, Z, crowned)
    band = G.bands(cl.loc[sid, "geometry"], st[valid], r_["type_group"])[0]
    design = G.design_surface(offs, fit, coef, crowned, band=band)
    reg = np.nansum(np.clip(design - fit, 0, None) * G.cross_weights(offs)[None, :], axis=1)
    rms_i = np.sqrt(np.nanmean((Z - fit) ** 2, axis=1))
    clean = np.where(rms_i <= np.nanpercentile(rms_i, 30))[0]   # clean LiDAR slices only (no vehicles, gaps)
    i = int(clean[np.argsort(reg[clean])[int(0.6 * len(clean))]])   # typical (60th percentile) clean slice
    base = np.nanmin(fit[i])
    mm = lambda z: (z - base) * 1000
    ax.scatter(offs, mm(Z[i]), s=9, color="#718096", label="LiDAR DTM (1 m)", zorder=3)
    ax.plot(offs, mm(fit[i]), color="#2d3748", lw=1.4, label="Existing surface (fitted)")
    ax.fill_between(offs, mm(fit[i]), mm(design[i]), color="#ed8936", alpha=0.55, label="Regulating course")
    ax.fill_between(offs, mm(design[i]), mm(design[i]) + 100, color="#2b6cb0", alpha=0.35, label="100 mm overlay")
    ax.plot(offs, mm(design[i]), color="#c05621", lw=1.2)
    edge = w / 2 - G.EDGE
    for x0, x1 in [(-w / 2 - 0.3, -edge), (edge, w / 2 + 0.3)]:
        ax.axvspan(x0, x1, color="#e2e8f0", zorder=0, label="Edge strip, not fitted" if x0 < 0 else None)
    xf = np.abs(coef[i, 1:3] if crowned else coef[i, 1:2]) * 100
    if crowned:
        ax.axvline(coef[i, 3], color="#c05621", lw=0.8, ls=":")
        ax.text(coef[i, 3], 0.99, " fitted crown", transform=ax.get_xaxis_transform(), fontsize=6.5,
                color="#c05621", va="top")
    ax.set_title(f"{sid}: {r_['SECTION_NAME'].split(' ', 1)[1].split(':')[0].title()} "
                 f"({'crowned' if crowned else 'one-way'}), existing cross-fall {', '.join(f'{v:.1f}%' for v in xf)}",
                 fontsize=7.8)
    ax.set_xlabel("Offset from centreline (m)")
    ax.set_ylabel("Height above lowest point (mm)")
    ax.text(0.02, 0.95, f"regulating {reg[i] / w * 1000:.0f} mm average", transform=ax.transAxes, fontsize=7.2, va="top")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=6.8)
fig.suptitle("Why overlays need more asphalt than length x width x depth: restoring cross-fall", fontsize=9.5)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(FIG / "fig_cross_section.png", dpi=300)
plt.close(fig)

# ------------------------------------------------------------- 4. robustness
rb = pd.read_csv(OUT / "robustness_centreline.csv")
order_c = ["base", "central 60% strip", "shift -1.5 m", "shift +1.5 m"]
fig, ax = plt.subplots(figsize=(4.6, 3.0))
data = [rb[rb["case"] == c]["regulating_mm"].clip(upper=150).values for c in order_c]
ax.boxplot(data, tick_labels=["OSM centreline\n(base)", "Central 60%\nstrip", "Shift\n-1.5 m", "Shift\n+1.5 m"],
           showfliers=True, medianprops={"color": "#c05621"})
ax.axhline(np.median(data[0]) * 0.6, ls=":", color="#2b6cb0", lw=1)
ax.text(1.35, 48, "dotted line: expected for\na pure cross-fall wedge\n(base x 0.6)", fontsize=6.8, color="#2b6cb0")
ax.set_ylabel("Regulating, average mm (clipped at 150)")
ax.set_title("Sensitivity to centreline position (A and M samples)", fontsize=9.5)
fig.tight_layout()
fig.savefig(FIG / "fig_robustness.png", dpi=300)
plt.close(fig)
print("figures written to", FIG)
