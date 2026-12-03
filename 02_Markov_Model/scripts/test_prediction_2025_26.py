"""
Out-of-sample test of the pre-registered 2025/26 prediction (prediction_2025_26_LOCKED.csv, locked 2026-11-21)
against the NISRA SCANNERLGD statistics published on 2 December 2026.

Steps
  1 check that the locked file is unchanged (SHA-256 recorded at the lock)
  2 read the published table (downloaded once to 01_Data_Collection/inputs/nisra/SCANNERLGD_2025_26.json)
  3 check that the earlier years 2019/20-2024/25 were not revised (they are the model's inputs)
  4 score each method on the Good and Poor shares of A, B and C roads: mean absolute deviation (MAD, pp),
    and whether the observed values fall inside the 5-95% ranges

Outputs: ../outputs/prediction_test_2025_26.csv, .md and fig_prediction_test.png
Run: uv run --with pandas --with numpy --with matplotlib --with tabulate python test_prediction_2025_26.py
"""
from pathlib import Path
import hashlib
import itertools
import json
import urllib.request
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "02_Markov_Model" / "outputs"
LOCK = OUT / "prediction_2025_26_LOCKED.csv"
LOCK_SHA = "65e53e8b3ebef1430052a747d6e10b6feecd95d7e0c4277b80f40a5e8c79bce7"
SRC = ROOT / "01_Data_Collection" / "inputs" / "nisra" / "SCANNERLGD_2025_26.json"
URL = "https://ws-data.nisra.gov.uk/public/api.restful/PxStat.Data.Cube_API.ReadDataset/SCANNERLGD/JSON-stat/2.0/en"

sha = hashlib.sha256(LOCK.read_bytes()).hexdigest()
assert sha == LOCK_SHA, "locked prediction has changed since 2026-11-21"
if not SRC.exists():
    SRC.parent.mkdir(parents=True, exist_ok=True)
    SRC.write_bytes(urllib.request.urlopen(URL, timeout=120).read())
j = json.loads(SRC.read_text(encoding="utf8"))

ids = j["id"]
order = []
for d in ids:
    idx = j["dimension"][d]["category"]["index"]
    order.append(idx if isinstance(idx, list) else sorted(idx, key=idx.get))
lab = [j["dimension"][d]["category"]["label"] for d in ids]
df = pd.DataFrame([dict(zip(ids, [lab[k][c] for k, c in enumerate(combo)]), value=j["value"][i])
                   for i, combo in enumerate(itertools.product(*order))])
ni = df[df["LGD2014"] == "Northern Ireland"].assign(road_class=lambda x: x["CLASS"].str[0])
obs = ni.pivot_table(index=["TLIST(A1)", "road_class"], columns="STATISTIC", values="value").reset_index()
obs.columns = [c.lower() for c in ["year", "road_class"] + list(obs.columns[2:])]

cond = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "condition.csv")
m = cond.merge(obs, on=["year", "road_class"])
revision = max((m[f"{s}_pct"] - m[s]).abs().max() for s in ["good", "average", "poor"])
assert len(m) == 18, "earlier years missing from the published table"

o = obs[obs["year"] == "2025/26"].set_index("road_class")
L = pd.read_csv(LOCK)
L["observed"] = [o.loc[r.road_class, r.state] for r in L.itertuples()]
L["in_markov_90"] = (L["observed"] >= L["markov_p05"]) & (L["observed"] <= L["markov_p95"])
L["in_section_90"] = np.where(L["section_p05"].notna(),
                              (L["observed"] >= L["section_p05"]) & (L["observed"] <= L["section_p95"]), np.nan)
L.round(2).to_csv(OUT / "prediction_test_2025_26.csv", index=False)

gp = L[L["state"].isin(["good", "poor"])]
METHODS = {"markov_mean": "Network Markov chain", "section_mean": "Section model", "no_change": "No change",
           "linear_trend": "Linear trend"}
score = pd.DataFrame([{"method": lab_, "MAD_good_poor_pp": np.abs(gp[c] - gp["observed"]).mean(),
                       "MAD_poor_pp": np.abs(gp.loc[gp.state == "poor", c] - gp.loc[gp.state == "poor", "observed"]).mean(),
                       "MAD_good_poor_B_C_pp": np.abs(gp.loc[gp.road_class != "A", c] - gp.loc[gp.road_class != "A", "observed"]).mean()}
                      for c, lab_ in METHODS.items()]).round(2)
score.to_csv(OUT / "prediction_test_2025_26_scores.csv", index=False)
cov_m = f"{int(L['in_markov_90'].sum())} of {len(L)}"
cov_s = f"{int(np.nansum(L['in_section_90']))} of {int(L['in_section_90'].notna().sum())}"

md = ["# Out-of-sample test of the pre-registered 2025/26 prediction", "",
      f"Locked prediction: `prediction_2025_26_LOCKED.csv`, SHA-256 `{sha}` (unchanged since 2026-11-21).",
      f"Published data: NISRA SCANNERLGD, updated {j.get('updated', 'n/a')}. Earlier years 2019/20-2024/25: 18 class-year rows, "
      f"largest revision {revision:.1f} pp.", "",
      "## Scores (Good and Poor shares of A, B and C roads, percentage points)", "", score.to_markdown(index=False), "",
      f"Observed values inside the 90% range: network chain {cov_m} (Good, Average, Poor); section model {cov_s} (Good, Poor).", "",
      "## Values", "", L.round(2).to_markdown(index=False)]
(OUT / "prediction_test_2025_26.md").write_text("\n".join(md), encoding="utf8")

# ------------------------------------------------------------------ figure
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
for ax, s in zip(axes, ["good", "poor"]):
    d = L[L["state"] == s].reset_index(drop=True)
    x = np.arange(len(d))
    ax.errorbar(x - 0.2, d["markov_mean"], yerr=[d["markov_mean"] - d["markov_p05"], d["markov_p95"] - d["markov_mean"]],
                fmt="o", color="#1f77b4", capsize=4, label="Network chain (5-95%)")
    ax.errorbar(x - 0.07, d["section_mean"], yerr=[d["section_mean"] - d["section_p05"], d["section_p95"] - d["section_mean"]],
                fmt="s", color="#2ca02c", capsize=4, label="Section model (5-95%)")
    ax.scatter(x + 0.07, d["no_change"], marker="_", s=250, color="grey", label="No change", zorder=3)
    ax.scatter(x + 0.2, d["linear_trend"], marker="x", color="#9467bd", label="Linear trend", zorder=3)
    ax.scatter(x, d["observed"], marker="*", s=180, color="#d62728", label="Observed 2025/26", zorder=4)
    ax.set_xticks(x, [f"{c} roads" for c in d["road_class"]])
    ax.set_title(f"{s.capitalize()} share, 2025/26")
    ax.set_ylabel("% of class length")
    ax.grid(axis="y", alpha=0.3)
axes[0].legend(fontsize=8, loc="lower left")
fig.tight_layout()
fig.savefig(OUT / "fig_prediction_test.png", dpi=300)
print("\n".join(md))
