"""Convex QUBO reformulation and certified hourly commitment-pattern generation.

Squares use continuous affine variables so binary-square simplification cannot
remove convexity. Startup/off penalties use nonnegative epigraphs, not products.
Continuous slack preserves the minimum: max(0, surplus) is on the exact lattice.
Pointwise objective checks retain the original input slack bits.
"""
from dataclasses import replace
from pathlib import Path
import time
import numpy as np
from pyscipopt import Model, quicksum
from .models import runtime_metadata

PARAMETERS = {'limits/gap':0., 'limits/absgap':0., 'parallel/maxnthreads':1,
              'lp/threads':1, 'numerics/feastol':1e-9, 'randomization/randomseedshift':0}


def objective_values(q, samples):
    """Independent cost + convex penalties on one vector or a batch."""
    x=np.atleast_2d(samples).astype(np.float64); on={}; power={}
    values=np.zeros(len(x))
    for i,unit in enumerate(q.instance.units):
        for t in range(q.T):
            u=on[i,t]=x[:,q.u[i,t]] if (i,t) in q.u else np.ones(len(x))
            p=power[i,t]=int(unit.pmin[t])*u+sum(float(q.grids[i].step[t]*2**k)*x[:,q.b[i,t,k]] for k in range(int(q.grids[i].bits[t])))
            a,b,c=unit.cost[t]; previous=on[i,t-1] if t else int(unit.initial_on)
            values+=a*u+b*p+c*p*p+unit.startup[t]*np.maximum(u-previous,0)
            for k in range(int(q.grids[i].bits[t])):
                values+=q.lambda1*np.maximum(x[:,q.b[i,t,k]]-u,0)
    for t in range(q.T):
        h=sum(power[i,t] for i in range(len(q.instance.units)))-q.instance.demand[t]
        if q.penalty=='slack':
            h=h-sum(float(q.slack_step*2**k)*x[:,j] for (tt,k),j in q.e.items() if tt==t)
            values+=q.lambda2*h*h
        else: values+=q.lambda2*(h*h-2*q.h0*h)
    return values


def build_exact(q,limit=1200):
    m=Model('convex_QUBO'); m.hideOutput()
    for key,value in dict(PARAMETERS,**{'limits/time':float(limit)}).items(): m.setParam(key,value)
    x={j:m.addVar(vtype='B',name=f'x{j}') for j,label in enumerate(q.variables) if label[0]!='e'}
    on={}; power={}; terms=[]
    def square(expr,weight,label):
        if not weight: return 0
        affine=m.addVar(lb=None,name=f'affine_{label}'); m.addCons(affine==expr)
        v=m.addVar(lb=0,name=label); m.addCons(v>=affine*affine)
        return float(weight)*v
    for i,unit in enumerate(q.instance.units):
        for t in range(q.T):
            u=on[i,t]=x[q.u[i,t]] if (i,t) in q.u else 1
            p=power[i,t]=int(unit.pmin[t])*u+quicksum(float(q.grids[i].step[t]*2**k)*x[q.b[i,t,k]] for k in range(int(q.grids[i].bits[t])))
            previous=on[i,t-1] if t else int(unit.initial_on)
            v=m.addVar(lb=0,ub=1); m.addCons(v>=u-previous)
            a,b,c=map(float,unit.cost[t]); assert c>=0 and unit.startup[t]>=0
            terms.extend([a*u,b*p,square(p,c,f'cost{i}_{t}'),float(unit.startup[t])*v])
            for k in range(int(q.grids[i].bits[t])):
                w=m.addVar(lb=0,ub=1); m.addCons(w>=x[q.b[i,t,k]]-u)
                terms.append(q.lambda1*w)
    for t in range(q.T):
        h=quicksum(power[i,t] for i in range(len(q.instance.units)))-int(q.instance.demand[t])
        if q.penalty=='slack':
            smax=q.slack_step*(2**int(q.slack_bits[t])-1)
            assert (int(q.instance.demand[t])/q.slack_step).denominator==1
            for i,unit in enumerate(q.instance.units):
                assert (int(unit.pmin[t])/q.slack_step).denominator==1
                assert (q.grids[i].step[t]/q.slack_step).denominator==1
            assert sum(int(u.pmax[t]) for u in q.instance.units)-int(q.instance.demand[t])<=smax
            slack=m.addVar(lb=0,ub=float(smax)); terms.append(square(h-slack,q.lambda2,f'demand{t}'))
        else: terms.extend([square(h-q.h0,q.lambda2,f'demand{t}'),-q.lambda2*q.h0**2])
    m.setObjective(quicksum(terms),'minimize')
    return m,x


def extract_bits(q,m,x):
    bits=np.zeros(q.num_variables,dtype=np.int8)
    for j,v in x.items():
        value=m.getVal(v); assert abs(value-round(value))<1e-5
        bits[j]=round(value)
    _,p,_=q.decode(bits)
    if q.penalty=='slack':
        for t in range(q.T):
            ticks=max(0,(sum(p[:,t])-int(q.instance.demand[t]))/q.slack_step)
            assert ticks==int(ticks) and ticks<2**int(q.slack_bits[t])
            for k in range(int(q.slack_bits[t])): bits[q.e[t,k]]=(int(ticks)>>k)&1
    assert np.isclose(objective_values(q,bits)[0],m.getObjVal(),rtol=1e-7,atol=1e-3)
    return bits


def result(q,m,status,dual,start,build,seconds,limit,bits=None,**extra):
    meta=runtime_metadata(m); meta.update(dtype='float64',threads=1,parameters=dict(PARAMETERS,**{'limits/time':limit}))
    quota=Path('/sys/fs/cgroup/cpu.max'); meta['cpu_quota']=quota.read_text().strip() if quota.exists() else None
    row=dict(status=status,gap=None,wall_seconds=time.perf_counter()-start,build_seconds=build,
             solve_seconds=seconds,dual_bound=dual,metadata=meta,E_Q=None,z_Q=None,
             feasible=None,infeasible_ground_state=None,**extra)
    if bits is not None:
        energy=float(objective_values(q,bits)[0]); u,p,_=q.decode(bits)
        assert np.isclose(energy,q.energy(bits),rtol=1e-9,atol=1e-4)
        cost=q.true_cost(u,p); feasible=q.is_feasible(u,p)
        row.update(bits=bits.tolist(),incumbent_energy=energy,incumbent_cost=cost,incumbent_feasible=feasible)
        if dual is not None: row['gap']=max(0.,energy-dual)/max(1.,min(abs(energy),abs(dual)))
        if status=='optimal': row.update(E_Q=energy,z_Q=cost,feasible=feasible,infeasible_ground_state=not feasible,gap=0.)
    return row


def solve_exact(q,limit=1200,warm_bits=None):
    start=time.perf_counter(); m,x=build_exact(q,limit); build=time.perf_counter()-start
    if warm_bits is not None:
        sol=m.createPartialSol()
        for j,v in x.items(): m.setSolVal(sol,v,int(warm_bits[j]))
        m.addSol(sol)
    m.optimize(); status=str(m.getStatus())
    if status=='optimal': assert m.getGap()==0
    bits=extract_bits(q,m,x) if m.getNSols() else None
    return result(q,m,status,m.getDualbound(),start,build,m.getSolvingTime(),limit,bits,method='SCIP_convex_QUBO')


def solve_patterns(q,limit=1200,warm_bits=None,progress=None):
    """Exact hourly pricing with an optimistic unseen-pattern master option.

    Hourly pricing imposes no physical constraints. Known commitment patterns
    have exact minimum hourly QUBO costs. Unseen patterns have a certified lower
    bound and unrestricted commitments. A master optimum with no unseen hour is
    also feasible for the complete QUBO, proving optimality (Task 1 machinery).
    """
    from .qubo import build_qubo
    start=time.perf_counter(); hourly=[]; patterns=[[] for _ in range(q.T)]
    bounds=[None]*q.T; exhausted=[False]*q.T; pricing=[]; masters=[]; seconds=0.
    for t in range(q.T):
        units=tuple(replace(unit,pmin=unit.pmin[t:t+1],pmax=unit.pmax[t:t+1],cost=unit.cost[t:t+1],startup=np.zeros(1),must_run=unit.must_run[t:t+1]) for unit in q.instance.units)
        inst=replace(q.instance,units=units,demand=q.instance.demand[t:t+1])
        hour=build_qubo(inst,1,q.B,q.lambda1,q.lambda2,penalty=q.penalty)
        m,x=build_exact(hour,limit); hourly.append((hour,m,x))
    build=time.perf_counter()-start; stopped='timelimit'
    def optimize(m):
        nonlocal seconds,stopped
        remaining=limit-(time.perf_counter()-start)
        if remaining<=0: stopped='timelimit'; return False
        m.setParam('limits/time',remaining); m.optimize(); seconds+=m.getSolvingTime()
        stopped=str(m.getStatus())
        return stopped=='infeasible' or (stopped=='optimal' and m.getGap()==0)
    def generate(t):
        hour,m,x=hourly[t]
        if not optimize(m): return False
        status=str(m.getStatus()); event=dict(hour=t,status=status,seconds=m.getSolvingTime(),gap=m.getGap())
        pricing.append(event)
        if progress: progress(event)
        if status=='infeasible': exhausted[t]=True; return True
        bits=extract_bits(hour,m,x); u,_,_=hour.decode(bits)
        energy=float(objective_values(hour,bits)[0]); patterns[t].append((u[:,0],bits,energy))
        bounds[t]=min(energy,m.getDualbound())-1e-7
        m.freeTransform()
        differences=[1-x[j] if u[i,0] else x[j] for (i,_),j in hour.u.items()]
        if differences: m.addCons(quicksum(differences)>=1)
        else: exhausted[t]=True
        return True
    # Safe initial lower bound even if the first pricing solve times out.
    lower=[]
    for t in range(q.T):
        bound=-q.lambda2*q.h0**2 if q.penalty=='unbalanced' else 0.
        for unit in q.instance.units:
            a,b,c=map(float,unit.cost[t]); hi=float(unit.pmax[t]); points=[0.,hi]
            if c>0: points.append(min(hi,max(0.,-b/(2*c))))
            bound+=min(0.,a)+min(b*p+c*p*p for p in points)
        lower.append(bound)
    failed=False
    for t in range(q.T):
        if not generate(t): failed=True; break
        lower[t]=patterns[t][0][2]-1e-7
    dual=sum(lower); best=None
    while not failed:
        master=Model('QUBO_pattern_master'); master.hideOutput()
        for key,value in PARAMETERS.items(): master.setParam(key,value)
        on={}; choices={}; unseen={}; terms=[]
        for t in range(q.T):
            choices[t]=[master.addVar(vtype='B') for _ in patterns[t]]
            unseen[t]=master.addVar(vtype='B',ub=0 if exhausted[t] else 1)
            master.addCons(quicksum(choices[t])+unseen[t]==1)
            terms.extend(float(pat[2])*v for pat,v in zip(patterns[t],choices[t]))
            terms.append(float(bounds[t])*unseen[t])
            for i,unit in enumerate(q.instance.units):
                on[i,t]=master.addVar(vtype='B',lb=int(unit.must_run[t]))
                known=quicksum(int(pat[0][i])*v for pat,v in zip(patterns[t],choices[t]))
                master.addCons(on[i,t]>=known); master.addCons(on[i,t]<=known+unseen[t])
                v=master.addVar(lb=0,ub=1); master.addCons(v>=on[i,t]-(on[i,t-1] if t else int(unit.initial_on)))
                terms.append(float(unit.startup[t])*v)
        master.setObjective(quicksum(terms),'minimize')
        if not optimize(master): failed=True; break
        assert str(master.getStatus())=='optimal'
        dual=master.getDualbound(); missing=[t for t in range(q.T) if master.getVal(unseen[t])>.5]
        event=dict(energy=master.getObjVal(),dual_bound=dual,gap=master.getGap(),unseen_hours=missing,seconds=master.getSolvingTime())
        masters.append(event)
        if progress: progress(event)
        if not missing:
            best=np.zeros(q.num_variables,dtype=np.int8)
            for t in range(q.T):
                at=next(k for k,v in enumerate(choices[t]) if master.getVal(v)>.5)
                bits=patterns[t][at][1]; hour=hourly[t][0]
                for (i,_),j in hour.u.items(): best[q.u[i,t]]=bits[j]
                for (i,_,k),j in hour.b.items(): best[q.b[i,t,k]]=bits[j]
                for (_,k),j in hour.e.items(): best[q.e[t,k]]=bits[j]
            assert np.isclose(objective_values(q,best)[0],master.getObjVal(),rtol=1e-9,atol=1e-4)
            break
        for t in missing:
            if not generate(t): failed=True; break
    if best is None and warm_bits is not None: best=np.asarray(warm_bits)
    status=('unproven' if stopped=='optimal' else stopped) if failed else 'optimal'
    return result(q,hourly[0][1],status,dual,start,build,seconds,limit,best,
                  method='SCIP_convex_hourly_patterns',pricing_certificates=pricing,
                  master_certificates=masters,patterns_per_hour=list(map(len,patterns)))
