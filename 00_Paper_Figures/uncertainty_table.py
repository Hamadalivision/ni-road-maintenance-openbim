"""
Paper Table: every assumed or fitted parameter, its value, source and range, and the effect of the range
on the two headline results:
  (1) overlay geometry factor (geometry / simple tonnes, median of A and M overlays, mid width)
  (2) Poor km on A, B, C roads in 2039/40 at the historical budget (GBP115.8m/yr)
All numbers are read from the step outputs, so the table stays in sync with the models.
Run: uv run --with pandas --with tabulate python uncertainty_table.py
"""
from pathlib import Path
import re
import pandas as pd

P = Path(__file__).resolve().parents[1]
O5 = P / "05_Civil3D_Sample_Roads" / "outputs"
O4 = P / "04_Treatment_Allocation" / "outputs"
O2 = P / "02_Markov_Model" / "outputs"

g = pd.read_csv(O5 / "geometry_quantities.csv")
ov = g[(g["treatment"] == "structural_overlay_100mm") & (g["treatment_key"] == "resurf")]
mid = ov[ov["width_case"] == "mid"]
base = mid["ratio_tonnes"].median()
rb = pd.read_csv(O5 / "robustness_centreline.csv")
age = pd.read_csv(O5 / "lidar_age_check.csv").set_index("sample_id")["listed_works_after_lidar"]
mid = mid.assign(later_works=mid["sample_id"].map(age).fillna(0) > 0)
c3d = pd.read_csv(O5 / "civil3d_inputs" / "c3d_results.csv")
c3d_ratio = c3d["net_m3"].sum() / c3d["py_net_design_minus_raw_m3"].sum()


def rng(a, b):
    return f"{min(a, b):.2f}-{max(a, b):.2f}"


rows = [
    ("Carriageway width", "by section type (mid)", "DfI section type; CD 127 lane widths", "low / high width",
     rng(ov[ov.width_case == "lo"]["ratio_tonnes"].median(), ov[ov.width_case == "hi"]["ratio_tonnes"].median()), ""),
    ("Design cross-fall rule", "2.5%, correct outside 2-3%", "DMRB CD 109 cl. 4.1.1; MCHW 702NI +-6 mm",
     "full correction to 2.5%", rng(base, mid["ratio_tonnes_full"].median()), ""),
    ("Superelevation on curves", "CD 109 Eq. 4.2 allowance", "DMRB CD 109 cl. 4.2-4.4", "no allowance",
     rng(base, mid["ratio_tonnes_nocurve"].median()), ""),
    ("Centreline position", "OSM, crown fitted", "OpenStreetMap; LiDAR", "shift +-1.5 m (regulating mm, median)",
     "regulating " + " / ".join(f"{rb[rb.case == c]['regulating_mm'].median():.0f}" for c in ["shift -1.5 m", "base", "shift +1.5 m"])
     + " mm; factor ~" + rng(1 + rb[rb.case == "shift -1.5 m"]["regulating_mm"].median() / 100,
                             1 + rb[rb.case == "shift +1.5 m"]["regulating_mm"].median() / 100), ""),
    ("LiDAR age (2009-2017)", "surface as surveyed", "DfI council reports 2019/20-2025/26",
     "samples with later listed works vs none",
     f"{mid[mid.later_works]['ratio_tonnes'].median():.2f} vs {mid[~mid.later_works]['ratio_tonnes'].median():.2f}", ""),
    ("Civil 3D vs Python volumes", "Python", "Civil 3D 2026 TIN volume surfaces", "19 samples", f"total ratio {c3d_ratio:.3f}", ""),
]

# section model (step 04)
alloc = (O4 / "allocation_summary.md").read_text(encoding="utf8")
m = re.search(r"ranges (\d+)-(\d+) km", alloc)
cs = pd.read_csv(O4 / "preventive_share_sensitivity.csv")
ts = pd.read_csv(O4 / "treatment_summary.csv")
s2 = ts[(ts.scenario == "S2 Historical 115.8")]["poor_km_classified_mean"].iloc[-1]
cs_txt = re.search(r"Classified budget share 0\.30 / 0\.38 / 0\.45 \(S2\):\s*\n\s*\n(.*?)\n\n", alloc, re.S)
cs_vals = re.findall(r"\|\s*0\.\d+\s*\|\s*([\d.]+)\s*\|", cs_txt.group(1)) if cs_txt else []
rows += [
    ("Classified share of SM capital", "0.38", "DfI council reports 2022/23-2023/24", "0.30-0.45", "",
     f"{float(cs_vals[0]):.0f} / {s2:.0f} / {float(cs_vals[-1]):.0f}" if len(cs_vals) >= 2 else ""),
    ("Targeting efficiency, deterioration multiplier", "0.70, 1.00 (fitted)", "best history fit 2019/20-2024/25",
     "sets within 0.15 pp of best fit", "", f"at GBP143m: {m.group(1)}-{m.group(2)} km" if m else ""),
    ("Preventive share", "0.10 (fitted)", "best history fit", "0.0 / 0.3", "",
     f"{cs[cs.preventive_share == 0.0]['poor_km_2039_40_mean'].iloc[0]:.0f} / {s2:.0f} / "
     f"{cs[cs.preventive_share == 0.3]['poor_km_2039_40_mean'].iloc[0]:.0f}"),
]
dec = pd.read_csv(O2 / "uncertainty_decomposition.csv").set_index("source")
rows += [
    ("Markov parameters (posterior)", "1,000 draws", "Bayesian calibration on NISRA 2019/20-2024/25", "P10-P90", "",
     f"spread {dec.loc['parameter uncertainty only (budget fixed)', 'p90_minus_p10']:.0f} km (Markov)"),
    ("Budget path (bootstrap of observed years)", "GBP115.8m mean", "NISRA outturn; DfI opening budgets", "P10-P90", "",
     f"spread {dec.loc['budget uncertainty only (parameters fixed)', 'p90_minus_p10']:.0f} km (Markov)"),
]
tm = pd.read_csv(P / "01_Data_Collection" / "outputs" / "treatments_m2.csv").set_index("treatment")
rows += [(f"Unit cost: {t.replace('_', ' ')}", f"GBP{tm.loc[t, 'cost_gbp_m2']:.0f}/m2", tm.loc[t, "source"][:60],
          f"GBP{tm.loc[t, 'cost_lo']:.1f}-{tm.loc[t, 'cost_hi']:.0f}/m2", "", "cost only")
         for t in ["surface_dressing", "resurfacing_40mm", "structural_overlay_100mm"]]

T = pd.DataFrame(rows, columns=["parameter", "base value", "source", "range tested",
                                f"overlay geometry factor (base {base:.2f})", f"Poor km 2039/40 at GBP115.8m (base {s2:.0f})"])
T.to_csv(Path(__file__).parent / "table_uncertainty.csv", index=False)
(Path(__file__).parent / "table_uncertainty.md").write_text(
    "# Uncertainty and assumptions\n\n" + T.to_markdown(index=False), encoding="utf8")
print(T.to_markdown(index=False))
