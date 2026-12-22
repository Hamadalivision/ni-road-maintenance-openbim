"""Base case of the paper: geometry feedback under DfI's recorded planing practice, with no planing as the upper case.

Runs (same calibration, 50 realisations, common random numbers as the simple run):
  practice_k1, practice_k06    factor read back from the IFC file (NIRM_GEOM_STAT=practice)
  practice_p05, practice_p95   bootstrap of the 70 samples (5,000 draws within road type; no-planing and 40 mm factors
                               resampled together), 5th/95th percentile sets of the S2 costing gap
  practice_recent, practice_upper, practice_recent_upper   other shares / shape not removed by full-depth planing
  <setting>                    seven model settings of robustness.py; constant prices with both deflators
Outputs: outputs/practice/<run>, practice_results.csv, practice_robustness.csv, practice_results.md
Run: uv run --with pandas --with numpy --with scipy --with tabulate python practice_results.py [--force]
"""
from pathlib import Path
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "05_Civil3D_Sample_Roads" / "scripts"))
import practice_factor as PF
O = ROOT / "08_Comparison_Results" / "outputs"; R = O / "practice"; T90 = stats.t.ppf(0.95, 49)
AL = Path("04_Treatment_Allocation") / "scripts" / "allocate.py"; ALLOC = ROOT / AL
SC = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
S2 = SC[2]; TYPES = ["dual", "motorway", "roundabout_slip", "single"]
pf = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "practice_factors.csv").set_index("type_group")
f0, fp = pf["f_no_planing"], pf["f_practice"]
tg = lambda t: ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL") else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")

def plan_costs(d):
    p = pd.read_csv(d / "treatment_plan.csv"); ty = p["SECTION_TYPE_NAME"].str.upper().map(tg); ov = p["treatment"] == "structural_overlay_100mm"
    c = p[ov].groupby([p["scenario"], ty])["cost_gbp"].sum().unstack(fill_value=0.0).reindex(columns=TYPES, fill_value=0.0)
    return c, p.groupby("scenario")["cost_gbp"].sum()
def gap(d, f):
    c, tot = plan_costs(d); return 100 * ((f.reindex(TYPES) - 1) * c).sum(axis=1) / tot
def paired(ds, dg):
    m = pd.read_csv(ds / "realisations.csv").merge(pd.read_csv(dg / "realisations.csv"), on=["scenario", "realisation"], suffixes=("_s", "_g"))
    st = (m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]).groupby(m["scenario"]).agg(["mean", "std", "size"]); h = T90 * st["std"] / np.sqrt(st["size"])
    return pd.DataFrame({"km": st["mean"], "lo": st["mean"] - h, "hi": st["mean"] + h})

# bootstrap: both factors of a sample are drawn together
rng = np.random.default_rng(20261222); a = PF.shares(); B = 5000; boot = {}
for t in TYPES:
    x = PF.samples[PF.samples["type_group"] == t][[PF.NONE, PF.PART]].values
    md = np.median(x[rng.integers(0, len(x), (B, len(x)))], axis=1); boot[t] = a[0] * md[:, 0] + a[1] * md[:, 1] + a[2]
boot = pd.DataFrame(boot); c, tot = plan_costs(O / "simple")
gb = pd.DataFrame({s: 100 * ((boot - 1) * c.loc[s]).sum(axis=1) / tot[s] for s in SC})
pick = lambda q: boot.loc[(gb[S2] - gb[S2].quantile(q)).abs().idxmin()]
fmt = lambda f: ",".join(f"{k}={v:.8f}" for k, v in f.items())
FIX = {"NIRM_PARAMS": "1.0,0.1,0.7"}; EX = lambda f: {"NIRM_GEOM_K": "1", "NIRM_GEOM_FACTORS": fmt(f)}
ALT = {"practice_recent": pf["f_practice_2021_25"], "practice_upper": pf["f_practice_upper"], "practice_recent_upper": pf["f_practice_2021_25_upper"]}
ok = PF.samples[~PF.samples["sample_id"].isin(["S03", "S15", "S38", "S85"])].groupby("type_group")[[PF.NONE, PF.PART]].mean()
f_mean = a[0] * ok[PF.NONE] + a[1] * ok[PF.PART] + a[2]   # road-type means without the four terrain-model outliers
SET = {"tau_0.6": {"NIRM_PARAMS": "1.0,0.1,0.6"}, "tau_0.8": {"NIRM_PARAMS": "1.0,0.1,0.8"}, "m_0.75_tau_0.4": {"NIRM_PARAMS": "0.75,0.1,0.4"},
       "classified_share_0.30": {**FIX, "NIRM_CS": "0.30"}, "classified_share_0.45": {**FIX, "NIRM_CS": "0.45"},
       "overlay_cost_GBP50_m2": {**FIX, "NIRM_OV_COST": "50"}, "overlay_cost_GBP75_m2": {**FIX, "NIRM_OV_COST": "75"}}
CPR = ["constant_prices", "constant_prices_opi_infra"]
jobs = {"practice_k1": (ALLOC, {**FIX, "NIRM_GEOM_K": "1", "NIRM_GEOM_STAT": "practice"}), "practice_k06": (ALLOC, {**FIX, "NIRM_GEOM_K": "0.6", "NIRM_GEOM_STAT": "practice"}),
        "practice_p05": (ALLOC, {**FIX, **EX(pick(.05))}), "practice_p95": (ALLOC, {**FIX, **EX(pick(.95))}), "practice_mean_excl": (ALLOC, {**FIX, **EX(f_mean)}), **{k: (ALLOC, {**FIX, **EX(f)}) for k, f in ALT.items()},
        **{k: (ALLOC, {**e, **EX(fp)}) for k, e in SET.items()}, **{k: (O / k / "pipeline" / AL, EX(fp)) for k in CPR}}
def run(it):
    name, (al, env) = it; out = R / name
    if (out / "treatment_summary.csv").exists() and "--force" not in sys.argv: return f"{name}: cached"
    r = subprocess.run(["uv", "run", "-q", *sum([["--with", p] for p in ("pandas", "numpy", "scipy", "matplotlib", "ifcopenshell", "tabulate")], []), "python", str(al)],
                       env=dict(os.environ, **env, NIRM_OUT=str(out), PYTHONIOENCODING="utf8", MPLBACKEND="Agg"), cwd=al.parent, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"{name} failed:\n{r.stderr[-2000:]}")
    return f"{name}: " + next((l for l in r.stdout.splitlines() if "read from IFC" in l), "done")
with ThreadPoolExecutor(4) as ex:
    for m in ex.map(run, jobs.items()): print(m, flush=True)

# ---- scenario table (Table 5)
D1 = ROOT / "01_Data_Collection" / "outputs"; epd = pd.read_csv(D1 / "asphalt_epd.csv").set_index("mix")["kgco2e_per_tonne"]
BIND = epd["AC base/binder"]; cs = pd.read_csv(ROOT / "07_Carbon_Calculation" / "outputs" / "carbon_by_scenario.csv").set_index("scenario")
p = pd.read_csv(O / "simple" / "treatment_plan.csv"); ty = p["SECTION_TYPE_NAME"].str.upper().map(tg); ov = p["treatment"] == "structural_overlay_100mm"
reg = lambda f: (p["asphalt_tonnes"] * (ty.map(f) - 1)).where(ov, 0).groupby(p["scenario"]).sum()
def last(d, col): return pd.read_csv(d / "treatment_summary.csv").groupby("scenario")[col].agg("last" if "poor" in col else "mean")
b, k6, lo, hi, n1 = (paired(O / "simple", d) for d in (R / "practice_k1", R / "practice_k06", R / "practice_p05", R / "practice_p95", O / "geometry_k1"))
u = {k: paired(O / "simple", R / k) for k in ALT}; simple = last(O / "simple", "poor_km_classified_mean")
ovl = lambda d: 100 * (last(d, "area_overlay100_mean") / last(O / "simple", "area_overlay100_mean") - 1)
t = pd.DataFrame({"poor_km_simple": simple, "gap_pct": gap(O / "simple", fp), "gap_p05": gb.quantile(.05), "gap_p95": gb.quantile(.95), "gap_gbp_m_yr": gap(O / "simple", fp) * tot / 1e8 / 15,
    "extra_km": b.km, "ci_lo": b.lo, "ci_hi": b.hi, "env_lo": np.minimum(lo.lo, b.lo), "env_hi": np.maximum(hi.hi, b.hi), "extra_km_k06": k6.km, "extra_pct": 100 * b.km / simple,
    "overlay_area_pct": ovl(R / "practice_k1"), "carbon_simple_kt": cs["tco2e_simple_mid"] / 1000, "carbon_practice_kt": cs["tco2e_simple_mid"] / 1000 + reg(fp) * BIND / 1e6,
    "carbon_noplaning_kt": cs["tco2e_geometry_mid"] / 1000, "np_gap_pct": gap(O / "simple", f0), "np_gap_gbp_m_yr": gap(O / "simple", f0) * tot / 1e8 / 15, "np_km": n1.km, "np_lo": n1.lo, "np_hi": n1.hi,
    **{f"{k}_{x}": v[x] for k, v in u.items() for x in ("km", "lo", "hi")}, **{f"{k}_gap": gap(O / "simple", f) for k, f in ALT.items()}}).loc[SC]
t["carbon_pct"] = 100 * (t.carbon_practice_kt / t.carbon_simple_kt - 1); t["carbon_np_pct"] = 100 * (t.carbon_noplaning_kt / t.carbon_simple_kt - 1)
t["rank_same"] = (simple.loc[SC].rank() == last(R / "practice_k1", "poor_km_classified_mean").loc[SC].rank())
t.round(3).to_csv(O / "practice_results.csv")

# ---- robustness table (Table 6)
rows = []
def add(lab, ds, dg, dn, f=fp, fn=f0):
    g = paired(ds, dg); n = paired(ds, dn) if dn else None; ps = last(ds, "poor_km_classified_mean")
    rows.append(dict(setting=lab, poor_simple_S2=ps[S2], **{f"km_{s[:3].strip()}": g.km[s] for s in SC}, S2_lo=g.lo[S2], S2_hi=g.hi[S2], gap_S2=gap(ds, f)[S2],
                     rank_same=bool((ps.loc[SC].rank() == last(dg, "poor_km_classified_mean").loc[SC].rank()).all()), np_km_S2=n.km[S2] if dn else np.nan, np_gap_S2=gap(ds, fn)[S2] if dn else np.nan))
add("base", O / "simple", R / "practice_k1", O / "geometry_k1")
for k in SET: add(k, O / "robustness" / k / "simple", R / k, O / "robustness" / k / "geometry")
add("bootstrap p05", O / "simple", R / "practice_p05", O / "revision" / "boot_p05", pick(.05)); add("bootstrap p95", O / "simple", R / "practice_p95", O / "revision" / "boot_p95", pick(.95))
add("mean excl. 4 outliers", O / "simple", R / "practice_mean_excl", None, f_mean)
for k in CPR: add(k, O / k / "simple", R / k, O / k / "geometry_k1")
for k, f in ALT.items(): add(k, O / "simple", R / k, None, f)
r = pd.DataFrame(rows).round(2); r.to_csv(O / "practice_robustness.csv", index=False)
s = PF.samples; pooled = a[0] * s[PF.NONE] + a[1] * s[PF.PART] + a[2]
md = f"# Geometry feedback under recorded planing practice\n\nPooled practice factor of the 70 samples: median {pooled.median():.3f}, IQR {pooled.quantile(.25):.3f}-{pooled.quantile(.75):.3f}.\n\n" + t.round(2).T.to_markdown() + "\n\n" + r.to_markdown(index=False)
(O / "practice_results.md").write_text(md, encoding="utf8"); print(md)
