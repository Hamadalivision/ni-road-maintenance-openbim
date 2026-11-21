"""
Paper Figure 1: the portfolio-to-section openBIM pipeline (all stages done).
Run: uv run --with matplotlib python make_workflow.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7.2, 4.3))
ax.set_xlim(0, 100); ax.set_ylim(0, 62); ax.axis("off")
C = {"net": "#2b6cb0", "sec": "#2f855a", "geo": "#c05621", "plan": "#718096"}


def box(x, y, w, h, title, body, col, planned=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc=col + "18", ec=col, lw=1.2, ls="--" if planned else "-"))
    ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.6, fontweight="bold", color=col)
    ax.text(x + w / 2, y + h - 6.2, body, ha="center", va="top", fontsize=7.3, color="#2d3748", linespacing=1.2)


def arrow(x0, y0, x1, y1, planned=False):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9, lw=1.1,
                                 color="#4a5568", ls="--" if planned else "-"))


ax.text(1, 60, "NETWORK LEVEL", fontsize=7.8, color=C["net"], fontweight="bold")
ax.text(1, 39.5, "SECTION LEVEL", fontsize=7.8, color=C["sec"], fontweight="bold")
ax.text(1, 19, "GEOMETRY AND openBIM LEVEL", fontsize=7.8, color=C["geo"], fontweight="bold")
# row 1
box(1, 42, 30, 16, "1. Open data", "DfI network, defects 2019-25,\ntraffic counts, council reports,\nNISRA, OSNI, LiDAR 1 m", C["net"])
box(35, 42, 30, 16, "2. Bayesian Markov model", "Funding-dependent G/A/P chain\nMetropolis calibration (A, B, C)\nback-test vs naive and trend", C["net"])
box(69, 42, 30, 16, "3. Budget scenarios", "6 budget paths, 2025-2040\nall from NIAO / DfI documents\nMonte Carlo, volatility", C["net"])
# row 2
box(69, 21.5, 30, 16, "4. Section disaggregation", "6,828 classified sections\n(6,630 A, B, C modelled)\nGaussian copula, NISRA LGD cells", C["sec"])
box(35, 21.5, 30, 16, "5. Treatment allocation", "Budget-constrained simulation\nsurface dressing / 40 mm inlay /\n100 mm overlay; back-test", C["sec"])
box(1, 21.5, 30, 16, "6. Sample roads", "85 QA'd samples (70 overlays)\nOSM centrelines, 4 road types\nLiDAR corridors, LandXML", C["sec"])
# row 3
box(1, 1, 30, 16, "7. Geometry quantities", "Cross-sections 1 m x 0.5 m\nfitted crown and cross-fall\nregulating vs L x W x D", C["geo"])
box(35, 1, 30, 16, "8. Civil 3D check", "EG, design, TIN volume surfaces\n19 overlay samples (Dynamo)\nr = 0.9999, ratio 0.95", C["geo"])
box(69, 1, 30, 16, "9-10. IFC, carbon, feedback", "IfcRoad / IfcCourse, IDS-checked\nembodied A1-A3 per task\ngeometry factor back to budgets", C["geo"])
arrow(31.8, 50, 34.2, 50); arrow(65.8, 50, 68.2, 50); arrow(84, 41.2, 84, 38.3)
arrow(68.2, 29.5, 65.8, 29.5); arrow(34.2, 29.5, 31.8, 29.5); arrow(30, 20.7, 30, 17.8)
arrow(31.8, 9, 34.2, 9); arrow(65.8, 9, 68.2, 9)
fig.tight_layout(pad=0.2)
out = Path(__file__).resolve().parent / "fig_workflow.png"
fig.savefig(out, dpi=300)
print("written", out)
