"""
Step 08 (Day 10): what changes when the budget model uses LiDAR-geometry quantities instead of length x width x depth.

Runs compared (Step 04 model, same calibration, 50 realisations, 2025/26-2039/40):
  simple       overlays cost GBP60/m2 and weigh 100 mm x 2.35 t/m3            (outputs/simple)
  geometry K1  overlays weigh f x simple and cost x f (all cost scales with tonnes)   (outputs/geometry_k1)
  geometry K06 overlays weigh f x simple and cost x (1 + 0.6 (f - 1))                (outputs/geometry_k06)
  f = Step 05 median geometry factor by road type (dual 1.11, single 1.19, roundabout/slip 1.25).

Also:
  costing gap  the simple plan (representative realisation) re-costed with geometry: extra money needed to deliver it as planned
  carbon       embodied A1-A3 of each run (Step 07 factors), by scenario
Outputs: final_results_summary.csv/.md, geometry_vs_simple.csv, fig_geometry_feedback.png
Run: uv run --with pandas --with numpy --with matplotlib --with tabulate python compare.py
"""
from pathlib import Path
import numpy as np
from scipy import stats
T90 = stats.t.ppf(0.95, 49)  # review v2: Student t with n - 1 = 49 df instead of z = 1.645
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"
D1 = ROOT / "01_Data_Collection" / "outputs"
epd = pd.read_csv(D1 / "asphalt_epd.csv").set_index("mix")["kgco2e_per_tonne"]
SURF, BIND = epd["HRA surface course"], epd["AC base/binder"]
SD = pd.read_csv(D1 / "treatments_m2.csv").set_index("treatment").loc["surface_dressing", "kgco2e_m2"]
geo = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
FAC = ov.groupby("type_group")["ratio_tonnes"].median()          # central estimate (robust)
FAC_MEAN = ov.groupby("type_group")["ratio_tonnes"].mean()       # upper estimate: all 70 samples incl. bridges/junctions
RUNS = {"simple": "simple", "geometry (K=1)": "geometry_k1", "geometry (K=0.6)": "geometry_k06",
        "geometry mean (K=1)": "geometry_k1_mean", "geometry mean (K=0.6)": "geometry_k06_mean"}


def tg(t):
    t = str(t).upper()
    return ("motorway" if t.startswith("MOTORWAY") else "dual" if t.startswith("DUAL")
            else "roundabout_slip" if t.startswith(("ROUNDABOUT", "SLIP")) else "single")


def carbon(plan, fac):
    """Embodied A1-A3 (t) of a plan; in geometry runs overlay tonnes already include regulating (fac = factors used)."""
    f = plan["SECTION_TYPE_NAME"].map(tg).map(fac).fillna(fac["single"]) if fac is not None else 1.0
    t = plan["asphalt_tonnes"]
    c = np.where(plan.treatment == "surface_dressing", plan.area_m2 * SD,
                 np.where(plan.treatment == "resurfacing_40mm", t * SURF,
                          (t / f) * (0.4 * SURF + 0.6 * BIND) + (t - t / f) * BIND))
    return plan.assign(kgco2e=c).groupby("scenario")["kgco2e"].sum() / 1000


rows, traj = [], {}
for lab, d in RUNS.items():
    s = pd.read_csv(O / d / "treatment_summary.csv")
    plan = pd.read_csv(O / d / "treatment_plan.csv")
    cb = carbon(plan, None if lab == "simple" else (FAC_MEAN if "mean" in lab else FAC))
    for sc, g in s.groupby("scenario"):
        last = g.iloc[-1]
        rows.append({"run": lab, "scenario": sc, "poor_km_2039_40": last["poor_km_classified_mean"],
                     "poor_km_p05": last["poor_km_p05"], "poor_km_p95": last["poor_km_p95"],
                     "km_treated_per_yr": g["km_treated_mean"].mean(),
                     "overlay_000m2_per_yr": g["area_overlay100_mean"].mean() / 1000,
                     "asphalt_t_per_yr": g["tonnes_mean"].mean(), "spend_gbp_m_per_yr": g["cost_mean"].mean() / 1e6,
                     "embodied_tco2e_15yr_r0": cb.get(sc, np.nan)})
        traj[(lab, sc)] = g["poor_km_classified_mean"].values
R = pd.DataFrame(rows)
piv = R.pivot(index="scenario", columns="run")
cmp = pd.DataFrame({
    "poor_km_simple": piv[("poor_km_2039_40", "simple")],
    "poor_km_geometry_K1": piv[("poor_km_2039_40", "geometry (K=1)")],
    "poor_km_geometry_K06": piv[("poor_km_2039_40", "geometry (K=0.6)")],
    "overlay_area_change_pct_K1": 100 * (piv[("overlay_000m2_per_yr", "geometry (K=1)")] / piv[("overlay_000m2_per_yr", "simple")] - 1),
    "km_treated_change_pct_K1": 100 * (piv[("km_treated_per_yr", "geometry (K=1)")] / piv[("km_treated_per_yr", "simple")] - 1),
    "asphalt_change_pct_K1": 100 * (piv[("asphalt_t_per_yr", "geometry (K=1)")] / piv[("asphalt_t_per_yr", "simple")] - 1),
    "carbon_simple_kt": piv[("embodied_tco2e_15yr_r0", "simple")] / 1000,
    "carbon_geometry_K1_kt": piv[("embodied_tco2e_15yr_r0", "geometry (K=1)")] / 1000,
    "poor_km_geometry_mean_K1": piv[("poor_km_2039_40", "geometry mean (K=1)")],
    "poor_km_geometry_mean_K06": piv[("poor_km_2039_40", "geometry mean (K=0.6)")],
    "overlay_area_change_pct_mean_K1": 100 * (piv[("overlay_000m2_per_yr", "geometry mean (K=1)")] / piv[("overlay_000m2_per_yr", "simple")] - 1),
})
cmp["poor_km_change_K1"] = cmp["poor_km_geometry_K1"] - cmp["poor_km_simple"]
cmp["poor_km_change_pct_K1"] = 100 * cmp["poor_km_change_K1"] / cmp["poor_km_simple"]
cmp["carbon_change_pct_K1"] = 100 * (cmp["carbon_geometry_K1_kt"] / cmp["carbon_simple_kt"] - 1)
cmp["poor_km_change_mean_K1"] = cmp["poor_km_geometry_mean_K1"] - cmp["poor_km_simple"]
cmp["poor_km_change_pct_mean_K1"] = 100 * cmp["poor_km_change_mean_K1"] / cmp["poor_km_simple"]
cmp["poor_km_change_K06"] = cmp["poor_km_geometry_K06"] - cmp["poor_km_simple"]
cmp["poor_km_change_mean_K06"] = cmp["poor_km_geometry_mean_K06"] - cmp["poor_km_simple"]

# costing gap of the simple plan (representative realisation): money needed to deliver it as planned with real quantities
plan0 = pd.read_csv(O / "simple" / "treatment_plan.csv")
isov = plan0["treatment"] == "structural_overlay_100mm"
for fac, tag in [(FAC, ""), (FAC_MEAN, "_mean")]:
    f0 = plan0["SECTION_TYPE_NAME"].map(tg).map(fac).fillna(fac["single"])
    for K in [1.0, 0.6]:
        extra = (plan0["cost_gbp"] * (f0 - 1) * K).where(isov, 0.0)
        gap = extra.groupby(plan0["scenario"]).sum() / plan0.groupby("scenario")["cost_gbp"].sum() * 100
        cmp[f"costing_gap_pct{tag}_K{str(K).replace('.', '')}"] = gap
# paired differences per realisation (simple and geometry runs share their random numbers): 90% CI of the mean
_s = pd.read_csv(O / "simple" / "realisations.csv")
_g = pd.read_csv(O / "geometry_k1" / "realisations.csv")
_m = _s.merge(_g, on=["scenario", "realisation"], suffixes=("_s", "_g"))
_m["d"] = _m["poor_km_2039_40_g"] - _m["poor_km_2039_40_s"]
_pd = _m.groupby("scenario")["d"].agg(["mean", "std", "size"])
cmp["paired_ci90_lo_K1"] = _pd["mean"] - T90 * _pd["std"] / np.sqrt(_pd["size"])
cmp["paired_ci90_hi_K1"] = _pd["mean"] + T90 * _pd["std"] / np.sqrt(_pd["size"])
# costing gap in money: share of the simple plan's 15-year spend, per year
_pc = plan0.groupby("scenario")["cost_gbp"].sum() / 15 / 1e6
cmp["plan_spend_gbp_m_per_yr"] = _pc
cmp["costing_gap_gbp_m_per_yr_K1"] = _pc * cmp["costing_gap_pct_K10"] / 100
order = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S4 Needs-based 115.8", "S5 Optimised 115.8", "S3 Constrained 87.3"]
cmp = cmp.loc[order]
cmp.round(2).to_csv(O / "final_results_summary.csv")
R.round(2).to_csv(O / "runs_long.csv", index=False)

# ranking check
rank_s = cmp["poor_km_simple"].rank().astype(int)
rank_g = cmp["poor_km_geometry_K1"].rank().astype(int)
rank_m = cmp["poor_km_geometry_mean_K1"].rank().astype(int)

# range table for the paper: low = median factor, K=0.6; central = median, K=1; high = mean factor, K=1
rng_tab = pd.DataFrame({
    "costing_gap_pct": [f"{cmp.loc[s, 'costing_gap_pct_K10']:.1f} ({cmp.loc[s, 'costing_gap_pct_K06']:.1f}-{cmp.loc[s, 'costing_gap_pct_mean_K10']:.1f})" for s in order],
    "extra_poor_km_2039_40": [f"+{cmp.loc[s, 'poor_km_change_K1']:.0f} ({cmp.loc[s, 'poor_km_change_K06']:+.0f} to {cmp.loc[s, 'poor_km_change_mean_K1']:+.0f})" for s in order],
    "extra_poor_pct": [f"+{cmp.loc[s, 'poor_km_change_pct_K1']:.0f}% (to +{cmp.loc[s, 'poor_km_change_pct_mean_K1']:.0f}%)"
                       if cmp.loc[s, "poor_km_simple"] >= 20 else "n/a (base about 1 km)" for s in order],
    "overlay_area_change_pct": [f"{cmp.loc[s, 'overlay_area_change_pct_K1']:.0f} (to {cmp.loc[s, 'overlay_area_change_pct_mean_K1']:.0f})" for s in order],
}, index=order)
rng_tab.to_csv(O / "geometry_effect_range.csv")

# sample-level geometry vs simple table (Step 05)
gv = ov[["sample_id", "CLASS", "type_group", "lidar_area", "survey_year", "register_length_m", "width_m", "simple_tonnes",
         "geo_layer_tonnes", "geo_regulating_tonnes", "geo_tonnes", "ratio_tonnes", "ratio_tonnes_full", "real_crossfall_median_pct",
         "real_resid_rms_m", "complex_geometry"]]
gv.round(3).to_csv(O / "geometry_vs_simple.csv", index=False)

# ---------------------------------------------------------- figure
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.9), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
yrs = np.arange(15)
cols = {"S1b Stable 190": "#17becf", "S1 Stable 143": "#1f77b4", "S2 Historical 115.8": "#2ca02c", "S3 Constrained 87.3": "#d62728"}
for sc, c in cols.items():
    ax.plot(yrs, traj[("simple", sc)], color=c, lw=1.3, label=sc)
    ax.plot(yrs, traj[("geometry (K=1)", sc)], color=c, lw=1.3, ls="--")
ax.plot([], [], color="k", lw=1.3, label="simple quantities")
ax.plot([], [], color="k", lw=1.3, ls="--", label="LiDAR geometry quantities")
ax.set_xticks(yrs[::2], [f"{2025 + i}/{(26 + i) % 100:02d}" for i in yrs[::2]], rotation=45, fontsize=6.5)
ax.set_ylabel("Poor length, A, B and C roads\n(register carriageway km)")
ax.legend(frameon=False, fontsize=6.2, ncol=3, loc="upper center", bbox_to_anchor=(0.6, -0.28))
ax.set_title("(a) Same budget, real quantities", fontsize=8.5, loc="left")
ax = axes[1]
y = np.arange(len(order))
ax.barh(y, cmp["poor_km_change_K1"], height=0.55, color="#c05621", label="central: median factor, K = 1")
ax.errorbar(cmp["poor_km_change_K1"], y, xerr=[cmp["poor_km_change_K1"] - cmp["poor_km_change_K06"],
                                               cmp["poor_km_change_mean_K1"] - cmp["poor_km_change_K1"]],
            fmt="none", ecolor="#2d3748", lw=0.9, capsize=2.5, label="range: median K = 0.6 to mean K = 1")
ax.set_yticks(y, [o.replace(" Stable", "").replace(" Historical", " hist.").replace(" Constrained", "").replace(" Needs-based", " needs").replace(" Optimised", " opt.") for o in order], fontsize=7)
ax.axvline(0, color="k", lw=0.6)
ax.set_xlabel("geometry minus simple (km)")
ax.legend(frameon=False, fontsize=6.2, loc="upper center", bbox_to_anchor=(0.4, -0.28), ncol=1)
ax.set_title("(b) Extra Poor km in 2039/40", fontsize=8.5, loc="left")
fig.text(0.01, 0.01, "Section model, 50 realisations, same calibration and random numbers; overlays re-quantified with the "
         "geometry factor by road type.", fontsize=5.8, color="#4a5568")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(O / "fig_geometry_feedback.png", dpi=300)

md = ["# Step 08: simple vs LiDAR-geometry quantities in the budget model (Day 10)", "",
      f"Geometry factors, central (Step 05 medians): {', '.join(f'{k} {v:.2f}' for k, v in FAC.items())}.",
      f"Geometry factors, upper (means of all 70 samples incl. bridges/junctions): {', '.join(f'{k} {v:.2f}' for k, v in FAC_MEAN.items())}.", "",
      "## Range of the geometry effect (central, low-high)", "",
      "Low = median factor and K = 0.6; central = median factor and K = 1; high = mean factor and K = 1.", "",
      rng_tab.to_markdown(), "",
      "## Per scenario", "", cmp.round(1).to_markdown(), "",
      f"Ranking of scenarios by Poor km in 2039/40 unchanged: {bool((rank_s == rank_g).all())} "
      f"(simple {rank_s.to_dict()}, geometry {rank_g.to_dict()}). With the mean factor: {bool((rank_s == rank_m).all())}.", "",
      "Columns: poor_km_* = mean Poor km on A, B, C in 2039/40; *_change_pct_K1 = geometry (K=1) vs simple; "
      "carbon = embodied A1-A3, representative realisation, 15 years; costing_gap = extra money to deliver the simple plan as "
      "planned once overlays are quantified from geometry, % of plan cost."]
(O / "final_results_summary.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
