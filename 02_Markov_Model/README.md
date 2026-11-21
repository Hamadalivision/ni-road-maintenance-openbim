# Step 02: Markov Model (Days 2 and 3)

**Goal:** A funding-dependent 3-state Markov chain (Good, Average, Poor) for A, B and C roads. The chance of moving between states depends on how much money is spent.

**Why:** Network-level link between budget and condition, with parameter uncertainty, for the budget scenarios.

## Tasks
- [x] Day 2: Write `scripts/markov_model.py` with a transition matrix per road class (A, B, C; no official motorway G/A/P) that changes with the funding ratio.
- [x] Day 2: Estimate transition probabilities from the 2019/20 to 2022/23 condition data.
- [x] Day 3: Back-test on 2023/24 and 2024/25 and report the error (MAD).
- [x] Day 3: Run scenarios: £143m (old requirement), £190m (new estimate), historical average £115.8m, constrained £87.3m, needs-based, optimised.
- [x] Day 3: Run Monte Carlo on the budget (1,000 runs) over a 10 to 15 year horizon.
- [ ] 2 Dec 2026: test against the new 2025/26 statistics.

## Inputs
- `../01_Data_Collection/outputs/data_clean.xlsx`

## Outputs
- `outputs/transition_matrices.csv`
- `outputs/scenario_results.csv` (condition per class per year per scenario)
- `outputs/monte_carlo_results.csv`
- `outputs/validation.csv`

## Done when
- The back-test error is reported and every scenario runs from one script.

## Result after the rework (19 Nov 2026)
All inputs are official (NISRA SCANNER, NISRA spend, NIAO 2019, DfI 2026 strategy, DfI reports to councils). Motorways are out of the condition model.

- Bayesian calibration (Metropolis, 4 chains, R-hat <= 1.004). Spend driver by cross-validation: previous year's spend (lag 1).
- Back-test 2023/24-2024/25 (12 values): Markov 1.77 pp, linear trend 1.78 pp, no change 1.29 pp. One-year-ahead CV 1.12 pp vs no change 0.72 pp. **The chain does not beat persistence over two years**; it is used for budget scenarios, not short-term forecasting.

| Scenario (2039/40) | Budget £m/yr | Poor km, A+B+C | Poor share % |
|---|---|---|---|
| S1b Stable (DfI 2026 requirement) | 190 | 340 | 3.4 |
| S1 Stable (NIAO 2019 requirement) | 143 | 476 | 4.8 |
| S2 Historical mean outturn | 115.8 | 593 | 6.0 |
| S4 Needs-based | 115.8 | 565 | 5.7 |
| S5 Optimised shares A 14 / B 24 / C 62% | 115.8 | 584 | 5.9 |
| S3 Constrained (2025/26 opening capital £68m + mean resource) | 87.3 | 765 | 7.7 |

- Budget level dominates; splitting the same money differently changes little (S5 beats S2 in 59% of draws).
- Volatility alone has no cost. Late in-year money that buys less costs +7 km of Poor road by year 15 at 90% effectiveness, +20 km at 75%, +41 km at 50%.
- Parameter uncertainty is about 9 times budget uncertainty (P10-P90 spread 486 km vs 55 km).

Earlier exploratory results are kept locally and are not part of the repository.
