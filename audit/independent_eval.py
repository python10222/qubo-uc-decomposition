"""Independent OR-LIB evaluator. Run from the repository root, using NumPy only."""
import gzip
import json
from functools import lru_cache
from pathlib import Path

import numpy as np


def hours(value, count):
    return np.broadcast_to(value, (count,))


class Instance:
    def __init__(self, name):
        payload = next(Path('data/raw').glob(name + '.json*')).read_bytes()
        raw = json.loads(gzip.decompress(payload) if payload.startswith(b'\x1f\x8b') else payload)
        self.T = T = raw['Parameters']['Time (h)']
        self.d = np.ceil(sum(hours(bus['Load (MW)'], T) for bus in raw['Buses'].values())).astype(int)
        self.names = list(raw['Generators'])
        self.N = N = len(self.names)
        self.lo, self.hi, self.must, self.initial = (np.zeros(shape, dtype=int) for shape in
                                                     [(N,T), (N,T), (N,T), N])
        self.S = np.zeros((N,T))
        self.a, self.b, self.c = np.zeros((3,N,T))
        for i, gen in enumerate(raw['Generators'].values()):
            mw = np.array([hours(x,T) for x in gen['Production cost curve (MW)']]).T
            dollars = np.array([hours(x,T) for x in gen['Production cost curve ($)']]).T
            self.lo[i] = np.ceil(mw[:,0])
            self.hi[i] = np.floor(mw[:,-1])
            self.must[i] = hours(gen.get('Must run?', False), T)
            self.initial[i] = gen['Initial status (h)'] > 0
            self.S[i] = np.min([hours(x,T) for x in gen['Startup costs ($)']], axis=0)
            for t, (x, y) in enumerate(zip(mw, dollars)):
                if len(x) == 1:
                    fit = (y[0], 0, 0)
                else:
                    lin = np.polynomial.polynomial.polyfit(x, y, 1)
                    fit = (*lin, 0)
                    if max(abs(y-lin[0]-lin[1]*x)) > 1e-10 * max(1, max(abs(y))):
                        quad = np.polynomial.polynomial.polyfit(x, y, 2)
                        if quad[2] >= 0:
                            fit = quad
                self.a[i,t], self.b[i,t], self.c[i,t] = fit

    def weights(self, B, multiplier):
        widths = self.hi - self.lo
        return 2*(self.a+self.S).max(), multiplier*self.b.max()*(2**B-1)/widths[widths>0].min()

    def startup(self, u):
        previous = np.concatenate((np.broadcast_to(self.initial[:,None], (*u.shape[:-1],1)), u[...,:-1]), axis=-1)
        return (self.S*u*(1-previous)).sum(axis=(-2,-1))

    def evaluate(self, bits, B, arm, lambda1, lambda2):
        """Decode binary storage order. All physical constraints use integer MW ticks."""
        x = np.atleast_2d(bits)
        assert np.isin(x, [0,1]).all()
        M, L = len(x), 2**B - 1
        u = np.ones((M,self.N,self.T), dtype=np.int64)
        levels = np.zeros_like(u)
        off_count = np.zeros(M, dtype=int)
        j = 0
        for i,t in np.ndindex(self.N,self.T):
            if not self.must[i,t]:
                u[:,i,t] = x[:,j]
                j += 1
            if self.hi[i,t] > self.lo[i,t]:
                digits = x[:,j:j+B]
                levels[:,i,t] = digits @ (1 << np.arange(B))
                off_count += digits.sum(axis=1)*(1-u[:,i,t])
                j += B
        ticks = self.lo*u*L + (self.hi-self.lo)*levels
        h = ticks.sum(axis=1) - self.d*L
        p = ticks/L
        start = self.startup(u)
        cost = (self.a*u+self.b*p+self.c*p*p).sum(axis=(1,2)) + start
        feasible = (h>=0).all(axis=1) & (levels <= L*u).all(axis=(1,2))
        if arm == 'slack':
            slack = np.zeros_like(h)
            for t,cap in enumerate((self.hi.sum(axis=0)-self.d)*L):
                n = int(cap).bit_length()
                slack[:,t] = x[:,j:j+n] @ (1 << np.arange(n))
                j += n
            demand_penalty = ((h-slack)/L)**2
        elif arm == 'unbalanced':
            demand_penalty = (h/L)**2-2*h/L
        else:
            raise ValueError(arm)
        assert j == x.shape[1]
        energy = cost + lambda1*off_count + lambda2*demand_penalty.sum(axis=1)
        return u, cost, feasible, energy, h, start

    @lru_cache(maxsize=None)
    def dispatch(self, t, commitment, B):
        """Minimum grid production cost at fixed commitment, via integer-tick DP.

        A feasible rounded-up dispatch supplies an upper bound. Reduced costs
        against any nonnegative demand multiplier give valid per-level pruning.
        The DP then minimizes over every retained level and every sufficient sum.
        """
        on = np.asarray(commitment, dtype=bool)
        L = 2**B-1
        lo, hi = self.lo[on,t], self.hi[on,t]
        if hi.sum() < self.d[t]:
            return float('inf'), None
        width = hi-lo
        a,b,c = self.a[on,t], self.b[on,t], self.c[on,t]
        assert (c>0).all() and (b+2*c*lo>0).all() and (width>0).all()  # audited instances
        if lo.sum() >= self.d[t]:
            return float((a+b*lo+c*lo**2).sum()), int((lo.sum()-self.d[t])*L)
        left, right = 0., max(b+2*c*hi)+1
        for _ in range(40):
            price = .5*(left+right)
            if np.clip((price-b)/(2*c),lo,hi).sum() < self.d[t]:
                left = price
            else:
                right = price
        levels = np.arange(L+1)
        p = lo[:,None]+width[:,None]*levels/L
        f = a[:,None]+b[:,None]*p+c[:,None]*p**2
        k = np.clip(np.ceil((np.clip((right-b)/(2*c),lo,hi)-lo)*L/width),0,L).astype(int)
        assert (lo*L+width*k).sum() >= self.d[t]*L
        upper = f[np.arange(len(k)),k].sum()
        reduced = f-right*p
        base = reduced.min(axis=1)
        allowance = max(0., upper-right*self.d[t]-base.sum()) + 1e-6
        dp = np.array([0.])
        baseline = lo.sum()*L
        for w, costs, rc, minimum in zip(width, f, reduced, base):
            keep = levels[rc-minimum<=allowance]
            baseline += w*keep.min()
            shifts = w*(keep-keep.min())
            nxt = np.full(len(dp)+shifts.max(), np.inf)
            for shift, cost in zip(shifts, costs[keep]):
                dest = nxt[shift:shift+len(dp)]
                np.minimum(dest, dp+cost, out=dest)
            dp = nxt
        first = max(0,self.d[t]*L-baseline)
        best = first + dp[first:].argmin()
        return float(dp[best]), int(baseline+best-self.d[t]*L)

