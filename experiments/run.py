"""JSON-configured, atomic resumable runs; raw/+ED share each saved batch."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from src.loader import load_all
from src.qubo import build_qubo
from src.exact import solve_patterns,objective_values
from src.solvers import sample,ExactDispatch,evaluate_pipeline,metadata
from src.decompose import decompose
from experiments.feasibility import save,estimates
from experiments.baselines import fingerprint
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/task4'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:16]


def csv_write(path,rows):
    if not rows: return
    fields=list(dict.fromkeys(k for row in rows for k in row)); tmp=path.with_suffix('.csv.tmp')
    with tmp.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader()
        for row in rows: writer.writerow({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    tmp.replace(path)


def export():
    rows=[]
    for p in sorted((OUT/'runs').glob('*.json')):
        row=json.loads(p.read_text()); row.pop('best_feasible_bits',None); row.pop('best_energy_bits',None); rows.append(row)
    csv_write(OUT/'runs.csv',rows)
    rows=[]
    for p in sorted((OUT/'ground').glob('*.json')):
        row=json.loads(p.read_text()); row.pop('bits',None); rows.append(row)
    csv_write(OUT/'ground_states.csv',rows)


def reference(inst,B):
    tag='cont' if B is None else f'B{B}'
    r=json.loads((ROOT/f'results/runs/{inst.name}_{tag}.json').read_text())
    assert r['status']=='optimal' and r['gap']==0 and r['fingerprint']==fingerprint(inst,B)
    return r


def cell(inst,B,penalty,multiplier,lambda1=None):
    a,b=estimates(inst,B); l1=2*a if lambda1 is None else float(lambda1)
    q=build_qubo(inst,inst.hours,B,l1,multiplier*b,penalty=penalty)
    info=dict(instance=inst.name,N=len(inst.units),T=inst.hours,B=B,penalty=penalty,lambda1=l1,
              lambda2=q.lambda2,lambda2_multiplier=multiplier,n=q.num_variables,data_sha256=inst.audit['sha256'])
    return q,info,digest(info)


def ground(q,info,key,limit=1200,skip_reason=None):
    path=OUT/'ground'/f'{key}.json'; path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): return json.loads(path.read_text())
    if skip_reason:
        row=dict(info,status='skipped',reason=skip_reason,E_Q=None,z_Q=None,feasible=None,gap=None,wall_seconds=None,infeasible_ground_state=None,metadata=metadata())
    else:
        baseline=reference(q.instance,q.B); warm=q.encode(baseline['on'],baseline['grid_indices'])
        row=dict(info,**solve_patterns(q,limit,warm_bits=warm,progress=lambda event: print('EXACT_PROGRESS',key,event,flush=True)))
    save(path,row); export(); print('GROUND',info,row['status'],row.get('wall_seconds'),flush=True)
    return row


def main(config_path):
    config=json.loads(Path(config_path).read_text()); frozen=json.loads((ROOT/'experiments/solver_config.json').read_text())
    assert frozen['frozen']
    for directory in ('runs','samples','ground','configs'): (OUT/directory).mkdir(parents=True,exist_ok=True)
    config_id=digest(dict(config=config,solver_config=frozen))
    save(OUT/'configs'/f'{config_id}.json',dict(config=config,solver_config=frozen))
    instances={i.name:i for i in load_all()}
    for name,B,penalty,mult in itertools.product(config['instances'],config['B'],config['penalty_types'],config['lambda2_multipliers']):
        inst=instances[name]; q,info,key=cell(inst,B,penalty,mult,config.get('lambda1'))
        g=ground(q,info,key,config.get('exact_limit',1200))
        zd=reference(inst,B)['objective']; zc=reference(inst,None)['objective']
        save(OUT/'configs'/f'{name}_preprocessing.json',inst.audit); dispatch=ExactDispatch(q)
        for solver in config.get('solvers',['SA','SB']):
            settings=frozen['settings'][solver]
            for seed in config.get('seeds',frozen['seeds'])[solver]:
                run_id=digest(dict(cell=info,solver=solver,seed=seed,settings=settings))
                archive=OUT/'samples'/f'{run_id}.npz'; timing=archive.with_suffix('.json')
                if archive.exists() and timing.exists():
                    with np.load(archive) as data: xs=data['samples']
                    batch=json.loads(timing.read_text())
                else:
                    xs,batch=sample(q,solver,seed,settings)
                    tmp=archive.with_suffix('.tmp.npz'); np.savez_compressed(tmp,samples=xs); tmp.replace(archive); save(timing,batch)
                source_below=bool(np.min(objective_values(q,xs))<zd-1e-5)
                for pipeline in config['pipelines']:
                    path=OUT/'runs'/f'{run_id}_{pipeline.replace("+","")}.json'
                    if path.exists(): continue
                    evaluated=evaluate_pipeline(q,xs,pipeline,dispatch)
                    components=decompose(zc,zd,g,evaluated['z_S'],evaluated['E_S'],evaluated['feasibility_rate'],penalty=penalty,sample_below_z_disc=source_below)
                    row=dict(info,**batch,**evaluated,**{k:v for k,v in components.items() if k not in evaluated},pipeline=pipeline,config_id=config_id,sample_archive=str(archive.relative_to(ROOT)),total_seconds=batch['wall_seconds']+evaluated['pipeline_seconds'])
                    save(path,row); export()
                    print('RUN',name,B,penalty,mult,solver,seed,pipeline,row['z_S'],row['total_seconds'],flush=True)
    export()

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('config'); main(parser.parse_args().config)
