"""Step 05: write outputs/civil3d_check_summary.md from c3d_results.csv and c3d_batch.csv."""
import numpy as np
import pandas as pd
import geometry as G

D = G.C3D
r = pd.read_csv(D / "c3d_results.csv")
b = pd.read_csv(D / "c3d_batch.csv")
d = r[["sample_id", "net_m3"]].merge(b, on="sample_id")
area = d["valid_length_m"] * d["width_m"]
d["ratio_same_quantity"] = d["net_m3"] / d["py_net_design_minus_raw_m3"]
d["c3d_mm"] = d["net_m3"] / area * 1000
d["py_mm"] = d["py_net_design_minus_raw_m3"] / area * 1000
tot = d["net_m3"].sum() / d["py_net_design_minus_raw_m3"].sum()
q = d["ratio_same_quantity"].quantile([0.25, 0.5, 0.75])
lines = [
    "# Civil 3D check of regulating volumes (19 overlay samples)", "",
    "Civil 3D 2026 built EG (1 m LiDAR DEM), DESIGN and TIN volume surfaces per sample via Dynamo "
    "(drawing `civil3d_files/regulating_check_v3.dwg`, 17 Nov 2026, after the edge-exclusion and fitted-crown fixes).",
    "Like-for-like comparison: Civil 3D net volume (design minus raw LiDAR over the carriageway) vs Python design minus raw "
    "LiDAR (`py_net_design_minus_raw_m3`). Python regulating (design minus fitted existing surface) is shown too.", "",
    f"- Total, same quantity: Civil 3D {d['net_m3'].sum():,.0f} m3 vs Python {d['py_net_design_minus_raw_m3'].sum():,.0f} m3 (ratio {tot:.3f}).",
    f"- Median per-sample ratio: {q[0.5]:.3f} (IQR {q[0.25]:.3f}-{q[0.75]:.3f}).",
    f"- Correlation per sample: r = {np.corrcoef(d['net_m3'], d['py_net_design_minus_raw_m3'])[0, 1]:.4f}. "
    f"Mean absolute difference {(d['c3d_mm'] - d['py_mm']).abs().mean():.1f} mm of average thickness.",
    f"- Against the Python regulating volume used for quantities: total ratio {d['net_m3'].sum() / d['py_regulating_m3'].sum():.3f}, "
    f"r = {np.corrcoef(d['net_m3'], d['py_regulating_m3'])[0, 1]:.4f}.", "",
    "Earlier runs are kept: `c3d_results_v1_before_edge_fix.csv` (ratio 0.948, r = 0.9998) and the edge-fix run "
    "(ratio 0.951, r = 0.9999, drawing `regulating_check_final.dwg`).", "",
    d[["sample_id", "class", "type_group", "net_m3", "py_net_design_minus_raw_m3", "py_regulating_m3",
       "ratio_same_quantity", "c3d_mm", "py_mm"]].round(2).to_markdown(index=False),
]
(G.OUT / "civil3d_check_summary.md").write_text("\n".join(lines), encoding="utf8")
print("\n".join(lines[:10]))
