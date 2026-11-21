"""
How representative are the overlay sample roads of the A-road network?

1. Compare the A-road overlay samples with all A-road sections of the DfI register: road-type mix, section length,
   traffic (AADT), defect rate (empirical Bayes score) and modelled probability of Poor.
2. Within the 70 overlay samples, test whether the geometry factor depends on these attributes (Spearman rank
   correlation). If it does not, differences in sample composition cannot bias the factor much.
3. Reweight the samples to the network's distribution of defect-score terciles within each road type and recompute
   the median factor by type.

Outputs: ../outputs/representativeness.csv, ../outputs/representativeness.md
Run: uv run --with pandas --with numpy --with scipy --with tabulate python representativeness.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
smp = pd.read_csv(OUT / "samples.csv")
geo = pd.read_csv(OUT / "geometry_quantities.csv")
ov = geo[(geo.width_case == "mid") & (geo.treatment == "structural_overlay_100mm") & (geo.treatment_key == "resurf")]
ov = ov.merge(smp[["sample_id", "SECTION_CODE", "aadt", "defect_score", "p_poor", "length_km"]], on="sample_id", how="left")


def tg(t):
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")


A = sec[sec.CLASS == "A"].copy()
A["type_group"] = A["SECTION_TYPE_NAME"].map(tg)
As = ov[ov.CLASS == "A"]

rows = []
for lab, d, w in [("A-road network (all sections)", A, A["length_km"]), ("A-road overlay samples", As, As["length_km"])]:
    rows.append({"group": lab, "sections": len(d), "km": d["length_km"].sum(),
                 "share dual (% km)": 100 * w[d.type_group == "dual"].sum() / w.sum(),
                 "share single (% km)": 100 * w[d.type_group == "single"].sum() / w.sum(),
                 "share roundabout/slip (% km)": 100 * w[d.type_group == "roundabout_slip"].sum() / w.sum(),
                 "median length (km)": d["length_km"].median(), "median AADT": d["aadt"].median(),
                 "median defect score": d["defect_score"].median(), "mean P(Poor)": d["p_poor"].mean()})
C = pd.DataFrame(rows)

corr = []
for v, lab in [("aadt", "AADT"), ("defect_score", "defect score"), ("p_poor", "P(Poor)"), ("length_km", "section length")]:
    x = ov[[v, "ratio_tonnes"]].dropna()
    rho, pv = spearmanr(x[v], x["ratio_tonnes"])
    corr.append({"attribute": lab, "n": len(x), "Spearman rho with geometry factor": rho, "p": pv})
R = pd.DataFrame(corr)

# reweight within type to the network's defect-score terciles (A roads)
A["terc"] = A.groupby("type_group")["defect_score"].transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
cuts = A.groupby("type_group")["defect_score"].quantile([1 / 3, 2 / 3]).unstack()
rw = []
for t, d in As.groupby("type_group"):
    if t not in cuts.index or len(d) < 3:
        continue
    q1, q2 = cuts.loc[t]
    terc = np.where(d.defect_score <= q1, 0, np.where(d.defect_score <= q2, 1, 2))
    share_s = pd.Series(terc).value_counts(normalize=True)
    share_n = A[A.type_group == t]["terc"].value_counts(normalize=True)
    w = np.array([share_n.get(k, 0) / share_s.get(k, np.nan) for k in terc])
    order = np.argsort(d["ratio_tonnes"].values)
    cw = np.cumsum(w[order]) / w.sum()
    wmed = d["ratio_tonnes"].values[order][np.searchsorted(cw, 0.5)]
    rw.append({"road type": t, "n": len(d), "median factor (sample)": d["ratio_tonnes"].median(),
               "median factor (reweighted to network defect terciles)": wmed})
W = pd.DataFrame(rw)

C.round(3).to_csv(OUT / "representativeness.csv", index=False)
md = ["# Representativeness of the overlay sample roads", "",
      "## A-road samples vs the A-road network", "", C.round(2).to_markdown(index=False), "",
      "## Does the geometry factor depend on section attributes? (70 overlay samples)", "", R.round(3).to_markdown(index=False), "",
      "## Median factor reweighted to the network's defect-score terciles within each road type (A roads)", "",
      W.round(3).to_markdown(index=False)]
(OUT / "representativeness.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
