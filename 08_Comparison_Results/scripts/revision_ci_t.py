"""Review v2: recompute every paired 90% confidence interval of the extra Poor km with Student's t (n - 1 = 49 df)
instead of z = 1.645, from the saved realisations (no rerun needed). Writes outputs/revision_ci_t.csv and .md.
Run: uv run --with pandas --with scipy --with tabulate python scripts/revision_ci_t.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

O = Path(__file__).resolve().parents[1] / "outputs"
PAIRS = {  # name: (simple dir, geometry dir)
    "central K=1": ("simple", "geometry_k1"),
    "low K=0.6": ("simple", "geometry_k06"),
    "bootstrap p05": ("simple", "revision/boot_p05"),
    "bootstrap p95": ("simple", "revision/boot_p95"),
    "screened mean": ("simple", "revision/screened_mean"),
    "constant prices": ("constant_prices/simple", "constant_prices/geometry_k1"),
}
for d in sorted((O / "robustness").iterdir()):
    if (d / "simple" / "realisations.csv").exists():
        PAIRS["robustness " + d.name] = (f"robustness/{d.name}/simple", f"robustness/{d.name}/geometry")

rows = []
for name, (a, b) in PAIRS.items():
    s = pd.read_csv(O / a / "realisations.csv")
    g = pd.read_csv(O / b / "realisations.csv")
    m = s.merge(g, on=["scenario", "realisation"], suffixes=("_s", "_g"))
    m["d"] = m["poor_km_2039_40_g"] - m["poor_km_2039_40_s"]
    for sc, d in m.groupby("scenario")["d"]:
        n = len(d); se = d.std(ddof=1) / np.sqrt(n); t = stats.t.ppf(0.95, n - 1)
        rows.append({"run": name, "scenario": sc, "n": n, "mean": d.mean(),
                     "z_lo": d.mean() - 1.645 * se, "z_hi": d.mean() + 1.645 * se,
                     "t_lo": d.mean() - t * se, "t_hi": d.mean() + t * se, "t_crit": t})
r = pd.DataFrame(rows)
r.round(2).to_csv(O / "revision_ci_t.csv", index=False)
with open(O / "revision_ci_t.md", "w", encoding="utf-8") as f:
    f.write("# Review v2: paired 90% CI with t(n-1) instead of z = 1.645\n\n")
    f.write(f"t(0.95, 49) = {stats.t.ppf(0.95, 49):.4f}. Extra Poor km on A, B, C roads in 2039/40, geometry minus simple.\n\n")
    f.write(r.round(1).to_markdown(index=False))
print(r[r.scenario.str.startswith("S2")].round(1).to_string(index=False))

# update the saved summary tables in place, so that the manuscript tables use the t intervals
T = r.set_index(["run", "scenario"])
u = pd.read_csv(O / "revision_uncertainty.csv").set_index("scenario")
for tag, run in [("central", "central K=1"), ("boot_p05", "bootstrap p05"), ("boot_p95", "bootstrap p95"),
                 ("screened_mean", "screened mean")]:
    for sc in u.index:
        u.loc[sc, f"ci90_{tag}_lo"] = round(T.loc[(run, sc), "t_lo"], 2)
        u.loc[sc, f"ci90_{tag}_hi"] = round(T.loc[(run, sc), "t_hi"], 2)
u["combined_lo"] = u[[c for c in u.columns if c.startswith("ci90_") and c.endswith("_lo") and "screened" not in c]].min(axis=1)
u["combined_hi"] = u[[c for c in u.columns if c.startswith("ci90_") and c.endswith("_hi") and "screened" not in c]].max(axis=1)
u.to_csv(O / "revision_uncertainty.csv")
c = pd.read_csv(O / "revision_constant_prices_flat.csv").set_index("scenario")
for sc in c.index:
    c.loc[sc, "cp_ci90_lo"] = T.loc[("constant prices", sc), "t_lo"]; c.loc[sc, "cp_ci90_hi"] = T.loc[("constant prices", sc), "t_hi"]
    c.loc[sc, "nom_ci90_lo"] = T.loc[("central K=1", sc), "t_lo"]; c.loc[sc, "nom_ci90_hi"] = T.loc[("central K=1", sc), "t_hi"]
c.to_csv(O / "revision_constant_prices_flat.csv")
print("summary tables updated with t intervals")
