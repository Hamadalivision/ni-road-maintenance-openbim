"""
Step 02 (Day 3): budget scenarios, optimal class allocation, Monte Carlo and
the cost of budget volatility, using the calibrated funding-dependent Markov chain.

Set-up
  - Start: observed 2024/25 condition by class. Horizon 2025/26-2039/40 (15 years).
  - Spend driver: previous year's spend (chosen by cross-validation on Day 2).
    So 2025/26 condition is driven by actual 2024/25 spend (£135.8m).
  - Parameter uncertainty: every run uses a posterior draw (posterior_draws_full.csv).
  - Budget is split across the four classified classes. A class's funding ratio is
        f_j = (share_j x budget) / (143 x km_j / km_classified)
    so proportional-by-km allocation gives every class f = budget / 143.
    Unclassified roads are outside the condition model (no published SCANNER data); so are
    motorways (DfI publishes residual life, not Good/Average/Poor, for motorways).
  - Network risk R = Poor share of A, B and C km (the official NISRA indicator, length-weighted).
    Secondary: traffic-weighted Poor share (vehicle-km on Poor roads), class AADT from DfI counters
    (B and C rest on few counter sites, so this is indicative only).
  - Backlog added: sum over years of max(0, requirement - budget), for 143 and 190.

Scenarios (£m per year, total structural maintenance)
  S1  Stable 143           NIAO 2019 requirement, proportional
  S1b Stable 190           DfI Road Maintenance Strategy (July 2026), proportional
  S2  Historical 115.8     mean NISRA outturn 2019/20-2024/25, proportional
  S3  Constrained 87.3     2025/26 opening capital (GBP68m, DfI) + mean SM resource 2019/20-2024/25
                           (GBP19.3m), i.e. no in-year capital uplift, proportional
  S4  Needs-based 115.8    class shares proportional to current Poor km, updated yearly
  S5  Optimised 115.8      fixed class shares chosen to minimise mean Poor share over 15 years

Monte Carlo (budget uncertainty)
  Observed years 2019/20-2024/25 are resampled as (opening capital, in-year capital uplift,
  resource) triples (bootstrap; opening capital from DfI reports to councils, outturn from NISRA).
  Sensitivity: normal fit to the same data.
  An "uplift efficiency" eta < 1 represents late in-year money buying less
  (NIAO 2019); eta = 1 is the base case.

Volatility test
  Same mean budget, three patterns: constant, observed volatility, double volatility.

Run:  uv run --with pandas --with numpy --with matplotlib --with tabulate python scenarios.py
"""
from pathlib import Path
import itertools
import sys
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from markov_model import CLASSES, PARAMS, transition_matrix

BASE = Path(__file__).resolve().parents[1]
DATA = BASE.parents[0] / "01_Data_Collection" / "outputs"
OUT = BASE / "outputs"
RNG = np.random.default_rng(20261117)

SM_REQ, SM_REQ_NEW = 143.0, 190.0
H = 15
YEARS = [f"{2025 + i}/{(26 + i) % 100:02d}" for i in range(H)]
N_DRAWS = 1000

# ------------------------------------------------------------------ data
cond = pd.read_csv(DATA / "condition.csv")
spend = pd.read_csv(DATA / "expenditure.csv")
length = pd.read_csv(DATA / "network_length.csv")
last = length.iloc[-1]
KM = {"A": last["a_total_km"], "B": last["b_km"], "C": last["c_km"]}
KM_CLS = sum(KM.values())
KM_SHARE = np.array([KM[c] / KM_CLS for c in CLASSES])
X0 = np.array([cond.query("road_class == @c and year == '2024/25'")[["good_pct", "average_pct", "poor_pct"]]
               .values[0] / 100 for c in CLASSES])
X0 = X0 / X0.sum(axis=1, keepdims=True)
SM_2425 = spend["sm_total"].iloc[-1]
OPEN = spend["opening_sm_capital"].values            # DfI opening SM capital
UPL = spend["capital_uplift"].values                   # in-year capital uplift (NISRA outturn - opening)
RES = spend["sm_resource"].values                      # SM resource outturn
S3_BUDGET = 68.0 + RES.mean()
aadt = pd.read_csv(DATA / "traffic_aadt.csv").set_index("road_class")["aadt_median"]

post = pd.read_csv(OUT / "posterior_draws_full.csv")
THETA = np.zeros((N_DRAWS, len(CLASSES), 4))
for k, c in enumerate(CLASSES):
    p = post[post["road_class"] == c][PARAMS].values
    THETA[:, k, :] = p[RNG.integers(0, len(p), N_DRAWS)]
AADT_VEC = np.array([aadt[c] for c in CLASSES])
KM_VEC = np.array([KM[c] for c in CLASSES])


# ----------------------------------------------------------------- engine
def run(budget_path, alloc="proportional", shares=None, theta=THETA, eta=1.0, uplift_part=None):
    """
    budget_path : array (n_runs, H) or (H,) of total SM £m per year (2025/26 ...).
    Spend in year t drives the change into year t+1 (lag 1). The first transition
    uses actual 2024/25 spend.
    Returns dict of arrays: state (n, H, classes, 3), risk (n, H).
    """
    n = theta.shape[0]
    B = np.broadcast_to(np.asarray(budget_path, float), (n, H)).copy()
    if uplift_part is not None and eta != 1.0:      # late money is less effective
        B = B - (1 - eta) * np.broadcast_to(uplift_part, (n, H))
    driver = np.concatenate([np.full((n, 1), SM_2425), B[:, :-1]], axis=1)
    x = np.broadcast_to(X0, (n, len(CLASSES), 3)).copy()
    states = np.zeros((n, H, len(CLASSES), 3))
    for t in range(H):
        if alloc == "proportional":
            sh = np.broadcast_to(KM_SHARE, (n, len(CLASSES)))
        elif alloc == "needs_based":
            w = x[:, :, 2] * KM_VEC
            sh = w / w.sum(axis=1, keepdims=True)
        elif alloc == "fixed":
            sh = np.broadcast_to(shares, (n, len(CLASSES)))
        f = sh * driver[:, [t]] / (SM_REQ * KM_SHARE)
        for k in range(len(CLASSES)):
            T = np.array([transition_matrix(theta[i, k], f[i, k]) for i in range(n)])
            x[:, k, :] = np.einsum("ni,nij->nj", x[:, k, :], T)
        states[:, t] = x
    risk = 100 * (states[:, :, :, 2] * KM_VEC).sum(axis=2) / KM_CLS
    risk_traffic = 100 * (states[:, :, :, 2] * KM_VEC * AADT_VEC).sum(axis=2) / (KM_VEC * AADT_VEC).sum()
    return {"state": states, "risk": risk, "risk_traffic": risk_traffic, "budget": B}


def summarise(name, res, rows):
    for t in range(H):
        for k, c in enumerate(CLASSES):
            for si, s in enumerate(["good", "average", "poor"]):
                v = res["state"][:, t, k, si] * 100
                rows.append({"scenario": name, "year": YEARS[t], "road_class": c, "state": s,
                             "mean": v.mean(), "p05": np.percentile(v, 5), "p50": np.median(v),
                             "p95": np.percentile(v, 95)})
        for key, lab in [("risk", "poor_share_pct"), ("risk_traffic", "poor_share_traffic_pct")]:
            r = res[key][:, t]
            rows.append({"scenario": name, "year": YEARS[t], "road_class": "network", "state": lab,
                         "mean": r.mean(), "p05": np.percentile(r, 5), "p50": np.median(r), "p95": np.percentile(r, 95)})


def poor_km(res, t):
    return (res["state"][:, t, :, 2] * KM_VEC).sum(axis=1)


# --------------------------------------------------- 1. deterministic budgets
SCEN = {"S1 Stable 143": (143.0, "proportional"), "S1b Stable 190": (190.0, "proportional"),
        "S2 Historical 115.8": (spend["sm_total"].mean(), "proportional"),
        "S3 Constrained 87.3": (S3_BUDGET, "proportional"),
        "S4 Needs-based 115.8": (spend["sm_total"].mean(), "needs_based")}
results, rows = {}, []
for name, (b, alloc) in SCEN.items():
    results[name] = run(np.full(H, b), alloc)

# ------------------------------------------- 2. optimised fixed class shares
# Constrained optimisation of fixed class shares on 200 draws.
# Objective: mean Poor share of A, B, C km over all 15 years (not only year 15).
# Constraint: every class keeps at least half its proportional (km) share, so no class
# is abandoned. Shares sum to 1.
from scipy.optimize import minimize

sub = THETA[:200]
B_HIST = spend["sm_total"].mean()


def objective(sh):
    sh = np.clip(sh, 0, None)
    sh = sh / sh.sum()
    return run(np.full(H, B_HIST), "fixed", sh, theta=sub)["risk"].mean()


floor = 0.5 * KM_SHARE
opt = minimize(objective, KM_SHARE.copy(), method="SLSQP",
               bounds=[(f, 1.0) for f in floor],
               constraints=[{"type": "eq", "fun": lambda x: x.sum() - 1.0}],
               options={"ftol": 1e-7, "maxiter": 200, "eps": 1e-3})
best = np.clip(opt.x, 0, None)
best = best / best.sum()
print("S5 optimiser:", opt.message, "shares A/B/C:", np.round(best * 100, 1))
results["S5 Optimised 115.8"] = run(np.full(H, spend["sm_total"].mean()), "fixed", best)
opt_shares = pd.DataFrame({"road_class": CLASSES, "km_share_pct": KM_SHARE * 100, "optimised_share_pct": best * 100,
                           "needs_based_share_y1_pct": (X0[:, 2] * KM_VEC / (X0[:, 2] * KM_VEC).sum()) * 100})
opt_shares.round(1).to_csv(OUT / "optimised_allocation.csv", index=False)

for name, res in results.items():
    summarise(name, res, rows)
scen = pd.DataFrame(rows)
scen.round(4).to_csv(OUT / "scenario_results.csv", index=False)

# headline table: year 5 (2029/30) and year 15 (2039/40)
head = []
for name, res in results.items():
    b = res["budget"][0, 0]
    for t, lab in [(4, "Y5 2029/30"), (14, "Y15 2039/40")]:
        pk = poor_km(res, t)
        c_idx = CLASSES.index("C")
        head.append({"scenario": name, "horizon": lab, "budget_gbp_m": round(b, 1),
                     "C_good_pct": res["state"][:, t, c_idx, 0].mean() * 100,
                     "C_poor_pct": res["state"][:, t, c_idx, 2].mean() * 100,
                     "A_poor_pct": res["state"][:, t, CLASSES.index("A"), 2].mean() * 100,
                     "poor_km_abc": pk.mean(), "poor_km_p05": np.percentile(pk, 5), "poor_km_p95": np.percentile(pk, 95),
                     "poor_share_pct": res["risk"][:, t].mean(), "poor_share_p05": np.percentile(res["risk"][:, t], 5),
                     "poor_share_p95": np.percentile(res["risk"][:, t], 95),
                     "poor_share_traffic_pct": res["risk_traffic"][:, t].mean(),
                     "backlog_added_vs143_gbp_m": max(0, SM_REQ - b) * (t + 1),
                     "backlog_added_vs190_gbp_m": max(0, SM_REQ_NEW - b) * (t + 1)})
head = pd.DataFrame(head)
head.round(3).to_csv(OUT / "scenario_headline.csv", index=False)

# probability S4 / S5 beat S2 on risk (paired draws)
r2 = results["S2 Historical 115.8"]["risk"][:, -1]
p_s4_worse = (results["S4 Needs-based 115.8"]["risk"][:, -1] > r2).mean()
p_s5_better = (results["S5 Optimised 115.8"]["risk"][:, -1] < r2).mean()

# ----------------------------------------------------------- 3. Monte Carlo
N_MC = N_DRAWS
idx = RNG.integers(0, len(OPEN), (N_MC, H))          # bootstrap observed years
open_mc, upl_mc, res_mc = OPEN[idx], UPL[idx], RES[idx]
budget_boot = open_mc + upl_mc + res_mc                # = observed SM total of the sampled year
budget_norm = np.maximum(40, RNG.normal(OPEN.mean(), OPEN.std(ddof=1), (N_MC, H))
                         + np.clip(RNG.normal(UPL.mean(), UPL.std(ddof=1), (N_MC, H)), 0, None)
                         + np.clip(RNG.normal(RES.mean(), RES.std(ddof=1), (N_MC, H)), 0, None))
mc = {"MC bootstrap": run(budget_boot),
      "MC normal": run(budget_norm),
      "MC bootstrap, late money 75% effective": run(budget_boot, eta=0.75, uplift_part=upl_mc)}
mc_rows = []
for name, res in mc.items():
    summarise(name, res, mc_rows)
pd.DataFrame(mc_rows).round(4).to_csv(OUT / "monte_carlo_results.csv", index=False)
mc_head = []
for name, res in mc.items():
    pk = poor_km(res, -1)
    mc_head.append({"run": name, "mean_budget_gbp_m": res["budget"].mean(),
                    "risk_y15_p10": np.percentile(res["risk"][:, -1], 10), "risk_y15_p50": np.median(res["risk"][:, -1]),
                    "risk_y15_p90": np.percentile(res["risk"][:, -1], 90),
                    "poor_km_y15_p10": np.percentile(pk, 10), "poor_km_y15_p50": np.median(pk),
                    "poor_km_y15_p90": np.percentile(pk, 90)})
mc_head = pd.DataFrame(mc_head)

# ------------------------------------------------------- 4. volatility test
# (a) Pure volatility: same mean, deviations scaled 0x, 1x, 2x, all money equally effective.
# (b) Budget process: a settled budget known in advance (all money planned) versus the
#     current process (opening budget + uncertain in-year uplift) where late uplift money
#     is only eta as effective (NIAO 2019: late confirmation reduces programme effectiveness).
m = budget_boot.mean()
dev = budget_boot - budget_boot.mean(axis=1, keepdims=True)
vol_rows = []
for lab, k in [("constant", 0.0), ("observed volatility", 1.0), ("double volatility", 2.0)]:
    res = run(np.maximum(20, m + k * dev))
    vol_rows.append({"test": "pure volatility", "pattern": lab, "uplift_efficiency": 1.0,
                     "mean_budget": m, "risk_y15_mean": res["risk"][:, -1].mean(),
                     "poor_km_y15_mean": poor_km(res, -1).mean()})
settled = run(np.full(H, m))
vol_rows.append({"test": "budget process", "pattern": "settled multi-year budget", "uplift_efficiency": 1.0,
                 "mean_budget": m, "risk_y15_mean": settled["risk"][:, -1].mean(),
                 "poor_km_y15_mean": poor_km(settled, -1).mean()})
for eta in [1.0, 0.9, 0.75, 0.5]:
    res = run(budget_boot, eta=eta, uplift_part=upl_mc)
    vol_rows.append({"test": "budget process", "pattern": "opening + in-year uplift (observed)",
                     "uplift_efficiency": eta, "mean_budget": m,
                     "risk_y15_mean": res["risk"][:, -1].mean(), "poor_km_y15_mean": poor_km(res, -1).mean()})
vol = pd.DataFrame(vol_rows)
base_pk = settled_pk = poor_km(settled, -1).mean()
vol["extra_poor_km_vs_settled"] = vol["poor_km_y15_mean"] - settled_pk
vol.round(4).to_csv(OUT / "volatility_test.csv", index=False)

# ------------------------------------------- 5. where the uncertainty comes from
TH_MEAN = np.broadcast_to(THETA.mean(axis=0), THETA.shape).copy()
decomp = []
for lab, bp, th in [("budget uncertainty only (parameters fixed)", budget_boot, TH_MEAN),
                    ("parameter uncertainty only (budget fixed)", np.full(H, m), THETA),
                    ("both", budget_boot, THETA)]:
    res = run(bp, theta=th)
    pk = poor_km(res, -1)
    decomp.append({"source": lab, "poor_km_y15_p10": np.percentile(pk, 10), "poor_km_y15_p50": np.median(pk),
                   "poor_km_y15_p90": np.percentile(pk, 90), "p90_minus_p10": np.percentile(pk, 90) - np.percentile(pk, 10),
                   "risk_y15_sd": res["risk"][:, -1].std()})
decomp = pd.DataFrame(decomp)
decomp.round(3).to_csv(OUT / "uncertainty_decomposition.csv", index=False)

# ---------------------------------------------------------------- figures
cols = {"S1 Stable 143": "#1f77b4", "S1b Stable 190": "#17becf", "S2 Historical 115.8": "#2ca02c",
        "S3 Constrained 87.3": "#d62728", "S4 Needs-based 115.8": "#ff7f0e", "S5 Optimised 115.8": "#9467bd"}
yrs = np.arange(H)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
for name, res in results.items():
    ci = CLASSES.index("C")
    v = res["state"][:, :, ci, 2] * 100
    axes[0].plot(yrs, v.mean(0), color=cols[name], label=name)
    axes[0].fill_between(yrs, np.percentile(v, 5, 0), np.percentile(v, 95, 0), color=cols[name], alpha=0.08)
    r = res["risk"]
    axes[1].plot(yrs, r.mean(0), color=cols[name], label=name)
    axes[1].fill_between(yrs, np.percentile(r, 5, 0), np.percentile(r, 95, 0), color=cols[name], alpha=0.08)
axes[0].set_title("C roads in Poor condition (%)")
axes[1].set_title("Poor share of A, B and C roads (% of km)")
for ax in axes:
    ax.set_xticks(yrs[::2], [YEARS[i] for i in yrs[::2]], rotation=45, fontsize=8)
axes[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "fig_scenarios.png", dpi=200)

fig, ax = plt.subplots(figsize=(7, 4.5))
for name, res in mc.items():
    r = res["risk"]
    ax.plot(yrs, np.median(r, 0), label=name)
    ax.fill_between(yrs, np.percentile(r, 10, 0), np.percentile(r, 90, 0), alpha=0.12)
for name in ["S2 Historical 115.8", "S3 Constrained 87.3"]:
    ax.plot(yrs, results[name]["risk"].mean(0), ls="--", color=cols[name], label=name + " (fixed)")
ax.set_title("Poor share of A, B, C km under budget uncertainty (P10-P90)")
ax.set_xticks(yrs[::2], [YEARS[i] for i in yrs[::2]], rotation=45, fontsize=8)
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig(OUT / "fig_monte_carlo.png", dpi=200)

# ---------------------------------------------------------------- summary
md = ["# Step 02 Day 3: scenarios, allocation, Monte Carlo", "",
      f"Start: observed 2024/25. Horizon {YEARS[0]} to {YEARS[-1]}. {N_DRAWS} posterior draws per scenario.", "",
      "Risk = Poor share of A, B and C km (%). Traffic-weighted share uses class median AADT from DfI counters.", "",
      "## Headline results (means; 90% range)", "",
      head.round(2).to_markdown(index=False), "",
      "## Allocation across classes at £115.8m", "",
      opt_shares.round(1).to_markdown(index=False), "",
      f"- Probability needs-based (S4) ends with a higher Poor share than proportional (S2) in year 15: {p_s4_worse:.2f}",
      f"- Probability optimised (S5) ends with a lower Poor share than proportional (S2) in year 15: {p_s5_better:.2f}", "",
      "## Monte Carlo budget uncertainty (year 15)", "",
      f"Opening SM capital (DfI) GBP m: {np.round(OPEN, 1).tolist()}; in-year capital uplift GBP m: {np.round(UPL, 1).tolist()}; "
      f"SM resource GBP m: {np.round(RES, 1).tolist()}", "",
      mc_head.round(3).to_markdown(index=False), "",
      "## Cost of budget volatility and of the budget process (same mean budget)", "",
      vol.round(4).to_markdown(index=False), "",
      "## Where the uncertainty comes from (year 15, poor km on classified roads)", "",
      decomp.round({"poor_km_y15_p10": 1, "poor_km_y15_p50": 1, "poor_km_y15_p90": 1, "p90_minus_p10": 1,
                    "risk_y15_sd": 4}).to_markdown(index=False), ""]
(OUT / "scenario_summary.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
