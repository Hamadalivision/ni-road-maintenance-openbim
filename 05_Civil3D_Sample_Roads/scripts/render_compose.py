"""
Step 05: compose the Blender renders into one paper figure with a colour bar.
Run after render_blender.py:  uv run --with matplotlib --with numpy python render_compose.py
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize

R = Path(__file__).resolve().parent.parent / "outputs" / "render"
FIG = R.parent / "figures"
STOPS = [(0, (0.80, 0.80, 0.80)), (10, (1.00, 0.93, 0.60)), (30, (0.99, 0.60, 0.25)),
         (60, (0.85, 0.20, 0.10)), (100, (0.45, 0.00, 0.05))]     # same as render_blender.py
cm = LinearSegmentedColormap.from_list("reg", [(v / 100, c) for v, c in STOPS])
panels = [("S12_roundabout", "(a) S12 roundabout, A road (whole sample)"),
          ("S01_M2_motorway", "(b) S01 M2 Ballymena Bypass, 300 m"),
          ("S13_A_single", "(c) S13 A single carriageway, 300 m")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.75))
for ax, (nm, title) in zip(axes, panels):
    ax.imshow(plt.imread(R / f"{nm}_raw.png"))
    ax.set_title(title, fontsize=7.5, loc="left")
    ax.axis("off")
cax = fig.add_axes([0.30, 0.19, 0.40, 0.03])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, 100), cmap=cm), cax=cax, orientation="horizontal")
cb.ax.set_title("Regulating course to restore cross-fall (mm), band rule", fontsize=7)
cb.ax.tick_params(labelsize=6.5)
fig.text(0.01, 0.015, "Blender renders of LiDAR DTM (1 m, green, 3x vertical exaggeration) and the fitted carriageway surface.",
         fontsize=6, color="#4a5568")
fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.33, wspace=0.03)
fig.savefig(FIG / "fig_render_3d.png", dpi=300)
print("written", FIG / "fig_render_3d.png")
