"""10,000 random states/setting and all 96 Task 3 threshold endpoints."""
import json
from pathlib import Path
import numpy as np
from src.loader import load_all
from src.qubo import build_qubo
from src.exact import solve_patterns,objective_values
from experiments.feasibility import reduced,save,estimates
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results/task4/validation'


def identity(q):
    rng=np.random.default_rng(20261102); maximum=0.
    for batch in range(100):
        xs=rng.integers(2,size=(100,q.num_variables)); expanded=q.energy(xs); convex=objective_values(q,xs)
        if batch==0: assert np.allclose(expanded[:4],[q.energy(x) for x in xs[:4]],rtol=1e-9,atol=1e-6)
        error=np.max(np.abs(expanded-convex)/np.maximum(1,np.abs(convex))); maximum=max(maximum,float(error))
        assert error<=1e-9,error
    return dict(random_states=10000,max_relative_error=maximum,seed=20261102,identity_api='QUBO.energy_batch_v1')


def endpoint(job):
    path,axis,side,value=job; r=json.loads(path.read_text()); inst=reduced(load_all()[0],r['k'],r['T'])
    target=OUT/f'{path.stem}_l{axis}_{side}.json'
    if target.exists(): return
    probes=[json.loads(p.read_text()) for p in path.parent.glob(f"{r['instance']}_B{r['B']}_l{axis}_*.json")]
    old=next(p for p in probes if p[f'lambda{axis}']==value)
    q=build_qubo(inst,inst.hours,r['B'],old['lambda1'],old['lambda2']); check=identity(q)
    result=solve_patterns(q,1200,warm_bits=old['bits'])
    assert result['status']=='optimal',result
    assert np.isclose(result['E_Q'],old['energy'],rtol=1e-9,atol=1e-4)
    assert result['feasible']==old['feasible']
    save(target,dict(**result,**check,expected_energy=old['energy'],expected_feasible=old['feasible'],validation_workers=2))
    print(target.name,result['wall_seconds'],flush=True)


def main():
    from concurrent.futures import ProcessPoolExecutor
    OUT.mkdir(parents=True,exist_ok=True); jobs=[]
    for path in sorted((ROOT/'results/task3').glob('*_threshold.json')):
        r=json.loads(path.read_text())
        for axis in (1,2):
            for side,value in zip(['lo','hi'],r[f'lambda{axis}_bracket']): jobs.append((path,axis,side,value))
    assert len(jobs)==96
    with ProcessPoolExecutor(max_workers=2) as pool: list(pool.map(endpoint,jobs))
    path=OUT/'full_identity.json'; rows=json.loads(path.read_text()) if path.exists() else []
    done={(r['instance'],r['B'],r['penalty'],r['multiplier']) for r in rows}; instances=load_all()
    for idx in (0,5):
        for B in (3,4,6):
            for penalty in ('slack','unbalanced'):
                for mult in (1,8,64,512,4096):
                    inst=instances[idx]
                    if (inst.name,B,penalty,mult) in done: continue
                    a,b=estimates(inst,B); q=build_qubo(inst,24,B,2*a,mult*b,penalty=penalty)
                    if penalty=='unbalanced': assert q.num_variables==len(inst.units)*24*(1+B)
                    rows.append(dict(instance=inst.name,B=B,penalty=penalty,multiplier=mult,**identity(q))); save(path,rows)
    print('all validation complete',flush=True)

if __name__=='__main__': main()
