"""
Step 06 (Day 8): check the two IFC files.

  1. Schema and EXPRESS rule validation (IfcOpenShell validate) for both files.
  2. Information requirements as an IDS 1.0 file (buildingSMART Information Delivery Specification),
     written by this script (../outputs/property_sets_spec.ids) and audited with IfcTester.
  3. Round trip: quantities read back from the IFC (not from the CSVs) are summed and compared with
     the pipeline outputs (Step 04 treatment plan, Step 05 geometry quantities).
  4. Geometry: the 3D course solids of the showcase roads are tessellated by IfcOpenShell and their
     volumes compared with the volumes computed directly from the same height grids.

Output: ../outputs/validation.md
Run: uv run --with ifcopenshell --with ifctester --with pytest --with networkx --with pandas --with tabulate python validate_ifc.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import ifcopenshell
import ifcopenshell.validate
import ifcopenshell.geom
import ifcopenshell.util.element as E
import ifcopenshell.util.shape as US
from ifctester import ids, reporter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "06_IFC_BIM_Model" / "outputs"
md = ["# IFC 4.3 validation (Day 8)", ""]

net = ifcopenshell.open(str(OUT / "NI_road_network.ifc"))
smp = ifcopenshell.open(str(OUT / "NI_sample_roads.ifc"))

# ------------------------------------------------------------ 1. schema
md += ["## 1. Schema and EXPRESS rules (IfcOpenShell validate)", "", "| File | Schema | Entities | Issues |", "|---|---|---|---|"]
for nm, f in [("NI_road_network.ifc", net), ("NI_sample_roads.ifc", smp)]:
    log = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(f, log, express_rules=True)
    md.append(f"| {nm} | {f.schema_identifier} | {len(list(f))} | {len(log.statements)} |")
    for st in log.statements[:5]:
        md.append(f"|  | | | {str(st.get('message'))[:120]} |")
md += [""]

# ------------------------------------------------------------ 2. IDS
spec = ids.Ids(title="NI road maintenance: information requirements", author="research@example.org",
               description="Required properties for road sections, pavements, maintenance tasks and courses")
V = ["IFC4X3_ADD2"]


def req(spc, pset, prop, dtype=None):
    spc.requirements.append(ids.Property(propertySet=pset, baseName=prop, dataType=dtype, cardinality="required"))


s1 = ids.Specification(name="Road section inventory", ifcVersion=V)
s1.applicability.append(ids.Entity(name="IFCROADPART"))
for p in ["SectionCode", "RoadClass", "CouncilArea", "SectionType"]:
    req(s1, "NIRM_SectionInventory", p, "IFCLABEL")
req(s1, "Pset_RoadDesignCriteriaCommon", "Crossfall")
s2 = ids.Specification(name="Pavement condition, size and geometry factor", ifcVersion=V)
s2.applicability.append(ids.Entity(name="IFCPAVEMENT", predefinedType="FLEXIBLE"))
s2.applicability.append(ids.Property(propertySet="Pset_PavementCommon", baseName="Status", value="EXISTING"))
req(s2, "Pset_Condition", "AssessmentCondition")
req(s2, "Pset_Condition", "AssessmentDate")
req(s2, "Qto_PavementBaseQuantities", "NetArea")
req(s2, "Pset_PavementCommon", "NominalWidth")
for p in ["OverlayTonnesFactor", "OverlayTonnesFactor_RecordedPractice"]:
    req(s2, "NIRM_GeometryFactor", p, "IFCREAL")
s3 = ids.Specification(name="Maintenance task quantities", ifcVersion=V)
s3.applicability.append(ids.Entity(name="IFCTASK"))
for p, t in [("Treatment", "IFCLABEL"), ("Area_m2", "IFCAREAMEASURE"), ("Mass_Simple", "IFCMASSMEASURE"),
             ("Mass_Geometry", "IFCMASSMEASURE"), ("Mass_RecordedPractice", "IFCMASSMEASURE"), ("Cost_GBP", "IFCMONETARYMEASURE"), ("FinancialYear", "IFCLABEL")]:
    req(s3, "NIRM_TreatmentQuantities", p, t)
s4 = ids.Specification(name="Overlay course quantities", ifcVersion=V)
s4.applicability.append(ids.Entity(name="IFCCOURSE", predefinedType="PAVEMENT"))
for p in ["Length", "Width", "Thickness", "Volume", "Weight"]:
    req(s4, "Qto_CourseBaseQuantities", p)
s5 = ids.Specification(name="Maintenance task carbon", ifcVersion=V)
s5.applicability.append(ids.Entity(name="IFCTASK"))
for p_ in ["Carbon_Simple_kgCO2e", "Carbon_Geometry_kgCO2e", "LifeCycleStage"]:
    req(s5, "NIRM_CarbonA1A3", p_)
s6 = ids.Specification(name="Course carbon", ifcVersion=V)
s6.applicability.append(ids.Entity(name="IFCCOURSE", predefinedType="PAVEMENT"))
req(s6, "NIRM_CarbonA1A3", "Carbon_kgCO2e")
spec.specifications += [s1, s2, s3, s4, s5, s6]
spec.to_xml(str(OUT / "property_sets_spec.ids"))
md += ["## 2. Information requirements (IDS 1.0, IfcTester)", "",
       "`property_sets_spec.ids` defines what every object must carry. Result per specification:", "",
       "| File | Specification | Applicable | Passed | Failed |", "|---|---|---|---|---|"]
for nm, f in [("NI_road_network.ifc", net), ("NI_sample_roads.ifc", smp)]:
    spec.validate(f)
    for sp in spec.specifications:
        n_app = len(sp.applicable_entities)
        n_fail = len(sp.failed_entities)
        if n_app:
            md.append(f"| {nm} | {sp.name} | {n_app} | {n_app - n_fail} | {n_fail} |")
md += [""]

# ------------------------------------------------------------ 3. round trip
plan = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "treatment_plan.csv")
rows = []
for ws in net.by_type("IfcWorkSchedule"):
    tasks = [r.RelatedObjects for r in ws.Controls] if ws.Controls else []
    tasks = [t for grp in tasks for t in grp if t.is_a("IfcTask")]
    if not tasks:   # tasks may be nested under a summary task
        tasks = [t for t in net.by_type("IfcTask") if (t.Identification or "").startswith(ws.Name.split()[0] + "-")]
    ms = mg = mp = area = cost = 0.0
    for t in tasks:
        q = E.get_pset(t, "NIRM_TreatmentQuantities")
        ms += q["Mass_Simple"]; mg += q["Mass_Geometry"]; mp += q["Mass_RecordedPractice"]; area += q["Area_m2"]; cost += q["Cost_GBP"]
    p = plan[plan["scenario"] == ws.Name]
    rows.append({"scenario": ws.Name, "tasks_ifc": len(tasks), "tasks_plan": len(p),
                 "tonnes_ifc": ms / 1000, "tonnes_plan": p["asphalt_tonnes"].sum(),
                 "area_ifc_m2": area, "area_plan_m2": p["area_m2"].sum(),
                 "cost_ifc_gbp_m": cost / 1e6, "cost_plan_gbp_m": p["cost_gbp"].sum() / 1e6,
                 "tonnes_geometry_ifc": mg / 1000, "tonnes_practice_ifc": mp / 1000, "geometry_uplift_pct": 100 * (mg / ms - 1),
                 "tco2e_geometry_ifc": sum(E.get_pset(t, "NIRM_CarbonA1A3")["Carbon_Geometry_kgCO2e"] for t in tasks) / 1000
                 if tasks and E.get_pset(tasks[0], "NIRM_CarbonA1A3") else float("nan")})
rt = pd.DataFrame(rows)
cs_ = pd.read_csv(ROOT / "07_Carbon_Calculation" / "outputs" / "carbon_by_scenario.csv").set_index("scenario")
rt["tco2e_geometry_step07"] = rt["scenario"].map(cs_["tco2e_geometry_mid"])
rt.round(2).to_csv(OUT / "roundtrip_network.csv", index=False)
md += ["## 3. Round trip: quantities read back from the IFC", "",
       "### Network model: maintenance tasks per scenario (2025/26-2039/40, representative realisation)", "",
       rt.round(1).to_markdown(index=False), "",
       f"Largest difference IFC vs plan: tasks {int((rt.tasks_ifc - rt.tasks_plan).abs().max())}, "
       f"tonnes {(rt.tonnes_ifc - rt.tonnes_plan).abs().max():.3f} t, cost GBP{(rt.cost_ifc_gbp_m - rt.cost_plan_gbp_m).abs().max() * 1e6:.2f}, "
       f"carbon {(rt.tco2e_geometry_ifc - rt.tco2e_geometry_step07).abs().max():.3f} tCO2e.", ""]

gq = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
gq = gq[(gq["width_case"] == "mid") & (gq["treatment_key"] == "resurf") & (gq["treatment"] == "structural_overlay_100mm")]
w_ifc = sum(E.get_pset(c, "Qto_CourseBaseQuantities")["Weight"] for c in smp.by_type("IfcCourse")) / 1000
md += ["### Sample model: overlay courses", "",
       f"Courses: {len(smp.by_type('IfcCourse'))} in {len(gq)} overlay samples. Total weight from IFC "
       f"Qto_CourseBaseQuantities: {w_ifc:,.1f} t; Step 05 geometry tonnes: {gq['geo_tonnes'].sum():,.1f} t "
       f"(difference {w_ifc - gq['geo_tonnes'].sum():+.3f} t).", ""]

# ------------------------------------------------------------ 4. geometry
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
grows = []
for c in smp.by_type("IfcCourse"):
    if not c.Representation:
        continue
    sh = ifcopenshell.geom.create_shape(settings, c)
    vol = abs(US.get_volume(sh.geometry))
    pav = c.Decomposes[0].RelatingObject
    L = E.get_pset(pav, "NIRM_ShowcaseMesh")["MeshLength_m"]
    q = E.get_pset(c, "Qto_CourseBaseQuantities")
    grows.append({"course": c.Name, "mesh_volume_m3": vol, "mesh_length_m": L, "mesh_m3_per_m": vol / L,
                  "qto_m3_per_m": q["Volume"] / q["Length"]})
gr = pd.DataFrame(grows)
gr["mesh_over_qto"] = gr["mesh_m3_per_m"] / gr["qto_m3_per_m"]
gr.round(4).to_csv(OUT / "roundtrip_geometry.csv", index=False)
md += ["## 4. Geometry: IFC solids of the showcase roads", "",
       "Volumes of the tessellated IfcCourse solids (IfcOpenShell geometry kernel) per metre of mesh, against the "
       "Qto per metre. Binder and surface should match closely (constant thickness). The regulating Qto is net of the "
       "LiDAR-noise floor and refers to the whole section, while the mesh is gross and covers the longest valid run, "
       "so it is expected to be somewhat higher.", "",
       gr.round(3).to_markdown(index=False), ""]
(OUT / "validation.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
