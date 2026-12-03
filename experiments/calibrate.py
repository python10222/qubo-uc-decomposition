"""Predeclared calibration, checkpointed once then frozen. No later tuning.

Eligibility: slowest of three seed times * sparse Q nnz ratio (SA), or n² ratio
(SB), projected from 10/B4 to 20/B6. Budgets are 120 s SA and 600 s SB.
"""
import json
from pathlib import Path
import numpy as np
from src.loader import load_all
from src.qubo import build_qubo
from src.exact import objective_values
from src.solvers import sample,SA_DEFAULTS,SB_DEFAULTS
from experiments.feasibility import estimates,save
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results/task4/calibration'


def main():
    frozen=ROOT/'experiments/solver_config.json'
    if frozen.exists(): print('settings already frozen'); return
    OUT.mkdir(parents=True,exist_ok=True)
    inst=load_all()[0]; a,b=estimates(inst,4); q=build_qubo(inst,24,4,2*a,64*b)
    target=load_all()[5]; a,b=estimates(target,6); big=build_qubo(target,24,6,2*a,64*b)
    candidates=[('SA',f'sweeps{s}',dict(SA_DEFAULTS,num_sweeps=s)) for s in (1000,10000)]
    candidates += [('SB',f'{mode}_{heated}',dict(SB_DEFAULTS,mode=mode,heated=heated)) for mode in ('ballistic','discrete') for heated in (False,True)]
    table=[]; choices={}
    for solver,name,settings in candidates:
        rows=[]
        for seed in range(3):
            path=OUT/f'{solver}_{name}_{seed}.json'
            if path.exists(): row=json.loads(path.read_text())
            else:
                xs,row=sample(q,solver,seed,settings)
                row.update(best_energy=float(min(objective_values(q,xs))),candidate=name,instance=inst.name,B=4,penalty='slack',lambda1=q.lambda1,lambda2=q.lambda2,lambda2_multiplier=64,n=q.num_variables)
                np.savez_compressed(path.with_suffix('.npz'),samples=xs); save(path,row)
            rows.append(row); print(solver,name,seed,row['wall_seconds'],row['best_energy'],flush=True)
        ratio=len(big.Q)/len(q.Q) if solver=='SA' else (big.num_variables/q.num_variables)**2
        projected=max(r['wall_seconds'] for r in rows)*ratio
        table.append(dict(solver=solver,candidate=name,settings=settings,median_best_energy=float(np.median([r['best_energy'] for r in rows])),seed_seconds=[r['wall_seconds'] for r in rows],projection_ratio=ratio,projected_seconds=projected,eligible=projected<=(120 if solver=='SA' else 600)))
        save(OUT/'table.json',table)
    for solver in ('SA','SB'):
        eligible=[r for r in table if r['solver']==solver and r['eligible']]
        if not eligible: raise RuntimeError(f'no eligible {solver} setting; do not tune further')
        choices[solver]=min(eligible,key=lambda r:r['median_best_energy'])['settings']
    save(frozen,dict(settings=choices,seeds={'SA':list(range(10)),'SB':list(range(3))},calibration_seeds=[0,1,2],calibration_problem=dict(instance=inst.name,B=4,penalty='slack',lambda1=q.lambda1,lambda2=q.lambda2,lambda2_multiplier=64),projection='max seed time * (Q nnz ratio for SA; n^2 ratio for SB)',frozen=True))

if __name__=='__main__': main()
