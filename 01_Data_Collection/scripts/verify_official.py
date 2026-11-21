"""
Audit: check data_clean against official NISRA tables (downloaded 16 Nov 2026).

  SCANNERLGD   condition by LGD x class x year (NISRA data portal, PxStat API)
  figure-11    spend by category 2019/20-2024/25 (NISRA report chart data)
  figure-5     residual life > 5 years (motorway, TRN, non-trunk A)

Writes ../outputs/scanner_lgd.csv (tidy) and ../outputs/verification.md
Run: uv run --with pandas --with tabulate python verify_official.py
"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
N = BASE / "inputs" / "nisra"
OUT = BASE / "outputs"
md = ["# Verification of clean data against official NISRA tables", ""]

# ---------------------------------------------------------- SCANNER by LGD
s = pd.read_csv(N / "SCANNERLGD.csv")
s.columns = ["statistic", "year", "lgd", "road_class", "value"]
s["road_class"] = s["road_class"].str[0]
tidy = s.pivot_table(index=["year", "lgd", "road_class"], columns="statistic", values="value").reset_index()
tidy = tidy.rename(columns={"Good": "good_pct", "Average": "average_pct", "Poor": "poor_pct"})
tidy.to_csv(OUT / "scanner_lgd.csv", index=False)
print("LGD labels:", sorted(tidy["lgd"].unique()))

clean = pd.read_csv(OUT / "condition.csv")
ni = tidy[tidy["lgd"].str.contains("Northern Ireland", case=False)]
cmp = clean.merge(ni, on=["year", "road_class"], how="inner", suffixes=("_clean", "_nisra"))
for k in ["good", "average", "poor"]:
    cmp[f"diff_{k}"] = (cmp[f"{k}_pct_clean"] - cmp[f"{k}_pct_nisra"]).round(2)
md += ["## 1. National condition: clean data vs NISRA SCANNERLGD (Northern Ireland rows)", "",
       f"Rows compared: {len(cmp)} (A, B, C x 6 years). Max absolute difference: "
       f"{cmp[[c for c in cmp.columns if c.startswith('diff_')]].abs().max().max():.2f} pp", "",
       cmp[["year", "road_class", "good_pct_clean", "good_pct_nisra", "poor_pct_clean", "poor_pct_nisra",
            "diff_good", "diff_poor"]].to_markdown(index=False), ""]

# ---------------------------------------------------------------- spend
f11 = pd.read_csv(N / "figure-11-public-expenditure-on-northern-ireland-roads-by-category-201920-to-202425.csv",
                  encoding="latin-1")
f11.columns = ["year", "category", "pct", "spend"]
sm = f11[f11["category"].str.startswith("Structural Maintenance")].pivot(index="year", columns="category", values="spend") / 1e6
sm.index = sm.index.str.replace("-", "/20", regex=False).str.replace("/2020", "/20", regex=False)
exp = pd.read_csv(OUT / "expenditure.csv").set_index("year")
sm = sm.rename(columns={"Structural Maintenance - Capital": "cap_nisra", "Structural Maintenance - Resource": "res_nisra"})
sm.index = [f"{y[:4]}/{y[-2:]}" for y in sm.index]
chk = exp[["sm_capital", "sm_resource"]].join(sm)
chk["diff_cap"] = (chk["sm_capital"] - chk["cap_nisra"]).round(3)
chk["diff_res"] = (chk["sm_resource"] - chk["res_nisra"]).round(3)
md += ["## 2. Structural maintenance spend (£m): clean data vs NISRA Figure 11", "",
       chk.round(3).to_markdown(), ""]

# ------------------------------------------------------------ motorway
f5 = pd.read_csv(N / "figure-5-percentage-of-trunk-road-network-motorway-and-nontrunk-a-roads-with-residual-life-of-more-than-five-years-201920-to-202425.csv")
mw = f5[f5["variable"] == "Motorway"]
md += ["## 3. Motorway condition", "",
       "NISRA publishes motorway condition only as % of length with more than 5 years residual life "
       "(Deflectograph), not Good/Average/Poor. A motorway Good/Average/Poor series found in the earlier "
       "compiled workbook has no official source and does not match this measure, so it is NOT used. "
       "Motorways are excluded from the condition model; the official residual-life series is reported as context.", "",
       "| Year | NISRA motorway residual life > 5 yrs |", "|---|---|",
       *[f"| {y.replace('-', '/')} | {r} |" for y, r in zip(mw["Year"], mw["Percentage"])], ""]

# ------------------------------------------------------- opening budgets
exp_all = pd.read_csv(OUT / "expenditure.csv")
md += ["## 4. Opening SM capital budgets (DfI Roads annual reports to councils)", "",
       "These replace opening budgets in the earlier compiled workbook, which differed in 2022/23 (75 vs ~80) "
       "and 2024/25 (81 vs 89).", "",
       exp_all[["year", "opening_sm_capital", "sm_capital", "opening_pct_of_capital_outturn", "opening_source"]].to_markdown(index=False), ""]

# ------------------------------------------------- LGD spread for 2024/25
l25 = tidy[(tidy["year"] == "2024/25") & ~tidy["lgd"].str.contains("Northern Ireland", case=False)]
md += ["## 5. Condition by council area 2024/25 (Poor %)", "",
       l25.pivot(index="lgd", columns="road_class", values="poor_pct").to_markdown(), ""]
(OUT / "verification.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
