"""
Step 01: build the single clean data file for the pipeline.

Every number is read from an official file in ../inputs or typed from a named primary document
(file and page/paragraph given in the 'source' column). Nothing is taken from the dissertation.

  condition        A, B, C Good/Average/Poor, NI, 2019/20-2024/25    NISRA SCANNERLGD (PxStat)
  motorway_rl      motorway % length with residual life > 5 years    NISRA 2024/25 report, Figure 5
  network_length   route km by class, NI, 2019/20-2024/25            NISRA RDLENGLGD (PxStat)
  expenditure      roads spend by category, 2019/20-2024/25          NISRA 2024/25 report, Figures 10-11
                   opening SM capital budget by year                 DfI Roads annual reports to councils
  benchmarks       funding requirement, backlog, 2025/26-26/27 opening  NIAO 2019; DfI strategy 2026; DfI reports
  traffic_aadt     AADT by class from DfI permanent counters         Open Data NI traffic count data 2019/22/23

Motorways: DfI publishes no Good/Average/Poor for motorways (deflectograph residual life only),
so the condition model covers A, B and C roads.

Run:  uv run --with pandas --with openpyxl python build_clean_data.py
"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
INP = BASE / "inputs"
OUT = BASE / "outputs" / "data_clean.xlsx"
YEARS = ["2019/20", "2020/21", "2021/22", "2022/23", "2023/24", "2024/25"]
NISRA_RPT = "NISRA/DfI (2025) Northern Ireland Road Network and Condition Statistics 2024/25"

# ---------------------------------------------------------------- condition (A, B, C)
sc = pd.read_csv(INP / "nisra" / "SCANNERLGD.csv")
sc = sc[sc["Local Government District"] == "Northern Ireland"]
sc["road_class"] = sc["Road Class"].str[0]
condition = (sc.pivot_table(index=["Financial Year", "road_class"], columns="Statistic", values="value")
             .reset_index().rename(columns={"Financial Year": "year", "Good": "good_pct",
                                            "Average": "average_pct", "Poor": "poor_pct"}))
condition = condition[["year", "road_class", "good_pct", "average_pct", "poor_pct"]]
condition["sum_check"] = (condition["good_pct"] + condition["average_pct"] + condition["poor_pct"]).round(1)
condition["source"] = "NISRA PxStat SCANNERLGD (Northern Ireland rows)"
condition["status"] = "official"

# ---------------------------------------------------------------- motorway residual life
rl = pd.read_csv(INP / "nisra" / ("figure-5-percentage-of-trunk-road-network-motorway-and-nontrunk-a-roads-"
                                  "with-residual-life-of-more-than-five-years-201920-to-202425.csv"))
rl["year"] = rl["Year"].str.replace("-", "/")
rl["pct"] = rl["Percentage"].str.rstrip("%").astype(float)
motorway_rl = rl.pivot(index="year", columns="variable", values="pct").reset_index()
motorway_rl["measure"] = "% of length with residual life > 5 years (deflectograph)"
motorway_rl["source"] = NISRA_RPT + ", Figure 5"
motorway_rl["status"] = "official"

# ------------------------------------------------------------- network km
rd = pd.read_csv(INP / "nisra" / "RDLENGLGD.csv")
rd = rd[(rd["Local Government District"] == "Northern Ireland") & (rd["Statistic"] == "Total length of roads")]
rd = rd.pivot(index="Financial Year", columns="Road Class", values="value")
length = pd.DataFrame({
    "year": rd.index,
    "motorway_km": rd["Motorway"].values,
    "a_dual_km": rd["A Roads (dual)"].values,
    "a_single_km": rd["A Roads (single)"].values,
    "b_km": rd["B Roads"].values,
    "c_km": rd["C Roads"].values,
    "unclassified_km": rd["Unclassified"].values,
    "total_km": rd["All Road Type"].values,
})
length["a_total_km"] = length["a_dual_km"] + length["a_single_km"]
length["classified_km"] = length[["motorway_km", "a_total_km", "b_km", "c_km"]].sum(axis=1).round(1)
length["abc_km"] = length[["a_total_km", "b_km", "c_km"]].sum(axis=1).round(1)
length["source"] = "NISRA PxStat RDLENGLGD (route length, Northern Ireland rows)"
length["status"] = "official"

# ---------------------------------------------------- expenditure (GBP m)
f11 = pd.read_csv(INP / "nisra" / ("figure-11-public-expenditure-on-northern-ireland-roads-by-category-"
                                   "201920-to-202425.csv"))
f11["year"] = f11["Year"].str.replace("-", "/")
f11 = f11.pivot(index="year", columns="Category", values=f11.columns[3]) / 1e6
f10 = pd.read_csv(INP / "nisra" / "figure-10-total-public-expenditure-on-northern-ireland-roads-201920-to-202425.csv")
tot = {c.replace("-", "/"): float(f10[c].iloc[0]) / 1e3 for c in f10.columns[1:]}
spend = pd.DataFrame({
    "year": YEARS,
    "sm_capital": f11.loc[YEARS, "Structural Maintenance - Capital"].values,
    "sm_resource": f11.loc[YEARS, "Structural Maintenance - Resource"].values,
    "new_construction_improvement": f11.loc[YEARS, "New Construction & Improvement"].values,
    "routine": f11.loc[YEARS, "Routine Maintenance"].values,
    "winter": f11.loc[YEARS, "Winter Maintenance"].values,
    "public_lighting": f11.loc[YEARS, "Public Lighting"].values,
    "total_roads_spend": [tot[y] for y in YEARS],
})
spend["sm_total"] = (spend["sm_capital"] + spend["sm_resource"]).round(3)
# Opening SM CAPITAL budgets as stated by DfI Roads in its annual reports to the 11 councils
# (inputs/dfi_council_reports). "around" is DfI's own rounding.
OPENING_CAP = {
    "2019/20": (75.0, "DfI Roads reports to councils 2019/20 (e.g. Ards and North Down, p.6): allocate GBP75m to Structural Maintenance"),
    "2020/21": (75.0, "DfI Roads reports to councils 2021: a typical opening allocation of around GBP75m"),
    "2021/22": (80.0, "DfI Roads reports to councils 2022: opening allocation similar to last year at around GBP80m"),
    "2022/23": (80.0, "DfI Roads reports to councils 2022: opening Capital funding allocation around GBP80m"),
    "2023/24": (85.0, "DfI Roads reports to councils 2023: opening Capital budget in 2023/24 is GBP85m"),
    "2024/25": (89.0, "DfI Roads reports to councils 2024: opening Capital budget in 2024/25 is GBP89m"),
}
spend["opening_sm_capital"] = [OPENING_CAP[y][0] for y in YEARS]
spend["opening_source"] = [OPENING_CAP[y][1] for y in YEARS]
spend["capital_uplift"] = (spend["sm_capital"] - spend["opening_sm_capital"]).round(2)
spend["opening_pct_of_capital_outturn"] = (100 * spend["opening_sm_capital"] / spend["sm_capital"]).round(1)
spend["source"] = NISRA_RPT + ", Figures 10-11 (outturn); DfI Roads council reports (opening capital)"
spend["status"] = "official"

# ------------------------------------------------------- benchmarks / context
benchmarks = pd.DataFrame(
    [
        ("sm_required_2019", 143.0, "GBP m/yr", "Annual SM funding to keep the network in a steady state (2018 prices)",
         "NIAO (26 Mar 2019) Structural Maintenance of the Road Network, para 3.14", "official"),
        ("sm_required_2023_prices", 192.0, "GBP m/yr", "The same requirement at 2023 prices",
         "DfI Roads annual reports to councils 2023 (e.g. Ards and North Down): GBP143 million (GBP192m at today's prices)", "official"),
        ("sm_required_2026", 190.0, "GBP m/yr", "Annual SM budget needed, independently determined; plus about GBP60m routine",
         "DfI (July 2026) Road Maintenance Strategy Better Roads, p.9", "official"),
        ("backlog_2019", 1200.0, "GBP m", "Structural maintenance backlog", "NIAO (2019) para 3.16", "official"),
        ("opening_share_lo_2010_18", 22.0, "%", "Opening allocation as % of amount actually received, lowest year 2010-2018",
         "NIAO (2019) para 2.23", "official"),
        ("opening_share_hi_2010_18", 79.0, "%", "Opening allocation as % of amount actually received, highest year 2010-2018",
         "NIAO (2019) para 2.23", "official"),
        ("opening_sm_capital_2025_26", 68.0, "GBP m", "2025/26 opening SM capital budget",
         "DfI Roads annual reports to councils 2025 (Belfast; Causeway Coast and Glens): in 2025/26 is GBP68M", "official"),
        ("opening_sm_capital_2026_27", 98.0, "GBP m", "2026/27 opening indicative SM allocation (planning figure)",
         "DfI Roads report to Mid and East Antrim Borough Council 2026", "official"),
        ("stats_2025_26_release", None, "date", "DfI 2025/26 condition statistics due 2 Dec 2026",
         "GOV.UK release calendar", "official"),
    ],
    columns=["key", "value", "unit", "description", "source", "status"],
)

# --------------------------------------------------------------- traffic
frames = []
for y in [2019, 2022, 2023]:
    t = pd.read_csv(INP / "traffic_counts" / f"traffic_{y}_summary.csv", encoding="latin-1")
    t["aadt"] = pd.to_numeric(t["24 Hour AADT (7 day flow)"].astype(str).str.replace(",", ""), errors="coerce")
    t["hgv_pct"] = pd.to_numeric(t["% HGV (7 day flow)"], errors="coerce")
    t["road_class"] = t["Route"].astype(str).str.strip().str.upper().str[0]
    t["site"] = t["CP No."]
    t["count_year"] = y
    frames.append(t[["site", "count_year", "road_class", "aadt", "hgv_pct"]])
tc = pd.concat(frames)
tc = tc[tc["road_class"].isin(list("MABC")) & tc["aadt"].notna()]
site = tc.groupby(["road_class", "site"])[["aadt", "hgv_pct"]].median().reset_index()
aadt = site.groupby("road_class").agg(n_sites=("site", "count"), aadt_median=("aadt", "median"),
                                      aadt_mean=("aadt", "mean"), hgv_pct_median=("hgv_pct", "median")).reset_index()
aadt["aadt_median"] = aadt["aadt_median"].round(0)
aadt["aadt_mean"] = aadt["aadt_mean"].round(0)
aadt["source"] = "DfI permanent traffic counters, Open Data NI, 2019/2022/2023 (site median across years)"
aadt["status"] = "official data, own aggregation"
aadt["note"] = aadt["n_sites"].map(lambda n: "few sites: weak class estimate" if n < 10 else "")

# --------------------------------------------- treatments: cost and carbon
# Per-m2 values with their primary sources
treat = pd.DataFrame(
    [
        # name, depth_mm, cost_central, cost_lo, cost_hi, kg_m2_central, kg_m2_lo, kg_m2_hi, life_yr, source
        ("surface_dressing", 0, 3, 1.5, 5, 0.80, 0.715, 1.00, 12,
         "Cost: DfI council reports 2022/23-2023/24, £8k-20k per km (about £1.5-3.6/m2); England sources £3-5/m2. Carbon: NELC 2026; RSTA"),
        ("micro_asphalt", 10, 10, 9, 20, 1.30, 0.806, 2.00, 9,
         "NELC 2026; RSTA slides; Coventry"),
        ("resurfacing_40mm", 40, 30, 25, 57, 6.5, 6.29, 8.43, 12,
         "Cost: DfI council reports 2022/23-2023/24, GBP144k-314k per km (about GBP27-52/m2). Carbon: NELC 2026; RSTA; bottom-up 40mm x 2.35 t/m3 x 68.7 kgCO2e/t"),
        ("structural_overlay_100mm", 100, 60, 50, 75, 14.0, 12.0, 17.0, 20,
         "Cost: assumption, about 2 x the 40 mm inlay rate (no NI source found), tested GBP50-75/m2. Carbon: bottom-up 40mm surface + 60mm binder"),
        ("reconstruction", 300, 100, 75, 150, 24.3, 20.0, 30.0, 30,
         "NELC 2026 (24.308 kg/m2, £75); Staffordshire up to £150"),
        ("patching", 50, None, None, None, None, None, None, 3,
         "No clean public rate per m2 found; not used in the model"),
    ],
    columns=["treatment", "depth_mm", "cost_gbp_m2", "cost_lo", "cost_hi",
             "kgco2e_m2", "kgco2e_m2_lo", "kgco2e_m2_hi", "life_years", "source"],
)
treat["status"] = ["verify"] * len(treat)
treat["note"] = "A1-A3/A1-A5 product stage; revise when new Eurobitume bitumen factor is released"

asphalt = pd.DataFrame(
    [
        ("AC base/binder", 52.2), ("HRA surface course", 68.7),
        ("SMA surface course", 60.3), ("Thin surface course (PMB)", 73.0),
    ],
    columns=["mix", "kgco2e_per_tonne"],
)
asphalt["density_t_m3"] = 2.35
asphalt["stage"] = "A1-A3 cradle-to-gate"
asphalt["source"] = "MPA sector reference EPDs, briefing 24MPA12 (19 Aug 2024); bitumen at 510 kgCO2e/t"
asphalt["status"] = "confirmed"

# -------------------------------------------------------- use-phase factors
use_phase = pd.DataFrame(
    [
        ("car_fuel_per_iri", 2.0, "% fuel per +1 m/km IRI", "Zaabar & Chatti; NCHRP 720 (10.17226/22808)"),
        ("car_fuel_per_iri_hi", 3.0, "% fuel per +1 m/km IRI", "Chatti & Zaabar TRR 2014 (10.3141/2455-08)"),
        ("hgv_fuel_per_iri_lo", 1.0, "% fuel per +1 m/km IRI", "NCHRP 720"),
        ("hgv_fuel_per_iri_hi", 2.0, "% fuel per +1 m/km IRI", "NCHRP 720"),
        ("hgv_fuel_per_mpd", 1.75, "% fuel per +1 mm texture depth", "NCHRP 720"),
        ("miriam_car_c0", 0.00912, "rolling resistance constant", "Trupia et al. 2017 Int J LCA (10.1007/s11367-016-1203-9)"),
        ("miriam_car_c_iri", 0.0000210, "x IRI x speed", "Trupia et al. 2017"),
        ("miriam_car_c_mpd", 0.00172, "x MPD", "Trupia et al. 2017"),
    ],
    columns=["key", "value", "unit", "source"],
)
use_phase["status"] = "confirmed"

readme = pd.DataFrame(
    {
        "sheet": ["condition", "motorway_residual_life", "network_length", "expenditure", "benchmarks",
                  "traffic_aadt", "treatments_m2", "asphalt_epd", "use_phase"],
        "content": [
            "Good/Average/Poor % by class (A, B, C) and year, NISRA SCANNER",
            "Motorway and trunk road % with residual life > 5 years (no G/A/P published for motorways)",
            "Route length km by class and year, NISRA",
            "Roads spend by category (outturn, NISRA) and opening SM capital budgets (DfI) (GBP m nominal)",
            "Funding requirement, backlog, opening budgets 2025/26 and 2026/27",
            "AADT by class from DfI permanent counters",
            "Treatment cost and carbon per m2",
            "Asphalt carbon per tonne by mix",
            "Roughness-to-fuel factors for use-phase carbon",
        ],
    }
)

OUT.parent.mkdir(parents=True, exist_ok=True)
sheets = [("README", readme), ("condition", condition), ("motorway_residual_life", motorway_rl),
          ("network_length", length), ("expenditure", spend), ("benchmarks", benchmarks), ("traffic_aadt", aadt),
          ("treatments_m2", treat), ("asphalt_epd", asphalt), ("use_phase", use_phase)]
with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
    for name, df in sheets:
        df.to_excel(xw, sheet_name=name[:31], index=False)
for name, df in sheets[1:]:
    df.to_csv(OUT.parent / f"{name}.csv", index=False)

# ------------------------------------------------------------- quick checks
bad = condition[(condition["sum_check"] - 100).abs() > 0.15]
print("Condition rows not summing to 100:", len(bad))
print(bad[["year", "road_class", "sum_check"]].to_string(index=False) if len(bad) else "")
print(condition.to_string(index=False))
print(length[["year", "motorway_km", "a_total_km", "b_km", "c_km", "abc_km"]].to_string(index=False))
print(spend[["year", "sm_capital", "sm_resource", "sm_total", "opening_sm_capital", "opening_pct_of_capital_outturn"]].to_string(index=False))
print("Mean SM total 2019/20-2024/25: %.2f" % spend["sm_total"].mean())
print(aadt.to_string(index=False))
print("Saved", OUT)
