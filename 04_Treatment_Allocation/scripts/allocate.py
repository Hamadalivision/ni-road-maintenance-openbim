"""
Step 04 (Day 5): section-level, budget-constrained treatment allocation.

Why this model
  The Step 02 Markov chain lets the treated volume grow with the stock of Poor road,
  so it does not enforce the budget. Here money is a hard limit: each year a fixed
  budget buys treatments section by section until it runs out. The funding response
  therefore comes from treatment costs, not from prior assumptions.

Model
  - States per section: Good / Average / Poor.
  - Each year: the budget is split across classes (scenario rule) and spent worst-first
    (Poor, then Average; higher defect score first). Unspent money is pooled across classes.
    Treated sections become Good. Untreated sections deteriorate with probabilities d1
    (Good->Average) and d2 (Average->Poor), drawn per realisation from the Step 02 posterior.
  - Spend in year t-1 funds treatments in year t (Step 02 timing).
  - Treatment budget = SM total x capital share x classified share x A/B/C area share. The classified
    share (0.38) is an assumption informed by scheme counts in three DfI council reports (tested 0.30-0.45); three behavioural parameters are fitted on history.

Calibration and back-test (2019/20 -> 2024/25)
  - Start: section states in 2019/20, assigned within council x class cells to match NISRA
    SCANNERLGD 2019/20, ranked by 2019/20 defects only (no look-ahead).
  - Run 2020/21-2024/25 with the actual spend 2019/20-2023/24.
  - Fit deterioration multiplier, preventive share and targeting efficiency to observed national
    Poor % and Good % by class (A, B, C).
  - Check against what was not fitted: Poor % in the 33 council x class cells in 2024/25. National Good % is part of the fit.

Projection (2025/26 -> 2039/40)
  - Start: 2024/25 section states from Step 03. Six budget scenarios as in Step 02.

Scope: A, B and C roads. DfI publishes no Good/Average/Poor condition for motorways, so motorway
sections are not simulated; their share of the classified budget (by carriageway area) is set aside.

Quantities use the SIMPLE method (area = length x mid width, tonnes = area x depth x 2.35).
Step 05 compares this with Civil 3D geometry.

Run: uv run --with pandas --with numpy --with scipy --with matplotlib --with tabulate python allocate.py
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "03_Section_Disaggregation" / "scripts"))
from section_model import eb_rate, assign_states  # noqa: E402

import os  # noqa: E402
# Geometry mode (Step 08): NIRM_GEOM_K > 0 makes 100 mm overlays cost and weigh what the LiDAR geometry implies.
#   tonnes x geometry factor f (Step 05 median by road type); cost x (1 + K (f - 1)), K = share of the overlay
#   cost that scales with asphalt quantity. Applied to the projections only: calibration and back-test are
#   unchanged, so the comparison isolates the effect of real quantities on a fixed budget.
GEOM_K = float(os.environ.get("NIRM_GEOM_K", "0"))
OUT = Path(os.environ["NIRM_OUT"]) if os.environ.get("NIRM_OUT") else ROOT / "04_Treatment_Allocation" / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(20261119)
SIM_SEED = int(os.environ.get("NIRM_SEED", "20251126"))         # seed of every simulation run (common random numbers)
N_CAL = 30                   # realisations per calibration grid point
CLASSES = ["A", "B", "C"]
H = 15
YEARS = [f"{2025 + i}/{(26 + i) % 100:02d}" for i in range(H)]
HIST = ["2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25"]
N_REAL = 50
DENSITY = 2.35

# ------------------------------------------------------------------ inputs
D1 = ROOT / "01_Data_Collection" / "outputs"
sec = pd.read_csv(ROOT / "03_Section_Disaggregation" / "outputs" / "sections_with_condition.csv", low_memory=False)
real_2425 = np.load(ROOT / "03_Section_Disaggregation" / "outputs" / "state_realisations_baseline.npy")[:N_REAL]
# keep A, B, C; the motorway share of classified carriageway area is set aside from the budget
ABC_AREA_SHARE = sec.loc[sec["CLASS"].isin(CLASSES), "area_m2_mid"].sum() / sec["area_m2_mid"].sum()
keep_abc = sec["CLASS"].isin(CLASSES).values
sec = sec[keep_abc].reset_index(drop=True)
real_2425 = real_2425[:, keep_abc]
tm = pd.read_csv(D1 / "treatments_m2.csv").set_index("treatment")
spend = pd.read_csv(D1 / "expenditure.csv")
cond_nat = pd.read_csv(D1 / "condition.csv")
lgdc = pd.read_csv(D1 / "scanner_lgd.csv")
lgdc = lgdc[~lgdc["lgd"].str.contains("Northern Ireland")]
post = pd.read_csv(ROOT / "02_Markov_Model" / "outputs" / "posterior_draws_full.csv")
mk = pd.read_csv(ROOT / "02_Markov_Model" / "outputs" / "scenario_results.csv")
opt = pd.read_csv(ROOT / "02_Markov_Model" / "outputs" / "optimised_allocation.csv").set_index("road_class")

CAP_SHARE = (spend["sm_capital"] / spend["sm_total"]).mean()
SM = dict(zip(spend["year"], spend["sm_total"]))
B_HIST = spend["sm_total"].mean()
S3_BUDGET = 68.0 + spend["sm_resource"].mean()       # 2025/26 opening capital (DfI) + mean SM resource

n = len(sec)
cls = sec["CLASS"].values
cls_idx = np.array([CLASSES.index(c) for c in cls])
area = sec["area_m2_mid"].values
km = sec["length_km"].values
km_cls = np.array([km[cls == c].sum() for c in CLASSES])
score_full = sec["defect_score"].values
typ = sec["SECTION_TYPE_NAME"].fillna("").astype(str)
wide = (cls == "M") | typ.str.startswith(("DUAL", "SLIP", "ROUNDABOUT")).values

treat_avg = np.where(wide, "resurfacing_40mm", "surface_dressing")
treat_poor = np.where(np.isin(cls, ["A", "M"]), "structural_overlay_100mm", "resurfacing_40mm")
if os.environ.get("NIRM_OV_COST"):   # sensitivity: overlay unit cost (GBP/m2), calibrated parameters kept
    tm.loc["structural_overlay_100mm", "cost_gbp_m2"] = float(os.environ["NIRM_OV_COST"])
OV_TYPES = ["dual", "motorway", "roundabout_slip", "single"]
ov_type = np.select([typ.str.upper().str.startswith("MOTORWAY").values, typ.str.upper().str.startswith("DUAL").values,
                     typ.str.upper().str.startswith(("ROUNDABOUT", "SLIP")).values], ["motorway", "dual", "roundabout_slip"], default="single")
OV_RATE = float(tm.loc["structural_overlay_100mm", "cost_gbp_m2"])
cost_avg = area * tm.loc[treat_avg, "cost_gbp_m2"].values
cost_poor = area * tm.loc[treat_poor, "cost_gbp_m2"].values
depth_avg = tm.loc[treat_avg, "depth_mm"].values / 1000
depth_poor = tm.loc[treat_poor, "depth_mm"].values / 1000

# deterioration draws per realisation (posterior, Step 02)
D1D2 = np.zeros((N_REAL, n, 2))
for k, c in enumerate(CLASSES):
    p = post[post["road_class"] == c][["d1", "d2"]].values
    pick = p[RNG.integers(0, len(p), N_REAL)]
    D1D2[:, cls == c, :] = pick[:, None, :]
# Representative realisation for the exported section plan (IFC tasks, carbon per task): the realisation whose
# deterioration draws (d1, d2 for A, B, C) are closest to the posterior medians, in posterior-sd units.
# It depends only on the posterior draws, so it is the same in every scenario and in the Step 08 geometry runs.
_z = np.zeros(N_REAL)
for k, c in enumerate(CLASSES):
    p = post[post["road_class"] == c][["d1", "d2"]]
    _z += (((D1D2[:, cls == c, :][:, 0, :] - p.median().values) / p.std().values) ** 2).sum(axis=1)
REP = int(np.argmin(_z))

area_share = np.array([area[cls == c].sum() for c in CLASSES]) / area.sum()
OPT_SHARE = area_share * (opt["optimised_share_pct"].reindex(CLASSES).values / opt["km_share_pct"].reindex(CLASSES).values)
OPT_SHARE /= OPT_SHARE.sum()

pd.DataFrame([
    {"state": "Average", "sections": "A single, B, C", "treatment": "surface_dressing"},
    {"state": "Average", "sections": "M, dual, slip, roundabout", "treatment": "resurfacing_40mm"},
    {"state": "Poor", "sections": "B, C", "treatment": "resurfacing_40mm"},
    {"state": "Poor", "sections": "A, M", "treatment": "structural_overlay_100mm"}]).merge(
    tm[["depth_mm", "cost_gbp_m2", "cost_lo", "cost_hi"]], left_on="treatment", right_index=True).to_csv(
    OUT / "treatment_rules.csv", index=False)
tm.reset_index().to_csv(OUT / "unit_costs.csv", index=False)


# ------------------------------------------------------------ simulator
def simulate(init, driver, cshare, alloc="proportional", score=score_full, alpha=0.0, mult=1.0, tau=1.0,
             n_real=N_REAL, record_years=None, seed=SIM_SEED):
    """
    init   : int array (n_real, n) of starting states
    driver : £m SM spend funding each simulated year (len = years simulated)
    alpha  : share of each class budget reserved for preventive treatment of Average
             sections; the rest goes to Poor sections. Leftovers are pooled, worst first.
    mult   : multiplier on the Step 02 deterioration probabilities. Step 02 rates are NET of
             an assumed treatment rate, so gross deterioration (no treatment) is higher; mult is
             fitted to the 2019/20-2024/25 history.
    tau    : targeting efficiency. Of the resurfacing money (1 - alpha), a share tau goes worst-first
             to Poor sections; the rest funds resurfacing chosen for other reasons (safety, skid
             resistance, hierarchy, programme packaging), modelled as random sections of the class.
    seed   : every call starts its own random stream from the same seed (common random numbers), so
             calibration grid points, scenarios and the Step 08 geometry runs differ only through their
             inputs, not through Monte Carlo noise.
    Returns states per year (n_real, T, n), quantities dict (n_real, T), plan (representative realisation REP).
    """
    rng = np.random.default_rng(seed)
    T = len(driver)
    tb = np.asarray(driver) * 1e6 * CAP_SHARE * cshare * ABC_AREA_SHARE
    states = np.zeros((n_real, T, n), dtype=np.int8)
    q = {k: np.zeros((n_real, T)) for k in ["cost", "km_treated", "area_sd", "area_inlay40", "area_overlay100", "tonnes"]
         + [f"overlay_gbp_{g}" for g in OV_TYPES]}         # overlay cost at the simple unit rate, by road type
    plan = []
    for r in range(n_real):
        s = init[r].copy()
        d1 = np.clip(D1D2[r, :, 0] * mult, 0, 0.95)
        d2 = np.clip(D1D2[r, :, 1] * mult, 0, 0.95)
        for t in range(T):
            if alloc == "proportional":
                sh = area_share
            elif alloc == "fixed_opt":
                sh = OPT_SHARE
            else:  # needs_based: share ~ current Poor km of the class
                w = np.array([km[(cls == c) & (s == 2)].sum() for c in CLASSES])
                sh = w / w.sum() if w.sum() > 0 else area_share
            budgets = tb[t] * sh
            cand_cost = np.where(s == 2, cost_poor, np.where(s == 1, cost_avg, np.inf))
            key = np.where(s == 2, 2.0, np.where(s == 1, 1.0, -1.0)) * 1e6 + score
            treated = np.zeros(n, bool)
            other = np.zeros(n, bool)          # resurfaced for other priorities
            left = 0.0
            for k in range(len(CLASSES)):
                cm = cls_idx == k
                # targeted resurfacing of Poor, worst first
                idx = np.where(cm & (s == 2))[0]
                idx = idx[np.argsort(-score[idx])]
                pot = budgets[k] * (1.0 - alpha) * tau
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()
                # preventive treatment of Average, worst first
                idx = np.where(cm & (s == 1) & ~treated)[0]
                idx = idx[np.argsort(-score[idx])]
                pot = budgets[k] * alpha
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()
                # resurfacing chosen for other priorities: random sections of the class
                pot = budgets[k] * (1.0 - alpha) * (1.0 - tau)
                if pot > 0:
                    # permute ALL sections of the class, then drop treated ones: the number of random draws
                    # does not depend on costs, so runs that differ only in unit costs (Step 08) share the
                    # same random numbers (common random numbers) and differ only through the costs
                    idx = np.where(cm)[0]
                    idx = idx[rng.permutation(len(idx))]
                    idx = idx[~treated[idx]]
                    ok = idx[np.cumsum(cost_poor[idx]) <= pot]
                    treated[ok] = True
                    other[ok] = True
            idx = np.where((s > 0) & ~treated)[0]
            idx = idx[np.argsort(-key[idx])]
            ok = idx[np.cumsum(cand_cost[idx]) <= left]
            treated[ok] = True
            rs = treated & ((s == 2) | other)            # resurfacing-type treatments
            pv = treated & (s == 1) & ~other             # preventive treatments of Average
            q["cost"][r, t] = cost_poor[rs].sum() + cost_avg[pv].sum()
            q["km_treated"][r, t] = km[treated].sum()
            q["area_sd"][r, t] = area[pv & (treat_avg == "surface_dressing")].sum()
            q["area_inlay40"][r, t] = area[(pv & (treat_avg == "resurfacing_40mm")) | (rs & (treat_poor == "resurfacing_40mm"))].sum()
            q["area_overlay100"][r, t] = area[rs & (treat_poor == "structural_overlay_100mm")].sum()
            _ov = rs & (treat_poor == "structural_overlay_100mm")
            for g in OV_TYPES:
                q[f"overlay_gbp_{g}"][r, t] = area[_ov & (ov_type == g)].sum() * OV_RATE
            q["tonnes"][r, t] = DENSITY * ((area[rs] * depth_poor[rs]).sum() + (area[pv] * depth_avg[pv]).sum())
            if record_years is not None and r == REP:
                for i in np.where(treated)[0]:
                    res = rs[i]
                    plan.append((record_years[t], sec["SECTION_CODE"].iat[i], cls[i], ["Good", "Average", "Poor"][s[i]],
                                 treat_poor[i] if res else treat_avg[i], area[i],
                                 area[i] * (depth_poor[i] if res else depth_avg[i]) * DENSITY,
                                 cost_poor[i] if res else cost_avg[i]))
            u = rng.random(n)
            new = s.copy()
            new[(s == 0) & (u < d1)] = 1
            new[(s == 1) & (u < d2)] = 2
            new[treated] = 0
            s = new
            states[r, t] = s
    return states, q, plan


def class_pct(states, state_val):
    """(n_real, T, n) -> mean % of class km in state, shape (T, classes)."""
    out = np.zeros((states.shape[1], len(CLASSES)))
    for k in range(len(CLASSES)):
        m = cls_idx == k
        out[:, k] = ((states[:, :, m] == state_val) * km[m]).sum(axis=2).mean(axis=0) / km[m].sum() * 100
    return out


# ------------------------------------------------- 2019/20 starting states
def lgd_target(year, c, lgd):
    if c != "M":
        r = lgdc[(lgdc["year"] == year) & (lgdc["road_class"] == c) & (lgdc["lgd"] == lgd)]
        if len(r):
            v = r[["good_pct", "average_pct", "poor_pct"]].values[0]
            return v / v.sum()
    v = cond_nat[(cond_nat["year"] == year) & (cond_nat["road_class"] == c)][["good_pct", "average_pct", "poor_pct"]].values[0]
    return v / v.sum()


L = km.clip(min=0.01)
score_1920 = eb_rate(sec["defects_2019"].values, L, cls)          # 2019/20 defects only
init_1920 = np.zeros((N_REAL, n), dtype=np.int8)
for cell in sec["cell"].unique():
    m = (sec["cell"] == cell).values
    c, lgd = cell.split("|")
    init_1920[:, m] = assign_states(km[m], score_1920[m], lgd_target("2019/20", c, lgd), 0.5, RNG, N_REAL)

obs_poor = np.array([[cond_nat[(cond_nat["year"] == y) & (cond_nat["road_class"] == c)]["poor_pct"].iat[0]
                      for c in CLASSES] for y in HIST[1:]])
obs_good = np.array([[cond_nat[(cond_nat["year"] == y) & (cond_nat["road_class"] == c)]["good_pct"].iat[0]
                      for c in CLASSES] for y in HIST[1:]])
hist_driver = [SM[y] for y in HIST[:-1]]                                # 2019/20..2023/24 fund 2020/21..2024/25

# ---------------------------------------------------- calibrate on history
FIT = [0, 1, 2]   # A, B, C
# Budget share for classified roads is an ASSUMPTION informed by scheme counts: in the three Northern Division council
# reports parsed (2022/23-2023/24) A, B, C roads make up 38-39% of listed resurfacing schemes and 26-32% of surface
# dressing schemes. These are counts of roads, not spend. Central 0.38, tested 0.30-0.45.
CS = 0.38
# Three behavioural parameters are fitted:
#   mult  = gross deterioration multiplier on Step 02 rates
#   alpha = preventive share of each class budget
#   tau   = targeting efficiency of resurfacing money
# Stage 1: history fit, RMSE of Poor % and Good % for A, B, C, 2020/21-2024/25.
# The best history fit is used. Sets within 0.15 pp of it are kept and their 15-year projection
# at £143m/yr is reported as structural uncertainty (history alone cannot separate mult and tau).
calib = []
FORCED = os.environ.get("NIRM_PARAMS")      # "m,alpha,tau": skip the grid (robustness runs)
for mult in ([] if FORCED else [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5]):
    for alpha in [0.0, 0.1, 0.2, 0.3]:
        for tau in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0]:
            st, _, _ = simulate(init_1920[:N_CAL], hist_driver, CS, score=score_1920, alpha=alpha, mult=mult, tau=tau, n_real=N_CAL)
            sp, sg = class_pct(st, 2), class_pct(st, 0)
            e_p = np.sqrt(np.mean((sp[:, FIT] - obs_poor[:, FIT]) ** 2))
            e_g = np.sqrt(np.mean((sg[:, FIT] - obs_good[:, FIT]) ** 2))
            calib.append({"det_multiplier": mult, "alpha_preventive": alpha, "tau_targeting": tau,
                          "rmse_poor_pp": e_p, "rmse_good_pp": e_g, "rmse_combined": np.sqrt((e_p ** 2 + e_g ** 2) / 2),
                          **{f"sim_poor_{c}_2425": sp[-1, k] for k, c in enumerate(CLASSES)}})
calib = pd.DataFrame(calib, columns=["det_multiplier", "alpha_preventive", "tau_targeting", "rmse_poor_pp", "rmse_good_pp", "rmse_combined"])
start_poor_km = ((real_2425 == 2) * km).sum(axis=1).mean()
near = calib[calib["rmse_combined"] <= calib["rmse_combined"].min() + 0.15].copy()
ss = []
for _, row in near.iterrows():
    st, _, _ = simulate(real_2425[:N_CAL], np.r_[SM["2024/25"], np.full(H - 1, 143.0)], CS, alpha=row["alpha_preventive"],
                        mult=row["det_multiplier"], tau=row["tau_targeting"], n_real=N_CAL)
    ss.append(((st[:, -1, :] == 2) * km).sum(axis=1).mean())
near["poor_km_2039_40_at_143"] = ss
near["steady_state_gap_km"] = (near["poor_km_2039_40_at_143"] - start_poor_km).abs()
if FORCED:
    MULT, ALPHA, TAU = [float(v) for v in FORCED.split(",")]
    best = pd.Series({"det_multiplier": MULT, "alpha_preventive": ALPHA, "tau_targeting": TAU, "rmse_poor_pp": np.nan, "rmse_good_pp": np.nan})
else:
    best = near.sort_values(["rmse_combined", "rmse_poor_pp"]).iloc[0]
    MULT, ALPHA, TAU = float(best["det_multiplier"]), float(best["alpha_preventive"]), float(best["tau_targeting"])
CS_PROJ = float(os.environ.get("NIRM_CS", CS))   # classified share used in the projections (sensitivity)
calib.round(3).to_csv(OUT / "calibration_grid.csv", index=False)
near.round(3).to_csv(OUT / "calibration_near_best.csv", index=False)
area_unclassified_guess = 15886 * 1000 * 5.0
area_share_classified = area.sum() / (area.sum() + area_unclassified_guess)
print(f"Budget share {CS:.2f} (evidence); fitted: deterioration x{MULT:.2f}, preventive {ALPHA:.2f}, targeting {TAU:.2f}")

# back-test at the calibrated values, full realisations
st_h, q_h, _ = simulate(init_1920, hist_driver, CS, score=score_1920, alpha=ALPHA, mult=MULT, tau=TAU)
bt_poor, bt_good = class_pct(st_h, 2), class_pct(st_h, 0)
bt = []
for t, y in enumerate(HIST[1:]):
    for k, c in enumerate(CLASSES):
        bt.append({"year": y, "road_class": c, "poor_sim": bt_poor[t, k], "poor_obs": obs_poor[t, k],
                   "good_sim": bt_good[t, k], "good_obs": obs_good[t, k]})
bt = pd.DataFrame(bt)
bt.round(2).to_csv(OUT / "backtest_national.csv", index=False)

# spatial validation: council x class Poor % in 2024/25 (not fitted)
sp_rows = []
for cell in sec["cell"].unique():
    c, lgd = cell.split("|")
    if c == "M":
        continue
    m = (sec["cell"] == cell).values
    sim = ((st_h[:, -1, m] == 2) * km[m]).sum(axis=1).mean() / km[m].sum() * 100
    sp_rows.append({"cell": cell, "poor_sim_2425": sim, "poor_obs_2425": lgd_target("2024/25", c, lgd)[2] * 100,
                    "poor_obs_1920": lgd_target("2019/20", c, lgd)[2] * 100})
spv = pd.DataFrame(sp_rows)
spv.round(2).to_csv(OUT / "backtest_council_cells.csv", index=False)
from scipy.stats import spearmanr, pearsonr  # noqa: E402
mad_cells = (spv["poor_sim_2425"] - spv["poor_obs_2425"]).abs().mean()
mad_cells_naive = (spv["poor_obs_1920"] - spv["poor_obs_2425"]).abs().mean()
r_cells = pearsonr(spv["poor_sim_2425"], spv["poor_obs_2425"]).statistic

# ------------------------------------------------------- geometry mode
if GEOM_K > 0:
    _g = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
    _g = _g[(_g["width_case"] == "mid") & (_g["treatment"] == "structural_overlay_100mm") & (_g["treatment_key"] == "resurf")]
    # NIRM_GEOM_STAT: "median" (central, robust) or "mean" (upper: all 70 samples incl. bridges/junctions)
    # or "practice" (base case of the paper: DfI's recorded planing practice, Step 05 practice_factor.py)
    _stat = os.environ.get("NIRM_GEOM_STAT", "median")
    _fac = (pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "practice_factors.csv").set_index("type_group")["f_practice"]
            if _stat == "practice" else _g.groupby("type_group")["ratio_tonnes"].agg(_stat))
    # NIRM_GEOM_FACTORS: explicit factors "dual=1.11,single=1.19,..." (revision runs: bootstrap bounds, screened mean);
    # these do not exist in the IFC file, so they are taken as given and the IFC read-back is skipped
    if os.environ.get("NIRM_GEOM_FACTORS"):
        _fac = pd.Series({k: float(v) for k, v in (kv.split("=") for kv in os.environ["NIRM_GEOM_FACTORS"].split(","))})
        os.environ["NIRM_GEOM_SOURCE"] = "csv"
    _tg =np.select([typ.str.upper().str.startswith("MOTORWAY").values, typ.str.upper().str.startswith("DUAL").values,
                     typ.str.upper().str.startswith(("ROUNDABOUT", "SLIP")).values],
                    ["motorway", "dual", "roundabout_slip"], default="single")
    _f_csv = np.where(treat_poor == "structural_overlay_100mm", pd.Series(_tg).map(_fac).fillna(_fac["single"]).values, 1.0)
    # One-pass exchange: by default the factors are read back from the IFC 4.3 network file (Step 06, property set
    # NIRM_GeometryFactor on each section's IfcPavement) and checked against the Step 05 values they were written from.
    if os.environ.get("NIRM_GEOM_SOURCE", "ifc") == "ifc":
        import ifcopenshell
        import ifcopenshell.util.element as ifc_el
        _prop = {"median": "OverlayTonnesFactor", "practice": "OverlayTonnesFactor_RecordedPractice"}.get(_stat, "OverlayFactor_Mean")
        _m = ifcopenshell.open(str(ROOT / "06_IFC_BIM_Model" / "outputs" / "NI_road_network.ifc"))
        _ifc = {}
        for _pav in _m.by_type("IfcPavement"):
            _ps = ifc_el.get_psets(_pav).get("NIRM_GeometryFactor")
            if _ps and _prop in _ps:
                _ifc[_pav.Name.removesuffix(" surfacing")] = _ps[_prop]
        _fi = sec["SECTION_CODE"].map(_ifc)
        if _fi.isna().any():
            raise SystemExit(f"IFC lacks {_prop} for {int(_fi.isna().sum())} sections; rebuild Step 06 first")
        _f = np.where(treat_poor == "structural_overlay_100mm", _fi.values, 1.0)
        _dev = float(np.abs(_f - _f_csv).max())
        if _dev > 1e-6:
            raise SystemExit(f"factors read from IFC differ from Step 05 by up to {_dev:.2e}")
        print(f"geometry factors read from IFC ({_prop}, {len(_ifc)} pavements); max difference to Step 05: {_dev:.1e}")
    else:
        _f = _f_csv
    cost_poor = cost_poor * (1 + GEOM_K * (_f - 1))
    depth_poor = depth_poor * _f
    print(f"geometry mode: K={GEOM_K}, overlay sections {int((_f > 1).sum())}, mean factor {_f[_f > 1].mean():.3f}")

# ------------------------------------------------------------ projections
SCEN = {"S1 Stable 143": (143.0, "proportional"), "S1b Stable 190": (190.0, "proportional"),
        "S2 Historical 115.8": (B_HIST, "proportional"), "S3 Constrained 87.3": (S3_BUDGET, "proportional"),
        "S4 Needs-based 115.8": (B_HIST, "needs_based"), "S5 Optimised 115.8": (B_HIST, "fixed_opt")}
if os.environ.get("NIRM_SCEN"):        # run only the scenarios whose name starts with this text (uncertainty runs)
    SCEN = {k: v for k, v in SCEN.items() if k.startswith(os.environ["NIRM_SCEN"])}
summ, cond_rows, plan_rows, real_rows = [], [], [], []
for name, (b, alloc) in SCEN.items():
    driver = np.r_[SM["2024/25"], np.full(H - 1, b)]
    st, q, plan = simulate(real_2425, driver, CS_PROJ, alloc, alpha=ALPHA, mult=MULT, tau=TAU, record_years=YEARS)
    pp, pg = class_pct(st, 2), class_pct(st, 0)
    poor_km_draws = np.stack([((st[:, :, cls_idx == k] == 2) * km[cls_idx == k]).sum(axis=2) for k in range(len(CLASSES))], axis=2)
    for t in range(H):
        row = {"scenario": name, "year": YEARS[t]}
        for kq, v in q.items():
            row[f"{kq}_mean"], row[f"{kq}_p05"], row[f"{kq}_p95"] = v[:, t].mean(), np.percentile(v[:, t], 5), np.percentile(v[:, t], 95)
        tot = poor_km_draws[:, t, :].sum(axis=1)
        row["poor_km_classified_mean"], row["poor_km_p05"], row["poor_km_p95"] = tot.mean(), np.percentile(tot, 5), np.percentile(tot, 95)
        summ.append(row)
        for k, c in enumerate(CLASSES):
            mv = mk[(mk["scenario"] == name) & (mk["year"] == YEARS[t]) & (mk["road_class"] == c) & (mk["state"] == "poor")]["mean"]
            cond_rows.append({"scenario": name, "year": YEARS[t], "road_class": c, "poor_pct_bottom_up": pp[t, k],
                              "good_pct_bottom_up": pg[t, k], "poor_pct_markov": float(mv.iloc[0]) if len(mv) else np.nan})
    plan_rows += [(name,) + p for p in plan]
    # per-realisation outputs: final Poor km (paired comparisons, Step 08) and first-year class shares (2025/26 prediction)
    for r_ in range(st.shape[0]):
        row = {"scenario": name, "realisation": r_, "poor_km_2039_40": poor_km_draws[r_, -1, :].sum()}
        for k, c in enumerate(CLASSES):
            m = cls_idx == k
            for sv, lab in [(2, "poor"), (0, "good")]:
                row[f"{lab}_pct_{c}_{YEARS[0].replace('/', '_')}"] = ((st[r_, 0, m] == sv) * km[m]).sum() / km[m].sum() * 100
        real_rows.append(row)
summ = pd.DataFrame(summ)
pd.DataFrame(real_rows).round(3).to_csv(OUT / "realisations.csv", index=False)
cond = pd.DataFrame(cond_rows)
summ.round(2).to_csv(OUT / "treatment_summary.csv", index=False)
cond.round(3).to_csv(OUT / "condition_bottom_up_vs_markov.csv", index=False)

if FORCED:   # robustness run: export the plan and stop (no sensitivity runs, summary or figures)
    _pl = pd.DataFrame(plan_rows, columns=["scenario", "year", "SECTION_CODE", "road_class", "state_before", "treatment",
                                           "area_m2", "asphalt_tonnes", "cost_gbp"])
    _pl.merge(sec[["SECTION_CODE", "SECTION_TYPE_NAME"]], on="SECTION_CODE", how="left").to_csv(OUT / "treatment_plan.csv", index=False)
    print(f"robustness run done: m={MULT}, alpha={ALPHA}, tau={TAU}, CS={CS_PROJ}, overlay cost={tm.loc['structural_overlay_100mm', 'cost_gbp_m2']}")
    sys.exit(0)

# preventive-share policy lever (S2 budget): same money, different split
prio = []
for a in [0.0, ALPHA, 0.3, 0.5, 0.7]:
    st, q, _ = simulate(real_2425, np.r_[SM["2024/25"], np.full(H - 1, B_HIST)], CS, alpha=a, mult=MULT, tau=TAU)
    pk = ((st[:, -1, :] == 2) * km).sum(axis=1)
    pg = ((st[:, -1, :] == 0) * km).sum(axis=1)
    prio.append({"preventive_share": round(a, 2), "calibrated": a == ALPHA, "poor_km_2039_40_mean": pk.mean(),
                 "p05": np.percentile(pk, 5), "p95": np.percentile(pk, 95), "good_km_2039_40_mean": pg.mean(),
                 "km_treated_per_yr": q["km_treated"].mean(), "asphalt_t_per_yr": q["tonnes"].mean()})
prio = pd.DataFrame(prio)
prio.round(1).to_csv(OUT / "preventive_share_sensitivity.csv", index=False)

# classified-share sensitivity (S2): how much do projections depend on the calibrated share?
cs_sens = []
for cs in [0.30, CS, 0.45]:
    st, q, _ = simulate(real_2425, np.r_[SM["2024/25"], np.full(H - 1, B_HIST)], cs, alpha=ALPHA, mult=MULT, tau=TAU)
    cs_sens.append({"classified_share": round(cs, 2), "poor_km_2039_40": ((st[:, -1, :] == 2) * km).sum(axis=1).mean()})
cs_sens = pd.DataFrame(cs_sens)

# plan export
plan_df = pd.DataFrame(plan_rows, columns=["scenario", "year", "SECTION_CODE", "road_class", "state_before", "treatment",
                                           "area_m2", "asphalt_tonnes", "cost_gbp"])
plan_df = plan_df.merge(sec[["SECTION_CODE", "SECTION_NAME", "SECTION_TYPE_NAME", "lgd", "length_km", "width_lo", "width_mid",
                             "width_hi", "easting", "northing", "location_source", "in_open_lidar", "aadt"]],
                        on="SECTION_CODE", how="left")
plan_df.to_csv(OUT / "treatment_plan.csv", index=False)

# ---------------------------------------------------------------- summary
avg = summ.groupby("scenario")[["cost_mean", "km_treated_mean", "area_sd_mean", "area_inlay40_mean",
                                "area_overlay100_mean", "tonnes_mean"]].mean()
avg["cost_mean"] /= 1e6
avg[["area_sd_mean", "area_inlay40_mean", "area_overlay100_mean"]] /= 1e3
avg.columns = ["spend_£m_yr", "km_treated_yr", "surface_dressing_000m2_yr", "inlay40_000m2_yr", "overlay100_000m2_yr", "asphalt_t_yr"]
end = summ[summ["year"] == YEARS[-1]].set_index("scenario")[["poor_km_classified_mean", "poor_km_p05", "poor_km_p95"]]
mk_end = {}
for name in SCEN:
    d = mk[(mk["scenario"] == name) & (mk["year"] == YEARS[-1]) & (mk["state"] == "poor") & mk["road_class"].isin(CLASSES)]
    mk_end[name] = (d.set_index("road_class")["mean"].reindex(CLASSES).values / 100 * km_cls).sum()
end["markov_poor_km_register_basis"] = pd.Series(mk_end)
start_poor = ((real_2425 == 2) * km).sum(axis=1).mean()

md = ["# Step 04: budget-constrained treatment allocation (Day 5)", "",
      "## 1. Calibration on history (2019/20 -> 2024/25)", "",
      f"- Capital share of SM: {CAP_SHARE:.3f} (2019/20-2024/25 mean).",
      f"- **Classified-road share of SM capital: {CS:.2f}, assumed, from scheme counts in three DfI council reports** (A/B/C = 38-39% of listed "
      f"resurfacing schemes, 26-32% of surface dressing schemes, 2022/23-2023/24). Paved-area guess: {area_share_classified:.2f}. "
      f"Treatment budget for classified roads at £115.8m: £{B_HIST * CAP_SHARE * CS:.1f}m/yr.",
      f"- **Fitted behaviour:** gross deterioration multiplier {MULT:.2f} on Step 02 rates (which are net of assumed treatment), "
      f"preventive share {ALPHA:.2f}, targeting efficiency {TAU:.2f} (share of resurfacing money reaching Poor sections).",
      f"- Selection: best history fit (lowest combined RMSE of Poor and Good; ties broken by Poor RMSE). "
      f"Sets within 0.15 pp of it are kept as structural uncertainty: their 15-year Poor km at £143m/yr ranges "
      f"{near['poor_km_2039_40_at_143'].min():.0f}-{near['poor_km_2039_40_at_143'].max():.0f} km. "
      f"Six years of history cannot pin the long-run response; this range is reported with the projections.",
      f"- Fit uses national Poor % and Good % for A, B, C, 2020/21-2024/25 (official SCANNER). Council cells are not fitted.", "",
      f"- History fit of the chosen set: RMSE Poor {best['rmse_poor_pp']:.2f} pp, Good {best['rmse_good_pp']:.2f} pp "
      f"(A, B, C, 2020/21-2024/25).", "",

      "Sets within 0.15 pp of the best history fit, with their 15-year Poor km at £143m (start {:.0f} km):".format(start_poor_km), "",
      near.sort_values("rmse_combined")[["det_multiplier", "alpha_preventive", "tau_targeting", "rmse_poor_pp", "rmse_good_pp",
                                         "rmse_combined", "poor_km_2039_40_at_143"]].round(2).to_markdown(index=False), "",
      "## 2. Back-test at the calibrated share", "",
      bt.round(2).to_markdown(index=False), "",
      f"- National Poor MAD (A, B, C): {(bt[bt.road_class != 'M']['poor_sim'] - bt[bt.road_class != 'M']['poor_obs']).abs().mean():.2f} pp. "
      f"Good MAD (also fitted): {(bt[bt.road_class != 'M']['good_sim'] - bt[bt.road_class != 'M']['good_obs']).abs().mean():.2f} pp.",
      f"- **Council x class cells in 2024/25 (33 cells, not fitted):** Poor MAD {mad_cells:.2f} pp vs {mad_cells_naive:.2f} pp "
      f"if each cell had stayed at its 2019/20 value. Correlation simulated vs observed: {r_cells:.2f}.", "",
      "## 3. Projections 2025/26-2039/40 (50 realisations, posterior deterioration draws)", "",
      f"Poor km on classified roads (register km) at start (2024/25): {start_poor:.0f}", "",
      end.round(0).to_markdown(), "",
      "Markov column: Step 02 class Poor % applied to register km, for comparison.", "",
      "### Average annual quantities", "", avg.round(1).to_markdown(), "",
      "## 4. Sensitivity", "", "Preventive share of the budget (S2, same money):", "", prio.round(1).to_markdown(index=False), "",
      "Classified budget share 0.30 / 0.38 / 0.45 (S2):", "", cs_sens.round({"poor_km_2039_40": 1}).to_markdown(index=False, floatfmt=".2f"), "",
      f"Plan exported: `treatment_plan.csv`, {len(plan_df):,} section-year treatments (representative realisation {REP}, all scenarios)."]
(OUT / "allocation_summary.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))

# ---------------------------------------------------------------- figures
fig, axes = plt.subplots(1, len(CLASSES), figsize=(12, 3.8))
for ax, (k, c) in zip(axes, enumerate(CLASSES)):
    d = bt[bt["road_class"] == c]
    ax.plot(d["year"], d["poor_obs"], "o-", color="black", label="observed")
    ax.plot(d["year"], d["poor_sim"], "s--", color="#d62728", label="simulated")
    ax.set_title(f"{c}: Poor % back-test")
    ax.tick_params(axis="x", rotation=45, labelsize=7)
axes[0].legend(fontsize=7)
fig.tight_layout()
fig.savefig(OUT / "fig_backtest.png", dpi=200)

fig, ax = plt.subplots(figsize=(8, 4.5))
for name in SCEN:
    d = summ[summ["scenario"] == name]
    ax.plot(range(H), d["poor_km_classified_mean"], label=name)
    ax.fill_between(range(H), d["poor_km_p05"], d["poor_km_p95"], alpha=0.1)
ax.set_xticks(range(0, H, 2), [YEARS[i] for i in range(0, H, 2)], rotation=45, fontsize=8)
ax.set_ylabel("Poor km, A, B and C roads")
ax.set_title("Budget-constrained section model: Poor km by scenario (90% band)")
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig(OUT / "fig_scenarios_bottom_up.png", dpi=200)
