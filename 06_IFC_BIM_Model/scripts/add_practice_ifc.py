"""Write the recorded-practice geometry factor (Step 05 practice_factor.py) into NI_road_network.ifc.
IfcPavement NIRM_GeometryFactor: OverlayTonnesFactor_RecordedPractice + DfI area shares; IfcTask NIRM_TreatmentQuantities:
GeometryFactor_RecordedPractice, Mass_RecordedPractice. Values are updated if already present, so it can be rerun.
Run after add_carbon_ifc.py: uv run --with ifcopenshell --with pandas python add_practice_ifc.py
"""
from pathlib import Path
import pandas as pd, ifcopenshell
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "06_IFC_BIM_Model" / "outputs" / "NI_road_network.ifc"
pf = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "practice_factors.csv")
by_median = {round(r.f_no_planing, 6): r for r in pf.itertuples()}; assert len(by_median) == len(pf)
f = ifcopenshell.open(str(P))
def defs(o, name): return next((r.RelatingPropertyDefinition for r in o.IsDefinedBy if r.is_a("IfcRelDefinesByProperties") and r.RelatingPropertyDefinition.Name == name), None)
def put(ps, name, v):
    old = next((q for q in ps.HasProperties if q.Name == name), None)
    if old: old.NominalValue = v
    else: ps.HasProperties = list(ps.HasProperties) + [f.createIfcPropertySingleValue(name, None, v, None)]
real, ratio, mass = (lambda x: f.createIfcReal(float(x))), (lambda x: f.createIfcRatioMeasure(float(x))), (lambda x: f.createIfcMassMeasure(float(x)))
g = lambda ps, n: next(q.NominalValue.wrappedValue for q in ps.HasProperties if q.Name == n)
np_ = 0
for pav in f.by_type("IfcPavement"):
    ps = defs(pav, "NIRM_GeometryFactor")
    if ps is None: continue
    r = by_median[round(g(ps, "OverlayTonnesFactor"), 6)]
    put(ps, "OverlayTonnesFactor_RecordedPractice", real(r.f_practice))
    for n, v in [("Share_NoPlaning", r.share_no_planing), ("Share_PartlyPlaned", r.share_partly_planed), ("Share_FullDepthPlaned", r.share_full_depth)]: put(ps, n, ratio(v))
    put(ps, "PracticeSource", f.createIfcText("DfI Annex 1, DFI/2026-0877, A-road resurfacing schemes 2019/20-2024/25, share of area")); np_ += 1
nt = 0
for t in f.by_type("IfcTask"):
    ps = defs(t, "NIRM_TreatmentQuantities")
    if ps is None: continue
    fac = g(ps, "GeometryFactor"); fp = by_median[round(fac, 6)].f_practice if fac != 1.0 else 1.0
    put(ps, "GeometryFactor_RecordedPractice", real(fp)); put(ps, "Mass_RecordedPractice", mass(g(ps, "Mass_Simple") * fp)); nt += 1
f.write(str(P)); print(f"recorded-practice factor on {np_} pavements and {nt} tasks; {P.stat().st_size/1e6:.1f} MB")
