"""
Step 08 robustness: does the geometry effect hold under other model settings?

For each case, the section model (04 allocate.py) is run twice with the same random numbers: simple quantities and
geometry quantities (median factor, K = 1). Cases change one setting at a time from the calibrated base:
  targeting efficiency 0.6 / 0.8 and (m 0.75, tau 0.4)  - parameter sets within 0.15 pp of the best history fit
  classified budget share 0.30 / 0.45                     - range tested for the budget share
  overlay unit cost GBP50 / GBP75 per m2                 - range tested for the assumed overlay cost
Calibrated behavioural parameters are kept where they are not the setting being varied.

Outputs: outputs/robustness/<case>/{simple,geometry}/..., outputs/robustness_summary.csv/.md
Run: uv run --with pandas --with numpy --with tabulate python robustness.py   (runs 14 model runs, 4 in parallel)
"""
from pathlib import Path
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
R = O / "robustness"
ALLOC = ROOT / "04_Treatment_Allocation" / "scripts" / "allocate.py"
BASE = (1.0, 0.1, 0.7)
CASES = {
    "tau 0.6": {"NIRM_PARAMS": "1.0,0.1,0.6"},
    "tau 0.8": {"NIRM_PARAMS": "1.0,0.1,0.8"},
    "m 0.75, tau 0.4": {"NIRM_PARAMS": "0.75,0.1,0.4"},
    "classified share 0.30": {"NIRM_PARAMS": "1.0,0.1,0.7", "NIRM_CS": "0.30"},
    "classified share 0.45": {"NIRM_PARAMS": "1.0,0.1,0.7", "NIRM_CS": "0.45"},
    "overlay cost GBP50/m2": {"NIRM_PARAMS": "1.0,0.1,0.7", "NIRM_OV_COST": "50"},
    "overlay cost GBP75/m2": {"NIRM_PARAMS": "1.0,0.1,0.7", "NIRM_OV_COST": "75"},
}
SC = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
slug = lambda s: s.replace(" ", "_").replace(",", "").replace("/", "_")


def run(job):
    case, mode, env = job
    out = R / slug(case) / mode
    if (out / "treatment_summary.csv").exists() and "--force" not in sys.argv:
        return f"{case} {mode}: cached"
    e = dict(os.environ, **env, NIRM_OUT=str(out), PYTHONIOENCODING="utf8")
    if mode == "geometry":
        e["NIRM_GEOM_K"] = "1"
    r = subprocess.run(["uv", "run", "-q", "--with", "pandas", "--with", "numpy", "--with", "scipy", "--with", "matplotlib", "--with", "ifcopenshell",
                        "--with", "tabulate", "python", str(ALLOC)], env=e, cwd=ALLOC.parent, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{case} {mode} failed:\n{r.stderr[-2000:]}")
    return f"{case} {mode}: {r.stdout.strip().splitlines()[-1]}"


jobs = [(c, m, env) for c, env in CASES.items() for m in ["simple", "geometry"]]
with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(run, jobs):
        print(msg, flush=True)

# ------------------------------------------------------------- summary
geo = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
FAC = ov.groupby("type_group")["ratio_tonnes"].median()


def tg(t):
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")


def results(d_simple, d_geo):
    s = pd.read_csv(d_simple / "treatment_summary.csv").groupby("scenario").last()["poor_km_classified_mean"]
    g = pd.read_csv(d_geo / "treatment_summary.csv").groupby("scenario").last()["poor_km_classified_mean"]
    p = pd.read_csv(d_simple / "treatment_plan.csv")
    f = p["SECTION_TYPE_NAME"].map(tg).map(FAC).fillna(FAC["single"])
    extra = (p["cost_gbp"] * (f - 1)).where(p["treatment"] == "structural_overlay_100mm", 0.0)
    gap = extra.groupby(p["scenario"]).sum() / p.groupby("scenario")["cost_gbp"].sum() * 100
    rank_same = bool((s.loc[SC].rank() == g.loc[SC].rank()).all())
    return s, g, gap, rank_same


rows = []
for case, (ds, dg) in {"base (calibrated)": (O / "simple", O / "geometry_k1"),
                       **{c: (R / slug(c) / "simple", R / slug(c) / "geometry") for c in CASES}}.items():
    s, g, gap, same = results(ds, dg)
    for sc in SC:
        rows.append({"case": case, "scenario": sc, "poor_km_simple": s[sc], "poor_km_geometry": g[sc],
                     "extra_poor_km": g[sc] - s[sc], "extra_poor_pct": 100 * (g[sc] / s[sc] - 1) if s[sc] >= 20 else np.nan,
                     "costing_gap_pct": gap[sc], "ranking_unchanged": same})
T = pd.DataFrame(rows)
T.round(2).to_csv(O / "robustness_summary.csv", index=False)
piv_km = T.pivot(index="case", columns="scenario", values="extra_poor_km")[SC].round(0)
piv_gap = T.pivot(index="case", columns="scenario", values="costing_gap_pct")[SC].round(1)
piv_simple = T.pivot(index="case", columns="scenario", values="poor_km_simple")[SC].round(0)
rk = T.groupby("case")["ranking_unchanged"].first()
order = ["base (calibrated)"] + list(CASES)
md = ["# Robustness of the geometry effect (central case: median factor, K = 1)", "",
      "Each case changes one setting; same random numbers for the simple and geometry runs.", "",
      "## Extra Poor km in 2039/40 (geometry minus simple)", "", piv_km.loc[order].to_markdown(), "",
      "## Poor km in 2039/40 with simple quantities", "", piv_simple.loc[order].to_markdown(), "",
      "## Costing gap of the simple plan (%)", "", piv_gap.loc[order].to_markdown(), "",
      "## Scenario ranking unchanged by geometry", "", rk.loc[order].to_markdown(), "",
      f"Range of extra Poor km at the historical budget (S2) across cases: {piv_km['S2 Historical 115.8'].min():.0f} to "
      f"{piv_km['S2 Historical 115.8'].max():.0f} km; all cases positive: {bool((piv_km[[c for c in SC if c != 'S1b Stable 190']] > 0).all().all())}."]
(O / "robustness_summary.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
