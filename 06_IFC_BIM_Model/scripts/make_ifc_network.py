"""
Step 06 (Day 8): IFC 4.3 model of the Northern Ireland classified road network for maintenance planning.

Structure (IFC4X3_ADD2, georeferenced to EPSG:29902 TM65 / Irish Grid):
  IfcProject
   └ IfcSite  "Northern Ireland classified road network"
      └ IfcRoad  one per road number (A26, B98 ...)
         └ IfcRoadPart  one per DfI section (ROADSEGMENT / ROUNDABOUT), placed at the section centre
            └ contains IfcPavement (FLEXIBLE): the existing carriageway surfacing of the section
  IfcWorkSchedule  one per budget scenario (S1 ... S5)
   └ IfcTask (MAINTENANCE)  one per planned treatment, scheduled by financial year, assigned to the pavement

Property sets (standard where IFC 4.3 has one; custom sets carry the prefix NIRM_):
  IfcRoadPart : Pset_RoadDesignCriteriaCommon (Crossfall, DesignSpeed, DesignTrafficVolume, RoadDesignClass)
                NIRM_SectionInventory (DfI section code, name, type, council, location source, LiDAR cover)
  IfcPavement : Pset_PavementCommon, Qto_PavementBaseQuantities, Pset_Condition (2024/25 state)
                NIRM_ConditionModel (probability of Good/Average/Poor, defect score)
                NIRM_GeometryFactor (LiDAR overlay factor for the section's stratum, Day 7)
  IfcTask     : NIRM_TreatmentQuantities (area, depth, simple and geometry-adjusted asphalt mass in kg, cost)

Inputs: 03 sections_with_condition.csv, 04 treatment_plan.csv, 05 geometry_quantities.csv
Output: ../outputs/NI_road_network.ifc
Run:   uv run --with ifcopenshell --with pandas python make_ifc_network.py   (env NIRM_LIMIT=n for a test)
"""
from pathlib import Path
import os
import time
import numpy as np
import pandas as pd
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root, ifcopenshell.api.unit, ifcopenshell.api.context, ifcopenshell.api.georeference  # noqa: E401
import ifcopenshell.api.aggregate, ifcopenshell.api.spatial, ifcopenshell.api.pset, ifcopenshell.api.sequence  # noqa: E401
import ifcopenshell.guid
import sys
sys.path.insert(0, str(Path(__file__).parent))
from ifc_common import new_model, E0, N0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "06_IFC_BIM_Model" / "outputs"
OUT.mkdir(exist_ok=True)
LIMIT = int(os.environ.get("NIRM_LIMIT", "0"))
A = ifcopenshell.api

sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
plan = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "treatment_plan.csv")
tm = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment")
geo = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
if LIMIT:
    sec = sec[sec["road_number"].isin(sec["road_number"].dropna().unique()[:LIMIT])]
    plan = plan[plan["SECTION_CODE"].isin(sec["SECTION_CODE"])]


def type_group(t):
    t = str(t).upper()
    if t.startswith("MOTORWAY"):
        return "motorway"
    if t.startswith("DUAL"):
        return "dual"
    if t.startswith(("ROUNDABOUT", "SLIP")):
        return "roundabout_slip"
    return "single"


sec["type_group"] = sec["SECTION_TYPE_NAME"].map(type_group)
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
FACT = ov.groupby("type_group")["ratio_tonnes"].agg(median="median", q25=lambda x: x.quantile(0.25),
                                                       q75=lambda x: x.quantile(0.75), mean="mean", n="count")
DESIGN_SPEED_KPH = {"motorway": 120, "dual": 100, "single": 85, "roundabout_slip": 50}

# ------------------------------------------------------------------ project
f, project, site, body = new_model("NI road maintenance: portfolio to section",
                                  "Northern Ireland classified road network")
owner_hist = None


def placement(rel, e, n):
    p = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((float(e - E0), float(n - N0), 0.0)))
    return f.createIfcLocalPlacement(rel, p)


def val(v, kind):
    if kind == "label":
        return f.createIfcLabel(str(v))
    if kind == "text":
        return f.createIfcText(str(v))
    if kind == "real":
        return f.createIfcReal(float(v))
    if kind == "ratio":
        return f.createIfcRatioMeasure(float(v))
    if kind == "len":
        return f.createIfcLengthMeasure(float(v))
    if kind == "area":
        return f.createIfcAreaMeasure(float(v))
    if kind == "mass":
        return f.createIfcMassMeasure(float(v))
    if kind == "bool":
        return f.createIfcBoolean(bool(v))
    if kind == "money":
        return f.createIfcMonetaryMeasure(float(v))
    raise ValueError(kind)


def pset(obj, name, props):
    """Fast custom property set: props = [(name, value, kind), ...]; NaN values are skipped."""
    sv = [f.createIfcPropertySingleValue(k, None, val(v, kind), None) for k, v, kind in props
          if not (isinstance(v, float) and np.isnan(v))]
    ps = f.createIfcPropertySet(ifcopenshell.guid.new(), owner_hist, name, None, sv)
    f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), owner_hist, None, None, [obj], ps)
    return ps


t0 = time.time()
roads = {}
for rn, g in sec.groupby(sec["road_number"].fillna("UNNUMBERED")):
    r = A.root.create_entity(f, ifc_class="IfcRoad", name=str(rn), predefined_type="NOTDEFINED")
    r.ObjectPlacement = placement(site.ObjectPlacement, E0, N0)
    roads[rn] = r
A.aggregate.assign_object(f, relating_object=site, products=list(roads.values()))

pav_of = {}
parts_by_road = {}
for _, s in sec.iterrows():
    rn = s["road_number"] if isinstance(s["road_number"], str) else "UNNUMBERED"
    tg = s["type_group"]
    rp = A.root.create_entity(f, ifc_class="IfcRoadPart", name=s["SECTION_CODE"],
                              predefined_type="ROUNDABOUT" if "ROUNDABOUT" in str(s["SECTION_TYPE_NAME"]).upper() else "ROADSEGMENT")
    rp.LongName = str(s["SECTION_NAME"])[:250]
    rp.UsageType = "LONGITUDINAL"
    e, n = (s["easting"], s["northing"]) if np.isfinite(s["easting"]) else (E0, N0)
    rp.ObjectPlacement = placement(roads[rn].ObjectPlacement, e, n)
    parts_by_road.setdefault(rn, []).append(rp)
    ps = A.pset.add_pset(f, product=rp, name="Pset_RoadDesignCriteriaCommon")
    A.pset.edit_pset(f, pset=ps, properties={
        "Crossfall": 0.025, "DesignSpeed": DESIGN_SPEED_KPH[tg] / 3.6,
        "DesignTrafficVolume": int(round(s["aadt"])) if np.isfinite(s["aadt"]) else None,
        "RoadDesignClass": f"{s['CLASS']} road, {tg}"})
    pset(rp, "NIRM_SectionInventory", [
        ("SectionCode", s["SECTION_CODE"], "label"), ("SectionType", s["SECTION_TYPE_NAME"], "label"),
        ("RoadClass", s["CLASS"], "label"), ("CouncilArea", s["lgd"], "label"),
        ("DfIOffice", s["SECTION_OFFICE_NAME"], "label"), ("LocationSource", s["location_source"], "label"),
        ("InOpenLiDAR", s["in_open_lidar"], "bool"), ("AADT_Source", s["aadt_source"], "label")])

    pav = A.root.create_entity(f, ifc_class="IfcPavement", name=f"{s['SECTION_CODE']} surfacing", predefined_type="FLEXIBLE")
    pav.ObjectPlacement = placement(rp.ObjectPlacement, E0, N0)      # zero offset: same point as its road part
    A.spatial.assign_container(f, relating_structure=rp, products=[pav])
    pav_of[s["SECTION_CODE"]] = pav
    L, W = s["length_km"] * 1000, s["width_mid"]
    ps = A.pset.add_pset(f, product=pav, name="Pset_PavementCommon")
    A.pset.edit_pset(f, pset=ps, properties={"NominalLength": L, "NominalWidth": W, "Status": "EXISTING"})
    q = A.pset.add_qto(f, product=pav, name="Qto_PavementBaseQuantities")
    A.pset.edit_qto(f, qto=q, properties={"Length": L, "Width": W, "NetArea": L * W})
    modelled = s["CLASS"] != "M"
    ps = A.pset.add_pset(f, product=pav, name="Pset_Condition")
    A.pset.edit_pset(f, pset=ps, properties={
        "AssessmentDate": "2025-03-31",
        "AssessmentCondition": s["state_modal"] if modelled else "not modelled",
        "AssessmentDescription": ("Most likely SCANNER category, disaggregated from NISRA council-by-class condition "
                                  "2024/25 using defect history" if modelled else
                                  "DfI publishes motorway condition as residual life only")})
    if modelled:
        pset(pav, "NIRM_ConditionModel", [("P_Good", s["p_good"], "ratio"), ("P_Average", s["p_average"], "ratio"),
                                         ("P_Poor", s["p_poor"], "ratio"), ("DefectScore", s["defect_score"], "real"),
                                         ("CopulaRho", 0.5, "real"), ("Year", "2024/25", "label")])
    if tg in FACT.index:
        fr = FACT.loc[tg]
        ov = s["CLASS"] in ("A", "M")        # only A roads and motorways get a 100 mm overlay in the treatment rules
        one = lambda v: v if ov else 1.0
        pset(pav, "NIRM_GeometryFactor", [
            ("OverlayTonnesFactor", one(fr["median"]), "real"), ("OverlayFactor_Q25", one(fr["q25"]), "real"),
            ("OverlayFactor_Q75", one(fr["q75"]), "real"), ("OverlayFactor_Mean", one(fr["mean"]), "real"),
            ("InlayTonnesFactor", 1.0, "real"), ("RoadTypeGroup", tg, "label"), ("OverlayApplies", ov, "bool"),
            ("Basis", f"LiDAR geometry vs length x width x depth, {int(fr['n'])} {tg} samples (LiDAR cross-sections, median by road type)" if ov else
             "No 100 mm overlay in the treatment rules for B and C roads: factor 1.0 by definition, not measured", "text")])
for rn, parts in parts_by_road.items():
    A.aggregate.assign_object(f, relating_object=roads[rn], products=parts)
print(f"spatial structure: {len(roads)} roads, {len(sec)} sections, {time.time() - t0:.0f}s")

# ------------------------------------------------------------- work schedules
tg_of = dict(zip(sec["SECTION_CODE"], sec["type_group"]))
for scen, g in plan.groupby("scenario"):
    ws = A.sequence.add_work_schedule(f, name=scen, predefined_type="PLANNED")
    for _, t in g.iterrows():
        pav = pav_of.get(t["SECTION_CODE"])
        if pav is None:
            continue
        trt = t["treatment"]
        fac = FACT.loc[tg_of[t["SECTION_CODE"]], "median"] if trt == "structural_overlay_100mm" else 1.0
        task = A.sequence.add_task(f, work_schedule=ws, name=f"{trt} {t['SECTION_CODE']}",
                                   predefined_type="MAINTENANCE" if trt == "surface_dressing" else "RENOVATION")
        task.Identification = f"{scen.split()[0]}-{t['year']}-{t['SECTION_CODE']}"
        task.ObjectType = trt
        tt = A.sequence.add_task_time(f, task=task)
        y0 = int(t["year"][:4])
        A.sequence.edit_task_time(f, task_time=tt, attributes={"ScheduleStart": f"{y0}-04-01T00:00:00",
                                                                "ScheduleFinish": f"{y0 + 1}-03-31T00:00:00"})
        f.createIfcRelAssignsToProduct(ifcopenshell.guid.new(), owner_hist, None, None, [task], None, pav)
        pset(task, "NIRM_TreatmentQuantities", [
            ("Treatment", trt, "label"), ("StateBefore", t["state_before"], "label"),
            ("Area_m2", t["area_m2"], "area"), ("Depth_m", tm.loc[trt, "depth_mm"] / 1000, "len"),
            ("Mass_Simple", t["asphalt_tonnes"] * 1000, "mass"),
            ("GeometryFactor", fac, "real"), ("Mass_Geometry", t["asphalt_tonnes"] * fac * 1000, "mass"),
            ("Cost_GBP", t["cost_gbp"], "money"), ("FinancialYear", t["year"], "label")])
print(f"work schedules: {plan['scenario'].nunique()}, tasks: {len(plan)}, {time.time() - t0:.0f}s")

name = "NI_road_network_test.ifc" if LIMIT else "NI_road_network.ifc"
f.write(str(OUT / name))
print("written", OUT / name, f"{(OUT / name).stat().st_size / 1e6:.1f} MB")
