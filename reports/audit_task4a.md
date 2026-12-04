MERGE AFTER FIXES — The ground energies and feasible schedule costs reproduce, but 18 smoke-test rows attribute part of the cost gap to the solver using a physically infeasible ground state.

# Independent audit of Task 4a

Audited 4 December 2026 on `task4a` at `f28f1d17bc4e031f4f5fbe80c95d7a0cecee97d2`, also the published PR head. Coverage includes 16 full 24-hour ground states, 50 solver batches, all 100 pipeline rows and 50 Task 1 reference rows. The independent evaluator reads the raw JSON, refits costs, decodes bits and checks physical constraints in integer grid ticks. It imports no project source. Paths are relative to the repository root.

**Decision.** The 18 affected rows have valid `z_S`, `z_S − z_disc` and energy gaps. They need a blank `G_solv`. Seven rows have a valid three-term decomposition. The other 75 have no feasible sample. Correcting the attribution requires no new sampling, dispatch, exact solving or calibration.

## Findings

| ID | Check | Result | Severity | Evidence |
|---|---|---|---|---|
| A1 | Three-term sum | PASS | — | All 7 defined triples satisfy the relative 1e−6 criterion. They are the six 10-unit +ED/SB slack rows at multiplier 512 and the 20-unit +ED/SB timing row. `results/task4/runs.csv`, `audit/artifacts.log` |
| A2 | Continuous and discrete ordering | PASS | — | All 50 `(instance,B)` rows of `results/baselines.csv` have `z_disc ≥ z_cont`. Every Task 4 row joins to its reference and has the correct nonnegative difference. `audit/check_artifacts.py`, `audit/artifacts.log` |
| A3 | Slack penalty term | PASS | — | Of 52 slack pipeline rows, 28 have literal zero and 24 are blank. In all 6 feasible slack ground cells the independently evaluated cost agrees with the discrete optimum within $0.000002. `results/task4/{ground_states,runs}.csv`, keyed by instance, B, arm and multiplier |
| A4 | Ground feasibility and cost | PASS | — | All 8 feasible ground cells meet the discrete cost lower bound to numerical precision. All 48 pipeline rows attached to an infeasible ground have blank `G_pen` (24 per arm). `audit/check_artifacts.py`, `results/task4/runs.csv` |
| A4a | Solver term on infeasible ground | **FAIL** | **MAJOR** | 18 of those 48 rows have numeric `G_solv`. The affected keys and a dollar example are below. `src/decompose.py:16–21`, `reports/task4a.md:109`, `results/task4/runs.csv` |
| A5 | Same-cell energy lower bound | PASS | — | All 50 raw minima and all 5,700 individual reads exceed their own `E_Q` even without tolerance. Smallest raw excess $326,755.585885. All 25 defined +ED minima also clear their grounds. `audit/artifacts.log` |
| A6 | Feasible sample cost lower bound | PASS | — | The independent test found 0 feasible raw reads and 204 feasible +ED outputs. Each of the 204 costs meets its own `z_disc` bound. `audit/artifacts.log` |
| A7 | Combined and energy gaps | PASS | — | All 100 CSV rows contain both columns. Every defined value equals the difference of its own endpoints (absolute tolerance $0.000002). Both appear beside the three terms in the smoke table. `reports/task4a.md:115–212`, `src/decompose.py:22–25` |
| A8 | Empty rows and averages | PASS | — | All 75 empty rows leave `z_S`, `G_solv` and the combined cost gap blank. The report counts 50 raw and 25 +ED failures. It publishes per-seed cost gaps and averages elapsed times, including time spent on unsuccessful runs. No cost mean imputes zero. `reports/task4a.md:111–115`, `experiments/task4_report.py:21–23,89–94` |
| B1 | Full-instance certificates | PASS | — | 16/16 optimal, gap zero, 0 timed out, 0 skipped, 0 otherwise non-optimal. Checked 1,020 pricing records, 97 master records, all final unseen-hour lists empty, and final dual/objective agreement with `E_Q` within $0.000002. `results/task4/ground/*.json`, `src/exact.py:136–155,175–208`, `audit/artifacts.log` |
| B2 | Ground bitstrings, both evaluators | PASS | — | Linked every CSV row to its JSON bitstring by the four cell keys. Max absolute independent errors $2.33e−9 on energy and $1.87e−9 on cost, with 16/16 feasibility flags matching. The scalar production QUBO also passes its stated tolerance for all 16. `audit/{builder,artifacts}.log`, ground table below |
| B3 | Random identities and 96 known cases | PASS | — | Fresh runs executed 96 endpoint solves with 10,000 strings each and 60 full settings with 10,000 each. Every assertion passed. All 96 stored endpoint bitstrings, energies and flags reproduced. Endpoints run through a separate validation driver with an existing-file shortcut. The audit supplied an empty output directory. Two small-instance 10,000-string tests are also collected by pytest. `experiments/task4_validate.py:12–33,40–56`, `tests/test_task4.py:18–35`, `audit/{endpoints,full_replay,pytest}.log` |
| B4 | Slack lattice and capacity assertions ran | PASS | — | Slack pricing models check integrality of demand, minimum output and each grid step in slack ticks, then check fleet capacity minus demand against representable maximum. Extraction checks the selected surplus too. Fresh endpoint and small-instance solves executed these paths with assertions enabled. `src/exact.py:63–70,81–87,130–135`, `src/loader.py:85–96` |
| B5 | Effect of offset correction | PASS | — | Pre-fix and audited builders produced exactly equal coefficient dictionaries and variable order for all 16 grounds. Maximum constant shift $0.00390625. All 1,560,000 random checks passed after the fix. Seven existing timing certificates and the original validation artifacts were preserved in Git. `audit/builder.log`, `results/task4/numerics.json`, `2479206..19ee2af` |
| C1 | Recompute solver outcomes from samples | PASS | — | Checked all 100 rows in seeded random order (20261204). Independently recovered each success/failure, count, feasibility rate, cost minimum and defined energy minimum. Largest `z_S` difference $2.80e−9. `audit/check_artifacts.py`, `audit/artifacts.log` |
| C2 | Seeds, reads, agents and weights | PASS | — | Frozen defaults are SA seeds 0–9 × 100 and SB seeds 0–2 × 128. Declared smoke subset uses 0–2 for both, timing uses 0. Verified archive shapes and recorded seeds. Raw inputs reproduce `2 max(a+S)` and `multiplier × max(b)/min(Δ)`. Unbalanced uses `λ₂(h²−2h)` with no slack variables. `AGENTS.md:51–55`, `src/qubo.py:37–40,86–96`, `experiments/{solver_config,task4_smoke,task4_timing}.json` |
| C3 | Shared samples, exact dispatch and startups | PASS | — | Each of 50 archives is referenced once by each pipeline. Capacity screening and independent same-grid optimization reproduce all 25 nonempty batch minima. Every selected state retains a sampled commitment and meets all 24 demands. `src/solvers.py:67–103`, `src/models.py:171–179`, `audit/artifacts.log` |
| C4 | Calibration rule and freeze | PASS | — | Checked 18 calibration archives, 6 candidate medians, ratios and eligibility decisions. Each run uses the winning settings. Both saved config snapshots match. Git records one introduction of the frozen file and no subsequent edit. `experiments/calibrate.py:19–44`, `audit/artifacts.log`, chronology below |
| D1 | Loader and model scope | PASS | — | Compared fits, min/max, startup, initial and must-run flags, and demand for all 30 units × 24 hours across the measured instances. Both preprocessing logs match the loader, including 81 and 161 dropped-field records. `reports/task1.md:7–30`, `results/task4/configs/*_preprocessing.json`, `audit/builder.log` |
| D2 | Continuous baseline, second MILP solver | PASS | — | HiGHS optimal objective and dual $1,893,764.135324326, gap 0. SCIP reference $1,893,764.135291467. Relative difference 1.74e−11. `audit/continuous_highs.py`, `audit/highs.log`, `results/runs/10_0_1_w_cont.json` |
| E1 | Full pytest suite | PASS | — | 96 passed, 0 failed, 0 skipped in 40.73 s using the project environment. `audit/pytest.log`. The earlier 95-test log predates the added regression. |
| E2 | Error handling and checkpoint integrity | FAIL | MINOR | Resume trusts file existence for grounds, pipeline JSON and paired sample/timing files. A stale ground from a different time budget or a replaced archive can be accepted alongside an old pipeline row. No mismatch surfaced in this snapshot. `experiments/run.py:59–67,85–101`. The baseline broad catch records a traceback and returns failure. `experiments/baselines.py:319–326` |
| F1 | Quantitative claims | FAIL | MAJOR for A4a, otherwise MINOR | The printed tables reproduce the saved data, including the 18 erroneous solver terms. Some execution-history claims lack sufficient provenance. See claim ledger and `audit/report_checks.log`. |
| F2 | Wall-time projection | PASS | — | Rebuilt 200 projected subtotals from per-run timing anchors. 127.766954 h heuristics plus 12.036915 h exact = 139.803869 h. `audit/check_report.py`, `audit/report_checks.log` |
| F3 | Statistical interpretation | PASS | — | The report gives seed-level outcomes, candidate medians, counts and planning extrapolations. It makes no confidence-interval, significance or hypothesis decision from three seeds. `reports/task4a.md:38–51,103–115,276–291` |

## Required fix

**A4a / F1 — suppress solver attribution on infeasible ground states.** In `src/decompose.py`, emit `G_solv = None` whenever the ground state is infeasible or unproven. Preserve the feasible schedule’s `z_S`, `z_S − z_disc` and the separately defined `E_S − E_Q`. Add a regression with a proven infeasible ground and a feasible solver sample, plus an artifact assertion for that combination. Regenerate affected derived JSON, CSV and report entries from the existing checkpoints. Verify all 48 infeasible-ground pipeline rows have blank `G_pen` and `G_solv`, all 18 affected combined gaps are preserved, and all seven defined triples still telescope.

The 18 affected keys in `results/task4/runs.csv` all have `instance=10_0_1_w`, `pipeline=+ED` and multiplier 8.

| B | Penalty | SA seeds | SB seeds | Rows |
|---:|---|---|---|---:|
| 3 | slack | 0, 1, 2 | 0, 1, 2 | 6 |
| 4 | slack | 0, 1, 2 | 0, 1, 2 | 6 |
| 3 | unbalanced | 0, 1 | 2 | 3 |
| 4 | unbalanced | 0 | 1, 2 | 3 |

For B=3, slack, SA seed 0, the ground state costs $1,894,564.749417 and is physically infeasible. The discrete optimum is $1,896,945.738131. The feasible +ED schedule costs $2,001,876.487716, so its cost excess is **$104,930.749586**. The published `G_solv` of $107,311.738299 subtracts the infeasible schedule’s cost. The difference between the two excesses equals the amount by which the infeasible state undercuts the discrete optimum. See `results/task4/runs/292a254e7dd67cd0_ED.json` and `reports/task4a.md:117`.


## Full-state and dispatch evidence

These are five of the 16 independently decoded 24-hour states. The sample minimum uses every SA read and SB agent in the same cell. The complete table is in `audit/artifacts.log`. Seven timing-only ground cells have no same-cell sample archive. The 18 calibration archives are at multiplier 64, outside this ground-state CSV.

| Instance | B | Arm | Multiplier | Recomputed E_Q | Recomputed true cost | Feasible | Raw reads | Lowest raw energy |
|---|---:|---|---:|---:|---:|---|---:|---:|
| 10_0_1_w | 3 | slack | 8 | 1,895,359.338163 | 1,894,564.749417 | No | 684 | 2,337,900.485432 |
| 10_0_1_w | 3 | slack | 512 | 1,896,945.738131 | 1,896,945.738131 | Yes | 684 | 2,857,414.344662 |
| 10_0_1_w | 3 | unbalanced | 8 | 1,896,223.177378 | 1,895,699.747101 | No | 684 | 2,222,978.763263 |
| 10_0_1_w | 4 | unbalanced | 512 | 1,684,168.962064 | 1,901,300.072456 | Yes | 684 | 2,974,166.061976 |
| 20_0_1_w | 6 | slack | 4096 | 2,906,441.561564 | 2,906,441.561564 | Yes | 228 | 7,475,424.708174 |

The pointwise energy check retains the saved slack bits. Each unit’s output numerator is `Pmin·u·(2ᴮ−1) + (Pmax−Pmin)·k`. This permits exact checks of grid membership, off-unit violations and demand, even at an infeasible ground. The pricing records certify hourly patterns, and the final lower-bound master uses generated patterns in every hour. Comparing archived samples provides a separate check for a counterexample. See `audit/independent_eval.py`, `src/exact.py:119–155,173–209` and `results/task4/ground_states.csv`.

For +ED the independent calculation screened the original commitments by hourly capacity. It used minimum-cost dynamic programming over integer output ticks for capable schedules. A feasible dispatch upper bound and a nonnegative demand-price lower bound discard only levels that cannot improve the hourly minimum. It added startup costs for the complete commitment sequence, including hour 1 relative to the input initial status. Across 2,291 distinct hourly dispatches and 204 feasible complete schedules, all 25 selected schedules met demand in all 600 selected schedule-hours. The smallest hourly margin was exactly 0 MW. Startups contributed $4,856.616360 to $20,245.416935 per selected schedule. For the SA example above, production cost $1,994,115.279327 plus startups $7,761.208389 gives the saved `z_S`. See `audit/{independent_eval,check_artifacts}.py`, `audit/artifacts.log` and `results/task4/runs/292a254e7dd67cd0_ED.json`.

## Numerical correction, calibration and inputs

**Offset.** Only the constant accumulator in the QUBO builder changed. Adding a state-independent constant preserves every mathematical energy difference and the set of minimizing bitstrings. The convex exact solver constructs its objective separately. A different hunk in the same commit corrects the status label on an unsuccessful solve. All 16 audited cells closed optimally. Old and current builders agreed exactly on every Q entry, including all 298,607 in the 20-unit/B6/4096 cell. Its offset moved from 30,156,308,119,810.723 to 30,156,308,119,810.727. On the saved discrete optimum, scalar energy moved from 2,906,441.557126629 to 2,906,441.561032879 against a physical objective of 2,906,441.561564458. The relative errors are 1.53e−9 and 1.83e−10. The largest scalar-builder vs saved-ground discrepancy over 16 cells was $0.000991, within the production test’s `rtol=1e−9, atol=1e−4`. See `git diff 2479206^ 2479206 -- src/qubo.py src/exact.py`, `audit/builder.log` and `src/exact.py:91–104`.

The 96 endpoint replays reproduced the original bitstrings exactly. The historical and fresh maxima over all 1,560,000 random checks were both 9.54635e−12. The maximum for the 60 full settings alone moved from 8.89035e−15 to 7.27412e−15. The replay emitted two SCIP notices about an internal request for 1e−12 feasibility tolerance being limited to 1e−10 without GMP. All 96 endpoint comparisons passed their declared tolerances. See `audit/endpoints.log:73–74`, `audit/full_replay.log` and `results/task4/validation/`.

**Frozen calibration.** The selection code is byte-identical from `9e7601d` through the audit commit, blob `2a80e4a4a93251290bdd2082cb175f77a507c1cd`. That commit precedes the first saved SA results at `5f2207c`. The frozen config first appears at `ffd0f93`, before smoke checkpoints `fb13369` and `9251baa`. Its blob at freeze and HEAD is `c5c5561d2cecee3658d78e7e44c0551631ce6d17`. Each candidate uses the largest of three measured times. SA’s Q-nonzero ratio was 6.06259, making only 1,000 sweeps eligible (46.668758 s ≤ 120 s). SB’s squared variable-count ratio was 6.13880. Both ballistic candidates were eligible (537.295 and 569.672 s ≤ 600 s). Heated ballistic had the smaller median best energy (6.67418e8 versus 7.91190e9). Both discrete candidates exceeded the budget. The later 688.944896 s SB timing observation was retained with the frozen settings. See `results/task4/calibration/table.json`, `audit/check_artifacts.py`, `experiments/solver_config.json` and `reports/task4a.md:271–276`.

**Input spot checks.** These rows use the original generator breakpoints, cheapest startup category and rounded bus demand in the 10-unit raw JSON. The independent polynomial fit agrees with the loader’s fit. The field inventory and drop reasons are in `reports/task1.md:7–30` and the per-instance preprocessing JSON. See `audit/builder.log`.

| Unit | Hour | Rounded demand MW | Pmin | Pmax | a | b | c | Startup $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| g0 | 1 | 954 | 32 | 118 | 1337.773580 | 43.169962 | 0.076988 | 172.862432 |
| g4 | 12 | 1454 | 47 | 102 | 1468.958932 | 45.543018 | 0.052430 | 159.160047 |
| g9 | 24 | 1035 | 84 | 323 | 3057.595191 | 54.346844 | 0.002835 | 466.424559 |

**Independent continuous baseline.** All 10 units have positive quadratic terms. For each hour the audit enumerated the 1,024 possible commitments and minimized the original bounded quadratic dispatch using marginal prices. The maximum hourly primal–dual discrepancy was $1.31e−10. A feasible upper bound plus the sum of the other hourly lower bounds safely pruned 5,722 capacity-feasible hour/pattern choices to 440. HiGHS solved the resulting binary pattern MILP with inter-hour startup costs to zero gap. Neither the stored SCIP commitment nor its objective was supplied to this solve. See `audit/continuous_highs.py` and `audit/highs.log`.

## Expected behaviours

- **Negative unbalanced solver terms.** Zero observed. Both feasible unbalanced ground cells cost more than `z_disc`, but their 24 pipeline rows have no feasible sample. There are zero defined unbalanced solver terms once the six erroneous ones are blanked. A feasible sample below the true cost of a feasible unbalanced ground could legitimately produce a negative term. See `results/task4/runs.csv`, arm unbalanced, multiplier 512.
- **Bit depth.** Zero increases in `z_disc` over the 40 adjacent-B comparisons across 10 instances. The test imposes no monotonicity requirement because adjacent grids need not nest. See `results/baselines.csv` and `audit/artifacts.log`.
- **Infeasible ground states.** Eight of 16 (six slack, two unbalanced). Zero of 100 pipeline rows recorded a raw-sample-below-`z_disc` certificate. Absence of a heuristic witness is compatible with exact evidence of infeasibility. Six feasible slack ground cells have zero penalty cost. Both feasible unbalanced grounds have positive penalty costs. See `results/task4/{ground_states,runs}.csv`.
- **Missing outcomes.** 75/100 `z_S` values are blank. All 50 raw batches still have an energy minimum. In 25 +ED batches no complete commitment could meet demand, so the energy minimum is blank too. The 20-unit timing case contributes one +ED success (SB seed 0, 20/128 capable, `z_S=3,219,038.584392`). See `results/task4/runs.csv`.

## Report fidelity

Line numbers refer to `reports/task4a.md` at the audited revision. Each table range below covers every printed row and column, including flags and dashes. `audit/check_report.py` compares the rendered values at the report’s six-significant-digit precision. Matching the source table establishes transcription. The physical interpretation is checked separately in A–D.

| Lines | Claim and verdict | Evidence |
|---|---|---|
| 3 | **SUPPORTED** for the 4 Dec report commit, the measured stages and a projection-only report generator. The report commit adds the projection and changes no measured artifact. An off-record rerun is **UNSUPPORTED** either way. | `git diff --name-status 3b75f3c HEAD`, `experiments/task4_report.py:79–105` |
| 7–11 | **SUPPORTED** for the continuous affine-square formulation, nonnegative startup/off-bit epigraphs, continuous optimal slack, exact surplus lattice, and proof with no unseen hour. Random-state checks retain assigned slack bits. “No hard physical feasibility constraints” refers to the penalized demand and commitment/output coupling. The builder still substitutes must-run commitments. | `src/exact.py:19–71,119–155,175–203`, `src/qubo.py:54–70`, B1/B4 |
| 13 | **SUPPORTED** for 96/96 endpoints, 10,000 strings each, 60 full settings, 600,000 additional strings, 1,560,000 total, maximum 9.55e−12 below 1e−9, seed 20261102, scalar spot checks, two configured endpoint workers and single-threaded SCIP. Within-stage loops are serial for full validation, timings, calibration and smoke. Exclusivity of the historical machine is **UNSUPPORTED**. | `experiments/task4_validate.py:12–19,28–56`, `src/exact.py:15–16`, `experiments/{calibrate,task4_exact_timings,run}.py`, `audit/report_checks.log` |
| 15 | **SUPPORTED** for the ~3e13 offset, 0.0044 original discrepancy, both relative errors, unchanged coefficients/decisions, seven preserved certificates, addition of the eighth, 61 targeted tests and dedicated regression. **UNSUPPORTED** as direct historical observation of the original aborted process and its precise timing against all bulk checks. The failing numerical condition itself reproduces. The full identity artifact and fix first appear together at `2479206`. | `results/task4/{numerics.json,numerics_tests.txt}`, `audit/builder.log`, Git diff and fresh replays in B5 |
| 17 | **SUPPORTED** for 2 units × 2 hours, both penalties and exact methods, the listed tests, historical 95/96.16 s, 61/27.27 s and 1/1.50 s, plus artifact counts 100/50/16 and selected-state checks. “Independent” is **UNSUPPORTED** if it means an independent physical evaluator in the original artifact audit. It calls the same production decoder, feasibility and cost routines. This audit supplies the separate evaluator. | `tests/test_task4.py:12–83`, `results/task4/{tests.txt,numerics_tests.txt,artifact_audit.json}`, `experiments/task4_audit.py:60–75,91–99` |
| 19 | **SUPPORTED** for the unbalanced formula, h₀=q=1, N·T·(1+B) on these benchmarks, must-run/zero-width rules, λ₁ with the historical endpoint exception, and λ₂ as a scale. | `src/qubo.py:35–40,54–70,79–96`, `experiments/feasibility.py:45–47`, `experiments/task4_validate.py:26–29`, C2 |
| 21 | **SUPPORTED** for reported CPU, quota, configured solver/LP and BLAS/OMP thread counts, seven library versions and separate sampling/pipeline metadata. Exact subevents inherit their parent environment. **WRONG** literally that all numerical computations use float64. Floating-point solver calculations use double precision, while bit arrays, grid indices, scaled power and exact lattice arithmetic also use integers or fractions. | `results/task4/runs.csv` metadata and pipeline_metadata, `results/task4/ground/5db3b2aa1165de47.json` metadata, `src/qubo.py:119–133`, `src/solvers.py:36–55` |
| 25–36 | **SUPPORTED** for requested 10/20, B=4/6, multipliers 1/4096, eight optimal results, zero gaps, zero skips/timeouts, all 72 table fields and the policy withholding unproven values. The 1,200 s budget starts inside the exact solver and covers hourly model construction. External full-QUBO construction is excluded as line 216 states. Deadline checks occur between solver calls. | `audit/report_checks.log`, `results/task4/exact_timings.json`, `experiments/task4_exact_timings.py:7–15`, `src/exact.py:91–104,128–142`, `tests/test_task4.py:68–73` |
| 40–51, 53–78 | **SUPPORTED** for the source/target problems, seeds, candidates, budgets 120/600 s, projection and winner rule, all 6 candidate rows (42 fields, including each group of three times), frozen JSON, defaults 10/3, smoke 3/3 and timing 1/1. | `audit/{artifacts,report_checks}.log`, `experiments/calibrate.py:19–44`, frozen blob history above |
| 80, 82–101 | **SUPPORTED** for 18 archive minima, six median/eligibility calculations, winners, all 90 fields in the seed table, recorded resolved SA betas and SB environment, dtype and seed, and the try/finally dtype restoration. **UNSUPPORTED** for the particular historical no-agent-converged warning, final-position fallback on that invocation and an absolute no-retry claim. The archives contain returned samples but no per-invocation warning/retry log. | `results/task4/calibration/*_[012].{npz,json}`, `src/solvers.py:25–54`, `tests/test_task4.py:59–65`, C4 |
| 105–107 | **SUPPORTED** for raw selection, identical input samples, fixed commitments, hourly optimal dispatch, failure handling, cache key, startup restoration, separate energy/cost minima, and 25 empty +ED energy values. The one-sided certificate uses the original sample batch. All 100 saved flags are false. | `src/solvers.py:58–103`, `experiments/run.py:88–100`, `src/decompose.py:6–15`, `audit/artifacts.log` |
| 109 | **SUPPORTED** for null penalty semantics, feasible slack zero, the conditional sum and companion gaps. Negative `G_solv` is possible in principle with a feasible unbalanced ground. **WRONG** to report it whenever both costs exist. The physical solver term also requires a feasible ground. | A1, A3, A4a, A7; `src/decompose.py:15–24` |
| 111–113, 115–212 | **SUPPORTED** for B=3/4, both penalties, multipliers 8/512, 100/128 denominators, flags, separate pipelines, 50/50 raw failures, 25/50 +ED failures and 25 recoveries. All 1,344 fields of the 96 smoke rows match the saved artifacts. **WRONG** for the interpretation of the 18 numeric `G_solv` cells listed above. | `audit/{report_checks,artifacts}.log`, `results/task4/runs.csv`, A4a |
| 216, 218–269 | **SUPPORTED** for counting sampling once, cache sharing within a cell, the stated timing boundaries, and all 450 fields in the 50 timing rows. Lower +ED times in later seeds can occur. These are elapsed measurements with different commitments and cache histories. | `src/solvers.py:22–30,35–55,73–83,86–105`, `experiments/run.py:78–100`, `audit/report_checks.log` |
| 271–276 | **SUPPORTED** for both timing comparisons: 37.9391/46.6688 = 0.812944 (SA) and 688.945/569.672 = 1.20937 (SB), using unrounded operands. The actual SB time exceeded the projection and the 600 s eligibility budget. Projected eligibility was never a runtime cutoff. Calibration used multiplier 64 and timing used 4096. No frozen parameter change is present. Unrecorded retries are **UNSUPPORTED** either way. | `results/task4/calibration/table.json`, 20-unit seed-0 timing rows in `runs.csv`, `experiments/calibrate.py:36–44`, C4 |
| 280–291 | **SUPPORTED** for 500 cells, 5,000 SA + 1,500 SB batches, 13,000 pipeline rows, 500 planned exact attempts, timing assumptions, four group totals and all five headline hour estimates. These are planning estimates. **WRONG** if “No draft-grid cells … were run” is read literally: 16 already have exact grounds and 9 also have solver batches. The complete 500-cell sweep was not executed; the report commit only projects it. | `audit/report_checks.log`, `results/task4/{ground_states.csv,runs.csv,projection.json}`, F2 arithmetic below |
| 295 | **SUPPORTED** for refusal to retune after freezing, one row per observed pipeline/seed or ground key, saved bitstrings, certificates, preprocessing and environment metadata. Writes use temporary-file replacement in the production runner. **UNSUPPORTED** as a guarantee of transactional recovery of an archive, metadata and pipeline rows together: they are separate files with existence-based resume. | `experiments/calibrate.py:17–20`, `experiments/feasibility.py:29–34`, `experiments/run.py:24–41,59–67,85–101`, E2 |

## Projection arithmetic

For each instance, B and arm, charge five multipliers × solver seeds × [mean sampling seconds × size factor + mean raw-processing seconds + mean +ED seconds × (2ᴮ−1)/(2ᴮ⁰−1)]. The SA size factor is the Q-nonzero ratio, and SB uses the squared variable-count ratio. The audit computed both from the bit layout. On these inputs the hourly bits form cliques, with one additional inter-hour startup edge per unit per transition. B₀ is 4 for 10 units and 6 for 20 units. The following anchors come directly from pipeline timings in `results/task4/runs.csv`, with shared sampling counted once.

| Units | Solver | Anchor batches | Sampling s | Raw s | +ED s | Projected group hours |
|---:|---|---:|---:|---:|---:|---:|
| 10 | SA | 6 | 5.689661 | 0.834006 | 3.129161 | 7.463710 |
| 10 | SB | 6 | 105.554329 | 1.100747 | 9.689949 | 22.537259 |
| 20 | SA | 1 | 37.939110 | 4.329057 | 0.238890 | 16.371131 |
| 20 | SB | 1 | 688.944896 | 5.474583 | 102.416897 | 81.394854 |

- Heuristics and both postprocessors total **127.766954 h**. The grid is 10 × 5 depths × 2 arms × 5 multipliers = 500 cells. With 13 batches per cell and two pipelines, this gives 6,500 batches and 13,000 rows.
- The four measured exact timings per size average 36.377104 s and 136.954469 s. Charging 250 × (36.377104 + 136.954469) / 3,600 yields **12.036915 h**. Combined: **139.803869 h**.
- At the full exact-attempt allocation, 500 × 1,200 / 3,600 = **166.666667 h**. Adding projected heuristics gives **294.433621 h**. This budget cannot establish when all unmeasured optima would be certified. See `audit/report_checks.log` and `results/task4/exact_timings.json`.

## Limits of verification

**UNVERIFIABLE historical execution details.** Git establishes the frozen file and unchanged published settings. It cannot rule out off-record trial runs, prove machine exclusivity, authenticate the reported calibration warning, or identify the first failed exact process. Per-invocation stdout/stderr, attempt IDs and timestamps tied to input and config hashes would resolve these questions. The numerical failure can be reconstructed, both versions of the builder are available, and the independent checks establish outcomes on the saved data.

**Coverage of certificates.** Seven timing-only ground cells have no sample archive. The 16 full ground results are verified against saved states, formulation, bounds and final master certificates. Their independent verification here did not require a second full QUBO solve. The independent HiGHS solve addresses the continuous reference. The 96 fresh exact solves address the historical reduced endpoints. The ten-instance draft-grid results do not exist. See `results/task4/{ground_states,runs}.csv` and `audit/{highs,endpoints}.log`.

**Code-health scope.** A source search found no NaN-to-zero fill, skipped pytest marker, or optimized-Python launch in the inspected production/test paths. The audit interpreter had `__debug__=True`, optimization level 0. Production integrity gates use Python assertions, which an externally supplied `-O` would disable. Historical validation checks compare random energies at 1e−9 relative and endpoint energies at `rtol=1e−9, atol=1e−4`. The offset repair kept those checks intact. Checkpoint completeness and consistency were directly reconciled across the present CSV, JSON and NPZ files. See `experiments/task4_validate.py:16–32`, `src/exact.py:97–103`, `experiments/run.py:59–67,85–101` and `audit/check_artifacts.py`.


## Commands and evidence log

The commands below reproduce the revision selection, substantive tests, history checks and numerical comparisons, in execution order. The downloaded instruction file was read separately. Scripts under `audit/` contain the actual assertions and the independent formulations. The exact and heuristic production runners were inspected as source. Invoking their normal entry points would write into protected result directories.

**1. Resolve the revision.** In `/workspace/qubo-uc-decomposition`, the first checkout failed with `pathspec 'task4a' did not match`. The local fetch spec tracked only `main`. The explicit ref fetch then succeeded.

```bash
cd /workspace/qubo-uc-decomposition
git status -sb
git branch -av
git log -10 --oneline
git remote -v
git fetch origin && git checkout task4a && git pull && git log -3 --oneline && git merge-base --is-ancestor f28f1d1 HEAD && git status -sb
git ls-remote origin 'refs/heads/*' 'refs/pull/*/head'
git config --get-all remote.origin.fetch && git log origin/main -12 --oneline && git cat-file -t f28f1d1
git fetch origin refs/heads/task4a:refs/remotes/origin/task4a && git checkout -b task4a origin/task4a && git pull origin task4a && git log -3 --oneline && git merge-base --is-ancestor f28f1d1 HEAD && git status -sb
```

The requested three-commit log was:

```text
f28f1d1 Task 4a: complete report and draft-grid projection
3b75f3c Task 4a: complete step 7 smoke and timing runs
9251baa Task 4a: checkpoint complete smoke test
```

**2. Inspect the specification, methods, schemas, tests and reporting code.** The following were among the source reads. The report tables were also checked programmatically against their sources.

```bash
nl -ba reports/task4a.md
nl -ba AGENTS.md && cat docs/stage3_research_question.md docs/stage4_uc_qubo_derivation.md
cat AGENTS.md && cat src/loader.py
nl -ba src/decompose.py && nl -ba experiments/task4_audit.py
nl -ba src/qubo.py | head -330
nl -ba src/solvers.py | tail -185 && nl -ba experiments/task4_validate.py && cat results/task4/numerics.json
```

**3. Run the complete suite and inspect the solve and resume paths.** Audit-owned temp files, disabled bytecode output and the disabled pytest cache kept generated files out of source and test directories. The project environment already contained the dependencies.

```bash
mkdir -p audit && PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /workspace/.cloud-setup/qubo-uc-decomposition/venv/bin/python -m pytest -q -p no:cacheprovider --basetemp=audit/test-tmp > audit/pytest.log 2>&1
nl -ba src/exact.py | tail -245
nl -ba experiments/run.py
nl -ba tests/test_task4.py
git diff 2479206^ 2479206 -- src/qubo.py src/exact.py
nl -ba experiments/calibrate.py | head -125
git log --format='%h %s' -- experiments/calibrate.py
git rev-parse ffd0f93:experiments/solver_config.json HEAD:experiments/solver_config.json
```

**4. Execute independent checks and replay validation.** The following environment export preceded each analysis process. The endpoint replay was launched with an empty `audit/endpoint-replay` directory. To repeat without overwriting evidence, run it in a fresh checkout containing the audit scripts. Checks ran in this launch order. The longer validation processes completed in the background.

```bash
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. PATH=/workspace/.cloud-setup/qubo-uc-decomposition/venv/bin:$PATH
python audit/continuous_highs.py > audit/highs.log 2>&1
python audit/recheck_endpoints.py > audit/endpoints.log 2>&1
python -u audit/check_artifacts.py > audit/artifacts.log 2>&1
git diff --name-status 2479206 HEAD -- results/task4/ground/
git show 2479206:results/task4/exact_timings.json | python -c "import json,sys; print(len(json.load(sys.stdin)))"
rg -n 'except( Exception| BaseException|:)|nan_to_num|fillna\(|PYTHONOPTIMIZE|python[0-9.]* +-O|pytest.mark.skip|importorskip' src experiments tests README.md || true
git diff 5bf4382..HEAD -U0 -- src tests experiments | rg '^[-+].*(rtol|atol|feastol)' | head -60
python -u audit/check_builder.py > audit/builder.log 2>&1
python audit/check_report.py > audit/report_checks.log 2>&1
git log --oneline -- experiments/solver_config.json
git diff --name-status 3b75f3c..f28f1d1 -- results/ experiments/solver_config.json
git rev-parse 9e7601d:experiments/calibrate.py HEAD:experiments/calibrate.py
git diff --numstat 2479206..19ee2af -- results/task4/validation results/task4/ground
timeout 720 python audit/recheck_full.py > audit/full_replay.log 2>&1
git diff --exit-code 2479206 HEAD -- results/task4/validation
git diff --exit-code ffd0f93 HEAD -- experiments/solver_config.json
python -u audit/check_artifacts.py > audit/artifacts.log 2>&1
```

The final artifact pass also reconstructed +ED energy minima from independently optimized hourly dispatch. All test and audit processes exited 0, including the full identity replay before its timeout. Pytest logged 40.73 s. The 96 fresh endpoint certificates sum to 196.25 solver wall-seconds. The complete numerical rerun window was under eight elapsed minutes on this machine.

**5. Check final files and protected paths.**

```bash
head -1 reports/audit_task4a.md
rg -n '^#' reports/audit_task4a.md
wc -l audit/endpoints.log audit/full_replay.log
git diff --exit-code HEAD -- src/ experiments/ tests/ results/ reports/task4a.md
git status -sb
```

The protected-path diff was empty. The working tree shows only the new `audit/` directory and `reports/audit_task4a.md`. No commit, push or PR was made.

