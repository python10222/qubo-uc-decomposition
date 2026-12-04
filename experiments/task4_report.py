"""Render measured artifacts and project the unchanged draft grid; never run it."""
from collections import defaultdict
import json
import statistics as stats
from src.loader import load_all
from src.qubo import build_qubo
from experiments.feasibility import estimates,save
from experiments.run import OUT,ROOT


def fmt(v):
    if v is None: return '—'
    if isinstance(v,float): return f'{v:.6g}'
    return str(v)


def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(fmt,r))+' |' for r in rows])


def mean(rows,key):
    values=[r[key] for r in rows if r.get(key) is not None]
    return stats.mean(values) if values else None


def main():
    runs=[json.loads(p.read_text()) for p in sorted((OUT/'runs').glob('*.json'))]
    endpoints=[json.loads(p.read_text()) for p in (OUT/'validation').glob('*_threshold_*.json')]
    identities=json.loads((OUT/'validation/full_identity.json').read_text())
    calibration=json.loads((OUT/'calibration/table.json').read_text())
    exact=json.loads((OUT/'exact_timings.json').read_text())
    frozen=json.loads((ROOT/'experiments/solver_config.json').read_text())
    audit=json.loads((OUT/'artifact_audit.json').read_text())
    assert len(runs)==100 and len(endpoints)==96 and len(identities)==60
    assert len(calibration)==6 and len(exact)==8 and audit['status']=='passed'
    meta=runs[0]['metadata']; maximum=max(r['max_relative_error'] for r in endpoints+identities)
    sections=['# Task 4a: solvers and decomposition',
      'Completed 4 December 2026. Task 4a adds certified full-instance ground states, slack and unbalanced QUBOs, frozen SA/SB settings, and separate raw/+ED decompositions. This report uses the saved validation, calibration, smoke-test and timing artifacts. No experiments or calibration were rerun while preparing this report, and no measured results were changed. The draft grid is projected only; it was not run.',
      '## Model and validation',
      'The exact solver uses convex squares of continuous affine variables. This detail matters: directly expanding squares in binary variables permits x²=x simplification and destroys the convex quadratic structure. Startup uses v ≥ u_t−u_(t−1), v ≥ 0; off-unit violations use w ≥ b−u, w ≥ 0. Nonnegative objective coefficients make the epigraphs exact. No lifted binary products or hard physical feasibility constraints are introduced.',
      'Continuous slack preserves the minimum: its minimizer is max(0, surplus). Rounded integer input data and denominator 2^B−1 place every nonnegative surplus on the slack lattice, and construction asserts both this lattice property and the maximum-surplus bound. Pointwise random-state checks retain the original slack bits, since optimizing slack need not preserve an arbitrary slack assignment’s energy.',
      'Full solves adapt Task 1’s certified hourly pattern generation. Pricing finds the exact minimum hourly QUBO energy for each generated commitment pattern, without physical constraints. A master includes exact startup costs and an optimistic unseen-pattern option using certified pricing bounds. An optimal master with no unseen hour proves the full QUBO optimum.',
      f'All **96/96 Task 3 threshold endpoints** reproduced the ground-state energy and physical feasibility verdict. Each checked 10,000 random strings. A further 60 full-instance settings checked 600,000 strings, covering all benchmark/calibration/smoke settings. Maximum relative objective discrepancy across all 1,560,000 checks: **{maximum:.3g}**, below 1e-9. Seed: 20261102. Checks call batched QUBO.energy and compare selected vectors with scalar evaluation. Endpoint validation used two independent workers, each with single-threaded SCIP; all measured full-instance/heuristic stages ran serially.',
      'The final strong-penalty 20-unit timing cell initially reached an optimum but stopped at an energy consistency assertion. Naive accumulation of the approximately 3e13 offset caused a 0.0044 absolute discrepancy. Using math.fsum for constant-offset accumulation reduced the relative discrepancy on the saved discrete optimum from 1.53e-9 to 1.83e-10, without changing Q coefficients, the convex exact model, or ground-state decisions. The completed bulk validation sweeps and seven timing certificates were preserved; only the missing eighth solve was resumed. Post-fix verification includes 61 targeted tests and a dedicated large-penalty regression (`numerics_tests.txt`, `numerics.json`). The bulk random checks reported above preceded this numerical-only correction.',
      'Brute-force tests cover a 2-unit, 2-hour instance for both penalties, both direct and hourly exact solvers, random-state identities, feasible slack optimum energy, the decomposition sum, exact dispatch/cache reuse, SB dtype restoration, and timeout handling. The complete regression result is 95 passed in 96.16 s (`results/task4/tests.txt`); the post-fix results are 61 passed in 27.27 s plus the dedicated regression passed in 1.50 s. An independent saved-artifact audit verifies 100 pipeline rows, 50 shared sample batches, 16 ground-state cells, selected-state costs/energies and gap arithmetic (`artifact_audit.json`).',
      'Unbalanced energy is true cost + lambda1·off_bits + lambda2·Σ(h²−2h), with h0=q=1 MW and no slack bits. Variable count is N·T·(1+B) on these benchmarks. Existing must-run substitutions and zero-width-unit rules are preserved. All runs use lambda1=2·max_i(a_i+S_i), except the historical endpoint validation, which reproduces each endpoint’s original weights. lambda2=b_max/Delta_min is used only as a scale, never an exactness claim.',
      f'Timing environment: {meta["cpu_model"]}; cgroup CPU quota `{meta.get("cpu_quota")}`; one SCIP/LP thread, one SA thread, two SB threads, OMP/OPENBLAS=1. All numerical computations use float64. Library versions: `{json.dumps(meta["libraries"],sort_keys=True)}`. Every timing retains CPU, threads, versions and dtype; pipeline metadata is separate from sampling metadata.',
      '## Exact-solve timings',
      'Requested order: 10 units then 20; B=4 then B=6; multiplier 1 then 4096. Every full solve has a 1,200-second total wall budget including model construction; each SCIP subproblem receives the remaining budget. After an instance’s first timeout, its remaining larger timing cells are skipped. All eight requested benchmark solves completed optimally; no timeout occurred and no solve was skipped. No incumbent is promoted to an exact ground state. E_Q, feasibility and z_Q stay blank without proven optimality; bounds/incumbents remain in JSON.',
      table(['Instance','B','Multiplier','Status','Gap','Wall s','E_Q','Feasible','z_Q'],[[r['instance'],r['B'],r['lambda2_multiplier'],r['status'],r.get('gap'),r.get('wall_seconds'),r.get('E_Q'),r.get('feasible'),r.get('z_Q')] for r in exact]),
      '## Predeclared calibration and frozen settings',
      'Calibration: 10_0_1_w, B=4, slack, multiplier 64, seeds 0–2. SA candidates: 1,000 and 10,000 sweeps, 100 reads. SB candidates: ballistic/discrete × heated False/True, 128 agents and max_steps=10,000. Eligibility was declared before execution: maximum of the three seed times × target/source Q nonzero-count ratio (SA) or n² ratio (SB), projected to 20_0_1_w, B=6. Budgets: 120 s/SA seed and 600 s/SB seed. Select the eligible candidate with lowest median best energy. No later tuning.',
      table(['Solver','Candidate','Median best energy','Seed times s','Projection factor','Projected s','Eligible'],[[r['solver'],r['candidate'],r['median_best_energy'],', '.join(fmt(v) for v in r['seed_seconds']),r['projection_ratio'],r['projected_seconds'],r['eligible']] for r in calibration]),
      'Frozen settings (`experiments/solver_config.json`): default SA seeds 0–9 and SB seeds 0–2; the requested smoke test uses seeds 0–2 for both solvers, and the 20-unit timing case uses seed 0 for each.\n\n```json\n'+json.dumps(frozen['settings'],indent=2)+'\n```',
      'The saved calibration results were validated without rerunning calibration: all 18 sample archives reproduced their recorded best energies, all six candidate medians/projections/eligibility flags matched the predeclared rule, and the frozen settings matched its winners. The discrete unheated run emitted a no-agent-converged warning and returned final-position signs; these returned samples were retained without retries or tuning. All parameters are logged, including resolved SA beta range, SB environment, dtype and seed. The float64 wrapper sets torch’s default dtype for the complete SB call and restores it in finally. No float32 fallback is permitted.',
      table(['Solver','Candidate','Seed','Best energy','Wall s'],[[r['solver'],r['candidate'],r['seed'],r['best_energy'],r['wall_seconds']] for r in [json.loads(p.read_text()) for p in sorted((OUT/'calibration').glob('*_[012].json'))]]),
      '## Smoke-test decomposition',
      'Raw selects the lowest true cost among physically feasible returned samples. +ED uses the identical batch, keeps commitments, discards output/slack bits and solves exact discretized hourly dispatch. Its cache belongs to an instance/B and is keyed by (hour, commitment pattern); insufficient capacity makes a commitment infeasible, while an unproven dispatch raises an error. Full-schedule evaluation restores startup costs. Pipelines are never mixed.',
      'E_S is the minimum energy among each pipeline’s output states, independently of the state attaining z_S. If every +ED commitment is infeasible it has no output state, so E_S is also blank. The sample-below-z_disc flag examines the shared original batch. Only slack gives an infeasibility certificate; unbalanced penalties can put feasible energies below z_disc. Certificates are cross-checked against exact grounds when available; absence of a certificate proves nothing.',
      'An infeasible ground state leaves G_pen and G_solv undefined (None in code, null in JSON, empty in CSV). For a feasible slack ground state G_pen is exactly zero. When the ground state and solver sample are feasible, G_solv is z_S−z_Q and may be negative for unbalanced penalties. The sum is asserted whenever all three terms are defined. z_S−z_disc and E_S−E_Q remain available independently when their endpoints exist.',
      'The table reports every seed separately for 10_0_1_w, B={3,4}, both penalties and multipliers {8,512}. Feasibility rates count all 100 SA reads or 128 SB agents, including +ED failures. True/False flags are copied from the saved per-run results. A dash means undefined, not zero; no_feasible_sample=True leaves z_S and G_solv undefined. The two pipelines reuse each batch and are reported separately.'
    ]
    raw=[r for r in runs if r['pipeline']=='raw']; ed=[r for r in runs if r['pipeline']=='+ED']
    ed_by_archive={r['sample_archive']:r for r in ed}
    recovered=sum(r['no_feasible_sample'] and not ed_by_archive[r['sample_archive']]['no_feasible_sample'] for r in raw)
    sections.append(f"Across all 50 batches including the 20-unit timing run, raw had no feasible sample in {sum(r['no_feasible_sample'] for r in raw)}; +ED had none in {sum(r['no_feasible_sample'] for r in ed)}. +ED recovered a feasible result in {recovered} batches with no feasible raw sample, using no additional heuristic samples.")
    columns=['B','penalty','lambda2_multiplier','solver','pipeline','seed','G_disc','G_pen','G_solv','combined_gap','energy_gap','feasibility_rate','infeasible_ground_state','no_feasible_sample']
    headers=['B','Penalty','Mult','Solver','Pipeline','Seed','G_disc','G_pen','G_solv','z_S−z_disc','E_S−E_Q','Feasibility rate','infeasible_ground_state','no_feasible_sample']
    smoke=sorted((r for r in runs if r['N']==10),key=lambda r:(r['B'],r['penalty'],r['lambda2_multiplier'],r['solver'],r['pipeline'],r['seed']))
    sections.append(table(headers,[[r[k] for k in columns] for r in smoke]))
    sections.append('Corrected after independent audit (4 Dec 2026): G_solv is undefined when the ground state is infeasible.')
    sections+=['## Per-run times by instance size and B','Times are seconds. Each batch is sampled once and reused by both pipelines: adding both total_seconds columns would double-count sampling. +ED caching spans batches within a cell, so later seeds can be cheaper. Exact solve times above include model construction; sampling includes BQM/dense-matrix preparation. Full-QUBO construction, metadata serialization and CSV export are outside these timings.']
    batches=defaultdict(dict)
    for r in runs: batches[r['instance'],r['B'],r['penalty'],r['lambda2_multiplier'],r['solver'],r['seed']][r['pipeline']]=r
    sections.append(table(['Instance','B','Penalty','Mult','Solver','Seed','Sampling s','Raw s','+ED s'],[[*key,next(iter(rs.values()))['wall_seconds'],rs.get('raw',{}).get('pipeline_seconds'),rs.get('+ED',{}).get('pipeline_seconds')] for key,rs in sorted(batches.items())]))
    selected={solver:next(r for r in calibration if r['solver']==solver and r['settings']==frozen['settings'][solver]) for solver in ('SA','SB')}
    timing=[r for r in raw if r['N']==20]
    sections.append(table(['Solver','Calibration projection s','Measured 20-unit sampling s','Actual/projected'],[[r['solver'],selected[r['solver']]['projected_seconds'],r['wall_seconds'],r['wall_seconds']/selected[r['solver']]['projected_seconds']] for r in timing]))
    sections.append('The calibration budgets apply to the predeclared projection used for selection, not a runtime cutoff. The final timing case also uses multiplier 4096 rather than calibration multiplier 64. Observed overruns are retained without retries or tuning. The draft-grid projection below uses the measured 20-unit timing, not the calibration projection.')
    # Projection only, from measured anchors; no solver is invoked here.
    projected=[]; instances=load_all()
    for inst in instances:
        N=len(inst.units); anchor_B=4 if N==10 else 6
        anchor_inst=next(i for i in instances if len(i.units)==N)
        aa,bb=estimates(anchor_inst,anchor_B); anchor=build_qubo(anchor_inst,24,anchor_B,2*aa,bb)
        for B in range(2,7):
            for penalty in ('slack','unbalanced'):
                a,b=estimates(inst,B); target=build_qubo(inst,24,B,2*a,b,penalty=penalty)
                for solver,seeds in [('SA',10),('SB',3)]:
                    measured=[r for r in raw if r['N']==N and r['B']==anchor_B and r['penalty']=='slack' and r['solver']==solver]
                    ed_measured=[r for r in ed if r['N']==N and r['B']==anchor_B and r['penalty']=='slack' and r['solver']==solver]
                    ratio=len(target.Q)/len(anchor.Q) if solver=='SA' else (target.num_variables/anchor.num_variables)**2
                    ed_ratio=(2**B-1)/(2**anchor_B-1)
                    seconds=5*seeds*(mean(measured,'wall_seconds')*ratio+mean(measured,'pipeline_seconds')+mean(ed_measured,'pipeline_seconds')*ed_ratio)
                    projected.append(dict(instance=inst.name,B=B,penalty=penalty,solver=solver,seconds=seconds))
    total=sum(r['seconds'] for r in projected)
    measured_exact=[r for r in exact if r.get('wall_seconds') is not None]
    exact_estimate=sum(250*stats.mean(r['wall_seconds'] for r in measured_exact if r['N']==N) for N in (10,20))
    save(OUT/'projection.json',dict(heuristic_seconds=total,exact_attempt_seconds=exact_estimate,exact_cap_seconds=500*1200,certified_completion_seconds=None,cells=500,SA_batches=5000,SB_batches=1500,pipeline_rows=13000,details=projected))
    sections+=['## Draft-grid wall-time projection — not executed',
      'The unchanged grid is all 10 instances × B={2,3,4,5,6} × {slack,unbalanced} × multipliers {1,8,64,512,4096}: **500 cells**. SA uses 10 seeds and SB 3: **5,000 SA batches + 1,500 SB batches**, producing **13,000 raw/+ED rows**, plus **500 exact ground solves**. Sampling is counted once per shared batch.',
      'Assumptions: serial execution on the measured machine; one SCIP/SA thread, two SB threads. For each size use measured slack B=4 (10 units) or B=6 (20 units) mean seed times. Scale SA by Q nonzeros, SB by n², and +ED by discrete-level count. Copy that size’s anchor to its five instances and all multipliers. This is an extrapolation, particularly for unmeasured penalties/B, early stopping, commitment feasibility and dispatch-cache hit rates. Exact search complexity has no reliable polynomial scaling, so its planning estimate uses mean attempted benchmark times separately by size (250 cells each). Unbalanced exact costs and other instances remain uncertain.',
      table(['Units','Solver incl. raw/+ED','Projected hours'],[[N,solver,sum(r['seconds'] for r in projected if int(r['instance'].split('_')[0])==N and r['solver']==solver)/3600] for N in (10,20) for solver in ('SA','SB')]),
      f'Projected heuristic/postprocessing wall time: **{total/3600:.3f} h**. Exact-attempt estimate: **{exact_estimate/3600:.3f} h**. Combined planning estimate: **{(total+exact_estimate)/3600:.3f} h**. Allocating the full 1,200 seconds to all 500 exact attempts gives **166.667 h** for exact attempts, or **{(total+500*1200)/3600:.3f} h** including heuristics. Neither estimate guarantees a proof for every unmeasured cell; the time to certify the entire grid remains unknown. Skipped cells are not counted as zero-time solves. No draft-grid cells or additional tuning were run.',
      '## Reproduction and artifacts',
      'Run the commands in README with the pinned environment. Calibration refuses to retune after freezing. The runner checkpoints grounds, sample archives and pipeline rows atomically and resumes completed work. `runs.csv` has one row per pipeline/seed; `ground_states.csv` has one row per ground cell. JSON retains exact certificates, incumbent diagnostics, selected states, preprocessing audits and complete timing metadata.']
    (ROOT/'reports/task4a.md').write_text('\n\n'.join(sections)+'\n')

if __name__=='__main__': main()
