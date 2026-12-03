"""
Copy the paper figures from each step into 00_Paper_Figures with their planned numbers.
Sources stay where they are (each step's script regenerates them); rerun this after any change.
Run: py -I collect_figures.py
"""
import shutil
from pathlib import Path

P = Path(__file__).resolve().parent.parent
FIGS = [
    ("Fig01_workflow.png", "00_Paper_Figures/fig_workflow.png"),
    ("Fig02_network_sections_map.png", "00_Paper_Figures/fig_map.png"),
    ("Fig03_markov_fit.png", "02_Markov_Model/outputs/fig_fit_full.png"),
    ("Fig04_budget_scenarios.png", "00_Paper_Figures/fig_scenarios_network.png"),
    ("Fig05_section_backtest.png", "04_Treatment_Allocation/outputs/fig_backtest.png"),
    ("Fig06_section_scenarios.png", "00_Paper_Figures/fig_scenarios_section.png"),
    ("Fig07_cross_section_regulating.png", "05_Civil3D_Sample_Roads/outputs/figures/fig_cross_section.png"),
    ("Fig08_3D_renders.png", "05_Civil3D_Sample_Roads/outputs/figures/fig_render_3d.png"),
    ("Fig09_geometry_ratio.png", "05_Civil3D_Sample_Roads/outputs/figures/fig_geometry_ratio.png"),
    ("Fig10_civil3d_vs_python.png", "05_Civil3D_Sample_Roads/outputs/figures/fig_civil3d_vs_python.png"),
    ("Fig11a_civil3d_S12_roundabout.jpg", "05_Civil3D_Sample_Roads/outputs/screenshots/c3d_S12_roundabout.jpg"),
    ("Fig11b_civil3d_S13_alignment.jpg", "05_Civil3D_Sample_Roads/outputs/screenshots/c3d_S13_full_alignment.jpg"),
    ("Fig11c_civil3d_S13_surfaces.jpg", "05_Civil3D_Sample_Roads/outputs/screenshots/c3d_S13_surfaces_close.jpg"),
    ("Fig12_ifc_structure.png", "06_IFC_BIM_Model/outputs/fig_ifc_structure.png"),
    ("Fig13_ifc_courses_render.png", "06_IFC_BIM_Model/outputs/fig_ifc_courses.png"),
    ("Fig14_ifc_in_bonsai.png", "06_IFC_BIM_Model/outputs/fig_ifc_bonsai.png"),
    ("Fig15_carbon.png", "07_Carbon_Calculation/outputs/fig_carbon.png"),
    ("Fig16_geometry_feedback.png", "08_Comparison_Results/outputs/fig_geometry_feedback.png"),
    ("FigS1_monte_carlo.png", "02_Markov_Model/outputs/fig_monte_carlo.png"),
    ("FigS2_centreline_robustness.png", "05_Civil3D_Sample_Roads/outputs/figures/fig_robustness.png"),
    ("FigS3_sample_check.png", "05_Civil3D_Sample_Roads/outputs/fig_sample_check.png"),
    ("FigS8_prediction_test.png", "02_Markov_Model/outputs/fig_prediction_test.png"),
]
out = P / "00_Paper_Figures" / "numbered"
out.mkdir(exist_ok=True)
for name, src in FIGS:
    s = P / src
    if s.exists():
        shutil.copy2(s, out / name)
        print("ok     ", name)
    else:
        print("MISSING", name, src)
