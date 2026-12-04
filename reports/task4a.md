# Task 4a: solvers and decomposition

Completed 4 December 2026. Task 4a adds certified full-instance ground states, slack and unbalanced QUBOs, frozen SA/SB settings, and separate raw/+ED decompositions. This report uses the saved validation, calibration, smoke-test and timing artifacts. No experiments or calibration were rerun while preparing this report, and no measured results were changed. The draft grid is projected only; it was not run.

## Model and validation

The exact solver uses convex squares of continuous affine variables. This detail matters: directly expanding squares in binary variables permits x²=x simplification and destroys the convex quadratic structure. Startup uses v ≥ u_t−u_(t−1), v ≥ 0; off-unit violations use w ≥ b−u, w ≥ 0. Nonnegative objective coefficients make the epigraphs exact. No lifted binary products or hard physical feasibility constraints are introduced.

Continuous slack preserves the minimum: its minimizer is max(0, surplus). Rounded integer input data and denominator 2^B−1 place every nonnegative surplus on the slack lattice, and construction asserts both this lattice property and the maximum-surplus bound. Pointwise random-state checks retain the original slack bits, since optimizing slack need not preserve an arbitrary slack assignment’s energy.

Full solves adapt Task 1’s certified hourly pattern generation. Pricing finds the exact minimum hourly QUBO energy for each generated commitment pattern, without physical constraints. A master includes exact startup costs and an optimistic unseen-pattern option using certified pricing bounds. An optimal master with no unseen hour proves the full QUBO optimum.

All **96/96 Task 3 threshold endpoints** reproduced the ground-state energy and physical feasibility verdict. Each checked 10,000 random strings. A further 60 full-instance settings checked 600,000 strings, covering all benchmark/calibration/smoke settings. Maximum relative objective discrepancy across all 1,560,000 checks: **9.55e-12**, below 1e-9. Seed: 20261102. Checks call batched QUBO.energy and compare selected vectors with scalar evaluation. Endpoint validation used two independent workers, each with single-threaded SCIP; all measured full-instance/heuristic stages ran serially.

The final strong-penalty 20-unit timing cell initially reached an optimum but stopped at an energy consistency assertion. Naive accumulation of the approximately 3e13 offset caused a 0.0044 absolute discrepancy. Using math.fsum for constant-offset accumulation reduced the relative discrepancy on the saved discrete optimum from 1.53e-9 to 1.83e-10, without changing Q coefficients, the convex exact model, or ground-state decisions. The completed bulk validation sweeps and seven timing certificates were preserved; only the missing eighth solve was resumed. Post-fix verification includes 61 targeted tests and a dedicated large-penalty regression (`numerics_tests.txt`, `numerics.json`). The bulk random checks reported above preceded this numerical-only correction.

Brute-force tests cover a 2-unit, 2-hour instance for both penalties, both direct and hourly exact solvers, random-state identities, feasible slack optimum energy, the decomposition sum, exact dispatch/cache reuse, SB dtype restoration, and timeout handling. The complete regression result is 95 passed in 96.16 s (`results/task4/tests.txt`); the post-fix results are 61 passed in 27.27 s plus the dedicated regression passed in 1.50 s. An independent saved-artifact audit verifies 100 pipeline rows, 50 shared sample batches, 16 ground-state cells, selected-state costs/energies and gap arithmetic (`artifact_audit.json`).

Unbalanced energy is true cost + lambda1·off_bits + lambda2·Σ(h²−2h), with h0=q=1 MW and no slack bits. Variable count is N·T·(1+B) on these benchmarks. Existing must-run substitutions and zero-width-unit rules are preserved. All runs use lambda1=2·max_i(a_i+S_i), except the historical endpoint validation, which reproduces each endpoint’s original weights. lambda2=b_max/Delta_min is used only as a scale, never an exactness claim.

Timing environment: Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz; cgroup CPU quota `200000 100000`; one SCIP/LP thread, one SA thread, two SB threads, OMP/OPENBLAS=1. All numerical computations use float64. Library versions: `{"dimod": "0.12.23", "dwave-samplers": "1.8.0", "numpy": "2.5.4", "pyscipopt": "6.3.0", "scipy": "1.18.1", "simulated-bifurcation": "2.0.0", "torch": "2.15.0+cpu"}`. Every timing retains CPU, threads, versions and dtype; pipeline metadata is separate from sampling metadata.

## Exact-solve timings

Requested order: 10 units then 20; B=4 then B=6; multiplier 1 then 4096. Every full solve has a 1,200-second total wall budget including model construction; each SCIP subproblem receives the remaining budget. After an instance’s first timeout, its remaining larger timing cells are skipped. All eight requested benchmark solves completed optimally; no timeout occurred and no solve was skipped. No incumbent is promoted to an exact ground state. E_Q, feasibility and z_Q stay blank without proven optimality; bounds/incumbents remain in JSON.

| Instance | B | Multiplier | Status | Gap | Wall s | E_Q | Feasible | z_Q |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10_0_1_w | 4 | 1 | optimal | 0 | 32.1679 | 1.89238e+06 | False | 1.88829e+06 |
| 10_0_1_w | 4 | 4096 | optimal | 0 | 25.6178 | 1.89518e+06 | True | 1.89518e+06 |
| 10_0_1_w | 6 | 1 | optimal | 0 | 44.5437 | 1.89349e+06 | False | 1.89312e+06 |
| 10_0_1_w | 6 | 4096 | optimal | 0 | 43.1791 | 1.89395e+06 | True | 1.89395e+06 |
| 20_0_1_w | 4 | 1 | optimal | 0 | 113.676 | 2.90445e+06 | False | 2.90186e+06 |
| 20_0_1_w | 4 | 4096 | optimal | 0 | 107.455 | 2.90733e+06 | True | 2.90733e+06 |
| 20_0_1_w | 6 | 1 | optimal | 0 | 185.637 | 2.9057e+06 | False | 2.90528e+06 |
| 20_0_1_w | 6 | 4096 | optimal | 0 | 141.049 | 2.90644e+06 | True | 2.90644e+06 |

## Predeclared calibration and frozen settings

Calibration: 10_0_1_w, B=4, slack, multiplier 64, seeds 0–2. SA candidates: 1,000 and 10,000 sweeps, 100 reads. SB candidates: ballistic/discrete × heated False/True, 128 agents and max_steps=10,000. Eligibility was declared before execution: maximum of the three seed times × target/source Q nonzero-count ratio (SA) or n² ratio (SB), projected to 20_0_1_w, B=6. Budgets: 120 s/SA seed and 600 s/SB seed. Select the eligible candidate with lowest median best energy. No later tuning.

| Solver | Candidate | Median best energy | Seed times s | Projection factor | Projected s | Eligible |
| --- | --- | --- | --- | --- | --- | --- |
| SA | sweeps1000 | 2.85703e+06 | 6.59179, 6.6541, 7.69782 | 6.06259 | 46.6688 | True |
| SA | sweeps10000 | 2.77688e+06 | 65.2849, 61.3929, 61.6159 | 6.06259 | 395.796 | False |
| SB | ballistic_False | 7.9119e+09 | 82.7446, 81.9428, 87.5244 | 6.1388 | 537.295 | True |
| SB | ballistic_True | 6.67418e+08 | 85.6507, 92.7985, 91.4289 | 6.1388 | 569.672 | True |
| SB | discrete_False | 4.96276e+06 | 85.23, 104.989, 113.256 | 6.1388 | 695.258 | False |
| SB | discrete_True | 3.73613e+08 | 131.628, 115.988, 88.3006 | 6.1388 | 808.039 | False |

Frozen settings (`experiments/solver_config.json`): default SA seeds 0–9 and SB seeds 0–2; the requested smoke test uses seeds 0–2 for both solvers, and the 20-unit timing case uses seed 0 for each.

```json
{
  "SA": {
    "num_reads": 100,
    "num_sweeps": 1000,
    "num_sweeps_per_beta": 1,
    "beta_schedule_type": "geometric",
    "beta_range": null,
    "initial_states_generator": "random",
    "randomize_order": false,
    "proposal_acceptance_criteria": "Metropolis"
  },
  "SB": {
    "agents": 128,
    "max_steps": 10000,
    "mode": "ballistic",
    "heated": true,
    "early_stopping": true,
    "sampling_period": 50,
    "convergence_threshold": 50,
    "timeout": null,
    "best_only": false,
    "verbose": false
  }
}
```

The saved calibration results were validated without rerunning calibration: all 18 sample archives reproduced their recorded best energies, all six candidate medians/projections/eligibility flags matched the predeclared rule, and the frozen settings matched its winners. The discrete unheated run emitted a no-agent-converged warning and returned final-position signs; these returned samples were retained without retries or tuning. All parameters are logged, including resolved SA beta range, SB environment, dtype and seed. The float64 wrapper sets torch’s default dtype for the complete SB call and restores it in finally. No float32 fallback is permitted.

| Solver | Candidate | Seed | Best energy | Wall s |
| --- | --- | --- | --- | --- |
| SA | sweeps10000 | 0 | 2.70041e+06 | 65.2849 |
| SA | sweeps10000 | 1 | 2.77995e+06 | 61.3929 |
| SA | sweeps10000 | 2 | 2.77688e+06 | 61.6159 |
| SA | sweeps1000 | 0 | 2.85703e+06 | 6.59179 |
| SA | sweeps1000 | 1 | 2.87376e+06 | 6.6541 |
| SA | sweeps1000 | 2 | 2.83356e+06 | 7.69782 |
| SB | ballistic_False | 0 | 7.9119e+09 | 82.7446 |
| SB | ballistic_False | 1 | 7.92e+09 | 81.9428 |
| SB | ballistic_False | 2 | 7.90348e+09 | 87.5244 |
| SB | ballistic_True | 0 | 6.67418e+08 | 85.6507 |
| SB | ballistic_True | 1 | 6.81846e+08 | 92.7985 |
| SB | ballistic_True | 2 | 6.58889e+08 | 91.4289 |
| SB | discrete_False | 0 | 5.77154e+06 | 85.23 |
| SB | discrete_False | 1 | 4.96276e+06 | 104.989 |
| SB | discrete_False | 2 | 4.9389e+06 | 113.256 |
| SB | discrete_True | 0 | 3.49265e+08 | 131.628 |
| SB | discrete_True | 1 | 3.73613e+08 | 115.988 |
| SB | discrete_True | 2 | 5.82777e+08 | 88.3006 |

## Smoke-test decomposition

Raw selects the lowest true cost among physically feasible returned samples. +ED uses the identical batch, keeps commitments, discards output/slack bits and solves exact discretized hourly dispatch. Its cache belongs to an instance/B and is keyed by (hour, commitment pattern); insufficient capacity makes a commitment infeasible, while an unproven dispatch raises an error. Full-schedule evaluation restores startup costs. Pipelines are never mixed.

E_S is the minimum energy among each pipeline’s output states, independently of the state attaining z_S. If every +ED commitment is infeasible it has no output state, so E_S is also blank. The sample-below-z_disc flag examines the shared original batch. Only slack gives an infeasibility certificate; unbalanced penalties can put feasible energies below z_disc. Certificates are cross-checked against exact grounds when available; absence of a certificate proves nothing.

Undefined G_pen uses JSON null / blank CSV cells (NaN semantics). For a feasible slack ground state G_pen is exactly zero. G_solv is the defined true-cost difference z_S−z_Q when those costs exist; it may be negative for unbalanced penalties. If the ground is physically infeasible, G_pen is undefined and the three-term attribution is not interpreted as a valid physical decomposition. The sum is asserted whenever all three terms are defined. z_S−z_disc and E_S−E_Q remain available independently when their endpoints exist.

The table reports every seed separately for 10_0_1_w, B={3,4}, both penalties and multipliers {8,512}. Feasibility rates count all 100 SA reads or 128 SB agents, including +ED failures. True/False flags are copied from the saved per-run results. A dash means undefined, not zero; no_feasible_sample=True leaves z_S and G_solv undefined. The two pipelines reuse each batch and are reported separately.

Across all 50 batches including the 20-unit timing run, raw had no feasible sample in 50; +ED had none in 25. +ED recovered a feasible result in 25 batches with no feasible raw sample, using no additional heuristic samples.

| B | Penalty | Mult | Solver | Pipeline | Seed | G_disc | G_pen | G_solv | z_S−z_disc | E_S−E_Q | Feasibility rate | infeasible_ground_state | no_feasible_sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | slack | 8 | SA | +ED | 0 | 3181.6 | — | 107312 | 104931 | 106517 | 0.04 | True | False |
| 3 | slack | 8 | SA | +ED | 1 | 3181.6 | — | 108977 | 106596 | 108183 | 0.09 | True | False |
| 3 | slack | 8 | SA | +ED | 2 | 3181.6 | — | 115487 | 113106 | 114692 | 0.07 | True | False |
| 3 | slack | 8 | SA | raw | 0 | 3181.6 | — | — | — | 442541 | 0 | True | True |
| 3 | slack | 8 | SA | raw | 1 | 3181.6 | — | — | — | 454922 | 0 | True | True |
| 3 | slack | 8 | SA | raw | 2 | 3181.6 | — | — | — | 464133 | 0 | True | True |
| 3 | slack | 8 | SB | +ED | 0 | 3181.6 | — | 111037 | 108656 | 110243 | 0.117188 | True | False |
| 3 | slack | 8 | SB | +ED | 1 | 3181.6 | — | 111244 | 108863 | 110449 | 0.117188 | True | False |
| 3 | slack | 8 | SB | +ED | 2 | 3181.6 | — | 108587 | 106206 | 107793 | 0.109375 | True | False |
| 3 | slack | 8 | SB | raw | 0 | 3181.6 | — | — | — | 3.16826e+07 | 0 | True | True |
| 3 | slack | 8 | SB | raw | 1 | 3181.6 | — | — | — | 3.18673e+07 | 0 | True | True |
| 3 | slack | 8 | SB | raw | 2 | 3181.6 | — | — | — | 3.16783e+07 | 0 | True | True |
| 3 | slack | 512 | SA | +ED | 0 | 3181.6 | 0 | — | — | — | 0 | False | True |
| 3 | slack | 512 | SA | +ED | 1 | 3181.6 | 0 | — | — | — | 0 | False | True |
| 3 | slack | 512 | SA | +ED | 2 | 3181.6 | 0 | — | — | — | 0 | False | True |
| 3 | slack | 512 | SA | raw | 0 | 3181.6 | 0 | — | — | 960469 | 0 | False | True |
| 3 | slack | 512 | SA | raw | 1 | 3181.6 | 0 | — | — | 981607 | 0 | False | True |
| 3 | slack | 512 | SA | raw | 2 | 3181.6 | 0 | — | — | 975951 | 0 | False | True |
| 3 | slack | 512 | SB | +ED | 0 | 3181.6 | 0 | 104468 | 104468 | 104468 | 0.015625 | False | False |
| 3 | slack | 512 | SB | +ED | 1 | 3181.6 | 0 | 116175 | 116175 | 116175 | 0.0234375 | False | False |
| 3 | slack | 512 | SB | +ED | 2 | 3181.6 | 0 | 114625 | 114625 | 114625 | 0.015625 | False | False |
| 3 | slack | 512 | SB | raw | 0 | 3181.6 | 0 | — | — | 2.00561e+09 | 0 | False | True |
| 3 | slack | 512 | SB | raw | 1 | 3181.6 | 0 | — | — | 2.04145e+09 | 0 | False | True |
| 3 | slack | 512 | SB | raw | 2 | 3181.6 | 0 | — | — | 1.95183e+09 | 0 | False | True |
| 3 | unbalanced | 8 | SA | +ED | 0 | 3181.6 | — | 95612.7 | 94366.7 | 94445.8 | 0.01 | True | False |
| 3 | unbalanced | 8 | SA | +ED | 1 | 3181.6 | — | 106106 | 104860 | 106638 | 0.01 | True | False |
| 3 | unbalanced | 8 | SA | +ED | 2 | 3181.6 | — | — | — | — | 0 | True | True |
| 3 | unbalanced | 8 | SA | raw | 0 | 3181.6 | — | — | — | 326756 | 0 | True | True |
| 3 | unbalanced | 8 | SA | raw | 1 | 3181.6 | — | — | — | 347971 | 0 | True | True |
| 3 | unbalanced | 8 | SA | raw | 2 | 3181.6 | — | — | — | 361888 | 0 | True | True |
| 3 | unbalanced | 8 | SB | +ED | 0 | 3181.6 | — | — | — | — | 0 | True | True |
| 3 | unbalanced | 8 | SB | +ED | 1 | 3181.6 | — | — | — | — | 0 | True | True |
| 3 | unbalanced | 8 | SB | +ED | 2 | 3181.6 | — | 113354 | 112108 | 111963 | 0.0078125 | True | False |
| 3 | unbalanced | 8 | SB | raw | 0 | 3181.6 | — | — | — | 5.30112e+06 | 0 | True | True |
| 3 | unbalanced | 8 | SB | raw | 1 | 3181.6 | — | — | — | 5.4666e+06 | 0 | True | True |
| 3 | unbalanced | 8 | SB | raw | 2 | 3181.6 | — | — | — | 5.33111e+06 | 0 | True | True |
| 3 | unbalanced | 512 | SA | +ED | 0 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SA | +ED | 1 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SA | +ED | 2 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SA | raw | 0 | 3181.6 | 10029.2 | — | — | 1.14291e+06 | 0 | False | True |
| 3 | unbalanced | 512 | SA | raw | 1 | 3181.6 | 10029.2 | — | — | 1.16467e+06 | 0 | False | True |
| 3 | unbalanced | 512 | SA | raw | 2 | 3181.6 | 10029.2 | — | — | 1.18008e+06 | 0 | False | True |
| 3 | unbalanced | 512 | SB | +ED | 0 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SB | +ED | 1 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SB | +ED | 2 | 3181.6 | 10029.2 | — | — | — | 0 | False | True |
| 3 | unbalanced | 512 | SB | raw | 0 | 3181.6 | 10029.2 | — | — | 3.1644e+08 | 0 | False | True |
| 3 | unbalanced | 512 | SB | raw | 1 | 3181.6 | 10029.2 | — | — | 3.07209e+08 | 0 | False | True |
| 3 | unbalanced | 512 | SB | raw | 2 | 3181.6 | 10029.2 | — | — | 3.20796e+08 | 0 | False | True |
| 4 | slack | 8 | SA | +ED | 0 | 1413.38 | — | 106510 | 105361 | 106131 | 0.06 | True | False |
| 4 | slack | 8 | SA | +ED | 1 | 1413.38 | — | 112829 | 111680 | 112450 | 0.02 | True | False |
| 4 | slack | 8 | SA | +ED | 2 | 1413.38 | — | 110047 | 108898 | 109668 | 0.02 | True | False |
| 4 | slack | 8 | SA | raw | 0 | 1413.38 | — | — | — | 563402 | 0 | True | True |
| 4 | slack | 8 | SA | raw | 1 | 1413.38 | — | — | — | 551324 | 0 | True | True |
| 4 | slack | 8 | SA | raw | 2 | 1413.38 | — | — | — | 542109 | 0 | True | True |
| 4 | slack | 8 | SB | +ED | 0 | 1413.38 | — | 114758 | 113609 | 114379 | 0.195312 | True | False |
| 4 | slack | 8 | SB | +ED | 1 | 1413.38 | — | 120104 | 118955 | 119725 | 0.117188 | True | False |
| 4 | slack | 8 | SB | +ED | 2 | 1413.38 | — | 115496 | 114347 | 115117 | 0.179688 | True | False |
| 4 | slack | 8 | SB | raw | 0 | 1413.38 | — | — | — | 8.21847e+07 | 0 | True | True |
| 4 | slack | 8 | SB | raw | 1 | 1413.38 | — | — | — | 8.44842e+07 | 0 | True | True |
| 4 | slack | 8 | SB | raw | 2 | 1413.38 | — | — | — | 8.61599e+07 | 0 | True | True |
| 4 | slack | 512 | SA | +ED | 0 | 1413.38 | 0 | — | — | — | 0 | False | True |
| 4 | slack | 512 | SA | +ED | 1 | 1413.38 | 0 | — | — | — | 0 | False | True |
| 4 | slack | 512 | SA | +ED | 2 | 1413.38 | 0 | — | — | — | 0 | False | True |
| 4 | slack | 512 | SA | raw | 0 | 1413.38 | 0 | — | — | 1.0466e+06 | 0 | False | True |
| 4 | slack | 512 | SA | raw | 1 | 1413.38 | 0 | — | — | 1.12901e+06 | 0 | False | True |
| 4 | slack | 512 | SA | raw | 2 | 1413.38 | 0 | — | — | 1.12934e+06 | 0 | False | True |
| 4 | slack | 512 | SB | +ED | 0 | 1413.38 | 0 | 111335 | 111335 | 111335 | 0.125 | False | False |
| 4 | slack | 512 | SB | +ED | 1 | 1413.38 | 0 | 113886 | 113886 | 113886 | 0.0703125 | False | False |
| 4 | slack | 512 | SB | +ED | 2 | 1413.38 | 0 | 116557 | 116557 | 116557 | 0.0703125 | False | False |
| 4 | slack | 512 | SB | raw | 0 | 1413.38 | 0 | — | — | 5.17734e+09 | 0 | False | True |
| 4 | slack | 512 | SB | raw | 1 | 1413.38 | 0 | — | — | 5.35632e+09 | 0 | False | True |
| 4 | slack | 512 | SB | raw | 2 | 1413.38 | 0 | — | — | 5.27891e+09 | 0 | False | True |
| 4 | unbalanced | 8 | SA | +ED | 0 | 1413.38 | — | 104347 | 104465 | 105545 | 0.01 | True | False |
| 4 | unbalanced | 8 | SA | +ED | 1 | 1413.38 | — | — | — | — | 0 | True | True |
| 4 | unbalanced | 8 | SA | +ED | 2 | 1413.38 | — | — | — | — | 0 | True | True |
| 4 | unbalanced | 8 | SA | raw | 0 | 1413.38 | — | — | — | 450570 | 0 | True | True |
| 4 | unbalanced | 8 | SA | raw | 1 | 1413.38 | — | — | — | 464792 | 0 | True | True |
| 4 | unbalanced | 8 | SA | raw | 2 | 1413.38 | — | — | — | 469317 | 0 | True | True |
| 4 | unbalanced | 8 | SB | +ED | 0 | 1413.38 | — | — | — | — | 0 | True | True |
| 4 | unbalanced | 8 | SB | +ED | 1 | 1413.38 | — | 119665 | 119782 | 120826 | 0.0078125 | True | False |
| 4 | unbalanced | 8 | SB | +ED | 2 | 1413.38 | — | 115629 | 115746 | 117364 | 0.0078125 | True | False |
| 4 | unbalanced | 8 | SB | raw | 0 | 1413.38 | — | — | — | 1.57101e+07 | 0 | True | True |
| 4 | unbalanced | 8 | SB | raw | 1 | 1413.38 | — | — | — | 1.60211e+07 | 0 | True | True |
| 4 | unbalanced | 8 | SB | raw | 2 | 1413.38 | — | — | — | 1.62011e+07 | 0 | True | True |
| 4 | unbalanced | 512 | SA | +ED | 0 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SA | +ED | 1 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SA | +ED | 2 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SA | raw | 0 | 1413.38 | 6122.56 | — | — | 1.31986e+06 | 0 | False | True |
| 4 | unbalanced | 512 | SA | raw | 1 | 1413.38 | 6122.56 | — | — | 1.29e+06 | 0 | False | True |
| 4 | unbalanced | 512 | SA | raw | 2 | 1413.38 | 6122.56 | — | — | 1.2912e+06 | 0 | False | True |
| 4 | unbalanced | 512 | SB | +ED | 0 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SB | +ED | 1 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SB | +ED | 2 | 1413.38 | 6122.56 | — | — | — | 0 | False | True |
| 4 | unbalanced | 512 | SB | raw | 0 | 1413.38 | 6122.56 | — | — | 9.97011e+08 | 0 | False | True |
| 4 | unbalanced | 512 | SB | raw | 1 | 1413.38 | 6122.56 | — | — | 9.44198e+08 | 0 | False | True |
| 4 | unbalanced | 512 | SB | raw | 2 | 1413.38 | 6122.56 | — | — | 9.66629e+08 | 0 | False | True |

## Per-run times by instance size and B

Times are seconds. Each batch is sampled once and reused by both pipelines: adding both total_seconds columns would double-count sampling. +ED caching spans batches within a cell, so later seeds can be cheaper. Exact solve times above include model construction; sampling includes BQM/dense-matrix preparation. Full-QUBO construction, metadata serialization and CSV export are outside these timings.

| Instance | B | Penalty | Mult | Solver | Seed | Sampling s | Raw s | +ED s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10_0_1_w | 3 | slack | 8 | SA | 0 | 3.79672 | 0.525781 | 6.36284 |
| 10_0_1_w | 3 | slack | 8 | SA | 1 | 3.87866 | 0.552748 | 9.61373 |
| 10_0_1_w | 3 | slack | 8 | SA | 2 | 4.12101 | 0.53341 | 6.34 |
| 10_0_1_w | 3 | slack | 8 | SB | 0 | 53.906 | 0.816925 | 9.42651 |
| 10_0_1_w | 3 | slack | 8 | SB | 1 | 63.2102 | 0.710052 | 8.71217 |
| 10_0_1_w | 3 | slack | 8 | SB | 2 | 46.0093 | 0.756586 | 6.86119 |
| 10_0_1_w | 3 | slack | 512 | SA | 0 | 4.10312 | 0.594801 | 0.121922 |
| 10_0_1_w | 3 | slack | 512 | SA | 1 | 4.09621 | 0.600535 | 0.114465 |
| 10_0_1_w | 3 | slack | 512 | SA | 2 | 4.0753 | 0.597628 | 0.114082 |
| 10_0_1_w | 3 | slack | 512 | SB | 0 | 45.7537 | 0.796744 | 2.872 |
| 10_0_1_w | 3 | slack | 512 | SB | 1 | 66.2158 | 0.751179 | 2.48363 |
| 10_0_1_w | 3 | slack | 512 | SB | 2 | 47.7832 | 0.769818 | 1.80908 |
| 10_0_1_w | 3 | unbalanced | 8 | SA | 0 | 2.55983 | 0.430255 | 1.35211 |
| 10_0_1_w | 3 | unbalanced | 8 | SA | 1 | 2.50913 | 0.404674 | 1.33516 |
| 10_0_1_w | 3 | unbalanced | 8 | SA | 2 | 2.32758 | 0.381079 | 0.10008 |
| 10_0_1_w | 3 | unbalanced | 8 | SB | 0 | 30.2508 | 0.476862 | 0.12722 |
| 10_0_1_w | 3 | unbalanced | 8 | SB | 1 | 30.9101 | 0.480584 | 0.128436 |
| 10_0_1_w | 3 | unbalanced | 8 | SB | 2 | 35.2237 | 0.483391 | 1.21998 |
| 10_0_1_w | 3 | unbalanced | 512 | SA | 0 | 1.90464 | 0.386214 | 0.0967944 |
| 10_0_1_w | 3 | unbalanced | 512 | SA | 1 | 1.86519 | 0.389877 | 0.0966948 |
| 10_0_1_w | 3 | unbalanced | 512 | SA | 2 | 1.89707 | 0.38859 | 0.0964595 |
| 10_0_1_w | 3 | unbalanced | 512 | SB | 0 | 30.6065 | 0.497427 | 0.125878 |
| 10_0_1_w | 3 | unbalanced | 512 | SB | 1 | 32.3009 | 0.490216 | 0.124492 |
| 10_0_1_w | 3 | unbalanced | 512 | SB | 2 | 33.966 | 0.624614 | 0.127407 |
| 10_0_1_w | 4 | slack | 8 | SA | 0 | 5.62228 | 0.769527 | 11.47 |
| 10_0_1_w | 4 | slack | 8 | SA | 1 | 5.72399 | 0.867283 | 3.4871 |
| 10_0_1_w | 4 | slack | 8 | SA | 2 | 5.8758 | 0.805097 | 3.45818 |
| 10_0_1_w | 4 | slack | 8 | SB | 0 | 76.4758 | 1.05018 | 15.8011 |
| 10_0_1_w | 4 | slack | 8 | SB | 1 | 73.1884 | 1.21573 | 8.93463 |
| 10_0_1_w | 4 | slack | 8 | SB | 2 | 115.797 | 1.03988 | 10.9176 |
| 10_0_1_w | 4 | slack | 512 | SA | 0 | 5.62631 | 0.967879 | 0.128126 |
| 10_0_1_w | 4 | slack | 512 | SA | 1 | 5.69648 | 0.786417 | 0.112601 |
| 10_0_1_w | 4 | slack | 512 | SA | 2 | 5.59311 | 0.807834 | 0.118988 |
| 10_0_1_w | 4 | slack | 512 | SB | 0 | 120.115 | 1.13294 | 13.9056 |
| 10_0_1_w | 4 | slack | 512 | SB | 1 | 125.451 | 1.09475 | 4.39958 |
| 10_0_1_w | 4 | slack | 512 | SB | 2 | 122.299 | 1.071 | 4.18122 |
| 10_0_1_w | 4 | unbalanced | 8 | SA | 0 | 3.79029 | 0.611867 | 2.52407 |
| 10_0_1_w | 4 | unbalanced | 8 | SA | 1 | 4.20937 | 0.672255 | 0.10964 |
| 10_0_1_w | 4 | unbalanced | 8 | SA | 2 | 3.72843 | 0.57633 | 0.115652 |
| 10_0_1_w | 4 | unbalanced | 8 | SB | 0 | 86.9837 | 0.712006 | 0.146988 |
| 10_0_1_w | 4 | unbalanced | 8 | SB | 1 | 75.1623 | 0.722713 | 1.83235 |
| 10_0_1_w | 4 | unbalanced | 8 | SB | 2 | 74.131 | 0.749543 | 2.25327 |
| 10_0_1_w | 4 | unbalanced | 512 | SA | 0 | 2.97341 | 0.557927 | 0.108172 |
| 10_0_1_w | 4 | unbalanced | 512 | SA | 1 | 3.23493 | 0.568532 | 0.1174 |
| 10_0_1_w | 4 | unbalanced | 512 | SA | 2 | 2.98426 | 0.590727 | 0.111846 |
| 10_0_1_w | 4 | unbalanced | 512 | SB | 0 | 45.479 | 0.850064 | 0.154573 |
| 10_0_1_w | 4 | unbalanced | 512 | SB | 1 | 46.4719 | 0.741499 | 0.140744 |
| 10_0_1_w | 4 | unbalanced | 512 | SB | 2 | 68.0836 | 0.923 | 0.161457 |
| 20_0_1_w | 6 | slack | 4096 | SA | 0 | 37.9391 | 4.32906 | 0.23889 |
| 20_0_1_w | 6 | slack | 4096 | SB | 0 | 688.945 | 5.47458 | 102.417 |

| Solver | Calibration projection s | Measured 20-unit sampling s | Actual/projected |
| --- | --- | --- | --- |
| SA | 46.6688 | 37.9391 | 0.812944 |
| SB | 569.672 | 688.945 | 1.20937 |

The calibration budgets apply to the predeclared projection used for selection, not a runtime cutoff. The final timing case also uses multiplier 4096 rather than calibration multiplier 64. Observed overruns are retained without retries or tuning. The draft-grid projection below uses the measured 20-unit timing, not the calibration projection.

## Draft-grid wall-time projection — not executed

The unchanged grid is all 10 instances × B={2,3,4,5,6} × {slack,unbalanced} × multipliers {1,8,64,512,4096}: **500 cells**. SA uses 10 seeds and SB 3: **5,000 SA batches + 1,500 SB batches**, producing **13,000 raw/+ED rows**, plus **500 exact ground solves**. Sampling is counted once per shared batch.

Assumptions: serial execution on the measured machine; one SCIP/SA thread, two SB threads. For each size use measured slack B=4 (10 units) or B=6 (20 units) mean seed times. Scale SA by Q nonzeros, SB by n², and +ED by discrete-level count. Copy that size’s anchor to its five instances and all multipliers. This is an extrapolation, particularly for unmeasured penalties/B, early stopping, commitment feasibility and dispatch-cache hit rates. Exact search complexity has no reliable polynomial scaling, so its planning estimate uses mean attempted benchmark times separately by size (250 cells each). Unbalanced exact costs and other instances remain uncertain.

| Units | Solver incl. raw/+ED | Projected hours |
| --- | --- | --- |
| 10 | SA | 7.46371 |
| 10 | SB | 22.5373 |
| 20 | SA | 16.3711 |
| 20 | SB | 81.3949 |

Projected heuristic/postprocessing wall time: **127.767 h**. Exact-attempt estimate: **12.037 h**. Combined planning estimate: **139.804 h**. Allocating the full 1,200 seconds to all 500 exact attempts gives **166.667 h** for exact attempts, or **294.434 h** including heuristics. Neither estimate guarantees a proof for every unmeasured cell; the time to certify the entire grid remains unknown. Skipped cells are not counted as zero-time solves. No draft-grid cells or additional tuning were run.

## Reproduction and artifacts

Run the commands in README with the pinned environment. Calibration refuses to retune after freezing. The runner checkpoints grounds, sample archives and pipeline rows atomically and resumes completed work. `runs.csv` has one row per pipeline/seed; `ground_states.csv` has one row per ground cell. JSON retains exact certificates, incumbent diagnostics, selected states, preprocessing audits and complete timing metadata.
