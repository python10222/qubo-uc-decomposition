# AGENTS.md — QUBO unit commitment error decomposition

Instructions for any coding agent working in this repository. Read `docs/stage3_research_question.md` and `docs/stage4_uc_qubo_derivation.md` before writing code; they define the problem and every formula.

## Research question

When solving QUBO-formulated unit commitment problems on 24-hour, 10- and 20-unit OR-LIB benchmarks using quantum and quantum-inspired methods, how much of the optimality gap stems from output discretization, penalty-based constraint enforcement, and solver suboptimality, and how does that attribution shift across varying bit depths, penalty weights, and instance sizes?

## The four costs and the decomposition (do not change these definitions)

- `z_cont`: proven-optimal cost of the preprocessed instance with continuous output.
- `z_disc`: proven-optimal cost of the same instance with each unit's output restricted to its bit grid.
- `z_Q`: true cost of the QUBO ground state (exact on reduced instances only).
- `z_S`: true cost of the best feasible state returned by a heuristic solver.
- Gap terms: `G_disc = z_disc - z_cont`, `G_pen = z_Q - z_disc`, `G_solv = z_S - z_Q`. They must sum to `z_S - z_cont` exactly; assert this in code.
- If a QUBO ground state is infeasible, record `G_pen = NaN` and set an `infeasible_ground_state` flag. Never fold infeasibility into a cost.

## Fixed modelling decisions

1. **Instances.** OR-LIB sets from UnitCommitment.jl: `or-lib/10_0_{1..5}_w` and `or-lib/20_0_{1..5}_w`, 24 hours, one bus. The JSON files are committed in `data/raw/` as either `<name>.json` or `<name>.json.gz` (e.g. `data/raw/10_0_1_w.json`); the loader must accept both, detecting gzip by its first two bytes (0x1f 0x8b) rather than by the file name. Originally from `https://axavier.org/UnitCommitment.jl/0.4/instances/or-lib/<name>.json.gz`. Read them from `data/raw/`; never generate or invent instance data. If a file is missing, stop and report.
   Field mapping (UnitCommitment.jl input format): `Generators` → units with `"Type": "Thermal"`; `Production cost curve (MW)` and `Production cost curve ($)` give a convex piecewise-linear total-cost curve: first MW point = Pmin, last MW point = Pmax, cost at the first point = no-load cost a_i (+ b_i·Pmin from the fit). `Startup costs ($)`/`Startup delays (h)` → use the cheapest category as S_i. `Initial status (h)` > 0 means on at t = 0. `Must run?` = true → fix u_it = 1 in every model and in the QUBO (log it). Demand D_t = `Load (MW)` of the bus (sum over buses if more than one). If any of these fields is time-varying, log it and use it per hour.
2. **Model scope.** Keep: demand balance (≥ demand), output limits, on/off, start-up cost, initial on/off status (needed for the hour-1 start-up term). Drop and list in the run log: minimum up/down times, ramp limits, reserves, network, multiple start-up categories (use the cheapest category's cost). Log every dropped field per instance.
3. **Rounded data and full-range output grids (q = 1 MW).** Round Pmin up, Pmax down, and aggregate demand up to multiples of q. Assert that every rounded Pmin, Pmax, and demand is an integer. `z_cont` is computed on this rounded instance, so all four costs refer to the same data.
   Every unit with Pmax_i > Pmin_i uses exactly B bits, with real step Δ_i = (Pmax_i − Pmin_i)/(2^B − 1). The top level equals Pmax_i exactly. Units with Pmax_i = Pmin_i use B_i = 0 and p_it = Pmin_i·u_it. Never reduce the bit depth of a nonzero-width unit or exclude bit values. In the discrete model use an integer index k: p_it = Pmin_i·u_it + Δ_i·k_it, with 0 ≤ k_it ≤ (2^B − 1)·u_it. Check grid membership using exact arithmetic (`fractions.Fraction` or integers scaled by 2^B − 1), never floating-point equality.
4. **Cost function.** Report the cost form in the raw files. If it is a piecewise-linear curve, fit a convex quadratic a + b·p + c·p² by least squares over its breakpoints (c ≥ 0) and use that same function in every model. Log the fit error per unit. If the curve is linear, set c = 0.
5. **Slack grid and bits per hour.** Set Δ_s = q/(2^B − 1). Since Pmin, Pmax and demand are integers, every output level, demand and surplus is an integer multiple of Δ_s; slack therefore represents every surplus exactly. Use M_t = ceil(log2((Σ_i Pmax_i − D_t)/Δ_s + 1)). Check this lattice property with exact arithmetic. Slack encoding/QUBO construction remains deferred until its task.
6. **Encodings.** `linear` = binary weights 2^k (main). `log` = logarithmic levels after Christeson et al. (secondary; only after the main grid is done).
7. **Penalty types.** `slack` = squared demand penalty with slack bits (main). `unbalanced` = −α·h + β·h² with h = Σp − D, no slack (secondary).

## Solvers

- MILP/MIQP for `z_cont` and `z_disc`: SCIP via `pyscipopt` (handles the quadratic cost). HiGHS (`highspy`) is allowed when c = 0. Require proven optimality; record gap and time.
- Exact QUBO ground state on reduced instances: brute force when n ≤ 22, otherwise SCIP on the QUBO.
- Heuristics: simulated annealing (`dwave-samplers` `SimulatedAnnealingSampler`), simulated bifurcation (`simulated-bifurcation`). QAOA (one library, Qiskit or PennyLane) on reduced instances only, added last.
- Every heuristic run: fixed seed, ≥ 10 seeds per setting, log all solver parameters.
-    - Simulated bifurcation must run in float64. simulated-bifurcation 2.0.0 fails in float64 unless torch's default dtype is set to float64 for the duration of the call and restored afterwards; wrap every SB call this way. Never fall back to float32 silently. Record the dtype in every result row.
   - Record CPU model, thread count and library versions with every timing result.

## Engineering rules

- Python 3.11+, packages from `requirements.txt` only; pin versions in `requirements.lock` after the first successful install.
- Layout: `src/` (loader, models, qubo, solvers, decompose), `tests/`, `experiments/` (configs), `results/` (CSV + JSON, one row per run), `reports/`.
- Tests that must pass before any experiment: (a) energy of the discretized optimum equals `z_disc` to 1e-6 with slack penalties; (b) on a 2-unit, 2-hour instance, brute-force ground state equals `z_disc` when penalties exceed the threshold; (c) the three gap terms sum to the total gap.
- Never report a number you did not compute. If something cannot run (missing package, no internet, timeout), say so in the report and leave the cell empty.
- Each task ends with a short markdown report in `reports/` listing what ran, what failed, and any decision you had to make that this file does not cover.

## Corrections after Task 3 (2 Nov 2026)
- Slack arm: G_pen is either 0 or NaN. Every physically feasible state has energy >= its true cost >= z_disc, and the discretized optimum has energy z_disc, so a feasible ground state has true cost exactly z_disc. In the slack arm, penalty weight affects cost only through infeasibility and solver difficulty.
- The certificate is one-directional: a sample with energy below z_disc proves the ground state is infeasible; finding none proves nothing. Never report G_pen = 0 on that basis; use exact z_Q.
- The estimate lambda2 = b_max/Delta_min underestimates the exact threshold by 4-524x and is not monotone in B (Task 3). Use it only as the unit of scale for penalty grids.
- lambda1 = 2 * max_i(a_i + S_i) in all runs unless a config says otherwise.
- Unbalanced penalty: P_t = -alpha*h_t + beta*h_t^2, h_t = sum_i p_it - D_t, beta = lambda2, alpha = 2*beta*h0, h0 = q = 1 MW. No slack bits.
- Solver pipelines: "raw" = best physically feasible sample as returned. "+ED" = for every sample, keep its commitment u, discard output and slack bits, and solve the exact discretized dispatch for that fixed u (hourly, same grid, proven optimal; cache by (hour, commitment pattern); Task 1's hourly machinery may be reused). If a commitment cannot meet demand in some hour, that sample is infeasible. +ED reuses the same samples as raw. Each pipeline is a separate solver in the decomposition; never mix them.
- Seeds: SA 10 seeds x 100 reads; SB 3 seeds x 128 agents (each seed is a batch). This replaces the >=10-seed rule for SB only.
- Always report z_S - z_disc (penalty + solver combined) and the energy gap E_S - E_Q next to the three terms; both stay defined when G_pen is NaN.
