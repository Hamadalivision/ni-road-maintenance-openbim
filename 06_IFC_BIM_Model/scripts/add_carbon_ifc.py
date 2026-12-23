"""
Step 06/07 (Day 9): write the Step 07 carbon results into the two IFC 4.3 files (IFC as the data container).

  NI_road_network.ifc  each IfcTask        -> NIRM_CarbonA1A3 (simple and geometry carbon, low-high, regulating mass)
                       each IfcWorkSchedule -> NIRM_ScheduleCarbon (scenario totals)
  NI_sample_roads.ifc  each IfcCourse       -> NIRM_CarbonA1A3 (weight from Qto_CourseBaseQuantities x EPD factor:
                                               surface course HRA 68.7, binder and regulating AC 52.2 kgCO2e/t)
Run after make_ifc_network.py, make_ifc_samples.py and 07 carbon.py:
  uv run --with ifcopenshell --with pandas python add_carbon_ifc.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import ifcopenshell
import ifcopenshell.guid
import ifcopenshell.util.element as E

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "06_IFC_BIM_Model" / "outputs"
C7 = ROOT / "07_Carbon_Calculation" / "outputs"
SRC = "A1-A3, MPA sector reference EPDs (24MPA12, 2024); surface dressing assumed 0.80 kgCO2e/m2 (range 0.72-1.00); geometry factor from LiDAR cross-sections (median by road type)"


def add_pset(f, obj, name, props):
    if E.get_pset(obj, name):          # already written: keep the script safe to rerun
        return
    sv = []
    for k, v, kind in props:
        if kind == "mass":
            val = f.createIfcMassMeasure(float(v))
        elif kind == "real":
            val = f.createIfcReal(float(v))
        else:
            val = f.createIfcLabel(str(v))
        sv.append(f.createIfcPropertySingleValue(k, None, val, None))
    ps = f.createIfcPropertySet(ifcopenshell.guid.new(), None, name, None, sv)
    f.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [obj], ps)


# ------------------------------------------------------------ network
ct = pd.read_csv(C7 / "carbon_per_task.csv").set_index("task_id")
cs = pd.read_csv(C7 / "carbon_by_scenario.csv").set_index("scenario")
net = ifcopenshell.open(str(OUT / "NI_road_network.ifc"))
n = miss = 0
for t in net.by_type("IfcTask"):
    if t.Identification not in ct.index:
        miss += 1
        continue
    r = ct.loc[t.Identification]
    add_pset(net, t, "NIRM_CarbonA1A3", [
        ("Carbon_Simple_kgCO2e", r["kgco2e_simple_mid"], "real"),
        ("Carbon_Geometry_kgCO2e", r["kgco2e_geometry_mid"], "real"),
        ("Carbon_Geometry_Low_kgCO2e", r["kgco2e_geometry_lo"], "real"),
        ("Carbon_Geometry_High_kgCO2e", r["kgco2e_geometry_hi"], "real"),
        ("RegulatingMass", r["regulating_tonnes_mid"] * 1000, "mass"),
        ("LifeCycleStage", "A1-A3", "label"), ("Source", SRC, "label")])
    n += 1
for ws in net.by_type("IfcWorkSchedule"):
    r = cs.loc[ws.Name]
    add_pset(net, ws, "NIRM_ScheduleCarbon", [
        ("Carbon_Simple_tCO2e", r["tco2e_simple_mid"], "real"),
        ("Carbon_Geometry_tCO2e", r["tco2e_geometry_mid"], "real"),
        ("Carbon_Geometry_Low_tCO2e", r["tco2e_geometry_lo"], "real"),
        ("Carbon_Geometry_High_tCO2e", r["tco2e_geometry_hi"], "real"),
        ("GeometryUplift_pct", r["geometry_uplift_pct"], "real"),
        ("Period", "2025/26-2039/40", "label"), ("LifeCycleStage", "A1-A3", "label")])
net.write(str(OUT / "NI_road_network.ifc"))
print(f"network: carbon on {n} tasks ({miss} without a match), {len(net.by_type('IfcWorkSchedule'))} schedules")

# ------------------------------------------------------------ samples
FAC = {"surface": 68.7, "binder": 52.2, "regulating": 52.2}
smp = ifcopenshell.open(str(OUT / "NI_sample_roads.ifc"))
tot = 0.0
for c in smp.by_type("IfcCourse"):
    w = E.get_pset(c, "Qto_CourseBaseQuantities")["Weight"]           # kg
    kind = next(k for k in FAC if k in c.Name)
    kg = w / 1000 * FAC[kind]
    tot += kg
    add_pset(smp, c, "NIRM_CarbonA1A3", [("Carbon_kgCO2e", kg, "real"), ("Factor_kgCO2e_per_t", FAC[kind], "real"),
                                         ("LifeCycleStage", "A1-A3", "label"), ("Source", SRC, "label")])
smp.write(str(OUT / "NI_sample_roads.ifc"))
print(f"samples: carbon on {len(smp.by_type('IfcCourse'))} courses, total {tot / 1000:,.1f} tCO2e")
