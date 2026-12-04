"""Seeded SA/SB batches and exact fixed-commitment dispatch postprocessing."""
from dataclasses import replace
import importlib.metadata as md
import os
from pathlib import Path
import time
import numpy as np
from pyscipopt import Model
from .models import build_model,solve,runtime_metadata

SA_DEFAULTS=dict(num_reads=100,num_sweeps=1000,num_sweeps_per_beta=1,beta_schedule_type='geometric',beta_range=None,initial_states_generator='random',randomize_order=False,proposal_acceptance_criteria='Metropolis')
SB_DEFAULTS=dict(agents=128,max_steps=10000,mode='ballistic',heated=False,early_stopping=True,sampling_period=50,convergence_threshold=50,timeout=None,best_only=False,verbose=False)


def metadata(threads=1):
    m=runtime_metadata(Model()); m.update(dtype='float64',threads=threads,omp_threads=os.getenv('OMP_NUM_THREADS'),openblas_threads=os.getenv('OPENBLAS_NUM_THREADS'))
    quota=Path('/sys/fs/cgroup/cpu.max'); m['cpu_quota']=quota.read_text().strip() if quota.exists() else None
    m['libraries'].update({name:md.version(name) for name in ('torch','dimod','dwave-samplers','simulated-bifurcation')})
    return m


def sample(q,solver,seed,settings):
    import dimod
    parameters=dict(settings,seed=int(seed)); start=time.perf_counter()
    if solver=='SA':
        from dwave.samplers import SimulatedAnnealingSampler
        bqm=dimod.BinaryQuadraticModel.from_qubo(q.Q,offset=q.offset)
        bqm.add_variables_from({j:0 for j in range(q.num_variables)})
        result=SimulatedAnnealingSampler().sample(bqm,**parameters)
        xs=np.asarray(result.record.sample[:,[list(result.variables).index(j) for j in range(q.num_variables)]])
        xs=np.repeat(xs,result.record.num_occurrences,axis=0)
        parameters['resolved_info']=result.info; threads=1
    elif solver=='SB':
        import torch
        import simulated_bifurcation as sb
        matrix=np.zeros((q.num_variables,q.num_variables),dtype=np.float64)
        for (i,j),v in q.Q.items(): matrix[i,j]=v
        previous_dtype=torch.get_default_dtype(); previous_threads=torch.get_num_threads(); threads=2
        try:
            torch.set_num_threads(threads); torch.set_default_dtype(torch.float64)
            with torch.random.fork_rng():
                torch.manual_seed(seed)
                xs,energies=sb.minimize(matrix,q.offset,domain='binary',dtype=torch.float64,**settings)
                assert xs.dtype==energies.dtype==torch.float64
                xs=xs.numpy()
            from .exact import objective_values
            assert np.allclose(energies.numpy(),objective_values(q,xs),rtol=1e-8,atol=1e-3)
            parameters.update(environment=sb.get_env(),domain='binary',dtype='float64',device='cpu')
        finally:
            torch.set_default_dtype(previous_dtype); torch.set_num_threads(previous_threads)
    else: raise ValueError(solver)
    elapsed=time.perf_counter()-start
    assert xs.shape==(settings['num_reads' if solver=='SA' else 'agents'],q.num_variables)
    assert np.isin(xs,[0,1]).all()
    return xs.astype(np.int8),dict(solver=solver,seed=seed,parameters=parameters,wall_seconds=elapsed,metadata=metadata(threads))


class ExactDispatch:
    """Cache belongs to one instance/B; key is (hour, commitment tuple).

    Insufficient capacity proves infeasibility; an optimization timeout raises
    instead of misclassifying a potentially feasible commitment.
    """
    def __init__(self,q):
        self.q=q; self.cache={}; self.solves=0; self.hits=0

    def dispatch(self,u):
        q=self.q
        if any(sum(int(unit.pmax[t])*int(u[i,t]) for i,unit in enumerate(q.instance.units))<int(q.instance.demand[t]) for t in range(q.T)): return None
        indices=np.zeros(u.shape,dtype=np.int64)
        for t in range(q.T):
            key=(t,tuple(map(int,u[:,t])))
            if key not in self.cache:
                units=tuple(replace(unit,pmin=unit.pmin[t:t+1],pmax=unit.pmax[t:t+1],cost=unit.cost[t:t+1],startup=np.zeros(1),must_run=unit.must_run[t:t+1]) for unit in q.instance.units)
                inst=replace(q.instance,units=units,demand=q.instance.demand[t:t+1]); built=build_model(inst,q.B)
                for i,on in enumerate(key[1]):
                    built.model.chgVarLb(built.on[i,0],on); built.model.chgVarUb(built.on[i,0],on)
                result=solve(built,time_limit=1200)
                self.cache[key]=result.grid_indices[:,0]; self.solves+=1
            else: self.hits+=1
            indices[:,t]=self.cache[key]
        bits=q.encode(u,indices); assert np.array_equal(q.decode(bits)[0],u)
        return bits


def evaluate_pipeline(q,samples,pipeline,dispatch=None):
    start=time.perf_counter(); feasible_costs=[]; energies=[]
    best_feasible_bits=best_energy_bits=None
    for bits in samples:
        if pipeline=='+ED':
            bits=dispatch.dispatch(q.decode(bits)[0])
            if bits is None: continue
        elif pipeline!='raw': raise ValueError(pipeline)
        u,p,_=q.decode(bits); energy=q.energy(bits)
        if not energies or energy<min(energies): best_energy_bits=bits.tolist()
        energies.append(energy)
        if q.is_feasible(u,p):
            cost=q.true_cost(u,p)
            if not feasible_costs or cost<min(feasible_costs): best_feasible_bits=bits.tolist()
            feasible_costs.append(cost)
    return dict(z_S=min(feasible_costs) if feasible_costs else None,E_S=min(energies) if energies else None,
                best_feasible_bits=best_feasible_bits,best_energy_bits=best_energy_bits,
                feasible_count=len(feasible_costs),samples=len(samples),feasibility_rate=len(feasible_costs)/len(samples),
                pipeline_seconds=time.perf_counter()-start,pipeline_metadata=metadata(1),
                dispatch_solves=dispatch.solves if dispatch else 0,dispatch_cache_hits=dispatch.hits if dispatch else 0)
