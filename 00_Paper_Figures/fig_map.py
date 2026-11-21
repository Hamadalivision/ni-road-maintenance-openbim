"""
Paper Figure 2: classified A, B and C sections coloured by probability of Poor (2024/25), council boundaries,
LiDAR sample roads, scale bar and north arrow.
Run: uv run --with pandas --with geopandas --with pyogrio --with matplotlib python fig_map.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

P = Path(__file__).resolve().parents[1]
sec = pd.read_csv(P / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False,
                  usecols=["CLASS", "easting", "northing", "length_km", "p_poor"])
sec = sec[sec["CLASS"].isin(["A", "B", "C"]) & sec["easting"].notna() & sec["p_poor"].notna()].sort_values("p_poor")
lgd = gpd.read_file(P / "01_Data_Collection" / "inputs" / "osni_boundaries" / "lgd_2012.geojson").to_crs(29902)
smp = pd.read_csv(P / "05_Civil3D_Sample_Roads" / "outputs" / "samples.csv")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(7.4, 6.2))
lgd.plot(ax=ax, facecolor="#f4f4f2", edgecolor="#9a9a9a", linewidth=0.5, zorder=0)
sc = ax.scatter(sec["easting"], sec["northing"], c=sec["p_poor"], s=np.clip(sec["length_km"] * 5, 1.5, 22),
                cmap="RdYlGn_r", vmin=0, vmax=1, linewidths=0, zorder=2)
ax.scatter(smp["easting"], smp["northing"], marker="^", s=26, facecolor="none", edgecolor="#1a1a1a", linewidths=0.8,
           zorder=3, label=f"LiDAR sample roads (n = {len(smp)})")
cb = fig.colorbar(sc, ax=ax, shrink=0.72, pad=0.01)
cb.set_label("Probability of Poor condition, 2024/25")
x0, x1, y0, y1 = lgd.total_bounds[0], lgd.total_bounds[2], lgd.total_bounds[1], lgd.total_bounds[3]
ax.set_xlim(x0 - 5000, x1 + 5000)
ax.set_ylim(y0 - 5000, y1 + 5000)
ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
for s in ax.spines.values():
    s.set_visible(False)
# scale bar 50 km
sx, sy = x0 + 3000, y0 + 3000
ax.plot([sx, sx + 50000], [sy, sy], color="k", lw=2.5, solid_capstyle="butt")
ax.plot([sx, sx + 25000], [sy, sy], color="w", lw=1.2, solid_capstyle="butt")
for d, lab in [(0, "0"), (25000, "25"), (50000, "50 km")]:
    ax.text(sx + d, sy + 2500, lab, ha="center", va="bottom", fontsize=8)
# north arrow
nx, ny = x1 - 6000, y1 - 22000
ax.annotate("N", xy=(nx, ny + 16000), xytext=(nx, ny), ha="center", va="center", fontsize=11, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color="k", lw=1.5))
ax.legend(loc="lower right", frameon=False, fontsize=8)
ax.text(x0 - 4000, y1 + 3000, "Irish Grid (EPSG:29902); council boundaries: OSNI (LGD 2012)", fontsize=7, color="#555555")
fig.tight_layout()
out = Path(__file__).resolve().parent / "fig_map.png"
fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.05)
print("written", out)
