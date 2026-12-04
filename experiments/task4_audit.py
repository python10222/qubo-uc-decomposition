"""Verify saved Task 4 results without new solver runs or tuning."""
import json
import csv
import statistics
from itertools import product
import numpy as np
from src.loader import load_all
from src.qubo import build_qubo
from experiments.feasibility import save
from experiments.run import OUT,ROOT


def audit_calibration():
    """Read saved batches only; never invoke or retune a heuristic."""
    from experiments.run import cell
    from src.exact import objective_values
    instances=load_all(); q,_,_=cell(instances[0],4,'slack',64)
    big,_,_=cell(instances[5],6,'slack',64)
    table=json.loads((OUT/'calibration/table.json').read_text())
    frozen=json.loads((ROOT/'experiments/solver_config.json').read_text())
    expected={('SA',f'sweeps{s}') for s in (1000,10000)}
    expected.update(('SB',f'{mode}_{heated}') for mode in ('ballistic','discrete') for heated in (False,True))
    assert len(table)==6 and {(r['solver'],r['candidate']) for r in table}==expected
    for candidate in table:
        records=[]
        for seed in range(3):
            path=OUT/'calibration'/f"{candidate['solver']}_{candidate['candidate']}_{seed}.json"
            r=json.loads(path.read_text()); records.append(r)
            assert r['seed']==seed and r['candidate']==candidate['candidate']
            assert np.isfinite(r['best_energy']) and r['wall_seconds']>0
            assert all(r['parameters'][k]==v for k,v in candidate['settings'].items())
            m=r['metadata']
            assert all(k in m for k in ('cpu_model','threads','libraries','dtype','python','cpu_quota','omp_threads','openblas_threads'))
            assert m['dtype']=='float64' and m['cpu_model'] and m['libraries']
            if r['solver']=='SB':
                assert all(k in r['parameters'] for k in ('environment','domain','dtype','device'))
            with np.load(path.with_suffix('.npz')) as data: samples=data['samples']
            assert samples.shape==(100 if r['solver']=='SA' else 128,q.num_variables)
            assert np.isin(samples,[0,1]).all()
            assert np.isclose(min(objective_values(q,samples)),r['best_energy'],rtol=1e-9)
        ratio=len(big.Q)/len(q.Q) if candidate['solver']=='SA' else (big.num_variables/q.num_variables)**2
        assert candidate['seed_seconds']==[r['wall_seconds'] for r in records]
        assert candidate['median_best_energy']==statistics.median(r['best_energy'] for r in records)
        assert np.isclose(candidate['projection_ratio'],ratio,rtol=1e-12)
        projected=max(candidate['seed_seconds'])*ratio
        assert np.isclose(candidate['projected_seconds'],projected,rtol=1e-12)
        assert candidate['eligible']==(projected<=(120 if candidate['solver']=='SA' else 600))
    for solver in ('SA','SB'):
        winner=min((r for r in table if r['solver']==solver and r['eligible']),key=lambda r:r['median_best_energy'])
        assert frozen['settings'][solver]==winner['settings']
    assert frozen['frozen'] and frozen['calibration_seeds']==[0,1,2]


CELL_FIELDS = ('instance', 'B', 'penalty', 'lambda2_multiplier')
RUN_FIELDS = (*CELL_FIELDS, 'solver', 'seed', 'pipeline')


def record_key(row, fields):
    return tuple(row[field] for field in fields)


def expected_keys():
    """Count overlapping smoke, timing and grid configurations only once."""
    configs = [json.loads((ROOT/'experiments'/name).read_text())
               for name in ('task4_smoke.json', 'task4_timing.json')]
    for path in (OUT/'configs').glob('*.json'):
        if not path.name.endswith('_preprocessing.json'):
            configs.append(json.loads(path.read_text())['config'])
    timings = json.loads((OUT/'exact_timings.json').read_text())
    cells = {record_key(row, CELL_FIELDS) for row in timings}
    assert len(cells) == 8
    runs = set()
    for config in configs:
        for cell in product(config['instances'], config['B'], config['penalty_types'],
                            config['lambda2_multipliers']):
            cells.add(cell)
            for solver in config.get('solvers', ['SA', 'SB']):
                for seed, pipeline in product(config['seeds'][solver], config['pipelines']):
                    runs.add((*cell, solver, seed, pipeline))
    return cells, runs


def main():
    audit_calibration()
    instances={i.name:i for i in load_all()}; rows=[json.loads(p.read_text()) for p in (OUT/'runs').glob('*.json')]
    expected_cells, expected_runs = expected_keys()
    assert len(rows) == len(expected_runs)
    assert {record_key(row, RUN_FIELDS) for row in rows} == expected_runs
    batches={}; paired={}
    previous = None
    for r in sorted(rows, key=lambda row: record_key(row, CELL_FIELDS)):
        key = record_key(r, ('instance', 'B', 'penalty', 'lambda1', 'lambda2'))
        if previous != key:
            q = build_qubo(instances[r['instance']], 24, r['B'], r['lambda1'], r['lambda2'], penalty=r['penalty'])
            previous = key
        assert r['samples']==(100 if r['solver']=='SA' else 128)
        assert r['metadata']['dtype']==r['pipeline_metadata']['dtype']=='float64'
        assert r['metadata']['cpu_model'] and r['pipeline_metadata']['threads']==1
        assert r['no_feasible_sample']==(r['z_S'] is None)
        if r['best_feasible_bits'] is not None:
            u,p,_=q.decode(r['best_feasible_bits']); assert q.is_feasible(u,p)
            assert abs(q.true_cost(u,p)-r['z_S'])<1e-6
            assert abs(r['combined_gap']-(r['z_S']-r['z_disc']))<1e-6
        if r['best_energy_bits'] is not None: assert abs(q.energy(r['best_energy_bits'])-r['E_S'])<1e-6
        if r['infeasible_ground_state']:
            assert r['G_pen'] is None and r['G_solv'] is None
        if r['G_pen'] is not None and r['G_solv'] is not None:
            assert abs(r['G_disc']+r['G_pen']+r['G_solv']-(r['z_S']-r['z_cont']))<1e-4
        if r['energy_gap'] is not None: assert abs(r['energy_gap']-(r['E_S']-r['E_Q']))<1e-6
        archive=r['sample_archive']; batches.setdefault(archive,set()).add(r['pipeline'])
        paired.setdefault(archive,{})[r['pipeline']]=r
        if r['pipeline']=='raw':
            with np.load(ROOT/archive) as data: xs=data['samples']
            assert np.isclose(min(q.energy(xs)),r['E_S'],rtol=1e-9,atol=1e-3)
            for field in ('best_energy_bits','best_feasible_bits'):
                if r[field] is not None: assert np.any(np.all(xs==np.asarray(r[field]),axis=1))
    assert len(batches)==len({key[:-1] for key in expected_runs}) and all(v=={'raw','+ED'} for v in batches.values())
    for pair in paired.values():
        raw,ed=pair['raw'],pair['+ED']
        assert ed['feasible_count']>=raw['feasible_count']
        if raw['z_S'] is not None: assert ed['z_S']<=raw['z_S']+1e-5
    grounds=[json.loads(p.read_text()) for p in (OUT/'ground').glob('*.json')]
    assert len(grounds) == len(expected_cells)
    assert {record_key(row, CELL_FIELDS) for row in grounds} == expected_cells
    for name,expected_count in [('runs.csv',len(expected_runs)),('ground_states.csv',len(expected_cells))]:
        with (OUT/name).open(newline='') as stream:
            assert sum(1 for _ in csv.DictReader(stream))==expected_count
    for r in grounds:
        if r['status']!='optimal':
            assert r['E_Q'] is None and r['z_Q'] is None; continue
        q=build_qubo(instances[r['instance']],24,r['B'],r['lambda1'],r['lambda2'],penalty=r['penalty'])
        assert r['gap']==0 and r['master_certificates'][-1]['unseen_hours']==[]
        assert np.isclose(q.energy(r['bits']),r['E_Q'],rtol=1e-9,atol=1e-4)
        u,p,_=q.decode(r['bits']); assert q.is_feasible(u,p)==r['feasible']
        assert abs(q.true_cost(u,p)-r['z_Q'])<1e-6
    save(OUT/'artifact_audit.json',dict(status='passed',run_rows=len(rows),shared_batches=len(batches),ground_cells=len(grounds),selected_feasible_states_checked=sum(r['z_S'] is not None for r in rows),selected_energy_states_checked=sum(r['E_S'] is not None for r in rows)))
    print(f'Artifact audit passed: {len(rows)} rows, {len(batches)} shared batches, {len(grounds)} ground cells')

if __name__=='__main__': main()
