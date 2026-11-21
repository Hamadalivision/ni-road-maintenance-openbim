# Step 04: Treatment Allocation (Day 5)

**Goal:** For each budget scenario, decide which treatment each road section gets each year.

**Treatments:** surface dressing, micro-asphalt, resurfacing (40 mm inlay), structural overlay, reconstruction, patching.

## Tasks
- [x] Set simple rules for which condition gets which treatment (for example Average gets surface dressing, Poor gets resurfacing).
- [x] Use UK unit costs (£ per m2) from the research notes.
- [x] Spend each budget year by year, section by section, until it runs out, using each scenario's priority rule.
- [x] Calculate area (m2) and asphalt tonnes per section with the simple "length x width x depth" method. This is the baseline we compare against later.

## Inputs
- `../03_Section_Disaggregation/outputs/sections_with_condition.csv`
- Budget scenarios from Step 02

## Outputs
- `outputs/treatment_plan.csv` (section, year, scenario, treatment, area, tonnes, cost)
- `outputs/unit_costs.csv`

## Done when
- Every scenario spends its budget and produces a treatment list per section.

## Day 5 result (17 Nov 2026)
Script: `scripts/allocate.py`. Summary: `outputs/allocation_summary.md`.

**Model (rework 19 Nov 2026).** A section-level, budget-constrained simulation for the A, B and C sections. Motorway sections are not simulated, because DfI publishes no Good/Average/Poor for motorways; their share of the classified carriageway area is set aside from the budget. Each year the budget buys treatments until it runs out. Untreated sections deteriorate (Step 02 posterior draws). Spend in year t-1 funds year t.

**Parameters.**

| Parameter | Value | How it was set |
|---|---|---|
| Classified-road share of SM capital | 0.38 | DfI council reports 2022/23-2023/24: A, B, C roads are 38-39% of listed resurfacing schemes and 26-32% of surface dressing schemes |
| Surface dressing cost | £3/m² (range 1.5-5) | DfI council reports: £8k-20k per km |
| Resurfacing cost | £30/m² (range 25-57) | Confirmed by DfI council reports: £144k-314k per km, about £27-52/m² |
| Deterioration multiplier | 1.00 | Fitted to 2019/20-2024/25 Poor and Good history (A, B, C, NISRA SCANNER) |
| Preventive share | 0.10 | Fitted |
| Targeting efficiency | 0.70 | Fitted (best history fit, stable across random seeds). Sets within 0.15 pp (0.6-0.8) are kept as structural uncertainty |

The earlier rule "choose the set that holds Poor steady at £143m" was dropped: £143m is in 2018 prices and the rule overrode a better history fit.

**Review fix (20 Nov 2026): common random numbers and more realisations in the calibration.** Before the fix, each grid point was scored on 12 realisations with its own random draws. tau 0.5 and 0.6 tied (combined RMSE 1.237 each), so Monte Carlo noise decided the choice, and that choice moved the 2039/40 projections by hundreds of km. Now every simulation run starts from the same seed (`SIM_SEED`) and each grid point uses 30 realisations. Three different seeds all select tau 0.70, and their projections agree within about ±10 km. The random "other priorities" draw no longer depends on costs either, so the Step 08 geometry runs differ from the simple run only through the quantities.

**Back-test 2019/20 -> 2024/25.**
- National Poor error 0.72 pp, Good 1.30 pp (Good not fitted). Mean bias: A +0.6 pp, B -0.8 pp, C +0.25 pp.
- Across 33 council-by-class cells (not fitted), the correlation is 0.55; error 1.40 pp against 0.56 pp for no change. **The model does not beat persistence at council level.** The paper must present the projections as budget scenarios, not forecasts.

**Projections 2039/40, Poor km on A, B, C roads (register carriageway km, start 458 km; mean of 50 realisations, 90% band).**

| Scenario | Section model | Markov (Step 02) |
|---|---|---|
| £190m (DfI 2026) | 1 (0-0) | 345 |
| £143m (NIAO 2019) | 71 (0-298); structural range 53-330 | 483 |
| £115.8m historical | 266 (0-708) | 602 |
| £115.8m needs-based | 223 (0-672) | 577 |
| £115.8m optimised class shares | 229 (0-532) | 599 |
| £87.3m constrained (2025/26 opening capital £68m + resource) | 634 (48-1,171) | 777 |

- Both models agree on the ranking. The section model responds more strongly to money; the paper reports both as a structural range.
- **Sensitive inputs (state these in the paper):**
  - classified budget share 0.30 / 0.38 / 0.45 gives 606 / 266 / 88 Poor km at £115.8m;
  - sets within 0.15 pp of the best fit (tau 0.6-0.8 at m = 1; tau 0.3-0.4 at m = 0.75) give 53-330 km at £143m. The grid was extended to m = 0.5 and 0.75 on 20 Nov; the best fit stays at m = 1.00 (interior).
- Quantities (spend, km, m², tonnes) are driven by the budget and are robust to the condition model. These feed Steps 05 to 07.
- **Policy lever.** At the same £115.8m, raising the preventive share from 0.1 to 0.3 cuts 2039/40 Poor from 266 km to about 9 km, and asphalt from 100,000 to 71,000 t/yr. This rests on surface dressing restoring Average roads to Good, an assumption to test. Present it as a model property, not a finding.

**Output for Steps 05 to 07.** `outputs/treatment_plan.csv` holds 23,478 section-year treatments for six scenarios, each with location, LiDAR flag, width range, treatment, area, asphalt tonnes and cost. They come from the **representative realisation** (no. 13): the one whose deterioration draws are closest to the posterior median. Its 15-year asphalt is within -8% to +7% of the 50-realisation mean. Before the review fix the plan came from realisation 0, which was 30% below the mean.
