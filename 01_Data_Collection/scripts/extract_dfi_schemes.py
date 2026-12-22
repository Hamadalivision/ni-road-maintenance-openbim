"""DfI Annex 1 (ref. DFI/2026-0877, 17 Dec 2026): A-road resurfacing schemes 2019/20-2024/25.

Reads the PDF table cell by cell. In the PDF a merged cell comes back as None (value shared with the row above) and an
empty cell as "" (not reported by DfI). Merged depths/dates are carried down; empty ones stay missing. An area shared by
several rows is split by lane-km (by chainage length where lane-km is missing too). Every correction is written to the
`note` column. Depths are DfI's: lane 1 only, localised works excluded, and mostly nominal (100 mm).
Outputs: ../dfi_schemes/dfi_a_road_schemes.csv, dfi_planing_practice.csv, dfi_planing_practice.md
Run: uv run --with pandas --with pdfplumber --with tabulate python extract_dfi_schemes.py
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
import pdfplumber
HERE = Path(__file__).resolve()
PDF = HERE.parents[3] / "05_Correspondence_DfI" / "2026-12-17_DfI_Response_DFI-2026-0877_Annex_1.pdf"
OUT = HERE.parents[1] / "dfi_schemes"; OUT.mkdir(exist_ok=True)
COL = ["scheme", "agency", "route", "stretch", "start", "end", "length_km", "lane_km", "area_1000m2", "completed", "planed_mm", "laid_mm"]
FIX = {(3, 32, "area_1000m2"): ("17.59", "1.759"),    # 0.18 km long: 17.59 would be 98 m wide
       (3, 35, "area_1000m2"): ("2.02.5", "2.025")}   # typing error in the source
rows = []
with pdfplumber.open(PDF) as pdf:
    for i, pg in enumerate(pdf.pages):
        assert f"SCHEMES{2019+i}/{20+i}" in re.sub(r"\s", "", pg.extract_text())
        for j, r in enumerate(pg.extract_tables()[0]):
            if j > 2:
                rows.append([f"{2019+i}/{20+i}", i + 1, j] + [None if c is None else c.replace("\n", " ").strip() for c in r])
d = pd.DataFrame(rows, columns=["fy", "page", "row"] + COL, dtype=object)
d["note"] = ""
for (p, r, c), (old, new) in FIX.items():
    m = (d["page"] == p) & (d["row"] == r)
    assert d.loc[m, c].item() == old
    d.loc[m, c] = new; d.loc[m, "note"] += f"{c} {old} read as {new}; "
for c in ["scheme", "agency", "route", "completed", "planed_mm", "laid_mm"]:      # merged -> value of the row above
    d[c] = d.groupby("page")[c].transform(lambda s: s.where(s.notna()).ffill())
grp = (d["area_1000m2"].notna()).groupby(d["page"]).cumsum()                      # rows sharing one area cell
num = lambda s: pd.to_numeric(s.astype("string").str.replace(",", ""), errors="coerce")
for c in ["length_km", "lane_km", "area_1000m2", "planed_mm", "laid_mm"]:
    d[c] = num(d[c]).astype(float)
ch = (num(d["end"]) - num(d["start"])).abs().astype(float) / 1000
for _, ix in d.groupby(["page", grp]).groups.items():
    if len(ix) > 1:
        w = d.loc[ix, "lane_km"] if d.loc[ix, "lane_km"].notna().all() else ch.loc[ix]
        if w.isna().any(): w = pd.Series(1.0, ix)
        a = d.loc[ix, "area_1000m2"].sum(min_count=1)
        d.loc[ix, "area_1000m2"] = a * w / w.sum(); d.loc[ix, "note"] += "area shared by merged rows; "
        if d.loc[ix, "length_km"].isna().any():
            t = d.loc[ix, "length_km"].sum(min_count=1); d.loc[ix, "length_km"] = t * ch.loc[ix] / ch.loc[ix].sum()
rt = d["route"].str.replace(r"^([A-Z]+)0+", r"\1", regex=True)
key = pd.concat([rt, d["stretch"], d["start"], d["end"], d["area_1000m2"].round(3)], axis=1).astype("string").fillna("").agg("|".join, axis=1)
dup = key.duplicated() & d["stretch"].notna()
print("dropped as exact repeats:\n", d.loc[dup, ["fy", "row", "scheme", "stretch", "area_1000m2"]].to_string())
d = d[~dup].copy()
d["practice"] = np.select([d["planed_mm"].isna(), d["planed_mm"] == 0, d["planed_mm"] < d["laid_mm"]],
                          ["not reported", "no planing", "partly planed"], "planed to full laid depth")
# scope: the A-road carriageway resurfacing that the model represents. Kept in the table, left out of the shares:
r_ = d["route"].astype("string").str.strip().str.upper(); tx = (d["scheme"].astype("string").fillna("") + " " + d["stretch"].astype("string").fillna("")).str.lower()
d["scope"] = np.select([r_.str.startswith(("M", "U", "B", "C")).fillna(False).astype(bool), tx.str.contains("shoulder").astype(bool), (d["laid_mm"] > 150).astype(bool)],
                       ["not an A road", "hard shoulder", "reconstruction (over 150 mm laid)"], "in scope")
d.to_csv(OUT / "dfi_a_road_schemes.csv", index=False)
print("scope:\n", d.groupby("scope").agg(rows=("fy", "size"), area=("area_1000m2", "sum")).to_string())
full = d; d = d[d["scope"] == "in scope"].copy()
CATS = ["no planing", "partly planed", "planed to full laid depth", "not reported"]
t = d.pivot_table(index="fy", columns="practice", values="area_1000m2", aggfunc="sum", fill_value=0)[CATS]
t.loc["2019/20-2024/25"] = t.sum(); t.loc["2021/22-2024/25"] = t.iloc[2:6].sum()
k = t[CATS[:3]]; s = (100 * k.div(k.sum(axis=1), axis=0)).round(1).add_suffix(" (%)")
L = d.groupby("fy")["length_km"].sum(); s.insert(0, "area_1000m2", t.sum(axis=1).round(1))
s["length_km"] = L.round(1); s.loc["2019/20-2024/25", "length_km"] = round(L.sum(), 1); s.loc["2021/22-2024/25", "length_km"] = round(L.iloc[2:].sum(), 1)
s["not_reported_1000m2"] = t["not reported"].round(1)
s.to_csv(OUT / "dfi_planing_practice.csv")
k0 = full.pivot_table(index="fy", columns="practice", values="area_1000m2", aggfunc="sum", fill_value=0)[CATS[:3]].sum(); print("all records, shares %:", (100 * k0 / k0.sum()).round(1).to_dict())
(OUT / "dfi_planing_practice.md").write_text("# DfI A-road resurfacing: planing practice (share of area with reported depths)\n\n" + s.to_markdown(), encoding="utf8")
print(len(d), "rows"); print(s.to_string())
p = d[d["practice"] == "partly planed"]; print("partly planed depth, area-weighted share by planed mm:\n", (p.groupby("planed_mm")["area_1000m2"].sum() / p["area_1000m2"].sum()).round(2).to_dict())
print("laid depth 100 mm: %.0f%% of area" % (100 * d.loc[d["laid_mm"] == 100, "area_1000m2"].sum() / d.loc[d["laid_mm"].notna(), "area_1000m2"].sum()))
wd = d["area_1000m2"] / d["lane_km"]; print("lane width m, quantiles", wd.quantile([.05, .25, .5, .75, .95]).round(2).tolist())
print(d.loc[(wd > 7) | (wd < 2), ["fy", "row", "scheme", "lane_km", "area_1000m2"]].to_string())
