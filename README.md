# NI road maintenance: budget scenarios, LiDAR quantities and IFC 4.3

An open, reproducible pipeline for road maintenance planning on the classified road network of Northern Ireland (about 10,000 km of A, B and C roads). It runs from official open data to:

- **budget scenarios** for network condition (funding-dependent Markov model with Bayesian calibration);
- **section-level treatment plans** under a budget limit, calibrated on the historical record;
- **overlay quantities from LiDAR** cross-sections, checked against the design standards and in Civil 3D;
- **IFC 4.3 models** of the network and sample roads, with information requirements written as an IDS 1.0 file and validated automatically;
- **embodied carbon** per treatment, and a feedback of the measured geometry into the budget model.

## Pipeline

| Step | Folder | What it does |
|---|---|---|
| 01 | `01_Data_Collection` | Builds clean tables from official sources (NISRA, DfI, NIAO) and verifies them |
| 02 | `02_Markov_Model` | Funding-dependent Markov chain, Bayesian calibration, budget scenarios, Monte Carlo |
| 03 | `03_Section_Disaggregation` | Condition state per DfI section (empirical Bayes defect rates, Gaussian copula) |
| 04 | `04_Treatment_Allocation` | Budget-constrained section model, calibration on history, treatment plans |
| 05 | `05_Civil3D_Sample_Roads` | LiDAR cross-sections, regulating volumes, geometry factor; Civil 3D/Dynamo check |
| 06 | `06_IFC_BIM_Model` | IFC 4.3 network and sample models, IDS 1.0 specification, validation |
| 07 | `07_Carbon_Calculation` | Embodied A1-A3 carbon per task; use-phase bound |
| 08 | `08_Comparison_Results` | Geometry feedback into the budget model; robustness checks; key results |
| 10 | `10_Decision_Tool` | **NI Road Budget Explorer**: browser tool for budgets, section plans, maps and IFC 4.3 export |
| — | `00_Paper_Figures` | Summary figures and tables built from the step outputs |

Each step folder has a `README.md`, its `scripts/` and its `outputs/`.

## Run it

Requirements: Python 3.13 with [uv](https://docs.astral.sh/uv/).

1. Download the raw inputs listed in `01_Data_Collection/outputs/data_sources.md` into the `inputs/` folders (they are not stored here because of their size).
2. From this folder run:

```
bash run_all.sh 2>&1 | tee run_all.log
```

This reruns Steps 01-08 and the summary figures. Manual steps that are not rerun: the LiDAR download, the Civil 3D/Dynamo check, and the viewer screenshots.

## Decision tool
```
uv run --no-project --with streamlit --with pandas --with numpy --with altair --with pydeck --with pyproj --with ifcopenshell streamlit run 10_Decision_Tool/app.py
```
Opens at http://localhost:8501. See `10_Decision_Tool/README.md`.

## Not in the repository
- Raw inputs (about 1.2 GB) and the LiDAR terrain archives. They are open data; see `data_sources.md`.
- Civil 3D drawings (`.dwg`, about 220 MB each).
- The network IFC file (`NI_road_network.ifc`, 80 MB). Regenerate it with `06_IFC_BIM_Model/scripts/make_ifc_network.py` and `add_carbon_ifc.py`. The sample IFC file and the IDS file are included.

## Data licences
NISRA, DfI and Open Data NI data are under the Open Government Licence v3. OpenStreetMap data is © OpenStreetMap contributors (ODbL).
