"""Verify saved Task 4a results without new solver runs or tuning."""
import json
from pathlib import Path
import numpy as np
from src.loader import load_all
from src.qubo import build_qubo
from experiments.feasibility import save
from experiments.run import OUT,ROOT


def main():
    instances={i.name:i for i in load_all()}; rows=[json.loads(p.read_text()) for p in (OUT/'runs').glob('*.json')]
    assert len(rows)==100
    qubos={}; batches={}; paired={}
    for r in rows:
        key=(r['instance'],r['B'],r['penalty'],r['lambda1'],r['lambda2'])
        if key not in qubos: qubos[key]=build_qubo(instances[r['instance']],24,r['B'],r['lambda1'],r['lambda2'],penalty=r['penalty'])
        q=qubos[key]
        assert r['samples']==(100 if r['solver']=='SA' else 128)
        assert r['metadata']['dtype']==r['pipeline_metadata']['dtype']=='float64'
        assert r['metadata']['cpu_model'] and r['pipeline_metadata']['threads']==1
        assert r['no_feasible_sample']==(r['z_S'] is None)
        if r['best_feasible_bits'] is not None:
            u,p,_=q.decode(r['best_feasible_bits']); assert q.is_feasible(u,p)
            assert abs(q.true_cost(u,p)-r['z_S'])<1e-6
            assert abs(r['combined_gap']-(r['z_S']-r['z_disc']))<1e-6
        if r['best_energy_bits'] is not None: assert abs(q.energy(r['best_energy_bits'])-r['E_S'])<1e-6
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
    assert len(batches)==50 and all(v=={'raw','+ED'} for v in batches.values())
    for pair in paired.values():
        raw,ed=pair['raw'],pair['+ED']
        assert ed['feasible_count']>=raw['feasible_count']
        if raw['z_S'] is not None: assert ed['z_S']<=raw['z_S']+1e-5
    grounds=[json.loads(p.read_text()) for p in (OUT/'ground').glob('*.json')]; assert len(grounds)==16
    for r in grounds:
        if r['status']!='optimal':
            assert r['E_Q'] is None and r['z_Q'] is None; continue
        q=build_qubo(instances[r['instance']],24,r['B'],r['lambda1'],r['lambda2'],penalty=r['penalty'])
        assert r['gap']==0 and r['master_certificates'][-1]['unseen_hours']==[]
        assert np.isclose(q.energy(r['bits']),r['E_Q'],rtol=1e-9,atol=1e-4)
        u,p,_=q.decode(r['bits']); assert q.is_feasible(u,p)==r['feasible']
        assert abs(q.true_cost(u,p)-r['z_Q'])<1e-6
    save(OUT/'artifact_audit.json',dict(status='passed',run_rows=len(rows),shared_batches=len(batches),ground_cells=len(grounds),selected_feasible_states_checked=sum(r['z_S'] is not None for r in rows),selected_energy_states_checked=sum(r['E_S'] is not None for r in rows)))
    print('Artifact audit passed: 100 rows, 50 shared batches, 16 ground cells')

if __name__=='__main__': main()
