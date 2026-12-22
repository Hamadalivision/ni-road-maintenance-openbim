"""
NI Road Budget Explorer (version 1): a decision-support front end to the pipeline in this repository.

Tabs
  1 Budget explorer   live network model (Step 02 funding-dependent Markov chain, posterior draws): Poor km to
                      2039/40 for any yearly budget, with simple or LiDAR-based quantities
  2 Section plans     pre-computed section-level plans (Step 04 and Step 08 geometry runs): map, list, downloads
                      (CSV and IFC 4.3)
  3 LiDAR geometry    the geometry factor from 70 LiDAR samples and its effect on cost, condition and carbon
  4 About             method, data, limitations

Run from the repository root:
  uv run --with streamlit --with pandas --with numpy --with altair --with pydeck --with pyproj --with ifcopenshell \
      streamlit run 10_Decision_Tool/app.py
Research prototype: not an official DfI tool.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import altair as alt
import pydeck as pdk
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
D01 = ROOT / "01_Data_Collection" / "outputs"
D02 = ROOT / "02_Markov_Model" / "outputs"
D03 = ROOT / "03_Section_Disaggregation" / "outputs"
D04 = ROOT / "04_Treatment_Allocation" / "outputs"
D05 = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
D07 = ROOT / "07_Carbon_Calculation" / "outputs"
D08 = ROOT / "08_Comparison_Results" / "outputs"

CLASSES = ["A", "B", "C"]
SM_REF = 143.0                       # reference spend of the funding ratio (NIAO 2019 requirement)
H = 15
YEARS = [f"{2025 + i}/{(26 + i) % 100:02d}" for i in range(H)]
N_DRAWS = 1000                       # same draws and seed as 02 scenarios.py
TREAT_LABEL = {"surface_dressing": "Surface dressing", "resurfacing_40mm": "Resurfacing 40 mm",
               "structural_overlay_100mm": "Structural overlay 100 mm"}
TREAT_COLOR = {"surface_dressing": [46, 139, 87], "resurfacing_40mm": [230, 145, 30],
               "structural_overlay_100mm": [200, 40, 40]}
CASES, CASE_COLORS = ["Simple quantities", "Real geometry"], ["#4c9be8", "#e8604c"]
SIMPLE, PRACTICE, NO_PLANING = "Simple (length × width × depth)", "Recorded planing practice", "No planing (upper case)"
PLAN_DIRS = {SIMPLE: D04, PRACTICE: D08 / "practice" / "practice_k1", NO_PLANING: D08 / "geometry_k1"}

st.set_page_config(page_title="NI Road Budget Explorer", page_icon="🛣️", layout="wide")


# ------------------------------------------------------------------ data
@st.cache_data
def network_inputs():
    cond = pd.read_csv(D01 / "condition.csv")
    spend = pd.read_csv(D01 / "expenditure.csv")
    last = pd.read_csv(D01 / "network_length.csv").iloc[-1]
    km = np.array([last["a_total_km"], last["b_km"], last["c_km"]], float)
    x0 = np.array([cond.query("road_class == @c and year == '2024/25'")[["good_pct", "average_pct", "poor_pct"]]
                   .values[0] / 100 for c in CLASSES])
    x0 = x0 / x0.sum(axis=1, keepdims=True)
    post = pd.read_csv(D02 / "posterior_draws_full.csv")
    rng = np.random.default_rng(20261117)
    theta = np.zeros((N_DRAWS, 3, 4))
    for k, c in enumerate(CLASSES):
        p = post[post["road_class"] == c][["d1", "d2", "a", "b"]].values
        theta[:, k, :] = p[rng.integers(0, len(p), N_DRAWS)]
    return km, x0, theta, float(spend["sm_total"].iloc[-1]), cond


def project(budget_m, km, x0, theta, sm_last):
    """Poor km per draw, year and class for a constant yearly budget (proportional allocation, lag-1 spend).
    Returns array (draws, H, 3) of Poor km and (draws, H, 3, 3) shares."""
    n = theta.shape[0]
    driver = np.r_[sm_last, np.full(H - 1, budget_m)]
    x = np.broadcast_to(x0, (n, 3, 3)).copy()
    out = np.zeros((n, H, 3, 3))
    d1, d2, a, b = (theta[..., i] for i in range(4))
    for t in range(H):
        f = driver[t] / SM_REF
        rA = np.clip(a * f, 0, np.maximum(1 - d2, 0))
        rP = np.clip(b * f, 0, 1)
        G, Av, P = x[..., 0], x[..., 1], x[..., 2]
        x = np.stack([G * (1 - d1) + Av * rA + P * rP, G * d1 + Av * (1 - d2 - rA), Av * d2 + P * (1 - rP)], axis=-1)
        out[:, t] = x
    return out[..., 2] * km, out


@st.cache_data
def hold_budget(gap_pct):
    """Smallest constant budget (GBPm) whose mean Poor km in 2039/40 is not above today's."""
    km, x0, theta, sm_last, _ = network_inputs()
    goal = (x0[:, 2] * km).sum()
    lo, hi = 20.0, 400.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        pk, _ = project(mid / (1 + gap_pct / 100), km, x0, theta, sm_last)
        if pk[:, -1].sum(axis=1).mean() > goal:
            lo = mid
        else:
            hi = mid
    return hi


@st.cache_data
def sections():
    s = pd.read_csv(D03 / "sections_with_condition.csv", low_memory=False)
    t = s["SECTION_TYPE_NAME"].astype(str).str.upper()
    s["type_group"] = np.select([t.str.startswith("MOTORWAY"), t.str.startswith("DUAL"),
                                 t.str.startswith(("ROUNDABOUT", "SLIP"))], ["motorway", "dual", "roundabout_slip"],
                                default="single")
    return s.set_index("SECTION_CODE")


@st.cache_data
def geometry_factors():
    g = pd.read_csv(D05 / "geometry_quantities.csv")
    g = g[(g["width_case"] == "mid") & (g["treatment"] == "structural_overlay_100mm") & (g["treatment_key"] == "resurf")]
    return g, g.groupby("type_group")["ratio_tonnes"].median().to_dict()


@st.cache_data
def case_factors(kind):
    """Overlay factor by road type for a quantity case: medians without planing, or weighted by DfI's recorded practice."""
    if kind == PRACTICE:
        return pd.read_csv(D05 / "practice_factors.csv").set_index("type_group")["f_practice"].to_dict()
    return geometry_factors()[1]


@st.cache_data
def plan(kind):
    from pyproj import Transformer
    p = pd.read_csv(PLAN_DIRS[kind] / "treatment_plan.csv")
    if "easting" not in p:                               # robustness runs store no section attributes: look them up
        att = sections()
        full = pd.read_csv(D04 / "treatment_plan.csv", nrows=1).columns
        p = p.join(att[[c for c in full if c in att.columns and c not in p.columns]], on="SECTION_CODE")
    ok = p["easting"].notna()
    lon, lat = Transformer.from_crs(29902, 4326, always_xy=True).transform(p.loc[ok, "easting"].values,
                                                                          p.loc[ok, "northing"].values)
    p.loc[ok, "lon"], p.loc[ok, "lat"] = lon, lat
    return p


@st.cache_data
def summary(kind):
    return pd.read_csv(PLAN_DIRS[kind] / "treatment_summary.csv")


def band_chart(df, x, y, lo, hi, color, title, y_title):
    base = alt.Chart(df).encode(x=alt.X(f"{x}:N", title=None, axis=alt.Axis(labelAngle=-45)))
    band = base.mark_area(opacity=0.15).encode(y=alt.Y(f"{lo}:Q", title=y_title), y2=f"{hi}:Q",
                                                color=alt.Color(f"{color}:N", legend=alt.Legend(orient="top", title=None),
                                                               scale=alt.Scale(domain=CASES, range=CASE_COLORS)))
    line = base.mark_line(point=True).encode(y=f"{y}:Q", color=alt.Color(f"{color}:N", scale=alt.Scale(domain=CASES, range=CASE_COLORS)),
                                              tooltip=[x, color, alt.Tooltip(f"{y}:Q", format=",.0f"),
                                                       alt.Tooltip(f"{lo}:Q", format=",.0f"),
                                                       alt.Tooltip(f"{hi}:Q", format=",.0f")])
    return (band + line).properties(title=title, height=340)


# ------------------------------------------------------------------ page
st.title("🛣️ NI Road Budget Explorer")
st.caption("Road maintenance budgets, section plans, LiDAR quantities and IFC 4.3 for the classified road network "
           "of Northern Ireland. Research prototype built on open data; not an official DfI tool.")

tab1, tab2, tab3, tab4 = st.tabs(["📈 Budget explorer", "🗺️ Section plans", "📐 LiDAR geometry", "ℹ️ About"])

# ---------------------------------------------------------------- tab 1
with tab1:
    km, x0, theta, sm_last, cond = network_inputs()
    c1, c2 = st.columns([1, 2.2])
    with c1:
        st.subheader("Budget")
        budget = st.slider("Structural maintenance budget, £m per year (2025/26 onwards)", 40.0, 250.0, 115.8, 0.1,
                           help="Reference points: £87.3m constrained, £115.8m historical mean 2019/20–2024/25, "
                                "£143m NIAO requirement, £190m DfI strategy (2026).")
        real = st.toggle("Use real road geometry (LiDAR quantities)", value=True,
                         help="Overlays on real roads need more asphalt than length × width × depth, so the same "
                              "money buys less treatment. How much more depends on how often the old surface is planed.")
        gap = st.slider("Costing gap of simple quantities (%)", 0.0, 10.0, 1.2, 0.1, disabled=not real,
                        help="Share by which plans priced with simple quantities are under-costed. "
                             "Values from this study: 0.8–1.2% by scenario at DfI's recorded planing practice, "
                             "3.8–5.4% if nothing is planed.")
        st.markdown(f"**Classified A, B, C roads:** {km.sum():,.0f} km (A {km[0]:,.0f}, B {km[1]:,.0f}, C {km[2]:,.0f})")
        need = hold_budget(gap if real else 0.0)
        st.info(f"Budget needed to keep Poor road at today's level by 2039/40: **about £{need:,.0f}m per year**"
                f" ({'real' if real else 'simple'} quantities, mean of the model).")

    pk_s, sh_s = project(budget, km, x0, theta, sm_last)
    pk_r, sh_r = project(budget / (1 + gap / 100), km, x0, theta, sm_last) if real else (pk_s, sh_s)
    start = (x0[:, 2] * km).sum()
    tot_s, tot_r = pk_s.sum(axis=2), pk_r.sum(axis=2)

    with c2:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Poor road today (2024/25)", f"{start:,.0f} km", f"{100 * start / km.sum():.1f}% of A, B, C",
                  delta_color="off")
        end = tot_r[:, -1]
        m2.metric("Poor road in 2039/40", f"{end.mean():,.0f} km", f"{end.mean() - start:+,.0f} km vs today",
                  delta_color="inverse")
        m3.metric("90% range in 2039/40", f"{np.percentile(end, 5):,.0f}–{np.percentile(end, 95):,.0f} km")
        m4.metric("Extra Poor km from real geometry", f"{(tot_r[:, -1] - tot_s[:, -1]).mean():+,.0f} km" if real else "off")

        rows = []
        for lab, tot in ([("Simple quantities", tot_s), ("Real geometry", tot_r)] if real else [("Simple quantities", tot_s)]):
            rows.append(pd.DataFrame({"year": ["2024/25"], "case": lab, "mean": start, "p05": start, "p95": start}))
            rows.append(pd.DataFrame({"year": YEARS, "case": lab, "mean": tot.mean(axis=0),
                                      "p05": np.percentile(tot, 5, axis=0), "p95": np.percentile(tot, 95, axis=0)}))
        df = pd.concat(rows)
        st.altair_chart(band_chart(df, "year", "mean", "p05", "p95", "case",
                                   f"Poor A, B, C road (route km) at £{budget:,.1f}m per year", "Poor km"),
                        use_container_width=True)

    st.markdown("**By road class in 2039/40** (" + ("real geometry" if real else "simple quantities") + ")")
    sh = sh_r[:, -1]
    tab = pd.DataFrame({"Class": CLASSES, "Length km": km.round(0),
                        "Good % (today)": (x0[:, 0] * 100).round(1), "Poor % (today)": (x0[:, 2] * 100).round(1),
                        "Good % 2039/40": (sh[..., 0].mean(axis=0) * 100).round(1),
                        "Poor % 2039/40": (sh[..., 2].mean(axis=0) * 100).round(1),
                        "Poor km 2039/40": pk_r[:, -1].mean(axis=0).round(0)})
    st.dataframe(tab, hide_index=True, use_container_width=True)
    st.caption("Network model: funding-dependent Markov chain per class, calibrated on NISRA/DfI 2019/20–2024/25 "
               f"({N_DRAWS} posterior draws; band = 5–95%). Budget split across classes in proportion to length; "
               "2025/26 condition is driven by the actual 2024/25 spend. Real geometry is applied as a budget that "
               "buys less treatment by the costing gap. Section-level results with real quantities are in the "
               "Section plans tab.")

# ---------------------------------------------------------------- tab 2
with tab2:
    sec = sections()
    c1, c2, c3 = st.columns([1.4, 1.4, 1])
    kind = c1.radio("Quantities", list(PLAN_DIRS), horizontal=True, index=1)
    geo_plan = plan(kind)
    fac = case_factors(kind)
    geo_kind = kind if kind != SIMPLE else PRACTICE      # case compared with simple quantities
    scen = c2.selectbox("Budget scenario", sorted(geo_plan["scenario"].unique()), index=2)
    year = c3.selectbox("Year", ["All years"] + YEARS, index=1)

    s_simple = summary(SIMPLE).query("scenario == @scen").assign(case="Simple quantities")
    s_geo = summary(geo_kind).query("scenario == @scen").assign(case="Real geometry")
    both = pd.concat([s_simple, s_geo])
    k1, k2, k3, k4 = st.columns(4)
    end_s = s_simple.iloc[-1]["poor_km_classified_mean"]
    end_g = s_geo.iloc[-1]["poor_km_classified_mean"]
    k1.metric("Poor km 2039/40, simple", f"{end_s:,.0f}")
    k2.metric(f"Poor km 2039/40, {geo_kind[0].lower() + geo_kind[1:]}", f"{end_g:,.0f}", f"{end_g - end_s:+,.0f} km", delta_color="inverse")
    k3.metric("Treatment spend per year", f"£{s_geo['cost_mean'].mean() / 1e6:,.1f}m")
    k4.metric("Length treated per year", f"{s_geo['km_treated_mean'].mean():,.0f} km")
    st.altair_chart(band_chart(both, "year", "poor_km_classified_mean", "poor_km_p05", "poor_km_p95", "case",
                               f"{scen}: Poor A, B, C road (carriageway km), section model, 50 realisations", "Poor km"),
                    use_container_width=True)

    st.subheader("Where and what")
    p = geo_plan[geo_plan["scenario"] == scen]
    if year != "All years":
        p = p[p["year"] == year]
    f1, f2, f3 = st.columns(3)
    councils = f1.multiselect("Council", sorted(p["lgd"].dropna().unique()))
    classes = f2.multiselect("Road class", ["A", "B", "C"])
    treats = f3.multiselect("Treatment", list(TREAT_LABEL), format_func=TREAT_LABEL.get)
    if councils:
        p = p[p["lgd"].isin(councils)]
    if classes:
        p = p[p["road_class"].isin(classes)]
    if treats:
        p = p[p["treatment"].isin(treats)]

    from ifc_export import task_carbon
    geo_run = kind != SIMPLE
    tg = sec["type_group"].reindex(p["SECTION_CODE"]).values
    fct = np.where(p["treatment"].values == "structural_overlay_100mm", pd.Series(tg).map(fac).fillna(1.0).values, 1.0)
    t_simple = p["asphalt_tonnes"].values / (fct if geo_run else 1.0)
    co2 = sum(task_carbon(tr, a, ts, fc)[1 if geo_run else 0]
              for tr, a, ts, fc in zip(p["treatment"], p["area_m2"], t_simple, fct)) / 1e6
    s1, s2, s3, s4, s5 = st.columns(5)
    s1.metric("Treatments", f"{len(p):,}")
    s2.metric("Length", f"{p['length_km'].sum():,.0f} km")
    s3.metric("Cost", f"£{p['cost_gbp'].sum() / 1e6:,.1f}m")
    s4.metric("Asphalt", f"{p['asphalt_tonnes'].sum() / 1e3:,.1f} kt")
    s5.metric("Carbon A1–A3", f"{co2:,.1f} ktCO₂e")

    mp = p.dropna(subset=["lat"]).copy()
    mp["color"] = mp["treatment"].map(TREAT_COLOR)
    mp["label"] = mp["treatment"].map(TREAT_LABEL)
    mp["cost_k"] = (mp["cost_gbp"] / 1e3).round(0)
    st.pydeck_chart(pdk.Deck(
        layers=[pdk.Layer("ScatterplotLayer", mp[["lon", "lat", "color", "label", "SECTION_NAME", "year", "cost_k",
                                                  "road_class"]],
                          get_position="[lon, lat]", get_fill_color="color", get_radius=350, radius_min_pixels=2,
                          opacity=0.75, pickable=True)],
        initial_view_state=pdk.ViewState(latitude=54.62, longitude=-6.75, zoom=7.4),
        tooltip={"text": "{SECTION_NAME}\n{label}, {year}\nClass {road_class}, £{cost_k}k"}), use_container_width=True)
    st.caption("🟢 surface dressing  🟠 resurfacing 40 mm  🔴 structural overlay 100 mm. One representative realisation "
               "of the section model; each dot is a DfI section centre.")

    show = p[["year", "SECTION_CODE", "SECTION_NAME", "road_class", "lgd", "state_before", "treatment", "length_km",
              "area_m2", "asphalt_tonnes", "cost_gbp"]].sort_values("cost_gbp", ascending=False)
    st.dataframe(show.rename(columns={"lgd": "council", "asphalt_tonnes": "asphalt_t"}).round(
        {"length_km": 2, "area_m2": 0, "asphalt_t": 0, "cost_gbp": 0}), hide_index=True, use_container_width=True,
        height=320)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download plan (CSV)", show.to_csv(index=False).encode(),
                       file_name=f"plan_{scen.split()[0]}_{year.replace('/', '-')}.csv", mime="text/csv")
    MAX_IFC = 3000
    if len(p) > MAX_IFC:
        d2.warning(f"IFC export is limited to {MAX_IFC:,} treatments: filter by year, council or class.")
    elif len(p) and d2.button("Build IFC 4.3 file"):
        from ifc_export import build_ifc
        with st.spinner("Building IFC 4.3 …"):
            data = build_ifc(p, sec, fac, f"{scen}, {year}", geometry_plan=geo_run)
        d2.download_button("⬇️ Download IFC 4.3", data, file_name=f"plan_{scen.split()[0]}_{year.replace('/', '-')}.ifc",
                           mime="application/x-step")

# ---------------------------------------------------------------- tab 3
with tab3:
    g, fac = geometry_factors()
    st.subheader("How much more asphalt do real roads need?")
    st.markdown("A 100 mm overlay was computed on LiDAR cross-sections of **70 sample roads** (camber, superelevation "
                "and unevenness, with the design standards) and compared with **length × width × depth**. The chart shows "
                "overlays laid without planing; at DfI's recorded practice, where 70% of the A-road resurfacing area is "
                "planed to full depth, the average excess is much smaller.")
    c1, c2 = st.columns([1.4, 1])
    with c1:
        pts = g.rename(columns={"type_group": "road type", "ratio_tonnes": "geometry / simple"})
        ch = alt.Chart(pts).mark_boxplot(extent="min-max", size=40).encode(
            x=alt.X("road type:N", title=None), y=alt.Y("geometry / simple:Q", scale=alt.Scale(zero=False)))
        rule = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(strokeDash=[4, 4]).encode(y="y:Q")
        st.altair_chart((ch + rule).properties(height=320, title="Overlay tonnes, geometry ÷ simple"),
                        use_container_width=True)
    with c2:
        st.dataframe(pd.DataFrame({"Road type": list(fac), "Factor, no planing": [round(v, 3) for v in fac.values()],
                                   "Factor, recorded practice": [round(case_factors(PRACTICE)[k], 3) for k in fac],
                                   "Samples": [int((g["type_group"] == k).sum()) for k in fac]}),
                     hide_index=True, use_container_width=True)
        st.metric("All samples, median", f"{g['ratio_tonnes'].median():.2f}", "Civil 3D check: r = 0.9999",
                  delta_color="off")
    st.subheader("Effect on budget plans without planing (section model, upper case)")
    er = pd.read_csv(D08 / "geometry_effect_range.csv").rename(columns={
        "Unnamed: 0": "Scenario", "costing_gap_pct": "Costing gap %", "extra_poor_km_2039_40": "Extra Poor km 2039/40",
        "extra_poor_pct": "Extra Poor %", "overlay_area_change_pct": "Overlay area per year %"})
    er = er.rename(columns={er.columns[0]: "Scenario"})
    st.dataframe(er, hide_index=True, use_container_width=True)
    st.subheader("Embodied carbon without planing (A1–A3, 15 years, upper case)")
    cb = pd.read_csv(D07 / "carbon_by_scenario.csv")
    cb = pd.DataFrame({"Scenario": cb["scenario"], "Treatments": cb["treatments"],
                       "ktCO2e, simple": (cb["tco2e_simple_mid"] / 1e3).round(1),
                       "ktCO2e, geometry": (cb["tco2e_geometry_mid"] / 1e3).round(1),
                       "Uplift %": cb["geometry_uplift_pct"]})
    st.dataframe(cb, hide_index=True, use_container_width=True)

# ---------------------------------------------------------------- tab 4
with tab4:
    st.markdown("""
### What this tool does
- **Budget explorer** runs the network condition model live for any yearly budget, with uncertainty.
- **Section plans** shows which road sections get which treatment and when, under six budget scenarios, with simple
  quantities, at DfI's recorded planing practice or without planing, and exports the selection as CSV or as an **IFC 4.3** file (IfcRoad, IfcRoadPart,
  IfcPavement, IfcWorkSchedule and IfcTask with quantities and cost).
- **LiDAR geometry** shows how much real road geometry adds to overlay quantities, cost and carbon.

### Data
NISRA road condition and length statistics, DfI expenditure and section inventory, Open Data NI LiDAR and
OpenStreetMap, all open data (Open Government Licence v3; OSM under ODbL), and planing shares worked out from
records that DfI released on request (DFI-2026-0877). The full method is in the step folders of
this repository.

### Limitations
- Research prototype; it has not been checked against DfI's internal data or rates.
- Section condition is estimated from council-by-class statistics and defect records, not measured per section.
- Unit costs and carbon factors come from published sources and carry ranges.
- Motorways and unclassified roads are outside the condition model.
""")
