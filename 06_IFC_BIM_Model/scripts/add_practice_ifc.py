"""Write the recorded-practice geometry factor (Step 05 practice_factor.py) into NI_road_network.ifc.
IfcPavement NIRM_GeometryFactor: OverlayTonnesFactor_RecordedPractice + DfI area shares; IfcTask NIRM_TreatmentQuantities:
GeometryFactor_RecordedPractice, Mass_RecordedPractice. Values are updated if already present, so it can be rerun.
Run after add_carbon_ifc.py: uv run --with ifcopenshell --with pandas python add_practice_ifc.py
"""
from pathlib import Path
import pandas as pd, ifcopenshell
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "06_IFC_BIM_Model" / "outputs" / "NI_road_network.ifc"
pf = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "practice_factors.csv")
by_type = {r.type_group: r for r in pf.itertuples()}
BIND = float(pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "asphalt_epd.csv").set_index("mix")["kgco2e_per_tonne"]["AC base/binder"])   # regulating material
f = ifcopenshell.open(str(P))
def defs(o, name): return next((r.RelatingPropertyDefinition for r in o.IsDefinedBy if r.is_a("IfcRelDefinesByProperties") and r.RelatingPropertyDefinition.Name == name), None)
def put(ps, name, v):
    old = next((q for q in ps.HasProperties if q.Name == name), None)
    if old: old.NominalValue = v
    else: ps.HasProperties = list(ps.HasProperties) + [f.createIfcPropertySingleValue(name, None, v, None)]
real, ratio, mass = (lambda x: f.createIfcReal(float(x))), (lambda x: f.createIfcRatioMeasure(float(x))), (lambda x: f.createIfcMassMeasure(float(x)))
g = lambda ps, n: next(q.NominalValue.wrappedValue for q in ps.HasProperties if q.Name == n)
np_ = 0; tg_of = {}
for pav in f.by_type("IfcPavement"):
    ps = defs(pav, "NIRM_GeometryFactor")
    if ps is None: continue
    r = by_type[g(ps, "RoadTypeGroup")]; ov = g(ps, "OverlayApplies"); tg_of[pav.Name.removesuffix(" surfacing")] = r.type_group
    assert not ov or abs(g(ps, "OverlayTonnesFactor") - r.f_no_planing) < 1e-9, pav.Name
    put(ps, "OverlayTonnesFactor_RecordedPractice", real(r.f_practice if ov else 1.0))
    for n, v in [("Share_NoPlaning", r.share_no_planing), ("Share_PartlyPlaned", r.share_partly_planed), ("Share_FullDepthPlaned", r.share_full_depth)]: put(ps, n, ratio(v))
    put(ps, "PracticeSource", f.createIfcText("DfI Annex 1, DFI/2026-0877, A-road resurfacing schemes 2019/20-2024/25, share of area")); np_ += 1
nt = 0; add_c = {}
for t in f.by_type("IfcTask"):
    ps = defs(t, "NIRM_TreatmentQuantities")
    if ps is None: continue
    over = g(ps, "Treatment") == "structural_overlay_100mm"; fp = by_type[tg_of[t.Identification.split("-", 2)[-1]]].f_practice if over else 1.0
    put(ps, "GeometryFactor_RecordedPractice", real(fp)); put(ps, "Mass_RecordedPractice", mass(g(ps, "Mass_Simple") * fp)); nt += 1
    c = defs(t, "NIRM_CarbonA1A3"); extra = g(ps, "Mass_Simple") * (fp - 1) / 1000 * BIND
    put(c, "Carbon_RecordedPractice_kgCO2e", real(g(c, "Carbon_Simple_kgCO2e") + extra)); k = t.Identification.split("-")[0]; add_c[k] = add_c.get(k, 0) + extra
for ws in f.by_type("IfcWorkSchedule"):
    c = defs(ws, "NIRM_ScheduleCarbon"); put(c, "Carbon_RecordedPractice_tCO2e", real(g(c, "Carbon_Simple_tCO2e") + add_c[ws.Name.split()[0]] / 1000))
f.write(str(P)); print(f"recorded-practice factor on {np_} pavements and {nt} tasks; {P.stat().st_size/1e6:.1f} MB")
