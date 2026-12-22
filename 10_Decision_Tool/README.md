# NI Road Budget Explorer (version 1)

A browser-based decision-support tool on top of the pipeline in this repository. Research prototype; not an official DfI tool.

## What it shows
| Tab | What you can do |
|---|---|
| Budget explorer | Set any yearly structural maintenance budget and see Poor A, B, C road (km) to 2039/40 with a 90% band, by class, with simple or LiDAR-based quantities; the budget needed to hold today's Poor length |
| Section plans | Pick a scenario, year, council, road class or treatment; see the plan on a map and in a table; compare simple quantities, DfI's recorded planing practice and the no-planing upper case; download the plan as CSV or as an IFC 4.3 file |
| LiDAR geometry | Overlay factor from 70 LiDAR samples by road type; effect on cost, Poor km and embodied carbon |
| About | Method, data and limitations |

## Run
From the repository root, in PowerShell or a terminal:

```
uv run --no-project --with streamlit --with pandas --with numpy --with altair --with pydeck --with pyproj --with ifcopenshell streamlit run 10_Decision_Tool/app.py
```

The tool opens at http://localhost:8501. It reads the outputs of Steps 01–08, so run `run_all.sh` first on a fresh copy.

## Consistency with the pipeline
- The live network model uses the same 1,000 posterior draws and seed as `02_Markov_Model/scripts/scenarios.py`; at £143m, £190m, £115.8m and £87.3m it reproduces the 2039/40 Poor shares of `scenario_results.csv` (4.77, 3.41, 5.95, 7.67%).
- "Real geometry" in the Budget explorer is a quick estimate: the budget buys less treatment by the costing gap (default 1.2%, S2 at recorded planing practice; 5.4% if nothing is planed). The section-level effect of real quantities is in the Section plans tab (Step 08 runs).
- The IFC export uses the structure and property sets of `06_IFC_BIM_Model/scripts/make_ifc_network.py`, with carbon by the rules of `07_Carbon_Calculation/scripts/carbon.py`. Test exports of the S2 plan for 2025/26 in all three quantity cases have no schema issues, pass every applicable specification of `property_sets_spec.ids`, and return the plan's tonnes and cost exactly.
