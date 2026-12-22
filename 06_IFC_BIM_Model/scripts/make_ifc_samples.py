"""
Step 06 (Day 8): IFC 4.3 model of the LiDAR sample roads with alignments and overlay courses.

For every usable sample (Day 7):
  IfcAlignment     horizontal layout by the PI method from the OSM centreline (simplified 0.5 m),
                   vertical layout from the LiDAR ground profile (IFC CT 4.1.4.4.1.1)
  IfcRoadPart      the DfI section, referencing its alignment
   └ IfcPavement (FLEXIBLE, PROPOSED): the planned treatment
      └ IfcCourse (PAVEMENT) x 3 for overlays: regulating course, 60 mm binder, 40 mm surface
                   each with Qto_CourseBaseQuantities (Length, Width, Thickness, Volume, Weight)
                   from the Day 7 geometry engine (mid width, base design rule)
For three showcase roads (S12 roundabout, S01 M2, S13 A single) the courses also get 3D Body geometry
(IfcTriangulatedFaceSet solids between the fitted existing surface and the design surfaces, 2 m x 1 m mesh),
so their volumes can be checked against the quantities.

Output: ../outputs/NI_sample_roads.ifc
Run:    uv run --with ifcopenshell --with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy python make_ifc_samples.py
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root, ifcopenshell.api.unit, ifcopenshell.api.context, ifcopenshell.api.georeference  # noqa: E401
import ifcopenshell.api.aggregate, ifcopenshell.api.spatial, ifcopenshell.api.pset, ifcopenshell.api.alignment  # noqa: E401
import ifcopenshell.guid
sys.path.insert(0, str(Path(__file__).parent))
from ifc_common import new_model, E0, N0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
S5 = ROOT / "05_Civil3D_Sample_Roads"
sys.path.insert(0, str(S5 / "scripts"))
import geometry as G  # noqa: E402

OUT = ROOT / "06_IFC_BIM_Model" / "outputs"
DENS = 2350.0                      # kg/m3
SHOWCASE = ["S12", "S01", "S13"]
A = ifcopenshell.api

s = pd.read_csv(S5 / "outputs" / "samples.csv").set_index("sample_id")
qa = pd.read_csv(S5 / "outputs" / "centreline_qa.csv").set_index("sample_id")
cl = gpd.read_file(S5 / "outputs" / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
gq = pd.read_csv(S5 / "outputs" / "geometry_quantities.csv")
gq = gq[(gq["width_case"] == "mid") & (gq["treatment_key"] == "resurf")].set_index("sample_id")

f, project, site, body = new_model("NI road maintenance: LiDAR sample roads", "LiDAR sample roads, Northern Ireland")
AX0 = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)))


def place(parent=None):
    """A new placement at the project origin (each object needs its own instance)."""
    ax = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    return f.createIfcLocalPlacement(parent if parent is not None else site.ObjectPlacement, ax)
road = A.root.create_entity(f, ifc_class="IfcRoad", name="Sample roads (LiDAR geometry study)")
road.ObjectPlacement = place()
A.aggregate.assign_object(f, relating_object=site, products=[road])


ALIGN_METHOD = {}


def pi_alignment(sid, line):
    xy = np.array(line.simplify(0.5).coords) - [E0, N0]
    L = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    rad = []
    for i in range(1, len(xy) - 1):
        a, b = xy[i] - xy[i - 1], xy[i + 1] - xy[i]
        d = abs(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))
        rad.append(float(min(2000.0, 0.45 * min(L[i - 1], L[i]) / np.tan(d / 2))) if d > 1e-4 else 2000.0)
    pr = pd.read_csv(S5 / "outputs" / "civil3d_inputs" / sid / f"{sid}_profile.csv")
    pr = pr[np.isfinite(pr["z_dtm_m"])]
    keep = np.r_[np.arange(0, len(pr) - 1, 20), len(pr) - 1]
    vp = [(float(a), float(z)) for a, z in zip(pr["station_m"].values[keep], pr["z_dtm_m"].values[keep])]
    name = f"{sid} {s.loc[sid, 'road_number']}"
    args = ([tuple(p) for p in xy], rad, vp, [0.0] * (len(vp) - 2))
    ok = False
    try:                                                  # trial in a scratch model
        tmp, *_ = new_model("trial", "trial")
        A.alignment.create_by_pi_method(tmp, name, *args, start_station=0.0)
        ok = all(sum(sg.Transition == "DISCONTINUOUS" for sg in c.Segments) == 1 for c in tmp.by_type("IfcCompositeCurve"))
    except Exception as e:
        print(sid, "PI method failed:", str(e)[:80])
    if ok:
        ALIGN_METHOD[sid] = "PI method (horizontal + vertical)"
        return A.alignment.create_by_pi_method(f, name, *args, start_station=0.0)
    ALIGN_METHOD[sid] = "polyline (PI layout not continuous)"
    pts = [f.createIfcCartesianPoint(tuple(map(float, p))) for p in xy]
    return A.alignment.create_as_polyline(f, name, pts)


def qto_course(course, length, width, thickness, volume):
    q = A.pset.add_qto(f, product=course, name="Qto_CourseBaseQuantities")
    A.pset.edit_qto(f, qto=q, properties={"Length": length, "Width": width, "Thickness": thickness,
                                         "Volume": volume, "Weight": volume * DENS})


def solid(X, Y, top, bot):
    """Closed triangulated solid between two height grids (stations x offsets)."""
    ns, no = X.shape
    P = np.r_[np.c_[X.ravel(), Y.ravel(), top.ravel()], np.c_[X.ravel(), Y.ravel(), bot.ravel()]]
    idx = np.arange(ns * no).reshape(ns, no)
    off = ns * no
    tri = []
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    tri += list(zip(a, b, c)) + list(zip(a, c, d))                                   # top
    tri += list(zip(a + off, c + off, b + off)) + list(zip(a + off, d + off, c + off))   # bottom
    for e in [idx[0, :], idx[:, -1], idx[-1, ::-1], idx[::-1, 0]]:                  # walls around the boundary
        for u, v in zip(e[:-1], e[1:]):
            tri += [(u, v + off, v), (u, u + off, v + off)]
    tri = np.array([(i, k, j) for i, j, k in tri])                                   # outward normals
    P_ = np.asarray(P, float); a_ = np.cross(P_[tri[:, 1]] - P_[tri[:, 0]], P_[tri[:, 2]] - P_[tri[:, 0]])
    tri = tri[np.linalg.norm(a_, axis=1) > 1e-9]                                     # drop zero-area faces where the course has no thickness
    pts = f.createIfcCartesianPointList3D([tuple(map(float, p)) for p in P])
    return f.createIfcTriangulatedFaceSet(pts, None, True, [tuple(int(i) + 1 for i in t) for t in tri], None)


def showcase_surfaces(sid):
    r = s.loc[sid]
    line = cl.loc[sid, "geometry"]
    w = float(r["width_mid"])
    crowned = r["type_group"] == "single"
    with rasterio.open(S5 / "outputs" / "civil3d_inputs" / sid / f"{sid}_dtm.tif") as ds:
        arr = ds.read(1).astype(float)
        st, offs, Z = G.cross_sections(line, w, ds, arr)
    L = line.length
    pts = np.array([line.interpolate(v).coords[0] for v in st])
    ah = np.array([line.interpolate(min(v + 0.5, L)).coords[0] for v in st])
    bk = np.array([line.interpolate(max(v - 0.5, 0)).coords[0] for v in st])
    t = ah - bk
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.c_[-t[:, 1], t[:, 0]]
    X = pts[:, None, 0] + offs[None, :] * nrm[:, None, 0] - E0
    Y = pts[:, None, 1] + offs[None, :] * nrm[:, None, 1] - N0
    valid = np.isfinite(Z).mean(axis=1) > 0.8
    fit, coef, _ = G.fit_shape(offs, Z[valid], crowned)
    design = G.design_surface(offs, fit, coef, crowned, band=G.bands(line, st[valid], r["type_group"])[0])
    X, Y = X[valid], Y[valid]
    # keep runs of consecutive valid stations only: use the longest run, every 2 m and 1 m
    k = np.where(valid)[0]
    br = np.where(np.diff(k) > 1)[0]
    runs = np.split(np.arange(len(k)), br + 1)
    run = max(runs, key=len)
    sl = run[::2]
    sl = np.unique(np.r_[sl, run[-1]])                      # keep the last station
    oc = np.unique(np.r_[np.arange(0, X.shape[1], 2), X.shape[1] - 1])   # every 1 m, keep both edges
    k = np.ix_(sl, oc)
    return X[k], Y[k], fit[k], design[k], (sl[-1] - sl[0]) * G.DS


parts, n_al = [], 0
for sid, r in s.iterrows():
    if sid not in gq.index or qa.loc[sid, "use"].startswith("excluded"):
        continue
    g = gq.loc[sid]
    al = pi_alignment(sid, cl.loc[sid, "geometry"])
    n_al += 1
    rp = A.root.create_entity(f, ifc_class="IfcRoadPart", name=f"{sid} {r['SECTION_CODE']}",
                              predefined_type="ROUNDABOUT" if "ROUNDABOUT" in str(r["SECTION_TYPE_NAME"]).upper() else "ROADSEGMENT")
    rp.LongName = str(r["SECTION_NAME"])[:250]
    rp.UsageType = "LONGITUDINAL"
    rp.ObjectPlacement = place(road.ObjectPlacement)
    f.createIfcRelReferencedInSpatialStructure(ifcopenshell.guid.new(), None, None, None, [al], rp)
    parts.append(rp)
    ps = A.pset.add_pset(f, product=rp, name="NIRM_SectionInventory")
    A.pset.edit_pset(f, pset=ps, properties={"SectionCode": r["SECTION_CODE"], "SectionType": r["SECTION_TYPE_NAME"],
                                            "RoadClass": r["CLASS"], "CouncilArea": str(r["lgd"]),
                                            "AlignmentMethod": ALIGN_METHOD[sid]})
    ps = A.pset.add_pset(f, product=rp, name="Pset_RoadDesignCriteriaCommon")
    A.pset.edit_pset(f, pset=ps, properties={"Crossfall": 0.025, "RoadDesignClass": f"{r['CLASS']} road, {r['type_group']}"})
    pav = A.root.create_entity(f, ifc_class="IfcPavement", name=f"{sid} {r['treat_resurf']}", predefined_type="FLEXIBLE")
    pav.ObjectPlacement = place(rp.ObjectPlacement)
    A.spatial.assign_container(f, relating_structure=rp, products=[pav])
    ps = A.pset.add_pset(f, product=pav, name="Pset_PavementCommon")
    A.pset.edit_pset(f, pset=ps, properties={"NominalLength": float(g["register_length_m"]), "NominalWidth": float(g["width_m"]),
                                            "Status": "NEW"})
    ps = A.pset.add_pset(f, product=pav, name="NIRM_GeometryStudy")
    A.pset.edit_pset(f, pset=ps, properties={
        "SampleId": sid, "CentrelineUse": qa.loc[sid, "use"], "LiDARSurveyYear": int(r["survey_year"]),
        "CrossfallMedianPct": float(g["real_crossfall_median_pct"]), "ResidualRMS_m": float(g["real_resid_rms_m"]),
        "TonnesRatio_GeometryOverSimple": float(g["ratio_tonnes"]), "TonnesRatio_Full25": float(g["ratio_tonnes_full"]),
        "Simple_Tonnes": float(g["simple_tonnes"]), "Geometry_Tonnes": float(g["geo_tonnes"])})
    if r["treat_resurf"] != "structural_overlay_100mm":
        continue
    Lr, W, A3 = float(g["register_length_m"]), float(g["width_m"]), float(g["geo_area3d_m2"])
    v_reg = float(g["geo_regulating_tonnes"]) / 2.35
    spec = [("regulating course", v_reg / A3 if A3 else 0.0, v_reg),
            ("binder course AC 60 mm", 0.06, A3 * 0.06),
            ("surface course 40 mm", 0.04, A3 * 0.04)]
    courses = []
    for nm, th, vol in spec:
        c = A.root.create_entity(f, ifc_class="IfcCourse", name=f"{sid} {nm}", predefined_type="PAVEMENT")
        c.ObjectPlacement = place(pav.ObjectPlacement)
        qto_course(c, Lr, W, th, vol)
        courses.append(c)
    A.aggregate.assign_object(f, relating_object=pav, products=courses)
    if sid in SHOWCASE:
        X, Y, fit, des, Lmesh = showcase_surfaces(sid)
        layers = [(des, fit), (des + 0.06, des), (des + 0.10, des + 0.06)]
        for c, (top, bot) in zip(courses, layers):
            rep = f.createIfcShapeRepresentation(body, "Body", "Tessellation", [solid(X, Y, top, bot)])
            c.Representation = f.createIfcProductDefinitionShape(None, None, [rep])
        ps = A.pset.add_pset(f, product=pav, name="NIRM_ShowcaseMesh")
        A.pset.edit_pset(f, pset=ps, properties={"MeshLength_m": Lmesh, "MeshSpacing": "2 m x 1 m"})
        print(sid, "3D courses", X.shape)
A.aggregate.assign_object(f, relating_object=road, products=parts)
f.write(str(OUT / "NI_sample_roads.ifc"))
print("alignment methods:", pd.Series(ALIGN_METHOD).value_counts().to_dict())
print(f"alignments {n_al}, road parts {len(parts)}, courses {len(f.by_type('IfcCourse'))}, "
      f"{(OUT / 'NI_sample_roads.ifc').stat().st_size / 1e6:.1f} MB")
