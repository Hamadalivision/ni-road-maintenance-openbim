# Step 08: Comparison and Results (Day 10, done 20 Nov 2026)

**Question:** How much do cost, condition risk and carbon change when the budget model uses LiDAR-geometry quantities instead of length x width x depth?

## Method
- The Step 04 section model is rerun three times, with the same calibration, 50 realisations, 2025/26-2039/40:
  - `simple`: 100 mm overlays at GBP60/m2, 100 mm x 2.35 t/m3.
  - `geometry K=1`: overlay tonnes x f, and cost x f (all overlay cost scales with asphalt).
  - `geometry K=0.6`: tonnes x f, and cost x (1 + 0.6 (f - 1)) (40% of the cost is fixed: traffic management, planing, mobilisation).
  - f is the Step 05 median geometry factor by road type: dual 1.11, single 1.19, roundabout/slip 1.25 (central).
  - `geometry mean (K=1, K=0.6)`: the same with the mean of all 70 samples (dual 1.20, single 1.26, roundabout/slip 1.23), the upper estimate (`NIRM_GEOM_STAT=mean`).
- The geometry mode lives in `04/scripts/allocate.py`, switched on with the env vars `NIRM_GEOM_K` and `NIRM_OUT`. Calibration and back-test are untouched; only the projections change.
- **Costing gap:** the simple plan is re-costed with geometry quantities, giving the extra money needed to deliver it as planned.

## Results (`outputs/final_results_summary.md`, `outputs/table_key_results.md`)
- **Range used in the paper:**
  - low = median factor, K=0.6;
  - central = median, K=1;
  - high = mean, K=1.
  - Table: `outputs/geometry_effect_range.csv`.
- **The simple plan is under-costed** by 3.8-5.4% (central), with a range of 2.3-7.8% of the plan cost.
- **At a fixed budget with real quantities:**
  - overlay area falls 4-14% a year;
  - km treated falls 1-5%;
  - Poor km in 2039/40 rises by (central, range):
    - S1b, GBP190m: +3 (1-4);
    - S1: +24 (15-37), +34%;
    - S2: +49 (32-67), +18% (up to +25%);
    - S4: +33 (16-51);
    - S5: +37 (22-50);
    - S3: +41 (24-55), +6%.
  - With the mean factor, overlay area falls up to 20% a year.
- **Embodied carbon at a fixed budget** changes little (-1% to +6%). The same money buys the same asphalt; it just covers less road.
- **Scenario ranking:** unchanged in both the central and the upper case.
- **In one line:** using simple quantities understates what a plan costs by about 4-5%. At a fixed budget, geometry-based quantities leave up to about 50 km more Poor A, B and C road by 2039/40 (+18% at the historical budget), while carbon changes little.
- The upper case only matters if bridges and junctions occur on the network as often as in the sample. Without them, the mean is about the median (Step 05 README).
- **Review fix (20 Nov 2026):** all runs now use common random numbers (Step 04 `SIM_SEED`), so the geometry runs differ from the simple run only through the quantities. Before the fix, part of the differences was Monte Carlo noise.

## Robustness (added 20 Nov 2026, `scripts/robustness.py`)
- The simple and geometry runs (central case) are repeated for 7 alternative settings, one at a time: tau 0.6 / 0.8; m 0.75 with tau 0.4; classified share 0.30 / 0.45; overlay cost GBP50 / 75 per m2.
- Extra Poor km at the historical budget: **31 to 49 km in all settings** (base 49), positive in every scenario with Poor road left.
- Costing gap at the historical budget: 4.3-5.7%.
- The order of the four budget levels is unchanged in all cases; S4 and S5 (3-6 km apart) swap in two.
- Output: `outputs/robustness_summary.csv/.md`.
- Calibration grid extended to m = 0.5 and 0.75: the best fit stays m = 1.00 (now interior), so the base results are unchanged.

## Scripts
- The costing gap and carbon use the representative realisation of the plan (Step 04).
- `scripts/compare.py`: reads `outputs/simple`, `geometry_k1` and `geometry_k06`, and writes `final_results_summary.csv/.md`, `runs_long.csv`, `geometry_vs_simple.csv` and `fig_geometry_feedback.png` (Fig16).
- `scripts/key_results.py`: builds the one-page key results table from the step outputs and copies the numbered figures and tables to `09_Paper_Writing/figures` and `/tables`.

To rerun the three model runs, run this from `04_Treatment_Allocation/scripts`:
```
NIRM_OUT=../../08_Comparison_Results/outputs/simple      uv run --with pandas --with numpy --with scipy --with matplotlib --with tabulate python allocate.py
NIRM_GEOM_K=1   NIRM_OUT=../../08_Comparison_Results/outputs/geometry_k1  uv run ... python allocate.py
NIRM_GEOM_K=0.6 NIRM_OUT=../../08_Comparison_Results/outputs/geometry_k06 uv run ... python allocate.py
```
The `simple` run reproduces the Step 04 outputs exactly.

## Limits
- f comes from 70 overlay samples, so it is a statistic by road type (median, or mean as the upper case), not a per-section value.
- K is not known. 0.6 and 1 bracket it.
- Within-run spread across 50 realisations is wide (Step 04 90% bands); the paired differences above are much more precise than the levels.
