"""
Paper figure: structure of the IFC 4.3 maintenance model (entities, relationships, property sets),
with entity counts read from the two IFC files.
Run: uv run --with ifcopenshell --with matplotlib python fig_ifc_structure.py
"""
from pathlib import Path
import ifcopenshell
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / "outputs"
net = ifcopenshell.open(str(OUT / "NI_road_network.ifc"))
smp = ifcopenshell.open(str(OUT / "NI_sample_roads.ifc"))
n = lambda f, c: len(f.by_type(c))

plt.rcParams.update({"font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7.4, 5.0))
ax.set_xlim(0, 100); ax.set_ylim(0, 70); ax.axis("off")
C = {"sp": "#2b6cb0", "el": "#2f855a", "pr": "#c05621", "ps": "#4a5568"}


def box(x, y, w, h, title, sub, col, psets=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8", fc=col + "15", ec=col, lw=1.1))
    ax.text(x + 1.2, y + h - 1.6, title, fontsize=7.3, fontweight="bold", color=col, va="top")
    ax.text(x + 1.2, y + h - 4.6, sub, fontsize=6.0, color="#2d3748", va="top")
    if psets:
        ax.text(x + 1.2, y + 1.0, psets, fontsize=5.4, color=C["ps"], va="bottom", style="italic", linespacing=1.2)


def arrow(x0, y0, x1, y1, lab=None, col="#4a5568", dashed=False):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8, lw=0.9, color=col,
                                 ls="--" if dashed else "-"))
    if lab and y0 == y1:      # horizontal: label above the arrow, centred
        ax.text((x0 + x1) / 2, y0 + 1.0, lab, fontsize=5.3, color=col, va="bottom", ha="center")
    elif lab:
        ax.text((x0 + x1) / 2 + 0.6, (y0 + y1) / 2, lab, fontsize=5.3, color=col, va="center")


box(2, 60, 26, 8, "IfcProject", "IFC4X3_ADD2, SI units (m)", C["sp"])
box(2, 47, 26, 9, "IfcSite", "IfcMapConversion +\nIfcProjectedCRS EPSG:29902", C["sp"])
box(2, 33, 26, 10, f"IfcRoad  ({n(net, 'IfcRoad')})", "one per road number (A26, B98 ...)", C["sp"])
box(2, 14, 26, 15, f"IfcRoadPart  ({n(net, 'IfcRoadPart'):,})", "ROADSEGMENT / ROUNDABOUT\none per DfI section",
    C["sp"], "Pset_RoadDesignCriteriaCommon\nNIRM_SectionInventory")
box(37, 14, 28, 15, f"IfcPavement  ({n(net, 'IfcPavement'):,})", "FLEXIBLE, existing surfacing",
    C["el"], "Pset_PavementCommon, Pset_Condition\nQto_PavementBaseQuantities\nNIRM_ConditionModel\nNIRM_GeometryFactor")
box(74, 33, 25, 12, f"IfcWorkSchedule  ({n(net, 'IfcWorkSchedule')})", "one per budget scenario\nS1 ... S5", C["pr"])
box(74, 14, 25, 15, f"IfcTask  ({n(net, 'IfcTask'):,})", "MAINTENANCE / RENOVATION\nIfcTaskTime by financial year",
    C["pr"], "NIRM_TreatmentQuantities\n(area, mass, cost)\nNIRM_CarbonA1A3")
box(37, 1, 28, 10, f"IfcCourse  ({n(smp, 'IfcCourse')})", "regulating, binder, surface\n(sample model; 3 with 3D solids)",
    C["el"], "Qto_CourseBaseQuantities")
box(37, 47, 28, 12, f"IfcAlignment  ({n(smp, 'IfcAlignment')})", "sample model: horizontal (PI method)\n+ vertical from LiDAR",
    C["sp"])
arrow(15, 60, 15, 56, "IfcRelAggregates")
arrow(15, 47, 15, 43, "IfcRelAggregates")
arrow(15, 33, 15, 29, "IfcRelAggregates")
arrow(28.5, 21.5, 36.5, 21.5, "contains", C["el"])
arrow(51, 14, 51, 11.3, "IfcRelAggregates (sample model)", C["el"], dashed=True)
arrow(73.5, 21.5, 65.5, 21.5, "assigned to", C["pr"])
arrow(86.5, 33, 86.5, 29.3, "IfcRelAssignsToControl", C["pr"])
arrow(37, 51, 28.5, 26, "ReferencedInSpatialStructure", C["sp"], dashed=True)
ax.text(1, -1.5, f"Network model NI_road_network.ifc ({(OUT / 'NI_road_network.ifc').stat().st_size / 1e6:.0f} MB); "
        f"sample model NI_sample_roads.ifc ({(OUT / 'NI_sample_roads.ifc').stat().st_size / 1e6:.0f} MB). "
        "Custom sets use the prefix NIRM_; requirements in property_sets_spec.ids (IDS 1.0).", fontsize=5.6, color="#4a5568")
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "fig_ifc_structure.png", dpi=300)
print("written")
