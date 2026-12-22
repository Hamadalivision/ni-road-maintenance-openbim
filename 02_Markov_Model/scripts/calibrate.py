"""
Step 02: calibrate the funding-dependent Markov chain and back-test it.

Method
  - Data: DfI SCANNER Good/Average/Poor shares by class, 2019/20-2024/25, and
    structural maintenance (SM) spend per year (Step 01 clean data).
  - Funding ratio f_t = SM_t / 143 (£m, NIAO 2019 steady-state requirement).
    Spend in year t+1 drives the change from year t to t+1 (lag 0). Lag 1 is
    reported as a check.
  - Likelihood: one-year-ahead prediction of Good and Poor shares, Gaussian
    error with sd = 0.5 percentage points (survey and rounding noise).
  - Priors: weakly informative, from typical UK surfacing lives (see PRIORS).
  - Posterior sampled by random-walk Metropolis (bounded), 4 chains per class.

Outputs (../outputs)
  - parameters_summary.csv   posterior mean, sd, 5%, 95% per class and parameter
  - posterior_draws_*.csv    draws for Day 3 Monte Carlo (calibration and full data)
  - validation.csv           predicted vs observed for 2023/24 and 2024/25
  - validation_summary.md    MAD vs no-change and linear-trend baselines, lag check, CV
  - funding_to_hold.csv      funding ratio that holds today's Poor share long-run
  - fig_fit_*.png            observed vs model with 90% band

Run:  uv run --with pandas --with numpy --with matplotlib --with tabulate python calibrate.py
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from markov_model import CLASSES, PARAMS, simulate, step, funding_to_hold, stationary

BASE = Path(__file__).resolve().parents[1]
DATA = BASE.parents[0] / "01_Data_Collection" / "outputs"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261116)

SM_REQ = 143.0
SIGMA = 0.005
YEARS = ["2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25"]
CAL_END = 3            # index of 2022/23: calibrate on transitions into 20/21, 21/22, 22/23

# Priors: (mean, sd, lower, upper). Rationale:
#  d1: Good -> Average about every 8-20 years of surface life  -> ~0.05-0.12 per year
#  d2: Average -> Poor slower once surface protects structure   -> ~0.02-0.08
#  a : share of Average treated per year at f = 1               -> ~0.03-0.15
#  b : share of Poor treated per year at f = 1 (worst-first)    -> ~0.05-0.30
PRIORS = {"d1": (0.08, 0.05, 0.001, 0.5), "d2": (0.05, 0.04, 0.001, 0.5),
          "a": (0.08, 0.06, 0.0, 1.0), "b": (0.15, 0.10, 0.0, 1.0)}
# Observation noise sd (share units) is estimated too: half-normal prior, scale 1 pp.
SIGMA_PRIOR_SCALE = 0.01
ALL = PARAMS + ["sigma"]
DRIVER = "lag0"   # set by main loop: "lag0" | "lag1" | "ma2"

# ---------------------------------------------------------------- load data
cond = pd.read_csv(DATA / "condition.csv")
spend = pd.read_csv(DATA / "expenditure.csv")
f_by_year = dict(zip(spend["year"], spend["sm_total"] / SM_REQ))
obs = {c: np.array([cond.query("road_class == @c and year == @y")[["good_pct", "average_pct", "poor_pct"]]
                    .values[0] / 100 for y in YEARS]) for c in CLASSES}
for c in CLASSES:  # renormalise rounding
    obs[c] = obs[c] / obs[c].sum(axis=1, keepdims=True)
F = np.array([f_by_year[y] for y in YEARS])     # F[t] = funding during year t


def f_into(t, driver=None):
    """Funding ratio driving the transition into year index t."""
    driver = driver or DRIVER
    if driver == "lag0":
        return F[t]
    if driver == "lag1":
        return F[t - 1]
    if driver == "ma2":
        return 0.5 * (F[t] + F[t - 1])
    raise ValueError(driver)


# --------------------------------------------------------- log posterior
def log_prior(th):
    lp = 0.0
    for v, k in zip(th[:4], PARAMS):
        m, s, lo, hi = PRIORS[k]
        if not (lo <= v <= hi):
            return -np.inf
        lp += -0.5 * ((v - m) / s) ** 2
    sig = th[4]
    if not (0.0005 < sig < 0.1):
        return -np.inf
    return lp - 0.5 * (sig / SIGMA_PRIOR_SCALE) ** 2


def log_lik(th, x, trans_idx, lag=None):
    ll, sig = 0.0, th[4]
    for t in trans_idx:
        pred = step(x[t - 1], th[:4], f_into(t))
        if np.any(pred < -1e-9):
            return -np.inf
        err = pred[[0, 2]] - x[t][[0, 2]]
        ll += -0.5 * np.sum((err / sig) ** 2) - 2 * np.log(sig)
    return ll


def sample(x, trans_idx, lag=None, n_iter=30000, burn=10000, thin=10, chains=4):
    draws = []
    for ch in range(chains):
        th = np.r_[np.array([PRIORS[k][0] for k in PARAMS]) * RNG.uniform(0.7, 1.3, 4), 0.006]
        lp = log_prior(th) + log_lik(th, x, trans_idx)
        scale = np.array([0.01, 0.008, 0.01, 0.02, 0.002])
        acc = 0
        for i in range(n_iter):
            prop = th + RNG.normal(0, scale)
            lpp = log_prior(prop)
            if np.isfinite(lpp):
                lpp += log_lik(prop, x, trans_idx)
            if np.log(RNG.uniform()) < lpp - lp:
                th, lp = prop, lpp
                acc += 1
            if i < burn and (i + 1) % 1000 == 0:      # adapt during burn-in
                rate = acc / 1000
                scale *= 1.3 if rate > 0.35 else (0.75 if rate < 0.15 else 1.0)
                acc = 0
            if i >= burn and (i - burn) % thin == 0:
                draws.append(np.r_[th, ch])
    return pd.DataFrame(draws, columns=ALL + ["chain"])


def rhat(df):
    """Gelman-Rubin statistic per parameter."""
    out = {}
    for k in ALL:
        g = df.groupby("chain")[k]
        m, v, n = g.mean(), g.var(), g.size().min()
        W, B = v.mean(), n * m.var()
        out[k] = np.sqrt(((n - 1) / n * W + B / n) / W) if W > 0 else np.nan
    return out


# ------------------------------------------------------------- calibrate
cal_idx = list(range(1, CAL_END + 1))       # transitions into 20/21, 21/22, 22/23
all_idx = list(range(1, len(YEARS)))        # all 5 transitions


def loo_cv(driver, quick=True):
    """Leave-one-transition-out one-step errors (pp) for a spend driver."""
    global DRIVER
    DRIVER = driver
    idx = [t for t in all_idx if not (driver != "lag0" and t < 1)]
    rows = []
    for c in CLASSES:
        x = obs[c]
        for hold_t in idx:
            tr = [t for t in idx if t != hold_t]
            p = sample(x, tr, n_iter=8000 if quick else 12000, burn=3000, thin=10, chains=2)
            th = p[PARAMS].mean().values
            pred = step(x[hold_t - 1], th, f_into(hold_t))
            rows.append({"driver": driver, "road_class": c, "held_out": YEARS[hold_t],
                         "abs_err_good_pp": abs(pred[0] - x[hold_t, 0]) * 100,
                         "abs_err_poor_pp": abs(pred[2] - x[hold_t, 2]) * 100,
                         "naive_err_good_pp": abs(x[hold_t - 1, 0] - x[hold_t, 0]) * 100,
                         "naive_err_poor_pp": abs(x[hold_t - 1, 2] - x[hold_t, 2]) * 100})
    return pd.DataFrame(rows)


cv_all = pd.concat([loo_cv(d) for d in ["lag0", "lag1", "ma2"]])
cv_by_driver = cv_all.groupby("driver")[["abs_err_good_pp", "abs_err_poor_pp"]].mean().mean(axis=1)
DRIVER = cv_by_driver.idxmin()
print("CV MAD by driver (pp):", cv_by_driver.round(3).to_dict(), "-> using", DRIVER)

summ, val_rows, hold_rows, diag = [], [], [], []
post_cal, post_all = {}, {}

for c in CLASSES:
    x = obs[c]
    post_cal[c] = sample(x, cal_idx)
    post_all[c] = sample(x, all_idx)
    for label, post in [("calibration_2019-23", post_cal[c]), ("full_2019-25", post_all[c])]:
        rh = rhat(post)
        for k in ALL:
            v = post[k]
            summ.append({"fit": label, "road_class": c, "param": k, "mean": v.mean(), "sd": v.std(),
                         "p05": v.quantile(0.05), "p95": v.quantile(0.95), "rhat": rh[k]})

    # ---- back-test: start at observed 2022/23, run with observed spend 23/24, 24/25
    th_draws = post_cal[c][PARAMS].values
    sig_draws = post_cal[c]["sigma"].values
    paths = np.array([simulate(x[CAL_END], th, [f_into(4), f_into(5)]) for th in th_draws])
    for j, t in enumerate([4, 5], start=1):
        for si, s in enumerate(["Good", "Average", "Poor"]):
            # predictive band = model path + observation noise
            pr = (paths[:, j, si] + RNG.normal(0, sig_draws)) * 100
            val_rows.append({"year": YEARS[t], "road_class": c, "state": s,
                             "predicted_mean": pr.mean(), "p05": np.percentile(pr, 5), "p95": np.percentile(pr, 95),
                             "observed": x[t, si] * 100, "abs_error_pp": abs(pr.mean() - x[t, si] * 100),
                             "inside_90pct_band": np.percentile(pr, 5) <= x[t, si] * 100 <= np.percentile(pr, 95)})

    # ---- funding ratio that holds today's (2024/25) Poor share in the long run
    fr = np.array([funding_to_hold(th, x[-1], "P") for th in post_all[c][PARAMS].values[::5]])
    hold_rows.append({"road_class": c, "poor_2024_25_pct": x[-1, 2] * 100,
                      "f_hold_median": np.nanmedian(fr), "f_hold_p05": np.nanpercentile(fr, 5),
                      "f_hold_p95": np.nanpercentile(fr, 95),
                      "sm_gbp_m_median": np.nanmedian(fr) * SM_REQ,
                      "share_draws_unholdable": np.mean(np.isnan(fr))})

    # ---- in-sample one-step fit with the chosen driver
    th_map = post_all[c][PARAMS].mean().values
    e = [abs(step(x[t - 1], th_map, f_into(t))[[0, 2]] - x[t][[0, 2]]).mean() * 100 for t in all_idx]
    diag.append({"road_class": c, "driver": DRIVER, "in_sample_one_step_MAD_pp": np.mean(e)})

summ = pd.DataFrame(summ)
val = pd.DataFrame(val_rows)
hold = pd.DataFrame(hold_rows)
diag = pd.DataFrame(diag)
summ.round(4).to_csv(OUT / "parameters_summary.csv", index=False)
val.round(3).to_csv(OUT / "validation.csv", index=False)
hold.round(3).to_csv(OUT / "funding_to_hold.csv", index=False)
for c in CLASSES:
    post_cal[c].assign(road_class=c)
pd.concat([post_cal[c].assign(road_class=c) for c in CLASSES]).round(5).to_csv(OUT / "posterior_draws_calibration.csv", index=False)
pd.concat([post_all[c].assign(road_class=c) for c in CLASSES]).round(5).to_csv(OUT / "posterior_draws_full.csv", index=False)

# ---------------------------------------------- leave-one-transition-out CV
cv = cv_all[cv_all["driver"] == DRIVER].copy()
cv_all.round(3).to_csv(OUT / "cross_validation.csv", index=False)
cv_model = cv[["abs_err_good_pp", "abs_err_poor_pp"]].values.mean()
cv_naive = cv[["naive_err_good_pp", "naive_err_poor_pp"]].values.mean()

# ------------------------------------------------- baselines
# (1) no change: 2022/23 held constant; (2) linear trend: per class and state, a straight line fitted
# to 2019/20-2022/23 and extended to 2023/24 and 2024/25. Both use only calibration-period data.
gp = val[val["state"].isin(["Good", "Poor"])]
mad_new = gp["abs_error_pp"].mean()
naive, trend = [], []
for c in CLASSES:
    for si in [0, 2]:
        yv = obs[c][: CAL_END + 1, si]
        coef = np.polyfit(np.arange(CAL_END + 1), yv, 1)
        for t in [4, 5]:
            naive.append(abs(obs[c][CAL_END, si] - obs[c][t, si]) * 100)
            trend.append(abs(np.polyval(coef, t) - obs[c][t, si]) * 100)
mad_naive = np.mean(naive)
mad_trend = np.mean(trend)
n_vals = len(gp)

lines = ["# Step 02 validation summary", "",
         "Back-test: model calibrated on 2019/20-2022/23, started at observed 2022/23, run forward with observed spend.",
         f"Metric: mean absolute deviation (MAD) of Good and Poor shares, percentage points, {n_vals} values (A, B, C x Good, Poor x 2 years).", "",
         "| Model | MAD (pp) |", "|---|---|",
         f"| Funding-dependent Markov chain (this step) | {mad_new:.2f} |",
         f"| Linear trend 2019/20-2022/23 extended | {mad_trend:.2f} |",
         f"| No-change baseline (2022/23 held constant) | {mad_naive:.2f} |", "",
         f"Observed values inside the model's 90% band: {gp['inside_90pct_band'].mean() * 100:.0f}% of {n_vals}.", "",
         "## Error by class and state (pp)", "",
         gp.pivot_table(index=["road_class", "state"], columns="year", values="abs_error_pp").round(2).to_markdown(), "",
         "## Leave-one-year-out cross-validation (one-year-ahead, pp)", "",
         f"Spend driver chosen by CV: **{DRIVER}** (lag0 = same-year spend, lag1 = previous year, ma2 = 2-year average).", "",
         "| Driver | CV MAD (pp) |", "|---|---|",
         *[f"| {d} | {v:.2f} |" for d, v in cv_by_driver.items()],
         f"| No-change baseline | {cv_naive:.2f} |", "",
         cv.groupby("road_class")[["abs_err_good_pp", "abs_err_poor_pp", "naive_err_good_pp", "naive_err_poor_pp"]]
           .mean().round(2).to_markdown(), "",
         "## In-sample one-step fit (full data, pp)", "",
         diag.round(2).to_markdown(index=False), "",
         "## Funding needed to hold 2024/25 Poor share in the long run", "",
         hold.round(2).to_markdown(index=False), "",
         "## Convergence (R-hat, should be below 1.1)", "",
         summ.pivot_table(index=["fit", "road_class"], columns="param", values="rhat").round(3).to_markdown()]
(OUT / "validation_summary.md").write_text("\n".join(lines), encoding="utf8")

# ------------------------------------------------------------------ figures
fig, axes = plt.subplots(1, len(CLASSES), figsize=(4 * len(CLASSES), 4), sharey=False)
yr = np.arange(len(YEARS))
for ax, c in zip(axes, CLASSES):
    x = obs[c]
    th_draws = post_all[c][PARAMS].values[::4]
    paths = np.array([simulate(x[0], th, [f_into(t) for t in range(1, len(YEARS))]) for th in th_draws]) * 100
    for si, (s, col) in enumerate([("Good", "#2b7a3d"), ("Poor", "#b23b3b")]):
        k = 0 if s == "Good" else 2
        lo, hi = np.percentile(paths[:, :, k], [5, 95], axis=0)
        ax2 = ax if s == "Good" else ax.twinx()
        ax2.fill_between(yr, lo, hi, color=col, alpha=0.2)
        ax2.plot(yr, np.median(paths[:, :, k], axis=0), color=col, lw=1.5)
        ax2.plot(yr, x[:, k] * 100, "o", color=col, ms=4)
        ax2.set_ylabel(f"{s} %", color=col)
    ax.set_title({"M": "Motorway", "A": "A roads", "B": "B roads", "C": "C roads"}[c])
    ax.set_xticks(yr, [y[2:] for y in YEARS], rotation=45, fontsize=8)
    ax.axvline(CAL_END + 0.5, color="grey", ls=":", lw=1)
fig.suptitle("Funding-dependent Markov chain: observed (dots) vs model from 2019/20 with observed spend (line, 90% band)")
fig.tight_layout()
fig.savefig(OUT / "fig_fit_full.png", dpi=200)

print("\n".join(lines[:12]))
print(f"\nCV MAD model {cv_model:.2f} pp vs no-change {cv_naive:.2f} pp")
print(hold.round(3).to_string(index=False))
print(summ[summ.fit == "full_2019-25"].pivot_table(index="road_class", columns="param", values=["mean", "rhat"]).round(3).to_string())
