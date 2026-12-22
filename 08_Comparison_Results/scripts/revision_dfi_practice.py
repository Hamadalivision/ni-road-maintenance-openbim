"""Budget effect of cross-section geometry under DfI's recorded planing practice (Annex 1, DFI/2026-0877).

Structural overlays in the section model occur only on A roads, the class DfI reported. The factor of an average overlay is
  f = s_none f_none + s_part f_part + s_full f_full      (s = DfI area shares, f by road type, medians of 70 samples)
f_none: fill only (published factor); f_part: design may cut up to 40 mm (DfI's partial planing is 40 mm or deeper);
f_full: 1 in the central case (planing removes the shape error, layer laid at uniform depth); in the upper case the
cut = fill factor (planing leaves half of the shape to be corrected with asphalt). DfI's data do not say which applies.
Everything else as in revision_milling.py (K = 1, calibrated parameters, common random numbers, t(49) 90% CI).
Run: uv run --with pandas --with numpy --with scipy --with tabulate python revision_dfi_practice.py [--force]
"""
from pathlib import Path
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats
ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"; R = O / "revision"
ALLOC = ROOT / "04_Treatment_Allocation" / "scripts" / "allocate.py"
ms = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "milling_noise_sensitivity.csv").groupby("type_group")
f0, f40, fb = (ms[c].median() for c in ("ratio_tonnes_published", "factor | milling up to 40 mm", "factor | cut = fill (balanced)"))
pr = pd.read_csv(ROOT / "01_Data_Collection" / "dfi_schemes" / "dfi_a_road_schemes.csv")
a = pr[pr["practice"] != "not reported"]
def shares(d):
    s = d.groupby("practice")["area_1000m2"].sum() / d["area_1000m2"].sum()
    return s["no planing"], s["partly planed"], s["planed to full laid depth"]
ALL, REC = shares(a), shares(a[a["fy"] >= "2021/22"])
mix = lambda s, full: s[0] * f0 + s[1] * f40 + s[2] * full
FAC = {"dfi_2019_25": mix(ALL, 1.0), "dfi_2021_25": mix(REC, 1.0), "dfi_2019_25_upper": mix(ALL, fb), "dfi_2021_25_upper": mix(REC, fb)}
print("shares none/part/full: 2019-25", np.round(ALL, 3), " 2021-25", np.round(REC, 3)); print(pd.DataFrame(FAC).round(3).to_string())

def run(name):
    out = R / name
    if (out / "treatment_summary.csv").exists() and "--force" not in sys.argv: return f"{name}: cached"
    e = dict(os.environ, NIRM_GEOM_K="1", NIRM_GEOM_FACTORS=",".join(f"{k}={v:.6f}" for k, v in FAC[name].items()), NIRM_OUT=str(out),
             NIRM_PARAMS="1.0,0.1,0.7", PYTHONIOENCODING="utf8", MPLBACKEND="Agg")
    r = subprocess.run(["uv", "run", "-q", *sum([["--with", p] for p in ("pandas", "numpy", "scipy", "matplotlib", "ifcopenshell", "tabulate")], []),
                        "python", str(ALLOC)], env=e, cwd=ALLOC.parent, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"{name} failed:\n{r.stderr[-2000:]}")
    return f"{name}: done"
with ThreadPoolExecutor(4) as ex:
    for m in ex.map(run, FAC): print(m, flush=True)

T90 = stats.t.ppf(0.95, 49)
s = pd.read_csv(O / "simple" / "realisations.csv"); plan = pd.read_csv(O / "simple" / "treatment_plan.csv")
tg = lambda t: ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL") else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")
ty = plan["SECTION_TYPE_NAME"].str.upper().map(tg); isov = plan["treatment"] == "structural_overlay_100mm"; years = plan["year"].nunique()
rows = []
for name, f in {"published_no_planing": f0, **FAC}.items():
    d0 = O / "geometry_k1" if name == "published_no_planing" else R / name
    m = s.merge(pd.read_csv(d0 / "realisations.csv"), on=["scenario", "realisation"], suffixes=("_s", "_g"))
    m["d"] = m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]
    extra = (plan["cost_gbp"] * (ty.map(f) - 1)).where(isov, 0).groupby(plan["scenario"]).sum(); tot = plan.groupby("scenario")["cost_gbp"].sum()
    tons = (plan["asphalt_tonnes"] * (ty.map(f) - 1)).where(isov, 0).groupby(plan["scenario"]).sum() / plan.groupby("scenario")["asphalt_tonnes"].sum()
    for sc, g in m.groupby("scenario")["d"]:
        h = T90 * g.std() / np.sqrt(len(g))
        rows.append(dict(case=name, scenario=sc, f_single=f["single"], f_dual=f["dual"], gap_pct=100 * extra[sc] / tot[sc], gap_gbp_m_per_yr=extra[sc] / years / 1e6,
                         asphalt_understated_pct=100 * tons[sc], extra_poor_km=g.mean(), ci90_lo=g.mean() - h, ci90_hi=g.mean() + h))
d = pd.DataFrame(rows).round(3); d.to_csv(O / "revision_dfi_practice.csv", index=False)
(O / "revision_dfi_practice.md").write_text("# Budget effect under DfI's recorded planing practice (K = 1)\n\n" + d.round(2).to_markdown(index=False), encoding="utf8")
print(d[d["scenario"].str.startswith(("S2", "S3", "S5"))].round(2).to_string(index=False))
