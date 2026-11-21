"""
Step 07 (Day 9): carbon of the maintenance scenarios, simple vs LiDAR-geometry quantities.

1. Embodied carbon, A1-A3 product stage (EN 15804 modules), per planned treatment (Step 04 plan,
   24,355 section-year treatments, the same records as the IFC IfcTasks):
     surface dressing     area x 0.80 kgCO2e/m2 (0.715-1.00)            North East Lincolnshire Council (2026); RSTA
     40 mm inlay          tonnes x surface-course factor
     100 mm overlay       40 mm surface course + 60 mm AC binder (by mass share 40/60)
     regulating course    (geometry factor - 1) x overlay tonnes, as AC binder
   Asphalt factors, MPA sector reference EPDs (briefing 24MPA12, 2024), kgCO2e/t:
     surface course mid 68.7 (HRA), low 60.3 (SMA), high 73.0 (thin surface course, PMB); AC binder 52.2
   Geometry factor by road type (Step 05, 70 overlay samples): median, with IQR as the range.
   System boundary: A1-A3 only (no transport to site A4, no laying A5, no planings credit).

2. Use-phase bound (B-stage, vehicle fuel from roughness): extra Poor km relative to the best-funded
   scenario (S1b, GBP190m), from the Step 04 section model by class and year, x class median AADT x
   fuel sensitivity to roughness x vehicle emission factor x roughness gap Poor-vs-Good.
     fuel sensitivity: cars 2 (2-3) %/(m/km IRI), HGV 1.5 (1-2) %/(m/km)   NCHRP 720; Chatti & Zaabar 2014
     vehicle factors:  car 0.17, HGV 0.89 kgCO2e/veh-km (tank-to-wheel)   DESNZ 2025 GHG conversion factors
                       (average car; HGV all diesel, average laden)
     roughness gap Poor vs Good: 3 (2-4) m/km IRI                           ASSUMPTION (SCANNER does not report IRI)
   This is an order-of-magnitude bound, not a headline result.

Outputs (../outputs): carbon_by_scenario.csv, carbon_by_scenario.md, carbon_per_task.csv (for the IFC),
                      carbon_factors_used.csv, use_phase_bound.csv, fig_carbon.png
Run: uv run --with pandas --with numpy --with matplotlib --with tabulate python carbon.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "07_Carbon_Calculation" / "outputs"
OUT.mkdir(exist_ok=True)
D1 = ROOT / "01_Data_Collection" / "outputs"

plan = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "treatment_plan.csv")
tsum = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "treatment_summary.csv")
cond = pd.read_csv(ROOT / "04_Treatment_Allocation" / "outputs" / "condition_bottom_up_vs_markov.csv")
geo = pd.read_csv(ROOT / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
epd = pd.read_csv(D1 / "asphalt_epd.csv").set_index("mix")["kgco2e_per_tonne"]
tm = pd.read_csv(D1 / "treatments_m2.csv").set_index("treatment")
length = pd.read_csv(D1 / "network_length.csv").iloc[-1]
aadt = pd.read_csv(D1 / "traffic_aadt.csv").set_index("road_class")

SURF = {"mid": epd["HRA surface course"], "lo": epd["SMA surface course"], "hi": epd["Thin surface course (PMB)"]}
BIND = epd["AC base/binder"]
SD = {"mid": tm.loc["surface_dressing", "kgco2e_m2"], "lo": tm.loc["surface_dressing", "kgco2e_m2_lo"],
      "hi": tm.loc["surface_dressing", "kgco2e_m2_hi"]}
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
GF = ov.groupby("type_group")["ratio_tonnes"].agg(mid="median", lo=lambda x: x.quantile(0.25), hi=lambda x: x.quantile(0.75))


def type_group(t):
    t = str(t).upper()
    if t.startswith("MOTORWAY"):
        return "motorway"
    if t.startswith("DUAL"):
        return "dual"
    if t.startswith(("ROUNDABOUT", "SLIP")):
        return "roundabout_slip"
    return "single"


# ------------------------------------------------------------- 1. per task
p = plan.copy()
p["type_group"] = p["SECTION_TYPE_NAME"].map(type_group)
is_sd = p["treatment"] == "surface_dressing"
is_in = p["treatment"] == "resurfacing_40mm"
is_ov = p["treatment"] == "structural_overlay_100mm"
for k in ["mid", "lo", "hi"]:
    c = np.zeros(len(p))
    c[is_sd] = p.loc[is_sd, "area_m2"] * SD[k]
    c[is_in] = p.loc[is_in, "asphalt_tonnes"] * SURF[k]
    c[is_ov] = p.loc[is_ov, "asphalt_tonnes"] * (0.4 * SURF[k] + 0.6 * BIND)
    p[f"kgco2e_simple_{k}"] = c
    g = np.where(is_ov, p["type_group"].map(GF[k]).fillna(GF.loc["single", k]), 1.0)
    p[f"geometry_factor_{k}"] = g
    p[f"regulating_tonnes_{k}"] = np.where(is_ov, (g - 1) * p["asphalt_tonnes"], 0.0)
    p[f"kgco2e_geometry_{k}"] = c + p[f"regulating_tonnes_{k}"] * BIND
p["task_id"] = p["scenario"].str.split().str[0] + "-" + p["year"] + "-" + p["SECTION_CODE"]
keep = ["task_id", "scenario", "year", "SECTION_CODE", "road_class", "type_group", "treatment", "area_m2", "asphalt_tonnes",
        "geometry_factor_mid", "regulating_tonnes_mid", "kgco2e_simple_mid", "kgco2e_simple_lo", "kgco2e_simple_hi",
        "kgco2e_geometry_mid", "kgco2e_geometry_lo", "kgco2e_geometry_hi"]
p[keep].round(3).to_csv(OUT / "carbon_per_task.csv", index=False)

# ------------------------------------------------------- 2. per scenario
H = p["year"].nunique()
rows = []
for s, g in p.groupby("scenario"):
    r = {"scenario": s, "years": H, "treatments": len(g), "asphalt_t_simple": g["asphalt_tonnes"].sum(),
         "asphalt_t_geometry": g["asphalt_tonnes"].sum() + g["regulating_tonnes_mid"].sum()}
    for k in ["mid", "lo", "hi"]:
        r[f"tco2e_simple_{k}"] = g[f"kgco2e_simple_{k}"].sum() / 1000
        r[f"tco2e_geometry_{k}"] = g[f"kgco2e_geometry_{k}"].sum() / 1000
    r["geometry_uplift_pct"] = 100 * (r["tco2e_geometry_mid"] / r["tco2e_simple_mid"] - 1)
    r["share_overlay_pct"] = 100 * g.loc[g.treatment == "structural_overlay_100mm", "kgco2e_simple_mid"].sum() / g["kgco2e_simple_mid"].sum()
    r["tco2e_per_yr_geometry"] = r["tco2e_geometry_mid"] / H
    r["kgco2e_per_m2_treated"] = 1000 * r["tco2e_geometry_mid"] / g["area_m2"].sum()
    # 50-realisation spread of asphalt (Step 04 summary) as a check on the representative realisation
    ts = tsum[tsum["scenario"] == s]
    r["asphalt_t_50real_mean"] = ts["tonnes_mean"].sum()
    rows.append(r)
S = pd.DataFrame(rows).sort_values("tco2e_geometry_mid", ascending=False)
S.round(1).to_csv(OUT / "carbon_by_scenario.csv", index=False)

# ------------------------------------------------- 3. use-phase bound
KM = {"A": length["a_total_km"], "B": length["b_km"], "C": length["c_km"]}
REF = "S1b Stable 190"
EF_CAR, EF_HGV = 0.17, 0.89
cases = {"low": (2.0, 2.0, 1.0), "mid": (3.0, 2.0, 1.5), "high": (4.0, 3.0, 2.0)}   # dIRI, car %/IRI, HGV %/IRI
ub = []
for s in cond["scenario"].unique():
    for case, (diri, kc, kh) in cases.items():
        tot = 0.0
        for c in ["A", "B", "C"]:
            a = cond[(cond.scenario == s) & (cond.road_class == c)].set_index("year")["poor_pct_bottom_up"]
            r_ = cond[(cond.scenario == REF) & (cond.road_class == c)].set_index("year")["poor_pct_bottom_up"]
            extra_km = ((a - r_).clip(lower=0) / 100 * KM[c]).sum()           # km-years of extra Poor road
            hgv = aadt.loc[c, "hgv_pct_median"] / 100
            vkm = extra_km * aadt.loc[c, "aadt_median"] * 365
            tot += vkm * diri * ((1 - hgv) * EF_CAR * kc / 100 + hgv * EF_HGV * kh / 100)
        ub.append({"scenario": s, "case": case, "use_phase_tco2e_vs_S1b_15yr": tot / 1000})
U = pd.DataFrame(ub).pivot(index="scenario", columns="case", values="use_phase_tco2e_vs_S1b_15yr")[["low", "mid", "high"]]
U.round(0).to_csv(OUT / "use_phase_bound.csv")

# -------------------------------------------------- factors table
F = pd.DataFrame([
    ("Surface course, mid (HRA)", SURF["mid"], "kgCO2e/t", "MPA sector reference EPDs, briefing 24MPA12 (2024)"),
    ("Surface course, low (SMA)", SURF["lo"], "kgCO2e/t", "MPA 24MPA12"),
    ("Surface course, high (thin surface course, PMB)", SURF["hi"], "kgCO2e/t", "MPA 24MPA12"),
    ("AC binder (also regulating course)", BIND, "kgCO2e/t", "MPA 24MPA12"),
    ("Surface dressing, mid (low-high)", SD["mid"], "kgCO2e/m2", f"NELC (2026); RSTA; range {SD['lo']}-{SD['hi']}"),
    ("Overlay 100 mm, mid", 0.1 * 2.35 * (0.4 * SURF["mid"] + 0.6 * BIND), "kgCO2e/m2", "derived: 40 mm surface + 60 mm binder, 2.35 t/m3"),
    *[(f"Geometry factor {t} (IQR)", GF.loc[t, "mid"], "-", f"Step 05, IQR {GF.loc[t, 'lo']:.2f}-{GF.loc[t, 'hi']:.2f}") for t in GF.index],
    ("Car emission factor", EF_CAR, "kgCO2e/veh-km", "DESNZ 2025 GHG conversion factors, average car, tank-to-wheel (diesel 0.173, fleet average 0.177)"),
    ("HGV emission factor", EF_HGV, "kgCO2e/veh-km", "DESNZ 2025, HGV all diesel, average laden, tank-to-wheel (0.891)"),
    ("Fuel sensitivity car / HGV", "2 (2-3) / 1.5 (1-2)", "% per m/km IRI", "NCHRP 720 (Zaabar and Chatti); Chatti and Zaabar 2014"),
    ("Roughness gap Poor vs Good", "3 (2-4)", "m/km IRI", "assumption: SCANNER condition is not reported as IRI"),
], columns=["factor", "value", "unit", "source"])
F.to_csv(OUT / "carbon_factors_used.csv", index=False)

# ---------------------------------------------------------- figure
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
order = S.sort_values("tco2e_geometry_mid")["scenario"].tolist()
y = np.arange(len(order))
Si = S.set_index("scenario").loc[order]
ax.barh(y - 0.18, Si["tco2e_simple_mid"] / 1000, height=0.34, color="#a0aec0", label="Simple quantities (L x W x D)")
ax.barh(y + 0.18, Si["tco2e_geometry_mid"] / 1000, height=0.34, color="#c05621", label="LiDAR geometry quantities")
ax.errorbar(Si["tco2e_geometry_mid"] / 1000, y + 0.18,
            xerr=[(Si["tco2e_geometry_mid"] - Si["tco2e_geometry_lo"]) / 1000, (Si["tco2e_geometry_hi"] - Si["tco2e_geometry_mid"]) / 1000],
            fmt="none", ecolor="#2d3748", lw=0.8, capsize=2)
for yi, (_, r) in zip(y, Si.iterrows()):
    ax.text(r["tco2e_geometry_hi"] / 1000 + 1, yi + 0.18, f"+{r['geometry_uplift_pct']:.1f}%", va="center", fontsize=6.5, color="#c05621")
ax.set_yticks(y, order, fontsize=7)
ax.set_xlabel("Embodied carbon A1-A3, 2025/26-2039/40 (ktCO2e)")
ax.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
ax.set_title("(a) Embodied carbon of the maintenance plans", fontsize=8.5, loc="left")
ax = axes[1]
Uo = U.loc[[o for o in order if o != REF]]
yy = np.arange(len(Uo))
ax.barh(yy, Uo["mid"] / 1000, color="#2b6cb0", height=0.5)
ax.errorbar(Uo["mid"] / 1000, yy, xerr=[(Uo["mid"] - Uo["low"]) / 1000, (Uo["high"] - Uo["mid"]) / 1000],
            fmt="none", ecolor="#2d3748", lw=0.8, capsize=2)
ax.set_yticks(yy, Uo.index, fontsize=7)
ax.set_xlabel("Extra vehicle ktCO2e vs S1b, 15 yr")
ax.set_title("(b) Use-phase bound", fontsize=8.5, loc="left")
fig.text(0.01, 0.01, "Error bars: (a) EPD surface-course range and geometry-factor IQR; (b) roughness gap 2-4 m/km and fuel "
         "sensitivity ranges. Section-level plan, representative realisation.", fontsize=5.8, color="#4a5568")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "fig_carbon.png", dpi=300)

# --------------------------------------------------------- summary
md = ["# Step 07: carbon of the maintenance scenarios (Day 9)", "",
      "Embodied A1-A3 per planned treatment (Step 04 plan, representative realisation), simple vs LiDAR-geometry quantities.", "",
      S[["scenario", "treatments", "asphalt_t_simple", "asphalt_t_geometry", "tco2e_simple_mid", "tco2e_geometry_mid",
         "tco2e_geometry_lo", "tco2e_geometry_hi", "geometry_uplift_pct", "share_overlay_pct", "tco2e_per_yr_geometry",
         "kgco2e_per_m2_treated"]].round(1).to_markdown(index=False), "",
      "## Use-phase bound: extra vehicle CO2e from rougher roads, relative to S1b (GBP190m), 15 years (tCO2e)", "",
      U.round(0).to_markdown(), "",
      "## Factors", "", F.to_markdown(index=False)]
(OUT / "carbon_by_scenario.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md[:16]))
