"""Review v2 (C1): budget consequences of variable-depth milling.
Factor sets by road type come from 05_Civil3D_Sample_Roads/outputs/milling_noise_sensitivity.csv (medians of the
70 overlay samples). The section model is rerun with each set (K = 1, calibrated parameters, common random numbers)
and compared with the simple run: costing gap of the simple plan and extra Poor km in 2039/40 with a t(49) 90% CI.
Outputs: outputs/revision/mill_*/..., outputs/revision_milling.csv and .md
Run: uv run --with pandas --with numpy --with scipy --with tabulate python revision_milling.py
"""
from pathlib import Path
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
R = O / "revision"
ALLOC = ROOT / "04_Treatment_Allocation" / "scripts" / "allocate.py"
ms = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "milling_noise_sensitivity.csv")
SETS = {"mill_20mm": "factor | milling up to 20 mm", "mill_40mm": "factor | milling up to 40 mm",
        "mill_balanced": "factor | cut = fill (balanced)", "mill_none_recomputed": "factor | no milling (base)"}
FAC = {k: ms.groupby("type_group")[c].median() for k, c in SETS.items()}
fmt = lambda f: ",".join(f"{k}={v:.6f}" for k, v in f.items())


def run(job):
    name, env = job
    out = R / name
    if (out / "treatment_summary.csv").exists() and "--force" not in sys.argv:
        return f"{name}: cached"
    e = dict(os.environ, **env, NIRM_OUT=str(out), NIRM_PARAMS="1.0,0.1,0.7", PYTHONIOENCODING="utf8", MPLBACKEND="Agg")
    r = subprocess.run(["uv", "run", "-q", "--with", "pandas", "--with", "numpy", "--with", "scipy", "--with", "matplotlib",
                        "--with", "ifcopenshell", "--with", "tabulate", "python", str(ALLOC)],
                       env=e, cwd=ALLOC.parent, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{name} failed:\n{r.stderr[-2000:]}")
    return f"{name}: done"


with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(run, [(k, {"NIRM_GEOM_K": "1", "NIRM_GEOM_FACTORS": fmt(f)}) for k, f in FAC.items()]):
        print(msg, flush=True)

T90 = stats.t.ppf(0.95, 49)
s = pd.read_csv(O / "simple" / "realisations.csv")
plan = pd.read_csv(O / "simple" / "treatment_plan.csv")
def tg(t):   # as in compare.py
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")
isov = plan["treatment"] == "structural_overlay_100mm"
rows = []
for name, f in FAC.items():
    g = pd.read_csv(R / name / "realisations.csv")
    m = s.merge(g, on=["scenario", "realisation"], suffixes=("_s", "_g"))
    m["d"] = m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]
    st = m.groupby("scenario")["d"].agg(["mean", "std", "size"])
    fac = plan["SECTION_TYPE_NAME"].map(tg).map(f).fillna(f["single"])
    gap = (plan["cost_gbp"] * (fac - 1)).where(isov, 0).groupby(plan["scenario"]).sum() / plan.groupby("scenario")["cost_gbp"].sum() * 100
    for sc in st.index:
        rows.append({"factor_set": name, **{f"f_{k}": round(v, 3) for k, v in f.items()}, "scenario": sc,
                     "costing_gap_pct": gap[sc], "extra_poor_km": st.loc[sc, "mean"],
                     "ci90_lo": st.loc[sc, "mean"] - T90 * st.loc[sc, "std"] / np.sqrt(st.loc[sc, "size"]),
                     "ci90_hi": st.loc[sc, "mean"] + T90 * st.loc[sc, "std"] / np.sqrt(st.loc[sc, "size"])})
d = pd.DataFrame(rows)
d.round(2).to_csv(O / "revision_milling.csv", index=False)
(O / "revision_milling.md").write_text("# Review v2: budget effect under variable-depth milling (K = 1)\n\n" +
                                        d.round(2).to_markdown(index=False), encoding="utf8")
print(d[d["scenario"].str.startswith("S2")].round(2).to_string(index=False))
