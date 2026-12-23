"""
IFC 4.3 export of a filtered treatment plan for the decision tool.

Same structure and property sets as 06_IFC_BIM_Model/scripts/make_ifc_network.py, limited to the sections
that have a task in the selection:
  IfcProject > IfcSite > IfcRoad (road number) > IfcRoadPart (DfI section) > IfcPavement (FLEXIBLE)
  IfcWorkSchedule (scenario) > IfcTask per treatment, assigned to the pavement, with NIRM_TreatmentQuantities.
"""
from pathlib import Path
import sys
import tempfile
import numpy as np
import pandas as pd
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root, ifcopenshell.api.aggregate, ifcopenshell.api.spatial  # noqa: E401
import ifcopenshell.api.pset, ifcopenshell.api.sequence  # noqa: E401
import ifcopenshell.guid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "06_IFC_BIM_Model" / "scripts"))
from ifc_common import new_model, E0, N0  # noqa: E402

A = ifcopenshell.api
DEPTH_M = {"surface_dressing": 0.0, "micro_asphalt": 0.010, "resurfacing_40mm": 0.040, "structural_overlay_100mm": 0.100}
DESIGN_SPEED_KPH = {"motorway": 120, "dual": 100, "single": 85, "roundabout_slip": 50}
_epd = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "asphalt_epd.csv").set_index("mix")["kgco2e_per_tonne"]
SURF, BIND = _epd["HRA surface course"], _epd["AC base/binder"]
SD_KG_M2 = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment").loc[
    "surface_dressing", "kgco2e_m2"]


PF = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "practice_factors.csv").set_index("type_group")
# overlay factor by road type: without planing (upper case) and at DfI's recorded planing practice (base case)
F_NONE, F_PRACTICE = PF["f_no_planing"].to_dict(), PF["f_practice"].to_dict()


def task_carbon(treatment, area_m2, tonnes_simple, factor):
    """A1-A3 kgCO2e of one task, simple and with geometry (same rules as 07 carbon.py, mid values):
    surface dressing by area; 40 mm inlay as surface course; 100 mm overlay 40% surface + 60% binder;
    the geometry's extra (regulating) tonnes as binder."""
    if treatment == "surface_dressing":
        c = area_m2 * SD_KG_M2
    elif treatment == "resurfacing_40mm":
        c = tonnes_simple * SURF
    else:
        c = tonnes_simple * (0.4 * SURF + 0.6 * BIND)
    return c, c + (factor - 1) * tonnes_simple * BIND


def build_ifc(plan: pd.DataFrame, sec: pd.DataFrame, factors: dict, title: str, geometry_plan: bool = False) -> bytes:
    """plan: rows of treatment_plan.csv; sec: sections_with_condition.csv rows (indexed by SECTION_CODE);
    factors: type_group -> overlay factor of the plan's quantity case; geometry_plan: the plan's tonnes already include
    that factor (Step 08 geometry runs). As in the network file, every task carries its simple tonnage and its tonnage
    without planing and at recorded planing practice; the cost is that of the chosen case. Returns the file as bytes."""
    f, project, site, body = new_model(f"NI road maintenance: {title}", "Northern Ireland classified road network")
    oh = None

    def placement(rel, e, n):
        p = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((float(e - E0), float(n - N0), 0.0)))
        return f.createIfcLocalPlacement(rel, p)

    def pset(obj, name, props):
        mk = {"label": f.createIfcLabel, "real": lambda v: f.createIfcReal(float(v)),
              "area": lambda v: f.createIfcAreaMeasure(float(v)), "len": lambda v: f.createIfcLengthMeasure(float(v)),
              "mass": lambda v: f.createIfcMassMeasure(float(v)), "money": lambda v: f.createIfcMonetaryMeasure(float(v)),
              "ratio": lambda v: f.createIfcRatioMeasure(float(v))}
        sv = [f.createIfcPropertySingleValue(k, None, mk[kind](v if kind != "label" else str(v)), None)
              for k, v, kind in props if not (isinstance(v, float) and np.isnan(v))]
        ps = f.createIfcPropertySet(ifcopenshell.guid.new(), oh, name, None, sv)
        f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), oh, None, None, [obj], ps)

    codes = plan["SECTION_CODE"].unique()
    s_sel = sec.loc[sec.index.intersection(codes)].copy()
    s_sel["road_number"] = s_sel["road_number"].fillna("UNNUMBERED")
    roads, pav_of = {}, {}
    for rn, g in s_sel.groupby("road_number"):
        r = A.root.create_entity(f, ifc_class="IfcRoad", name=str(rn), predefined_type="NOTDEFINED")
        r.ObjectPlacement = placement(site.ObjectPlacement, E0, N0)
        roads[rn] = r
        parts = []
        for code, s in g.iterrows():
            rp = A.root.create_entity(f, ifc_class="IfcRoadPart", name=code,
                                      predefined_type="ROUNDABOUT" if "ROUNDABOUT" in str(s["SECTION_TYPE_NAME"]).upper()
                                      else "ROADSEGMENT")
            rp.LongName = str(s["SECTION_NAME"])[:250]
            rp.UsageType = "LONGITUDINAL"
            e, n = (s["easting"], s["northing"]) if np.isfinite(s["easting"]) else (E0, N0)
            rp.ObjectPlacement = placement(r.ObjectPlacement, e, n)
            parts.append(rp)
            ps = A.pset.add_pset(f, product=rp, name="Pset_RoadDesignCriteriaCommon")
            A.pset.edit_pset(f, pset=ps, properties={
                "Crossfall": 0.025, "DesignSpeed": DESIGN_SPEED_KPH[s["type_group"]] / 3.6,
                "DesignTrafficVolume": int(round(s["aadt"])) if np.isfinite(s["aadt"]) else None,
                "RoadDesignClass": f"{s['CLASS']} road, {s['type_group']}"})
            pset(rp, "NIRM_SectionInventory", [("SectionCode", code, "label"), ("SectionType", s["SECTION_TYPE_NAME"], "label"),
                                               ("RoadClass", s["CLASS"], "label"), ("CouncilArea", s["lgd"], "label")])
            pav = A.root.create_entity(f, ifc_class="IfcPavement", name=f"{code} surfacing", predefined_type="FLEXIBLE")
            pav.ObjectPlacement = placement(rp.ObjectPlacement, E0, N0)      # zero offset: same point as its road part
            A.spatial.assign_container(f, relating_structure=rp, products=[pav])
            L, W = s["length_km"] * 1000, s["width_mid"]
            ps = A.pset.add_pset(f, product=pav, name="Pset_PavementCommon")
            A.pset.edit_pset(f, pset=ps, properties={"NominalLength": L, "NominalWidth": W, "Status": "EXISTING"})
            q = A.pset.add_qto(f, product=pav, name="Qto_PavementBaseQuantities")
            A.pset.edit_qto(f, qto=q, properties={"Length": L, "Width": W, "NetArea": L * W})
            ps = A.pset.add_pset(f, product=pav, name="Pset_Condition")
            A.pset.edit_pset(f, pset=ps, properties={"AssessmentDate": "2025-03-31",
                                                     "AssessmentCondition": str(s["state_modal"])})
            pset(pav, "NIRM_ConditionModel", [("P_Good", s["p_good"], "ratio"), ("P_Average", s["p_average"], "ratio"),
                                             ("P_Poor", s["p_poor"], "ratio"), ("Year", "2024/25", "label")])
            pset(pav, "NIRM_GeometryFactor", [
                ("OverlayTonnesFactor", F_NONE[s["type_group"]] if s["CLASS"] in ("A", "M") else 1.0, "real"),
                ("OverlayTonnesFactor_RecordedPractice", F_PRACTICE[s["type_group"]] if s["CLASS"] in ("A", "M") else 1.0, "real")])
            pav_of[code] = (pav, s["type_group"])
        A.aggregate.assign_object(f, relating_object=r, products=parts)
    A.aggregate.assign_object(f, relating_object=site, products=list(roads.values()))

    for scen, g in plan.groupby("scenario"):
        ws = A.sequence.add_work_schedule(f, name=scen, predefined_type="PLANNED")
        for _, t in g.iterrows():
            if t["SECTION_CODE"] not in pav_of:
                continue
            pav, tg = pav_of[t["SECTION_CODE"]]
            trt = t["treatment"]
            fac = factors.get(tg, 1.0) if trt == "structural_overlay_100mm" else 1.0
            m_simple = t["asphalt_tonnes"] * 1000 / (fac if geometry_plan else 1.0)
            f_none, f_prac = (F_NONE[tg], F_PRACTICE[tg]) if trt == "structural_overlay_100mm" else (1.0, 1.0)
            task = A.sequence.add_task(f, work_schedule=ws, name=f"{trt} {t['SECTION_CODE']}",
                                       predefined_type="MAINTENANCE" if trt == "surface_dressing" else "RENOVATION")
            task.Identification = f"{scen.split()[0]}-{t['year']}-{t['SECTION_CODE']}"
            task.ObjectType = trt
            tt = A.sequence.add_task_time(f, task=task)
            y0 = int(str(t["year"])[:4])
            A.sequence.edit_task_time(f, task_time=tt, attributes={"ScheduleStart": f"{y0}-04-01T00:00:00",
                                                                    "ScheduleFinish": f"{y0 + 1}-03-31T00:00:00"})
            f.createIfcRelAssignsToProduct(ifcopenshell.guid.new(), oh, None, None, [task], None, pav)
            pset(task, "NIRM_TreatmentQuantities", [
                ("Treatment", trt, "label"), ("StateBefore", t["state_before"], "label"), ("Area_m2", t["area_m2"], "area"),
                ("Depth_m", DEPTH_M.get(trt, 0.0), "len"), ("Mass_Simple", m_simple, "mass"),
                ("GeometryFactor", f_none, "real"), ("Mass_Geometry", m_simple * f_none, "mass"),
                ("GeometryFactor_RecordedPractice", f_prac, "real"), ("Mass_RecordedPractice", m_simple * f_prac, "mass"),
                ("Cost_GBP", t["cost_gbp"], "money"), ("FinancialYear", t["year"], "label")])
            c_s, c_g = task_carbon(trt, t["area_m2"], m_simple / 1000, f_none)
            pset(task, "NIRM_CarbonA1A3", [
                ("Carbon_Simple_kgCO2e", c_s, "real"), ("Carbon_Geometry_kgCO2e", c_g, "real"),
                ("Carbon_RecordedPractice_kgCO2e", c_s + (f_prac - 1) * m_simple / 1000 * BIND, "real"),
                ("RegulatingMass", (f_none - 1) * m_simple, "mass"), ("LifeCycleStage", "A1-A3", "label"),
                ("Source", "MPA sector reference EPDs 24MPA12 (2024); surface dressing assumed 0.80 kgCO2e/m2 (range 0.72-1.00)", "label")])

    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "plan.ifc"
        f.write(str(p))
        return p.read_bytes()
