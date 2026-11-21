"""
Step 08: one table of the paper's key results, read from the step outputs (so it stays in sync),
and copies of the numbered figures and tables into 09_Paper_Writing/figures and /tables.
Run: uv run --with pandas --with tabulate python key_results.py
"""
from pathlib import Path
import shutil
import re
import pandas as pd

P = Path(__file__).resolve().parents[2]
O8 = P / "08_Comparison_Results" / "outputs"
W = P / "09_Paper_Writing"

geo = pd.read_csv(P / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_quantities.csv")
ov = geo[(geo["width_case"] == "mid") & (geo["treatment"] == "structural_overlay_100mm") & (geo["treatment_key"] == "resurf")]
c3d = pd.read_csv(P / "05_Civil3D_Sample_Roads" / "outputs" / "civil3d_inputs" / "c3d_results.csv")
mk = (P / "02_Markov_Model" / "outputs" / "validation_summary.md").read_text(encoding="utf8")
al = (P / "04_Treatment_Allocation" / "outputs" / "allocation_summary.md").read_text(encoding="utf8")
ifc = (P / "06_IFC_BIM_Model" / "outputs" / "validation.md").read_text(encoding="utf8")
cb = pd.read_csv(P / "07_Carbon_Calculation" / "outputs" / "carbon_by_scenario.csv").set_index("scenario")
up = pd.read_csv(P / "07_Carbon_Calculation" / "outputs" / "use_phase_bound.csv").set_index("scenario")
fr = pd.read_csv(O8 / "final_results_summary.csv").set_index("scenario")
ts = pd.read_csv(P / "04_Treatment_Allocation" / "outputs" / "treatment_summary.csv")
end = ts.groupby("scenario").last()["poor_km_classified_mean"]

g = lambda pat, txt: re.search(pat, txt).group(1)
rows = [
    ("Network model", "Markov back-test MAD 2023/24-2024/25 (pp)", f"{g(r'this step\) \| ([\d.]+)', mk)} (no change {g(r'held constant\) \| ([\d.]+)', mk)})", "02 validation_summary.md"),
    ("Section model", "Back-test national Poor MAD (pp)", g(r"National Poor MAD \(A, B, C\): ([\d.]+)", al), "04 allocation_summary.md"),
    ("Section model", "Poor km 2039/40 (register carriageway km): GBP190m / 143m / 115.8m / 87.3m",
     " / ".join(f"{end[s]:.0f}" for s in ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S3 Constrained 87.3"]) + " (start 458)", "04 treatment_summary.csv"),
    ("Geometry", "Overlay tonnes, geometry / simple (70 samples)",
     f"{ov['ratio_tonnes'].median():.2f} (IQR {ov['ratio_tonnes'].quantile(.25):.2f}-{ov['ratio_tonnes'].quantile(.75):.2f}); upper rule {ov['ratio_tonnes_full'].median():.2f}", "05 geometry_quantities.csv"),
    ("Geometry", "By road type: dual / single / roundabout-slip / motorway",
     " / ".join(f"{ov[ov.type_group == t]['ratio_tonnes'].median():.2f}" for t in ["dual", "single", "roundabout_slip", "motorway"]), "05"),
    ("Geometry", "Civil 3D vs Python volume (19 samples)",
     f"ratio {c3d['net_m3'].sum() / c3d['py_net_design_minus_raw_m3'].sum():.3f}, r = {c3d[['net_m3', 'py_net_design_minus_raw_m3']].corr().iloc[0, 1]:.4f}", "05 civil3d_check_summary.md"),
    ("IFC 4.3", "Objects / schema issues / IDS",
     f"6,828 sections, {len(pd.read_csv(P / '04_Treatment_Allocation' / 'outputs' / 'treatment_plan.csv', usecols=[0])):,} tasks, "
     f"85 alignments, 210 courses / {sum(int(x) for x in re.findall(r'\| NI_\w+\.ifc \| IFC4X3_ADD2 \| \d+ \| (\d+) \|', ifc))} / "
     f"{'all' if not re.search(r'\| [1-9]\d* \|$', ifc.split('## 2.')[1].split('## 3.')[0], re.M) else 'NOT all'} IDS specifications pass",
     "06 validation.md"),
    ("Carbon", "Embodied A1-A3, S2, 15 yr (ktCO2e): simple / geometry",
     f"{cb.loc['S2 Historical 115.8', 'tco2e_simple_mid'] / 1000:.1f} / {cb.loc['S2 Historical 115.8', 'tco2e_geometry_mid'] / 1000:.1f} (+{cb.loc['S2 Historical 115.8', 'geometry_uplift_pct']:.1f}%)", "07 carbon_by_scenario.csv"),
    ("Carbon", "Use-phase bound, S2 vs S1b, 15 yr (ktCO2e)",
     f"{up.loc['S2 Historical 115.8', 'mid'] / 1000:.0f} ({up.loc['S2 Historical 115.8', 'low'] / 1000:.0f}-{up.loc['S2 Historical 115.8', 'high'] / 1000:.0f}) vs extra embodied of S1b "
     f"{(cb.loc['S1b Stable 190', 'tco2e_geometry_mid'] - cb.loc['S2 Historical 115.8', 'tco2e_geometry_mid']) / 1000:.0f}", "07 use_phase_bound.csv"),
    ("Feedback", "Simple plan under-costed by: central (median factor, K=1); range (median K=0.6 to mean K=1)",
     f"{fr['costing_gap_pct_K10'].min():.1f}-{fr['costing_gap_pct_K10'].max():.1f}% ({fr['costing_gap_pct_K06'].min():.1f}-{fr['costing_gap_pct_mean_K10'].max():.1f}%)", "08 final_results_summary.csv"),
    ("Feedback", "Fixed budget, real quantities: overlay area per year",
     f"{fr['overlay_area_change_pct_K1'].min():.0f}% to {fr['overlay_area_change_pct_K1'].max():.0f}%", "08"),
    ("Feedback", "Extra Poor km 2039/40, central (range): S1b / S1 / S2 / S3",
     " / ".join(f"+{fr.loc[s, 'poor_km_change_K1']:.0f} ({fr.loc[s, 'poor_km_change_K06']:.0f}-{fr.loc[s, 'poor_km_change_mean_K1']:.0f})"
                for s in ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S3 Constrained 87.3"]), "08 geometry_effect_range.csv"),
]
rb = pd.read_csv(O8 / "robustness_summary.csv")
rb2 = rb[rb.scenario == "S2 Historical 115.8"]
rows.append(("Feedback", "Robustness, 8 settings (calibration, budget share, overlay cost): extra Poor km at GBP115.8m; costing gap",
             f"{rb2.extra_poor_km.min():.0f} to {rb2.extra_poor_km.max():.0f} km; {rb2.costing_gap_pct.min():.1f}-{rb2.costing_gap_pct.max():.1f}%", "08 robustness_summary.csv"))
T = pd.DataFrame(rows, columns=["Area", "Result", "Value", "Source"])
T.to_csv(O8 / "table_key_results.csv", index=False)
(O8 / "table_key_results.md").write_text("# Key results\n\n" + T.to_markdown(index=False), encoding="utf8")
print(T.to_markdown(index=False))

# copy figures and tables for writing
(W / "figures").mkdir(parents=True, exist_ok=True)
(W / "tables").mkdir(parents=True, exist_ok=True)
for f in (P / "00_Paper_Figures" / "numbered").glob("*"):
    shutil.copy2(f, W / "figures" / f.name)
for src in [O8 / "table_key_results.md", O8 / "final_results_summary.md", O8 / "geometry_effect_range.csv", O8 / "robustness_summary.md", P / "00_Paper_Figures" / "table_uncertainty.md",
            P / "07_Carbon_Calculation" / "outputs" / "carbon_by_scenario.md", P / "07_Carbon_Calculation" / "outputs" / "carbon_factors_used.csv",
            P / "06_IFC_BIM_Model" / "outputs" / "validation.md", P / "01_Data_Collection" / "outputs" / "data_sources.md",
            P / "05_Civil3D_Sample_Roads" / "outputs" / "geometry_summary.md", O8 / "geometry_vs_simple.csv"]:
    shutil.copy2(src, W / "tables" / src.name)
print("copied", len(list((W / "figures").glob("*"))), "figures and", len(list((W / "tables").glob("*"))), "tables")
