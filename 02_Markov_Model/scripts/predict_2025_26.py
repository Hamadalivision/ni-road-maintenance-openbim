"""
Pre-registered prediction of the 2025/26 condition shares (A, B, C roads, Northern Ireland), made BEFORE NISRA
publishes the 2025/26 statistics (expected 2 December 2026). Nothing here uses 2025/26 data.

Condition in 2025/26 is driven by the 2024/25 structural maintenance spend (GBP135.8m, already published), so the
prediction is fully determined by data up to 2024/25:
  network Markov chain   one-step predictive distribution from observed 2024/25, posterior draws (parameters and
                         observation error), funding ratio 135.8 / 143
  section model          mean and 5-95% range over 50 realisations, first projection year (S2, proportional
                         allocation, calibrated parameters)
  baselines              no change (2024/25 held) and linear trend 2019/20-2024/25 per class and state

Output: ../outputs/prediction_2025_26_LOCKED.csv and .md with a SHA-256 checksum of the CSV.
Run: uv run --with pandas --with numpy --with tabulate python predict_2025_26.py
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from markov_model import step  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "02_Markov_Model" / "outputs"
cond = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "condition.csv")
spend = pd.read_csv(ROOT / "01_Data_Collection" / "outputs" / "expenditure.csv")
post = pd.read_csv(OUT / "posterior_draws_full.csv")
real = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "realisations.csv")
if (OUT / "prediction_2025_26_LOCKED.csv").exists():
    sys.exit("prediction_2025_26_LOCKED.csv already exists: the pre-registered prediction must not be overwritten")
assert "2025/26" not in set(cond["year"]), "2025/26 data already in the inputs: the prediction would not be pre-registered"

f = spend.loc[spend.year == "2024/25", "sm_total"].iat[0] / 143.0
rng = np.random.default_rng(20261121)
YEARS = ["2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25"]
rows = []
for c in ["A", "B", "C"]:
    obs = cond[cond.road_class == c].set_index("year").loc[YEARS, ["good_pct", "average_pct", "poor_pct"]].values / 100
    obs = obs / obs.sum(axis=1, keepdims=True)
    x0 = obs[-1]
    p = post[post.road_class == c]
    pred = np.array([step(x0, th, f) for th in p[["d1", "d2", "a", "b"]].values])
    pred_noisy = (pred + rng.normal(0, p["sigma"].values[:, None], pred.shape)) * 100
    for si, s in enumerate(["good", "average", "poor"]):
        tr = np.polyval(np.polyfit(np.arange(6), obs[:, si] * 100, 1), 6)
        r = {"road_class": c, "state": s,
             "markov_mean": pred_noisy[:, si].mean(), "markov_p05": np.percentile(pred_noisy[:, si], 5),
             "markov_p95": np.percentile(pred_noisy[:, si], 95),
             "no_change": x0[si] * 100, "linear_trend": tr}
        if s in ("poor", "good"):
            col = f"{s}_pct_{c}_2025_26"
            v = real.loc[real.scenario == "S2 Historical 115.8", col]
            r.update({"section_mean": v.mean(), "section_p05": v.quantile(0.05), "section_p95": v.quantile(0.95)})
        rows.append(r)
T = pd.DataFrame(rows).round(2)
csv_path = OUT / "prediction_2025_26_LOCKED.csv"
T.to_csv(csv_path, index=False)
sha = hashlib.sha256(csv_path.read_bytes()).hexdigest()
stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
md = ["# Pre-registered prediction: A, B, C road condition in 2025/26 (Northern Ireland)", "",
      f"Locked: {stamp}. Inputs end at 2024/25; the 2025/26 statistics had not been published (latest NISRA SCANNERLGD year: 2024/25).", "",
      f"Driver: 2024/25 structural maintenance spend GBP{f * 143:.1f}m (funding ratio {f:.3f}).", "",
      "Shares in % of class length. Markov: one-step predictive mean and 5-95% range (parameters and observation error). "
      "Section model: mean and 5-95% range of 50 realisations (S2, proportional allocation). Baselines: no change and linear trend.", "",
      T.to_markdown(index=False), "",
      f"SHA-256 of prediction_2025_26_LOCKED.csv: `{sha}`", "",
      "Test after release: compare each column with the published 2025/26 shares (mean absolute deviation over Good and Poor, "
      "A, B, C) and report whether the observed values fall inside the 5-95% ranges. Do not change this file after the release."]
(OUT / "prediction_2025_26_LOCKED.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
