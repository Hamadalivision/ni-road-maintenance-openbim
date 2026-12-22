"""Geometry factor of an average A-road overlay under DfI's recorded planing practice (Annex 1, DFI/2026-0877).

f = s_none f_none + s_part f_part + s_full f_full, by road type; s = DfI area shares, factors = medians of the 70 samples.
f_none fill only; f_part design may cut up to 40 mm (recorded partial planing is 40 mm or deeper); f_full = 1 in the base
case (planing removes the shape error) or the cut = fill factor in the upper case (shape still corrected with asphalt).
Output: ../outputs/practice_factors.csv   Run: uv run --with pandas python practice_factor.py
"""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
PART, BAL, NONE = "factor | milling up to 40 mm", "factor | cut = fill (balanced)", "ratio_tonnes_published"
def shares(period="all"):
    d = pd.read_csv(ROOT / "01_Data_Collection" / "dfi_schemes" / "dfi_a_road_schemes.csv")
    d = d[(d["practice"] != "not reported") & (d["scope"] == "in scope")]
    if period == "recent": d = d[d["fy"] >= "2021/22"]
    s = d.groupby("practice")["area_1000m2"].sum() / d["area_1000m2"].sum()
    return s["no planing"], s["partly planed"], s["planed to full laid depth"]
def mix(m, s, full=1.0): return s[0] * m[NONE] + s[1] * m[PART] + s[2] * (full if full == 1.0 else m[BAL])
samples = pd.read_csv(OUT / "milling_noise_sensitivity.csv")
if __name__ == "__main__":
    m = samples.groupby("type_group")[[NONE, PART, BAL]].median(); a, r = shares(), shares("recent")
    t = pd.DataFrame({"f_no_planing": m[NONE], "f_part_40mm": m[PART], "f_balanced": m[BAL], "f_practice": mix(m, a),
                      "f_practice_2021_25": mix(m, r), "f_practice_upper": mix(m, a, None), "f_practice_2021_25_upper": mix(m, r, None)})
    for k, v in zip(["share_no_planing", "share_partly_planed", "share_full_depth"], a): t[k] = v
    t.to_csv(OUT / "practice_factors.csv"); print(t.round(3).T.to_string())
