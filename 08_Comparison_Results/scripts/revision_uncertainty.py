"""
Revision analysis (reviewer points M1 / C5): how much of the geometry effect is sampling uncertainty in the
70 LiDAR samples, and how much of the high case comes from the four samples on bridges and junctions?

1. Bootstrap: resample the 70 overlay samples within each road type (5,000 draws), take the median factor by type,
   and re-cost the simple plan of every scenario (K = 1): 90% interval of the costing gap from sampling alone.
2. Section-model runs (same calibration and random numbers as the main runs, K = 1) with
     boot_p05 / boot_p95  the bootstrap factor sets at the 5th and 95th percentile of the S2 costing gap
     screened_mean        mean factor by type without S03, S15, S38, S85 (bridges, junctions)
   plus a simple run that must reproduce the main simple run exactly (reproducibility check).
Outputs: outputs/revision/<run>/..., outputs/revision_uncertainty.csv/.md
Run: uv run --with pandas --with numpy --with tabulate python revision_uncertainty.py
"""
from pathlib import Path
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import stats
T90 = stats.t.ppf(0.95, 49)  # review v2: Student t with n - 1 = 49 df instead of z = 1.645
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
R = O / "revision"
ALLOC = ROOT / "04_Treatment_Allocation" / "scripts" / "allocate.py"
SC = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
OUTLIERS = ["S03", "S15", "S38", "S85"]
N_BOOT = 5000

geo = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
TYPES = ["dual", "motorway", "roundabout_slip", "single"]
FAC = ov.groupby("type_group")["ratio_tonnes"].median()
SCREENED = ov[~ov["sample_id"].isin(OUTLIERS)].groupby("type_group")["ratio_tonnes"].mean()


def tg(t):
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")


# ------------------------------------------------------------ 1. bootstrap of the costing gap
plan = pd.read_csv(O / "simple" / "treatment_plan.csv")
isov = plan["treatment"] == "structural_overlay_100mm"
ptype = plan["SECTION_TYPE_NAME"].map(tg)
tot = plan.groupby("scenario")["cost_gbp"].sum()
# overlay cost of each scenario by road type: the gap is linear in (f - 1)
ovc = plan[isov].groupby([plan["scenario"], ptype])["cost_gbp"].sum().unstack(fill_value=0.0).reindex(columns=TYPES, fill_value=0.0)

rng = np.random.default_rng(20261203)
vals = {t: ov.loc[ov["type_group"] == t, "ratio_tonnes"].values for t in TYPES}
boot = pd.DataFrame({t: [np.median(rng.choice(v, len(v))) for _ in range(N_BOOT)] for t, v in vals.items()})
gap_boot = pd.DataFrame({s: ((boot - 1.0) * ovc.loc[s]).sum(axis=1) / tot[s] * 100 for s in SC})
pooled_boot = np.array([np.median(np.concatenate([rng.choice(v, len(v)) for v in vals.values()])) for _ in range(N_BOOT)])


def pick(q):
    s2 = gap_boot["S2 Historical 115.8"]
    i = (s2 - s2.quantile(q)).abs().idxmin()
    return boot.loc[i]


FACTOR_SETS = {"boot_p05": pick(0.05), "boot_p95": pick(0.95), "screened_mean": SCREENED.reindex(TYPES)}
fmt = lambda f: ",".join(f"{k}={v:.6f}" for k, v in f.items())


# ------------------------------------------------------------ 2. section-model runs
def run(job):
    name, env = job
    out = R / name
    if (out / "treatment_summary.csv").exists() and "--force" not in sys.argv:
        return f"{name}: cached"
    e = dict(os.environ, **env, NIRM_OUT=str(out), NIRM_PARAMS="1.0,0.1,0.7", PYTHONIOENCODING="utf8")
    r = subprocess.run(["uv", "run", "-q", "--with", "pandas", "--with", "numpy", "--with", "scipy", "--with", "matplotlib",
                        "--with", "ifcopenshell", "--with", "tabulate", "python", str(ALLOC)],
                       env=e, cwd=ALLOC.parent, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{name} failed:\n{r.stderr[-2000:]}")
    return f"{name}: {r.stdout.strip().splitlines()[-1]}"


jobs = [("simple_check", {})] + [(k, {"NIRM_GEOM_K": "1", "NIRM_GEOM_FACTORS": fmt(f)}) for k, f in FACTOR_SETS.items()]
with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(run, jobs):
        print(msg, flush=True)

# reproducibility: the forced-parameter simple run must equal the main simple run
a = pd.read_csv(O / "simple" / "realisations.csv")
b = pd.read_csv(R / "simple_check" / "realisations.csv")
repro = float((a.select_dtypes("number") - b.select_dtypes("number")).abs().max().max())
print(f"simple run reproduced: max abs difference {repro:.2e}")


def paired(d_geo):
    s = pd.read_csv(O / "simple" / "realisations.csv")
    g = pd.read_csv(d_geo / "realisations.csv")
    m = s.merge(g, on=["scenario", "realisation"], suffixes=("_s", "_g"))
    m["d"] = m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]
    st = m.groupby("scenario")["d"].agg(["mean", "std", "size"])
    return st["mean"], st["mean"] - T90 * st["std"] / np.sqrt(st["size"]), st["mean"] + T90 * st["std"] / np.sqrt(st["size"])


rows = []
main_mean, main_lo, main_hi = paired(O / "geometry_k1")
for s in SC:
    row = {"scenario": s,
           "gap_pct_central": float(((FAC.reindex(TYPES) - 1) * ovc.loc[s]).sum() / tot[s] * 100),
           "gap_pct_boot_p05": gap_boot[s].quantile(0.05), "gap_pct_boot_p95": gap_boot[s].quantile(0.95),
           "gap_pct_screened_mean": float(((SCREENED.reindex(TYPES) - 1) * ovc.loc[s]).sum() / tot[s] * 100),
           "extra_poor_km_central": main_mean[s], "ci90_central_lo": main_lo[s], "ci90_central_hi": main_hi[s]}
    for k in FACTOR_SETS:
        mm, lo, hi = paired(R / k)
        row[f"extra_poor_km_{k}"], row[f"ci90_{k}_lo"], row[f"ci90_{k}_hi"] = mm[s], lo[s], hi[s]
    # sampling + simulation: the bootstrap bound runs widen the simulation CI
    row["combined_lo"] = min(row["ci90_boot_p05_lo"], row["ci90_central_lo"])
    row["combined_hi"] = max(row["ci90_boot_p95_hi"], row["ci90_central_hi"])
    rows.append(row)
res = pd.DataFrame(rows).set_index("scenario")
res.round(2).to_csv(O / "revision_uncertainty.csv")

fs = pd.DataFrame(FACTOR_SETS).T.assign(**{"S2 gap %": [gap_boot["S2 Historical 115.8"].quantile(q) for q in (0.05, 0.95)] + [np.nan]})
lines = ["# Revision: sampling uncertainty of the geometry factor and the screened high case", "",
         f"Bootstrap: {N_BOOT} resamples of the 70 overlay samples within road type; median factor by type.",
         f"Pooled median factor 1.14, bootstrap 90% interval {np.percentile(pooled_boot, 5):.3f} to {np.percentile(pooled_boot, 95):.3f}.",
         f"Bootstrap 90% interval of the median by type: " + "; ".join(
             f"{t} {boot[t].quantile(0.05):.3f}-{boot[t].quantile(0.95):.3f}" for t in TYPES) + ".",
         f"Screened mean (without {', '.join(OUTLIERS)}): " + ", ".join(f"{t} {SCREENED[t]:.3f}" for t in TYPES) + ".",
         f"Reproducibility of the forced-parameter simple run: max abs difference {repro:.2e}.", "",
         "Factor sets used in the section-model runs (K = 1):", "", fs.round(3).to_markdown(), "",
         "Results by scenario (costing gap %, extra Poor km on A, B, C roads in 2039/40, 90% CI of the paired mean):", "",
         res.round(1).to_markdown(), ""]
(O / "revision_uncertainty.md").write_text("\n".join(lines), encoding="utf8")
print("\n".join(lines))
