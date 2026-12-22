#!/usr/bin/env bash
# Reproduce the whole Python pipeline (Steps 01-08) from the raw inputs, in order.
# Not rerun here: council report download/parse (network), centrelines/terrain (LiDAR download),
# Civil 3D / Dynamo checks and Blender/Bonsai screenshots (desktop apps).
# Run from Paper_Pipeline:  bash run_all.sh 2>&1 | tee run_all.log
set -euo pipefail
export PYTHONIOENCODING=utf8 MPLBACKEND=Agg
P="$(cd "$(dirname "$0")" && pwd)"
D="--with pandas --with numpy --with scipy --with matplotlib --with tabulate --with openpyxl"
GEO="--with pandas --with geopandas --with pyogrio --with shapely --with rasterio --with scipy --with numpy --with matplotlib --with tabulate"
step() { echo; echo "=================== $1"; }

step "01 data";        cd "$P/01_Data_Collection/scripts"
uv run -q $D  python build_clean_data.py
uv run -q $D  python verify_official.py
step "02 markov";      cd "$P/02_Markov_Model/scripts"
uv run -q $D  python calibrate.py
uv run -q $D  python scenarios.py
# pre-registered 2025/26 prediction: locked on 2026-11-21 (predict_2025_26.py refuses to overwrite it); test after release
uv run -q $D  python test_prediction_2025_26.py
step "03 sections";    cd "$P/03_Section_Disaggregation/scripts"
uv run -q $D --with geopandas --with pyogrio python disaggregate.py
step "04 allocation";  cd "$P/04_Treatment_Allocation/scripts"
uv run -q $D  python allocate.py
step "05 geometry";    cd "$P/05_Civil3D_Sample_Roads/scripts"
uv run -q $GEO python geometry.py
uv run -q $GEO python robustness.py
uv run -q $GEO python milling_noise_sensitivity.py
uv run -q $GEO python geometry_checks.py          # null roads, known volumes, tilts, smoothing, cover
uv run -q $GEO python day7_figures.py
uv run -q $GEO python representativeness.py
step "07 carbon";      cd "$P/07_Carbon_Calculation/scripts"
uv run -q $D  python carbon.py
step "06 ifc";         cd "$P/06_IFC_BIM_Model/scripts"
uv run -q --with ifcopenshell --with pandas python make_ifc_network.py
uv run -q --with ifcopenshell $GEO python make_ifc_samples.py
uv run -q --with ifcopenshell --with pandas python add_carbon_ifc.py
# needs DfI's scheme records (not in the repository); without them the stored practice_factors.csv is used
if [ -f "$P/01_Data_Collection/dfi_schemes/dfi_a_road_schemes.csv" ]; then
  uv run -q --with pandas python ../../05_Civil3D_Sample_Roads/scripts/practice_factor.py
fi
uv run -q --with ifcopenshell --with pandas python add_practice_ifc.py
uv run -q --with ifcopenshell --with ifctester --with pytest --with networkx --with pandas --with tabulate python validate_ifc.py
uv run -q --with ifcopenshell --with ifctester --with pytest --with networkx --with pandas --with tabulate python fault_tests.py
uv run -q --with ifcopenshell --with matplotlib python fig_ifc_structure.py
step "08 comparison";  cd "$P/04_Treatment_Allocation/scripts"
A="uv run -q $D --with ifcopenshell python allocate.py"
NIRM_OUT="$P/08_Comparison_Results/outputs/simple" $A
NIRM_GEOM_K=1   NIRM_OUT="$P/08_Comparison_Results/outputs/geometry_k1"  $A
NIRM_GEOM_K=0.6 NIRM_OUT="$P/08_Comparison_Results/outputs/geometry_k06" $A
NIRM_GEOM_K=1   NIRM_GEOM_STAT=mean NIRM_OUT="$P/08_Comparison_Results/outputs/geometry_k1_mean"  $A
NIRM_GEOM_K=0.6 NIRM_GEOM_STAT=mean NIRM_OUT="$P/08_Comparison_Results/outputs/geometry_k06_mean" $A
cd "$P/08_Comparison_Results/scripts"
uv run -q $D  python compare.py
uv run -q $D  python robustness.py --force
uv run -q $D --with ifcopenshell python practice_results.py --force   # base case: recorded planing practice
uv run -q $D --with ifcopenshell python gap50.py
uv run -q $D --with ifcopenshell python joint_uncertainty.py
step "figures";        cd "$P/00_Paper_Figures"
uv run -q $D  python make_workflow.py
uv run -q $D  python uncertainty_table.py
py -I collect_figures.py
cd "$P/08_Comparison_Results/scripts"
uv run -q $D  python key_results.py
echo; echo "ALL DONE"
