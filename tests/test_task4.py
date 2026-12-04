from dataclasses import replace
import numpy as np
import pytest
from src.loader import load_all
from src.qubo import build_qubo
from src.exact import solve_exact,solve_patterns,objective_values
from src.models import build_model,solve
from src.decompose import decompose
from test_qubo import brute_force


def small():
    source=load_all()[0]
    units=tuple(replace(u,**{f:getattr(u,f)[:2] for f in ['pmin','pmax','cost','startup','must_run']}) for u in source.units[:2])
    return replace(source,units=units,demand=sum(u.pmax for u in units)-1)


@pytest.mark.parametrize('penalty',['slack','unbalanced'])
def test_ground_states_and_random_objectives(penalty):
    q=build_qubo(small(),2,2,1e5,1e4,penalty=penalty)
    xs=np.random.default_rng(20261102).integers(2,size=(10000,q.num_variables))
    assert np.allclose(q.energy(xs),objective_values(q,xs),rtol=1e-9)
    assert np.allclose(q.energy(xs[:100]),[q.energy(x) for x in xs[:100]],rtol=1e-9)
    energy,_=brute_force(q)
    for method in [solve_exact,solve_patterns]:
        ground=method(q,60)
        assert ground['status']=='optimal' and ground['gap']==0
        assert ground['E_Q']==pytest.approx(energy,abs=1e-3)
    if penalty=='slack':
        disc=solve(build_model(q.instance,2)); cont=solve(build_model(q.instance))
        assert q.energy(q.encode(disc.on,disc.grid_indices))==pytest.approx(disc.objective,abs=1e-6)
        assert ground['z_Q']==pytest.approx(disc.objective,abs=1e-4)
        r=decompose(cont.objective,disc.objective,ground,disc.objective,ground['E_Q'],1.)
        assert r['G_disc']+r['G_pen']+r['G_solv']==pytest.approx(disc.objective-cont.objective,abs=1e-4)
    else: assert q.num_variables==2*2*(1+2)


def test_unknown_infeasible_and_unbalanced_gaps():
    r=decompose(90,100,{'status':'timelimit'},110,95,.2,sample_below_z_disc=True)
    assert r['G_pen'] is None and r['energy_gap'] is None and r['infeasible_ground_state']
    r=decompose(90,100,dict(status='optimal',gap=0,z_Q=80,E_Q=95,infeasible_ground_state=True),None,97,0)
    assert r['no_feasible_sample'] and r['G_solv'] is None and r['energy_gap']==2
    r=decompose(90,100,dict(status='optimal',gap=0,z_Q=101,E_Q=98,infeasible_ground_state=False),102,99,1,penalty='unbalanced',sample_below_z_disc=True)
    assert not r['infeasibility_certificate'] and r['G_pen']==1


def test_infeasible_ground_with_feasible_sample():
    ground = dict(status='optimal', gap=0, z_Q=80, E_Q=95, infeasible_ground_state=True)
    row = decompose(90, 100, ground, 110, 115, .2)
    assert row['G_pen'] is None and row['G_solv'] is None
    assert row['z_S'] == 110 and row['combined_gap'] == 10
    assert row['energy_gap'] == 20


def test_dispatch_preserves_commitment_and_caches():
    from src.solvers import ExactDispatch,evaluate_pipeline
    q=build_qubo(small(),2,2,1e5,1e4); bits=np.zeros(q.num_variables,dtype=np.int8)
    for j in q.u.values(): bits[j]=1
    cache=ExactDispatch(q)
    raw=evaluate_pipeline(q,[bits,bits],'raw'); ed=evaluate_pipeline(q,[bits,bits],'+ED',cache)
    assert raw['z_S'] is None and ed['feasibility_rate']==1
    assert cache.solves==2 and cache.hits==2
    assert ed['z_S']==pytest.approx(solve(build_model(q.instance,2)).objective,abs=1e-5)
    assert cache.dispatch(np.zeros((2,2),dtype=int)) is None


def test_sb_dtype_restored():
    import torch
    from src.solvers import sample,SB_DEFAULTS
    q=build_qubo(small(),2,1,100,100,penalty='unbalanced'); previous=torch.get_default_dtype()
    xs,log=sample(q,'SB',0,dict(SB_DEFAULTS,agents=4,max_steps=5,early_stopping=False))
    assert torch.get_default_dtype()==previous
    assert xs.shape==(4,q.num_variables) and log['metadata']['dtype']=='float64'


def test_timeout_does_not_promote_warm_start():
    q=build_qubo(small(),2,2,1e5,1e4)
    warm=q.encode(np.ones((2,2),dtype=int),np.full((2,2),3))
    r=solve_patterns(q,limit=0,warm_bits=warm)
    assert r['status']=='timelimit' and r['E_Q'] is None and r['z_Q'] is None
    assert r['feasible'] is None and r['incumbent_feasible'] and r['gap'] is not None


def test_large_penalty_offset_accumulation():
    # Regression: naive accumulation of the ~3e13 offset lost enough precision
    # to fail the 1e-9 relative check on this near-ground state.
    from experiments.run import cell,reference
    q,_,_=cell(load_all()[5],6,'slack',4096)
    baseline=reference(q.instance,6)
    bits=q.encode(baseline['on'],baseline['grid_indices'])
    assert np.isclose(q.energy(bits),objective_values(q,bits)[0],rtol=1e-9,atol=1e-4)
