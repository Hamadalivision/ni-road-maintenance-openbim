"""
Step 03 (Day 4): give every classified DfI road section a location, width,
traffic, defect score and condition state, so class km totals match the official
2024/25 SCANNER shares.

Inputs
  01_Data_Collection/outputs: network_sections.csv, defects_per_section.csv,
      traffic_sites_2023.csv, traffic_aadt.csv, condition.csv
  01_Data_Collection/inputs: dfi_defects/*.csv (coordinates), lidar_index/extracted

Outputs (../outputs)
  sections_with_condition.csv   one row per section (M, A, B, C)
  width_assumptions.csv         width rules used
  signal_check.csv              split-half stability of the defect score
  disaggregation_summary.md     checks and key numbers
  fig_sections_map.png          map: probability of Poor

Run:
  uv run --with pandas --with numpy --with scipy --with geopandas --with pyogrio
         --with matplotlib --with tabulate python disaggregate.py
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.stats import spearmanr
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from section_model import widths, eb_rate, assign_states, WIDTH_BY_TYPE, WIDTH_SINGLE_BY_CLASS

BASE = Path(__file__).resolve().parents[1]
S1 = BASE.parents[0] / "01_Data_Collection"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261118)
N_REAL = 200
RHO_BASE, RHO_SENS = 0.5, [0.3, 0.8, 1.0]
CLASSES = ["M", "A", "B", "C"]          # sections kept (motorways for the geometry study)
COND = ["A", "B", "C"]                  # condition modelled: DfI publishes no G/A/P for motorways
md = ["# Step 03: section disaggregation (baseline 2024/25)", ""]

# ------------------------------------------------------------------ sections
net = pd.read_csv(S1 / "outputs" / "network_sections.csv", low_memory=False)
sec = net[net["CLASS"].isin(CLASSES) & net["ADOPTION_STATUS_NAME"].isin(["Adopted", "Pending"])].copy()
no_len = sec["length_km"].isna() | (sec["length_km"] <= 0)
md += [f"Dropped {int(no_len.sum())} section(s) with no length in the DfI register: "
       f"{', '.join(sec.loc[no_len, 'SECTION_CODE'].astype(str))}", ""]
sec = sec[~no_len].reset_index(drop=True)
sec = pd.concat([sec, widths(sec)], axis=1)
for w in ["lo", "mid", "hi"]:
    sec[f"area_m2_{w}"] = sec["length_km"] * 1000 * sec[f"width_{w}"]
md += [f"Sections: {len(sec):,}  km: {sec['length_km'].sum():,.0f}  "
       f"paved area (mid): {sec['area_m2_mid'].sum() / 1e6:,.1f} million m2", ""]

wa = pd.DataFrame([{"rule": f"type:{k}", "width_lo": v[0], "width_mid": v[1], "width_hi": v[2]} for k, v in WIDTH_BY_TYPE.items()] +
                  [{"rule": f"class single:{k}", "width_lo": v[0], "width_mid": v[1], "width_hi": v[2]} for k, v in WIDTH_SINGLE_BY_CLASS.items()])
wa.to_csv(OUT / "width_assumptions.csv", index=False)

# ----------------------------------------------------------- defect score
dps = pd.read_csv(S1 / "outputs" / "defects_per_section.csv").rename(columns={"Unnamed: 0": "SECTION_CODE"})
if "SECTION_CODE" not in dps.columns:
    dps = dps.rename(columns={dps.columns[0]: "SECTION_CODE"})
ycols = [c for c in dps.columns if c.startswith("defects_20")]
sec = sec.merge(dps[["SECTION_CODE"] + ycols], on="SECTION_CODE", how="left").fillna({c: 0 for c in ycols})
# Files are financial years (defects_2019 = 2019/20). The baseline is 2024/25, so only
# 2019/20-2024/25 may inform it. 2025/26 (defects_2025) is kept for an out-of-sample check.
score_cols = [c for c in ycols if c[-4:] in ("2019", "2020", "2021", "2022", "2023", "2024")]
early = [c for c in score_cols if c[-4:] in ("2019", "2020", "2021")]
late = [c for c in score_cols if c[-4:] in ("2022", "2023", "2024")]
L = sec["length_km"].clip(lower=0.01).values
cls = sec["CLASS"].values
sec["defects_early"] = sec[early].sum(axis=1)
sec["defects_late"] = sec[late].sum(axis=1)
sec["rate_early"] = eb_rate(sec["defects_early"], L * len(early), cls)
sec["rate_late"] = eb_rate(sec["defects_late"], L * len(late), cls)
sec["defect_score"] = eb_rate(sec[score_cols].sum(axis=1), L * len(score_cols), cls)   # 2019/20-2024/25
sec["rate_2025_26"] = eb_rate(sec["defects_2025"], L, cls)                            # held out

# split-half stability: does a section's defect rate persist between periods?
sig = []
for c in CLASSES:
    m = (sec["CLASS"] == c) & (sec["length_km"] >= 0.2)
    r = spearmanr(sec.loc[m, "rate_early"], sec.loc[m, "rate_late"]).statistic
    r_out = spearmanr(sec.loc[m, "defect_score"], sec.loc[m, "rate_2025_26"]).statistic
    sig.append({"road_class": c, "sections": int(m.sum()), "spearman_2019_21_vs_2022_24": r,
                "spearman_brown_reliability": 2 * r / (1 + r) if r > 0 else np.nan,
                "score_vs_held_out_2025_26": r_out})
sig = pd.DataFrame(sig)
sig.round(3).to_csv(OUT / "signal_check.csv", index=False)
md += ["## Defect signal stability (sections >= 0.2 km)", "",
       "Rank correlation of each section's defect rate in 2019/20-2021/22 against 2022/23-2024/25, and of the "
       "2019/20-2024/25 score against the held-out 2025/26 rate. High values mean defects mark persistent "
       "weak sections, not random events.", "", sig.round(3).to_markdown(index=False), ""]

# -------------------------------------------------------------- locations
pts = []
for f in sorted((S1 / "inputs" / "dfi_defects").glob("Surface_Defects_20*.csv")):
    d = pd.read_csv(f, encoding="latin-1", usecols=["SECTION_NAME", "EASTING", "NORTHING"], low_memory=False)
    d["SECTION_CODE"] = d["SECTION_NAME"].astype(str).str.split(" ").str[0]
    d = d[d["SECTION_CODE"].isin(set(sec["SECTION_CODE"]))]
    pts.append(d[["SECTION_CODE", "EASTING", "NORTHING"]])
pts = pd.concat(pts)
pts = pts[(pts["EASTING"].between(180000, 380000)) & (pts["NORTHING"].between(300000, 470000))]
loc = pts.groupby("SECTION_CODE").agg(easting=("EASTING", "median"), northing=("NORTHING", "median"),
                                      e_min=("EASTING", "min"), e_max=("EASTING", "max"),
                                      n_min=("NORTHING", "min"), n_max=("NORTHING", "max"),
                                      n_points=("EASTING", "size")).reset_index()
sec = sec.merge(loc, on="SECTION_CODE", how="left")
# fallback: sections without defects take the median location of their road (same road number)
road_loc = sec.groupby("road_number")[["easting", "northing"]].median()
miss = sec["easting"].isna()
sec.loc[miss, "easting"] = sec.loc[miss, "road_number"].map(road_loc["easting"])
sec.loc[miss, "northing"] = sec.loc[miss, "road_number"].map(road_loc["northing"])
sec["location_source"] = np.where(~miss, "own defects", np.where(sec["easting"].notna(), "road median", "none"))
locs = sec.groupby(["CLASS", "location_source"])["length_km"].sum().unstack(fill_value=0)
locs = (100 * locs.div(locs.sum(axis=1), axis=0)).round(1)
md += ["## Location coverage (% of class km)", "", locs.to_markdown(), ""]

# --------------------------------------------------------------- traffic
ts = pd.read_csv(S1 / "outputs" / "traffic_sites_2023.csv")
ts = ts[ts["aadt"].notna() & ts["road_number"].notna()]
road_aadt = ts.groupby("road_number")["aadt"].mean()
cls_aadt = pd.read_csv(S1 / "outputs" / "traffic_aadt.csv").set_index("road_class")["aadt_median"]
sec["aadt"] = sec["road_number"].map(road_aadt)
sec["aadt_source"] = np.where(sec["aadt"].notna(), "counter on same road", "class median of DfI counters")
sec["aadt"] = sec["aadt"].fillna(sec["CLASS"].map(cls_aadt))
hgv = pd.read_csv(S1 / "outputs" / "traffic_aadt.csv").set_index("road_class")["hgv_pct_median"]
sec["hgv_pct"] = sec["CLASS"].map(hgv)

# ----------------------------------------------------------------- LiDAR flag
ext = S1 / "inputs" / "lidar_index" / "extracted"
polys = []
for shp in ext.rglob("*.shp"):
    if "Grid_Index" in shp.name:
        continue
    g = gpd.read_file(shp)
    polys.append((g.set_crs(29902, allow_override=True) if g.crs is None else g.to_crs(29902))[["geometry"]])
lidar = gpd.GeoDataFrame(pd.concat(polys), crs=29902)
has_xy = sec["easting"].notna()
gsec = gpd.GeoDataFrame(sec[has_xy], geometry=gpd.points_from_xy(sec.loc[has_xy, "easting"], sec.loc[has_xy, "northing"]), crs=29902)
inside = gpd.sjoin(gsec[["geometry"]], lidar, predicate="within", how="left")
inside = inside[~inside.index.duplicated()]["index_right"].notna()
# a road-median point says nothing about where the section is, so only own-defect locations count
inside &= (sec.loc[inside.index, "location_source"] == "own defects")
sec["in_open_lidar"] = False
sec.loc[inside.index, "in_open_lidar"] = inside.values
lid = sec.groupby("CLASS").apply(lambda g: round(100 * g.loc[g["in_open_lidar"], "length_km"].sum() / g["length_km"].sum(), 1))
md += ["## Share of class km whose location falls inside open LiDAR (%)", "", lid.to_frame("pct").to_markdown(), ""]

# ------------------------------------------------------------ council area (LGD)
lgd_poly = gpd.read_file(S1 / "inputs" / "osni_boundaries" / "lgd_2012.geojson").to_crs(29902)[["LGDNAME", "geometry"]]
own = sec["location_source"] == "own defects"
gown = gpd.GeoDataFrame(sec[own], geometry=gpd.points_from_xy(sec.loc[own, "easting"], sec.loc[own, "northing"]), crs=29902)
j = gpd.sjoin(gown[["geometry"]], lgd_poly, predicate="within", how="left")
j = j[~j.index.duplicated()]
sec["lgd"] = None
sec.loc[j.index, "lgd"] = j["LGDNAME"].values
OFFICE_TO_LGD = [("ANTRIM and NEWTOWNABBEY", "Antrim and Newtownabbey"), ("ARDS", "Ards and North Down"),
                 ("ARMAGH", "Armagh City, Banbridge and Craigavon"), ("BELFAST", "Belfast"),
                 ("CASTLEREAGH", "Lisburn and Castlereagh"), ("CAUSEWAY", "Causeway Coast and Glens"),
                 ("FERMANAGH", "Fermanagh and Omagh"), ("LONDONDERRY", "Derry City and Strabane"),
                 ("MID ULSTER", "Mid Ulster"), ("MID and EAST ANTRIM", "Mid and East Antrim"),
                 ("NEWRY", "Newry, Mourne and Down")]


def office_lgd(o):
    for k, v in OFFICE_TO_LGD:
        if str(o).upper().startswith(k.upper()):
            return v
    return None


sec["lgd_office"] = sec["SECTION_OFFICE_NAME"].map(office_lgd)
sec["lgd_source"] = np.where(sec["lgd"].notna(), "location in LGD boundary", "DfI section office")
sec["lgd"] = sec["lgd"].fillna(sec["lgd_office"])
both = own & sec["lgd"].notna() & sec["lgd_office"].notna()
agree = (sec.loc[both, "lgd"] == sec.loc[both, "lgd_office"]).mean()
md += ["## Council area (LGD) assignment", "",
       f"Sections placed by their own location: {own.mean() * 100:.1f}%. Others use their DfI section office. "
       f"Where both exist they agree for {agree * 100:.1f}% of sections (DfI notes office and LGD boundaries differ slightly).",
       f"Sections with no LGD: {sec['lgd'].isna().sum()}", ""]

# ----------------------------------------------------------- condition states
# Targets: A, B, C by LGD from NISRA SCANNERLGD 2024/25. Motorways are not condition-modelled.
cond = pd.read_csv(S1 / "outputs" / "condition.csv")
lgdc = pd.read_csv(S1 / "outputs" / "scanner_lgd.csv")
lgdc = lgdc[(lgdc["year"] == "2024/25") & ~lgdc["lgd"].str.contains("Northern Ireland")]
nat = {c: cond.query("road_class == @c and year == '2024/25'")[["good_pct", "average_pct", "poor_pct"]].values[0] / 100
       for c in COND}


def target(c, lgd):
    r = lgdc[(lgdc["road_class"] == c) & (lgdc["lgd"] == lgd)]
    if len(r):
        v = r[["good_pct", "average_pct", "poor_pct"]].values[0] / 100
        return v / v.sum()
    v = nat[c]
    return v / v.sum()


sec["cell"] = np.where(sec["CLASS"] == "M", "M|not modelled", sec["CLASS"] + "|" + sec["lgd"].fillna("unknown"))
cells = [c for c in sec["cell"].unique() if not c.startswith("M|")]


def assign_all(rho, n_real):
    out = np.full((n_real, len(sec)), -1, dtype=np.int8)      # -1 = not modelled (motorways)
    for cell in cells:
        m = (sec["cell"] == cell).values
        c, lgd = cell.split("|")
        out[:, m] = assign_states(sec.loc[m, "length_km"], sec.loc[m, "defect_score"], target(c, lgd), rho, RNG, n_real)
    return out


real = assign_all(RHO_BASE, N_REAL)
mod = (sec["CLASS"] != "M").values
for s_i, lab in enumerate(["good", "average", "poor"]):
    sec[f"p_{lab}"] = np.where(mod, (real == s_i).mean(axis=0), np.nan)
modal = np.argmax(np.stack([sec["p_good"].fillna(0), sec["p_average"].fillna(0), sec["p_poor"].fillna(0)]), axis=0)
rep = np.argmax((real[:, mod] == modal[mod]).sum(axis=1))
names = {0: "Good", 1: "Average", 2: "Poor", -1: "not modelled"}
sec["state_rep"] = pd.Series(real[rep]).map(names).values
sec["state_modal"] = np.where(mod, pd.Series(modal).map(names).values, "not modelled")
np.save(OUT / "state_realisations_baseline.npy", real)

chk = []
for c in COND:
    m = sec["CLASS"] == c
    tot = sec.loc[m, "length_km"].sum()
    for st, lab in [("Good", 0), ("Average", 1), ("Poor", 2)]:
        chk.append({"road_class": c, "state": st, "official_national_pct": nat[c][lab] / nat[c].sum() * 100,
                    "assigned_pct": 100 * (sec.loc[m, f"p_{st.lower()}"] * sec.loc[m, "length_km"]).sum() / tot})
chk = pd.DataFrame(chk)
cell_err = []
for cell in cells:
    m = sec["cell"] == cell
    c, lgd = cell.split("|")
    t = target(c, lgd)
    cell_err.append({"cell": cell, "km": sec.loc[m, "length_km"].sum(), "target_poor_pct": t[2] * 100,
                     "assigned_poor_pct": 100 * (sec.loc[m, "p_poor"] * sec.loc[m, "length_km"]).sum() / sec.loc[m, "length_km"].sum()})
cell_err = pd.DataFrame(cell_err)
cell_err["abs_err_pp"] = (cell_err["target_poor_pct"] - cell_err["assigned_poor_pct"]).abs()
cell_err.round(2).to_csv(OUT / "lgd_cell_check.csv", index=False)
md += ["## Totals: official vs assigned", "",
       "National totals by class. LGD targets are matched cell by cell, so national shares can differ slightly "
       "from the official national figure (NISRA LGD and national figures use different weighting).", "",
       chk.round(2).to_markdown(index=False), "",
       f"LGD x class cells: {len(cells)}. Mean |Poor error| per cell: {cell_err['abs_err_pp'].mean():.2f} pp, "
       f"max {cell_err['abs_err_pp'].max():.2f} pp (section granularity).", ""]

bias = sec[sec["CLASS"].isin(["A", "B", "C"])].groupby(["CLASS", "lgd"]).apply(
    lambda g: pd.Series({"defects_per_km_yr": g[score_cols].sum(axis=1).sum() / len(score_cols) / g["length_km"].sum()}))
bias = bias.reset_index().merge(lgdc.rename(columns={"road_class": "CLASS"})[["CLASS", "lgd", "poor_pct"]], on=["CLASS", "lgd"])
rr = {c: spearmanr(g["defects_per_km_yr"], g["poor_pct"]).statistic for c, g in bias.groupby("CLASS")}
bias.round(2).to_csv(OUT / "defects_vs_lgd_condition.csv", index=False)
md += ["## Does defect density predict official condition between council areas?", "",
       "Rank correlation across the 11 LGDs of defects per km-year against official Poor %: " +
       ", ".join(f"{c} {v:.2f}" for c, v in rr.items()) + ".",
       "Low or negative values mean defect counts reflect local inspection and reporting as much as condition "
       "(NISRA notes staff vacancies differ by office). Defects are therefore used only to rank sections "
       "within a council area and class, never between areas.", ""]

sens = []
for rho in [RHO_BASE] + RHO_SENS:
    rr_ = assign_all(rho, 50)
    pp = (rr_ == 2).mean(axis=0)
    for c in COND:
        m = (sec["CLASS"] == c).values
        sens.append({"rho": rho, "road_class": c,
                     "km_with_p_poor_over_0.8": sec.loc[m, "length_km"].values[pp[m] > 0.8].sum(),
                     "km_with_p_poor_0.2_to_0.8": sec.loc[m, "length_km"].values[(pp[m] >= 0.2) & (pp[m] <= 0.8)].sum(),
                     "poor_km_expected": (sec.loc[m, "length_km"].values * pp[m]).sum()})
sens = pd.DataFrame(sens)
sens.round(1).to_csv(OUT / "rho_sensitivity.csv", index=False)
md += ["## How sure is each section's condition? (km by probability of Poor)", "",
       f"rho is the assumed correlation between defect score and true condition within an LGD and class. "
       f"Base case {RHO_BASE}. Section-level SCANNER data from DfI would replace this assumption.", "",
       sens.round(1).to_markdown(index=False), ""]

# ----------------------------------------------------------------- save
keep = ["SECTION_CODE", "SECTION_NAME", "SECTION_OFFICE_NAME", "DIVISION_NAME", "CLASS", "road_number",
        "SECTION_TYPE_NAME", "length_km", "width_lo", "width_mid", "width_hi", "width_rule",
        "area_m2_lo", "area_m2_mid", "area_m2_hi", "easting", "northing", "e_min", "e_max", "n_min", "n_max",
        "n_points", "location_source", "lgd", "lgd_source", "cell", "in_open_lidar", "aadt", "aadt_source", "hgv_pct"] + ycols + \
       ["defect_score", "rate_early", "rate_late", "rate_2025_26", "p_good", "p_average", "p_poor", "state_modal", "state_rep"]
sec[keep].to_csv(OUT / "sections_with_condition.csv", index=False)
(OUT / "disaggregation_summary.md").write_text("\n".join(md), encoding="utf8")

# ------------------------------------------------------------------ map
fig, ax = plt.subplots(figsize=(8, 7))
g = sec[sec["easting"].notna() & sec["p_poor"].notna()].sort_values("p_poor")
sc = ax.scatter(g["easting"], g["northing"], c=g["p_poor"], s=np.clip(g["length_km"] * 4, 1, 20),
                cmap="RdYlGn_r", vmin=0, vmax=1, linewidths=0)
plt.colorbar(sc, ax=ax, label="Probability section is Poor (2024/25)")
ax.set_aspect("equal")
ax.set_title("A, B and C road sections: probability of Poor condition (2024/25)")
ax.set_xticks([]); ax.set_yticks([])
fig.tight_layout()
fig.savefig(OUT / "fig_sections_map.png", dpi=200)
print("\n".join(md))
