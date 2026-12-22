# Step 07: Carbon Calculation (Day 9, done 20 Nov 2026)

**Goal:** carbon of each budget scenario, from materials (embodied) and, as a bound, from rougher roads (vehicle fuel), using simple and LiDAR-geometry quantities.

## Method (`scripts/carbon.py`)
- **Embodied, A1-A3 (product stage).** Calculated per planned treatment from the Step 04 plan (23,478 section-year treatments of the representative realisation; the same records as the IfcTasks):
  - surface dressing: 0.80 kgCO2e/m2 (0.715-1.0; NELC 2026, RSTA);
  - 40 mm inlay: tonnes x surface-course factor;
  - 100 mm overlay: 40 mm surface + 60 mm AC binder;
  - regulating course: (geometry factor - 1) x overlay tonnes, as AC binder.
  - Factors are MPA sector reference EPDs (24MPA12, 2024): surface 68.7 (HRA, mid), 60.3 (SMA, low), 73.0 (thin surface course, high); binder 52.2 kgCO2e/t.
  - The geometry factor is set by road type (Step 05 medians), with its IQR as the range.
- **Use-phase bound.** Extra Poor km relative to S1b (GBP190m), from the section model by class and year, x class median AADT x fuel sensitivity (cars 2 (2-3), HGV 1.5 (1-2) % per m/km IRI; NCHRP 720) x vehicle factors (car 0.17, HGV 0.89 kgCO2e/veh-km, tank-to-wheel; DESNZ 2025 average car and HGV all-diesel average laden, checked against published reproductions of the 2025 tables) x roughness gap Poor vs Good of 3 (2-4) m/km. The roughness gap is an assumption, because SCANNER does not report IRI. This is an order-of-magnitude bound.
- **Out of scope:** A4 transport, A5 laying, planings recycling credit, and electrification of the fleet.

## Results (`outputs/carbon_by_scenario.md`)
| Scenario | Embodied, simple (ktCO2e, 15 yr) | Embodied, geometry (ktCO2e) | Range | Geometry uplift | Use-phase vs S1b (ktCO2e) |
|---|---|---|---|---|---|
| S1b GBP190m | 123.1 | 126.5 | 113-140 | +2.7% | 0 (reference) |
| S1 GBP143m | 124.3 | 128.1 | 114-141 | +3.0% | 36 (23-71) |
| S2 GBP115.8m historical | 115.8 | 120.4 | 108-130 | +4.0% | 84 (52-164) |
| S4 needs-based | 114.7 | 119.2 | 106-129 | +3.9% | 86 (53-167) |
| S5 optimised | 114.8 | 119.3 | 107-129 | +3.9% | 97 (60-189) |
| S3 GBP87.3m constrained | 87.8 | 90.8 | 81-98 | +3.5% | 152 (95-298) |

(Geometry columns: no planing, recomputed 22 Dec 2026. Simple columns recomputed 20 Nov 2026 after the review fixes in Step 04: stable calibration and a representative realisation instead of realisation 0.)

- Embodied carbon is about 8 ktCO2e/yr at the historical budget. Overlays are 22-32% of it.
- More money does not mean more asphalt carbon: S1b uses slightly less than S1, because with roads in good condition more of the budget goes to preventive surface dressing.
- **Geometry:** without planing, LiDAR geometry adds 2.7-4.0% to plan carbon (0.6-0.9% at DfI's recorded planing practice). For a single overlay it adds 10-21% to the tonnes and less to the carbon, because regulating is costed at the lower binder factor.
- **Trade-off:** S1b adds about 6 ktCO2e of embodied carbon over 15 years compared with S2. Rougher roads under S2 add about 84 (52-164) ktCO2e of vehicle emissions. On this bound, underfunding raises total carbon.

## IFC
`06_IFC_BIM_Model/scripts/add_carbon_ifc.py` writes NIRM_CarbonA1A3 to every IfcTask and IfcCourse, and NIRM_ScheduleCarbon to every IfcWorkSchedule. The IDS has two carbon specifications, and both pass. Carbon read back from the IFC equals this step (within 0.05 tCO2e of rounding).

## Outputs
`carbon_by_scenario.csv/.md`, `carbon_per_task.csv`, `carbon_factors_used.csv`, `use_phase_bound.csv`, `fig_carbon.png`. The earlier hand-typed draft is kept as `scripts/carbon_v0_draft.py.bak`.
