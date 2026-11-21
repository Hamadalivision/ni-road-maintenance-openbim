"""
Step 05: centreline quality flag ('use' column in centreline_qa.csv), as a fixed rule.

  excluded : fewer than 50% of the section's defect points within 20 m of the centreline, or the
             centreline covers under 30% of the register length, or it is shorter than 150 m
  full     : centreline covers >= 80% of the register length and >= 75% of points within 20 m
  partial  : otherwise; quantities are compared per metre
  terrain edge: once terrain.py has run, more than 20% of the carriageway without LiDAR data -> partial
Run after centrelines.py, and again after terrain.py.
"""
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "outputs"
q = pd.read_csv(OUT / "centreline_qa.csv")
q = q.drop(columns=[c for c in ["use", "terrain_nodata_pct"] if c in q.columns])
excl = (q["pts_within_20m_pct"] < 50) | (q["length_ratio"] < 0.3) | (q["centreline_length_m"] < 150)
full = (q["length_ratio"] >= 0.8) & (q["pts_within_20m_pct"] >= 75)
q["use"] = "partial: compare per metre"
q.loc[full, "use"] = "full length"
q.loc[excl, "use"] = "excluded: centreline not reliable"
tq = OUT / "terrain_qa.csv"
if tq.exists():
    nd = q["sample_id"].map(pd.read_csv(tq).set_index("sample_id")["nodata_in_carriageway_pct"])
    q.loc[(nd > 20) & ~excl, "use"] = "partial: compare per metre (terrain edge)"
# documented exceptions (checked visually on Day 6)
OVERRIDE = {
    "S02": "full length (defects on both carriageways)",   # dual motorway: half the points lie on the other carriageway
}
for sid, v in OVERRIDE.items():
    q.loc[q["sample_id"] == sid, "use"] = v
q.to_csv(OUT / "centreline_qa.csv", index=False)
print(q["use"].value_counts().to_string())
print("excluded:", ", ".join(q.loc[excl, "sample_id"]))
