"""
Paper figure from the IFC itself: the IfcCourse solids of a showcase road are tessellated by the
IfcOpenShell geometry kernel (not taken from Python arrays) and rendered in Blender as a cut-away.

  1. this script (IfcOpenShell env): read NI_sample_roads.ifc, take the courses of SAMPLE, keep the
     first CUT metres from the start face, write ../outputs/render/<SAMPLE>_ifc_courses.npz
  2. Blender: blender -b --python ifc_render_blender.py  -> ../outputs/render/<SAMPLE>_ifc_raw.png
  3. compose with labels: this script with --compose
Run: uv run --with ifcopenshell --with numpy --with matplotlib python ifc_render.py [--compose]
"""
from pathlib import Path
import sys
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "outputs"
R = OUT / "render"
R.mkdir(exist_ok=True)
SAMPLE, CUT = "S13", 40.0

if "--compose" not in sys.argv:
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.element as E
    f = ifcopenshell.open(str(OUT / "NI_sample_roads.ifc"))
    st = ifcopenshell.geom.settings()
    st.set("use-world-coords", True)
    meshes = {}
    for c in f.by_type("IfcCourse"):
        if not c.Representation or not c.Name.startswith(SAMPLE + " "):
            continue
        g = ifcopenshell.geom.create_shape(st, c).geometry
        v = np.array(g.verts).reshape(-1, 3)
        fa = np.array(g.faces).reshape(-1, 3)
        meshes[c.Name.split(" ", 1)[1]] = (v, fa, E.get_pset(c, "Qto_CourseBaseQuantities"))
    # start face = the vertex nearest the alignment start; keep faces within CUT m of it (plan distance)
    import geopandas as gpd
    sys.path.insert(0, str(Path(__file__).parent))
    from ifc_common import E0, N0
    cl = gpd.read_file(OUT.parents[1] / "05_Civil3D_Sample_Roads" / "outputs" / "centrelines.gpkg",
                       layer="centrelines").to_crs(29902).set_index("sample_id")
    x0, y0 = cl.loc[SAMPLE, "geometry"].coords[0]
    v0 = list(meshes.values())[0][0]
    start = v0[np.argmin(np.hypot(v0[:, 0] - (x0 - E0), v0[:, 1] - (y0 - N0)))]   # mesh point nearest the road start
    out = {}
    for k, (v, fa, q) in meshes.items():
        d = np.linalg.norm(v[:, :2] - start[:2], axis=1)
        keep = (d[fa] < CUT).all(axis=1)
        out[k] = (v, fa[keep])
    c0 = np.vstack([v for v, _ in out.values()]).mean(0)
    np.savez(R / f"{SAMPLE}_ifc_courses.npz", **{f"{i}_v": out[k][0] - c0 for i, k in enumerate(out)},
             **{f"{i}_f": out[k][1] for i, k in enumerate(out)}, names=np.array(list(out)), start=start - c0)
    print({k: (len(v), len(fa)) for k, (v, fa) in out.items()})
else:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    img = plt.imread(R / f"{SAMPLE}_ifc_raw.png")
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.imshow(img)
    ax.axis("off")
    cols = [("surface course 40 mm", "#2d3748"), ("binder course AC 60 mm", "#a0aec0"), ("regulating course", "#dd6b20")]
    ax.legend(handles=[Patch(color=c, label=l) for l, c in cols], loc="upper right", frameon=True, fontsize=7)
    ax.set_title(f"{SAMPLE} A42 Galgorm Road: IfcCourse solids read back from the IFC 4.3 file "
                 f"(first {CUT:.0f} m, vertical x10)", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fig_ifc_courses.png", dpi=300)
    print("written", OUT / "fig_ifc_courses.png")
