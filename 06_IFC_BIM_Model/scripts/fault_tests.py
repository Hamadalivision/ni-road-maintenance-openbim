"""Do the IFC checks catch wrong data? A small correct model (decision-tool export, S2, 2025/26) must pass; then one fault
at a time is put into a copy and the check that should catch it must fail. Output: ../outputs/fault_tests.md
Run: uv run --with ifcopenshell --with ifctester --with pytest --with networkx --with pandas --with tabulate python fault_tests.py
"""
import sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd, ifcopenshell, ifcopenshell.util.element as E, ifcopenshell.util.placement as UP
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "10_Decision_Tool")]
from ids_spec import network_spec
import ifc_export as X
sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
sec["type_group"] = sec["SECTION_TYPE_NAME"].map(lambda t: (lambda u: "motorway" if u.startswith("MOTORWAY") else "dual" if u.startswith("DUAL") else "roundabout_slip" if u.startswith(("ROUNDABOUT", "SLIP")) else "single")(str(t).upper()))
sec = sec.set_index("SECTION_CODE", drop=False)
plan = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "treatment_plan.csv"); plan = plan[plan.scenario.str.startswith("S2") & (plan.year == "2025/26")]
plan = pd.concat([plan[plan.treatment == t].head(40) for t in plan.treatment.unique()])
raw = X.build_ifc(plan, sec, X.F_NONE, "fault test")


def load(b=raw):
    with tempfile.TemporaryDirectory() as d: p = Path(d) / "m.ifc"; p.write_bytes(b); return ifcopenshell.open(str(p))


def prop(f, cls, ps, name):
    for o in f.by_type(cls):
        for r in o.IsDefinedBy:
            if r.is_a("IfcRelDefinesByProperties") and r.RelatingPropertyDefinition.Name == ps:
                for q in r.RelatingPropertyDefinition.HasProperties:
                    if q.Name == name: return q


def ids_ok(f): s = network_spec(); s.validate(f); return all(bool(x.status) for x in s.specifications)


def place_ok(f):
    m = f.by_type("IfcMapConversion")[0]; w = 0
    for p in f.by_type("IfcPavement"):
        r = sec.loc[p.Name.removesuffix(" surfacing")]; a = UP.get_local_placement(p.ObjectPlacement)
        if np.isfinite(r["easting"]): w = max(w, np.hypot(a[0, 3] + m.Eastings - r["easting"], a[1, 3] + m.Northings - r["northing"]))
    return w < 0.01


def setv(cls, ps, name, v):
    def go(f): q = prop(f, cls, ps, name); q.NominalValue = f.create_entity(q.NominalValue.is_a(), v)
    return go


def drop(cls, ps, name):
    def go(f):
        q = prop(f, cls, ps, name); s = next(x for x in f.by_type("IfcPropertySet") if q in x.HasProperties); s.HasProperties = [x for x in s.HasProperties if x != q]
    return go


def shift(f): f.by_type("IfcPavement")[0].ObjectPlacement.RelativePlacement.Location.Coordinates = (500.0, 0.0, 0.0)


def no_tasks(f):
    for t in list(f.by_type("IfcTask")): f.remove(t)


TQ, GF = "NIRM_TreatmentQuantities", "NIRM_GeometryFactor"
FAULTS = [("Geometry factor below 1 (0.5)", setv("IfcPavement", GF, "OverlayTonnesFactor", 0.5), ids_ok), ("Geometry factor missing", drop("IfcPavement", GF, "OverlayTonnesFactor_RecordedPractice"), ids_ok),
          ("Negative asphalt mass", setv("IfcTask", TQ, "Mass_Simple", -5.0), ids_ok), ("Unknown treatment name", setv("IfcTask", TQ, "Treatment", "patching"), ids_ok),
          ("Zero cost", setv("IfcTask", TQ, "Cost_GBP", 0.0), ids_ok), ("Carbon missing", drop("IfcTask", "NIRM_CarbonA1A3", "Carbon_Simple_kgCO2e"), ids_ok),
          ("No maintenance tasks in the file", no_tasks, ids_ok), ("One pavement moved by 500 m", shift, place_ok)]
f = load(); assert ids_ok(f) and place_ok(f), "the correct model must pass"
rows = [("None (correct model)", "IDS and position", "passes")]
for n, go, chk in FAULTS:
    f = load(); go(f); rows.append((n, "IDS" if chk is ids_ok else "position", "NOT caught" if chk(f) else "caught"))
T = pd.DataFrame(rows, columns=["Fault", "Check", "Result"]); print(T.to_markdown(index=False))
(ROOT / "06_IFC_BIM_Model" / "outputs" / "fault_tests.md").write_text(f"# Fault tests of the IFC checks\n\n{len(plan)} tasks.\n\n" + T.to_markdown(index=False) + "\n", encoding="utf8")
assert (T.Result != "NOT caught").all()
