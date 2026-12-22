"""
Revision table (reviewer point C1): planned spend by road class and treatment in each scenario (section model,
representative realisation, simple quantities, mean per year 2025/26-2039/40), against the class shares each
allocation rule sets. Money a class cannot spend on whole sections returns to a common pool that is spent worst first
across the network (allocate.py, simulate), so the realised class shares differ from the nominal ones.
Outputs: outputs/revision_spend_by_class.csv/.md
Run: uv run --with pandas --with numpy --with tabulate python revision_spend_by_class.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
SC = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
CL = ["A", "B", "C"]
sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
sec = sec[sec["CLASS"].isin(CL)]
area = sec.groupby("CLASS")["area_m2_mid"].sum().reindex(CL)
area_share = area / area.sum()
opt = pd.read_csv(ROOT / "02_Markov_Model" / "outputs" / "optimised_allocation.csv").set_index("road_class").reindex(CL)
opt_share = area_share * opt["optimised_share_pct"] / opt["km_share_pct"]
opt_share /= opt_share.sum()

p = pd.read_csv(O / "simple" / "treatment_plan.csv")
spend = p.groupby(["scenario", "road_class", "treatment"])["cost_gbp"].sum().div(15e6).unstack(fill_value=0.0)
spend["total"] = spend.sum(axis=1)
tot = spend["total"].groupby(level=0).sum()
rows = []
for s in SC:
    for c in CL:
        r = spend.loc[(s, c)]
        nominal = (opt_share[c] if s.startswith("S5") else area_share[c] if not s.startswith("S4") else np.nan) * 100
        rows.append({"scenario": s, "road_class": c, "overlay_100mm": r.get("structural_overlay_100mm", 0.0),
                     "inlay_40mm": r.get("resurfacing_40mm", 0.0), "surface_dressing": r.get("surface_dressing", 0.0),
                     "total": r["total"], "share_realised_pct": r["total"] / tot[s] * 100, "share_nominal_pct": nominal})
t = pd.DataFrame(rows)
t.round(2).to_csv(O / "revision_spend_by_class.csv", index=False)
md = ["# Revision: planned spend by class and treatment (GBP m per year, section model, simple quantities)", "",
      "Nominal share: the share of the classified treatment budget the allocation rule gives each class "
      "(S4 follows the current Poor length year by year, so it has no fixed share). Realised share: share of planned spend. "
      "Money a class cannot spend on whole sections returns to a common pool spent worst first across classes.", "",
      t.round(2).to_markdown(index=False), ""]
(O / "revision_spend_by_class.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
