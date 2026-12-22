"""
Review v2 (C2): the constant-price rerun with a construction price index instead of the GDP deflator.
Copy of revision_constant_prices.py; only the index and the output names differ. Index: ONS construction output price
index, infrastructure new work (2015 = 100, monthly, financial-year means), file
01_Data_Collection/inputs/ons_opi/construction_output_price_indices_2026Q3.xlsx. Set NIRM_OPI_SERIES=rm to use
non-housing repair and maintenance instead.

Original purpose: are the results an artefact of nominal prices?

The main runs use nominal structural maintenance spend (2019/20-2024/25) and fixed money budgets, with unit costs from
2022/23-2023/24 council reports. This variant re-runs the whole budget chain in constant 2023/24 prices:
  - historical spend deflated with the HM Treasury / ONS GDP deflator (series L8GG, financial-year means of quarters)
  - the NIAO requirement (GBP143m, taken as 2019/20 prices), the DfI requirement (GBP190m) and the 2025/26 opening
    capital (GBP68m) (both taken as 2025/26 prices) restated in 2023/24 prices
  - the Markov chain is re-estimated (Step 02 calibrate + scenarios) and the section model re-calibrated (Step 04),
    simple and geometry (median factor, K = 1) runs.
Everything runs in a sandbox copy (outputs/constant_prices/pipeline); the main pipeline outputs are not touched.
Outputs: outputs/constant_prices/..., outputs/revision_constant_prices.csv/.md
Run: uv run --with pandas --with numpy --with tabulate python revision_constant_prices.py
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import stats
T90 = stats.t.ppf(0.95, 49)  # review v2: Student t with n - 1 = 49 df instead of z = 1.645
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
SER = os.environ.get("NIRM_OPI_SERIES", "infra")
CP = O / f"constant_prices_opi_{SER}"
SB = CP / "pipeline"
BASE_FY = "2023/24"

# ------------------------------------------------------------ price index (GDP deflator, financial years)
_x = pd.read_excel(ROOT / "01_Data_Collection" / "inputs" / "ons_opi" / "construction_output_price_indices_2026Q3.xlsx",
                   sheet_name="New work" if SER == "infra" else "Repair & maintenance", header=4)
_col = "Infrastructure  index 2015=100" if SER == "infra" else "Non-housing repair and maintenance index 2015=100"
_m = _x[["Time period", _col]].dropna()
_tp = _m["Time period"].astype(str).str.strip()
_yr = _tp.str.extract(r"^(\d{4})")[0].ffill().astype(int)
_mo = _tp.str.extract(r"([A-Z][a-z]{2})$")[0]
_m["date"] = pd.to_datetime(_yr.astype(str) + " " + _mo, format="%Y %b")
_m["fy_start"] = np.where(_m["date"].dt.month <= 3, _m["date"].dt.year - 1, _m["date"].dt.year)
fy = _m.groupby("fy_start").agg(index=(_col, "mean"), n=(_col, "size"))
fy = fy[fy["n"] == 12]
fy.index = [f"{y}/{(y + 1) % 100:02d}" for y in fy.index]
P = fy["index"]
to_base = lambda y: P[BASE_FY] / P[y]
R143, R190, R68 = 143.0 * to_base("2019/20"), 190.0 * to_base("2025/26"), 68.0 * to_base("2025/26")

# ------------------------------------------------------------ sandbox
if "--force" in sys.argv and SB.exists():
    shutil.rmtree(SB)
if not SB.exists():
    shutil.copytree(ROOT / "01_Data_Collection" / "outputs", SB / "01_Data_Collection" / "outputs")
    shutil.copytree(ROOT / "02_Markov_Model" / "scripts", SB / "02_Markov_Model" / "scripts")
    (SB / "02_Markov_Model" / "outputs").mkdir(parents=True)
    shutil.copytree(ROOT / "03_Section_Disaggregation" / "scripts", SB / "03_Section_Disaggregation" / "scripts")
    (SB / "03_Section_Disaggregation" / "outputs").mkdir(parents=True)
    for f in ["sections_with_condition.csv", "state_realisations_baseline.npy"]:
        shutil.copy(ROOT / "03_Section_Disaggregation" / "outputs" / f, SB / "03_Section_Disaggregation" / "outputs" / f)
    shutil.copytree(ROOT / "04_Treatment_Allocation" / "scripts", SB / "04_Treatment_Allocation" / "scripts")
    (SB / "05_Civil3D_Sample_Roads" / "outputs").mkdir(parents=True)
    shutil.copy(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv",
                SB / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")

    # deflate every money column of the spend table to 2023/24 prices
    sp = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "expenditure.csv")
    money = ["sm_capital", "sm_resource", "new_construction_improvement", "routine", "winter", "public_lighting",
             "total_roads_spend", "sm_total", "opening_sm_capital", "capital_uplift"]
    k = sp["year"].map(to_base)
    for c in money:
        sp[c] = sp[c] * k
    sp["status"] = f"constant {BASE_FY} prices (ONS construction OPI {SER})"
    sp.to_csv(SB / "01_Data_Collection" / "outputs" / "expenditure.csv", index=False)

    def patch(path, pairs):
        t = path.read_text(encoding="utf8")
        for a, b in pairs:
            if a not in t:
                raise SystemExit(f"patch target not found in {path.name}: {a}")
            t = t.replace(a, b)
        path.write_text(t, encoding="utf8")

    patch(SB / "02_Markov_Model" / "scripts" / "calibrate.py", [("SM_REQ = 143.0", f"SM_REQ = {R143:.4f}")])
    patch(SB / "02_Markov_Model" / "scripts" / "scenarios.py",
          [("SM_REQ, SM_REQ_NEW = 143.0, 190.0", f"SM_REQ, SM_REQ_NEW = {R143:.4f}, {R190:.4f}"),
           ("S3_BUDGET = 68.0 +", f"S3_BUDGET = {R68:.4f} +"),
           ('"S1 Stable 143": (143.0,', f'"S1 Stable 143": ({R143:.4f},'),
           ('"S1b Stable 190": (190.0,', f'"S1b Stable 190": ({R190:.4f},')])
    patch(SB / "04_Treatment_Allocation" / "scripts" / "allocate.py",
          [("S3_BUDGET = 68.0 +", f"S3_BUDGET = {R68:.4f} +"),
           ('"S1 Stable 143": (143.0,', f'"S1 Stable 143": ({R143:.4f},'),
           ('"S1b Stable 190": (190.0,', f'"S1b Stable 190": ({R190:.4f},'),
           ("np.full(H - 1, 143.0)", f"np.full(H - 1, {R143:.4f})")])

PKG = ["uv", "run", "-q", "--with", "pandas", "--with", "numpy", "--with", "scipy", "--with", "matplotlib", "--with", "tabulate"]


def sh(args, cwd, env=None, tag=""):
    r = subprocess.run(PKG + ["python"] + args, cwd=cwd, env=dict(os.environ, PYTHONIOENCODING="utf8", MPLBACKEND="Agg", **(env or {})),
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{tag} failed:\n{r.stderr[-3000:]}")
    return r.stdout


S02 = SB / "02_Markov_Model" / "scripts"
if not (SB / "02_Markov_Model" / "outputs" / "scenario_results.csv").exists():
    print(sh(["calibrate.py"], S02, tag="calibrate")[-600:], flush=True)
    print(sh(["scenarios.py"], S02, tag="scenarios")[-600:], flush=True)

A04 = SB / "04_Treatment_Allocation" / "scripts"
runs = {"simple": {}, "geometry_k1": {"NIRM_GEOM_K": "1", "NIRM_GEOM_SOURCE": "csv"}}


def run(item):
    name, env = item
    out = CP / name
    if (out / "treatment_summary.csv").exists():
        return f"{name}: cached"
    return f"{name}: " + sh(["allocate.py"], A04, env=dict(env, NIRM_OUT=str(out)), tag=name).strip().splitlines()[-1]


with ThreadPoolExecutor(2) as ex:
    for m in ex.map(run, runs.items()):
        print(m, flush=True)

# ------------------------------------------------------------ compare with the nominal main runs
SC = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
FAC = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
FAC = FAC[(FAC["width_case"] == "mid") & (FAC["treatment"] == "structural_overlay_100mm") & (FAC["treatment_key"] == "resurf")]
FAC = FAC.groupby("type_group")["ratio_tonnes"].median()


def tg(t):
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")


def summary(d_s, d_g, mk_dir):
    s = pd.read_csv(d_s / "realisations.csv")
    g = pd.read_csv(d_g / "realisations.csv")
    m = s.merge(g, on=["scenario", "realisation"], suffixes=("_s", "_g"))
    m["d"] = m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]
    st = m.groupby("scenario")["d"].agg(["mean", "std", "size"])
    p = pd.read_csv(d_s / "treatment_plan.csv")
    f = p["SECTION_TYPE_NAME"].map(tg).map(FAC).fillna(FAC["single"])
    gap = (p["cost_gbp"] * (f - 1)).where(p["treatment"] == "structural_overlay_100mm", 0.0).groupby(p["scenario"]).sum() \
        / p.groupby("scenario")["cost_gbp"].sum() * 100
    spend = p.groupby("scenario")["cost_gbp"].sum() / 15 / 1e6
    mk = pd.read_csv(mk_dir / "scenario_headline.csv").set_index("scenario") if (mk_dir / "scenario_headline.csv").exists() else None
    out = pd.DataFrame({"section_poor_km_simple": s.groupby("scenario")["poor_km_2039_40"].mean(),
                        "extra_poor_km": st["mean"], "ci90_lo": st["mean"] - T90 * st["std"] / np.sqrt(st["size"]),
                        "ci90_hi": st["mean"] + T90 * st["std"] / np.sqrt(st["size"]),
                        "costing_gap_pct": gap, "plan_spend_gbp_m_per_yr": spend}).reindex(SC)
    return out, mk


nom, mk_nom = summary(O / "simple", O / "geometry_k1", ROOT / "02_Markov_Model" / "outputs")
cp, mk_cp = summary(CP / "simple", CP / "geometry_k1", SB / "02_Markov_Model" / "outputs")
budgets = pd.Series({"S1b Stable 190": R190, "S1 Stable 143": R143,
                     "S2 Historical 115.8": pd.read_csv(SB / "01_Data_Collection" / "outputs" / "expenditure.csv")["sm_total"].mean(),
                     "S4 Needs-based 115.8": np.nan, "S5 Optimised 115.8": np.nan,
                     "S3 Constrained 87.3": np.nan})
budgets[["S4 Needs-based 115.8", "S5 Optimised 115.8"]] = budgets["S2 Historical 115.8"]
sp_c = pd.read_csv(SB / "01_Data_Collection" / "outputs" / "expenditure.csv")
budgets["S3 Constrained 87.3"] = R68 + sp_c["sm_resource"].mean()
res = pd.concat({"nominal": nom, f"constant {BASE_FY}": cp}, axis=1)
res.insert(0, ("constant", f"budget_{BASE_FY}_gbp_m"), budgets)

# Markov chain Poor km 2039/40 (mean) under both price bases
def chain_poor(mk_dir):
    sr = pd.read_csv(mk_dir / "scenario_results.csv")
    ln = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "network_length.csv").iloc[-1]
    km = {"A": ln["a_total_km"], "B": ln["b_km"], "C": ln["c_km"]}
    last = sr[(sr["year"] == "2039/40") & (sr["state"] == "poor")]
    return last.assign(km=last["road_class"].map(km) * last["mean"] / 100).groupby("scenario")["km"].sum().reindex(SC)


res[("chain", "poor_km_nominal")] = chain_poor(ROOT / "02_Markov_Model" / "outputs")
res[("chain", f"poor_km_constant_{BASE_FY}")] = chain_poor(SB / "02_Markov_Model" / "outputs")
res.round(2).to_csv(O / f"revision_constant_prices_opi_{SER}.csv")
cal = pd.read_csv(CP / "simple" / "calibration_near_best.csv").sort_values("rmse_combined").iloc[0]
lines = [f"# Revision: results in constant {BASE_FY} prices", "",
         f"ONS construction output price index ({SER}), financial-year means: " +
         ", ".join(f"{y} {P[y]:.2f}" for y in ["2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25", "2025/26"]) + ".",
         f"Requirements in {BASE_FY} prices: NIAO GBP143m (2019/20) -> {R143:.1f}; DfI GBP190m (2025/26) -> {R190:.1f}; "
         f"opening capital GBP68m (2025/26) -> {R68:.1f}.",
         f"Section model re-calibrated in constant prices: m = {cal['det_multiplier']}, alpha = {cal['alpha_preventive']}, "
         f"tau = {cal['tau_targeting']} (RMSE {cal['rmse_combined']:.2f} pp).", "",
         res.round(1).to_markdown(), ""]
(O / f"revision_constant_prices_opi_{SER}.md").write_text("\n".join(lines), encoding="utf8")
print("\n".join(lines))

# flat copy for the manuscript table generator
flat = cp.add_prefix("cp_").join(nom.add_prefix("nom_"))
flat["cp_budget_gbp_m"] = budgets
flat["chain_poor_km_nominal"] = res[("chain", "poor_km_nominal")]
flat["chain_poor_km_cp"] = res[("chain", f"poor_km_constant_{BASE_FY}")]
flat["cp_tau"], flat["cp_m"], flat["cp_alpha"] = cal["tau_targeting"], cal["det_multiplier"], cal["alpha_preventive"]
flat.index.name = "scenario"
flat.round(3).to_csv(O / f"revision_constant_prices_opi_{SER}_flat.csv")
