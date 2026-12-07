# Shared-hub joint rebuild ("hubscan"): one scan of a value set V for a new hub value U (one op from V) through which
# >= 2 existing values x_i can be re-derived as x_i = U op w_i, with w_i in V (cost 0) or one op from V (cost 1), such that
# the private cones freed (f_i values each) outweigh the new values: gain = sum(f_i - c_i) - 1 >= 1. Exact verification.
import numpy as np, time, itertools
from lib import *
from relink import G, prune, mask

def derivation(p, V):
    """one support (a, op, b) per non-start value, in closure order from the starts"""
    sv = set(p.sv); known = set(sv); D = {}; S = sorted(V)
    if 1 in V and 1 not in known and len(V) > 1: known.add(1); D[1] = (S[-1], '/', S[-1])
    ch = True
    while ch:
        ch = False
        kl = sorted(known)
        for i, a in enumerate(kl):
            for b in kl[i:]:
                for v, op, x, y in ((a + b, '+', a, b), (b - a, '-', b, a), (a * b, '*', a, b), (b // a if b % a == 0 else 0, '/', b, a)):
                    if v in V and v not in known and v not in D: D[v] = (x, op, y)
        new = [v for v in D if v not in known]
        if new: known.update(new); ch = True
    return D
def cones(p, V, D):
    """f(x): private cone of x on the support DAG (values used only for x, transitively), non-target, non-start"""
    T = set(p.targets); users = collections.defaultdict(set)
    for v, (a, op, b) in D.items(): users[a].add(v); users[b].add(v)
    C = {}
    for x in D:
        Rm = set(); q = [D[x][0], D[x][2]]
        while q:
            r = q.pop()
            if r in Rm or r not in D or r in T or r == x: continue
            if users[r] <= (Rm | {x}): Rm.add(r); q += [D[r][0], D[r][2]]; q += [y for y in (D[x][0], D[x][2])]
        # second pass until stable
        ch = True
        while ch:
            ch = False
            for r in list(Rm):
                for y in (D[r][0], D[r][2]):
                    if y in D and y not in T and y not in Rm and y != x and users[y] <= (Rm | {x}): Rm.add(y); ch = True
        C[x] = Rm
    return C
def s1(p, V):
    v = np.array(sorted(V), dtype=np.int64); n = len(v); L = p.limit
    I, J = np.triu_indices(n); a = v[I]; b = v[J]   # a <= b
    out = [a + b, b - a]
    ok = (a > 1) & (a.astype(np.float64) * b.astype(np.float64) < 9e18)
    pr = np.where(ok, a * np.where(ok, b, 1), 0); out.append(pr)
    q = np.where((a > 1) & (b % np.maximum(a, 1) == 0), b // np.maximum(a, 1), 0); out.append(q)
    r = np.concatenate(out); r = r[(r > 0) & (r <= L)]; r, cn = np.unique(r, return_counts=True)
    k = ~np.isin(r, v); return r[k], v, cn[k]
def s1x(p, v, x):
    """one-op results of x with every member of v (same enumeration as s1), with counts"""
    L = p.limit; a = np.minimum(v, x); b = np.maximum(v, x)
    out = [a + b, b - a]
    ok = (a > 1) & (a.astype(np.float64) * b.astype(np.float64) < 9e18)
    out.append(np.where(ok, a * np.where(ok, b, 1), 0)); out.append(np.where((a > 1) & (b % np.maximum(a, 1) == 0), b // np.maximum(a, 1), 0))
    r = np.concatenate(out); r = r[(r > 0) & (r <= L)]; return np.unique(r, return_counts=True)
def scan(p, V, want_neutral=False, maxver=400):
    D = derivation(p, V); 
    if set(D) | set(p.sv) != set(V) | set(p.sv): return None
    C = cones(p, V, D); S1, v, S1n = s1(p, V); L = p.limit
    xs = [x for x in D if len(C[x]) >= 1]
    est = np.full(len(S1), -1, dtype=np.int64); cnt = np.zeros(len(S1), dtype=np.int64); cnt0 = np.zeros(len(S1), dtype=np.int64)
    rel = {}
    U = S1; Uf = U.astype(np.float64)
    for x in xs:
        f = len(C[x]); best = np.full(len(U), 9, dtype=np.int64)
        xr, xc = s1x(p, v, x); pos = np.searchsorted(S1, xr); pos[pos >= len(S1)] = 0; hit = S1[pos] == xr
        free = np.ones(len(S1), dtype=bool); free[pos[hit]] = S1n[pos[hit]] > xc[hit]     # derivable in one op without x
        cand = [np.abs(x - U), np.where(Uf + x <= L, x + U, 0), np.where((U > 1) & (x % np.maximum(U, 1) == 0), x // np.maximum(U, 1), 0),
                np.where(U % x == 0, U // x, 0), np.where((Uf * x <= min(L, 9e18)) & (x > 1), U * (x if x * 1.0 * 1 < 4e9 or True else 1) if x < 3e9 else 0, 0)]
        ws = []
        for w in cand:
            w = np.where((w == x) | (w == U) | (w <= 0), 0, w)
            pw = np.searchsorted(S1, w); pw[pw >= len(S1)] = 0; in1 = (S1[pw] == w) & free[pw]
            c = np.where(np.isin(w, v), 0, np.where(in1, 1, 9)); c = np.where((w == 0) | ~free, 9, c)
            ws.append((w, c)); best = np.minimum(best, c)
        g = f - best; m = g > 0
        est[m] += g[m]; cnt[m] += 1; cnt0[m & (best == 0)] += 1
        rel[x] = (ws, best)
    res = []
    order = np.argsort(-est)
    T = set(p.targets); nver = 0; base = len(V - set(p.sv)); stats = collections.Counter()
    for k in order:
        e = int(est[k])
        if e < (0 if want_neutral else 1) or nver >= maxver: break
        if cnt[k] < 2: stats['single'] += 1; continue      # single-value re-derivation = stock rebuild territory
        u = int(U[k]); add = {u}; used = []
        cov = set(); tot = -1
        for x in sorted(xs, key=lambda x: -(len(C[x]) - int(rel[x][1][k]))):
            ws, best = rel[x]
            if x in cov or u in C[x] or x in add or any(x == w_ for _, w_, _ in used): continue
            for w, c in ws:
                if c[k] == best[k]:
                    wv = int(w[k]); m = len(C[x] - cov) - int(c[k]) - (1 if wv in cov else 0)
                    if m > 0 and wv not in C[x] and all(wv != x_ for x_, _, _ in used): add.add(wv); used.append((x, wv, int(c[k]))); cov |= C[x]; tot += m
                    break
        if tot < (0 if want_neutral else 1) or len(used) < 2: stats['est2_fail'] += 1; continue
        W = set(V) | add; g = G(p, W); al = bytearray([1]) * g.n
        nver += 1
        if not g.valid(al): stats['invalid'] += 1; continue
        cone = set(); 
        for x, w, c in used: cone |= C[x]
        first = [g.ix[r] for r in cone]; rest = [i for i in range(g.n) if g.vals[i] not in add]
        prune(g, al, first); prune(g, al, rest + [g.ix[a] for a in add])
        newV = {g.vals[i] for i in range(g.n) if al[i]}; c2 = len(newV - set(p.sv))
        stats['ver_%+d' % (c2 - base)] += 1
        if c2 < base or (want_neutral and c2 == base): res.append((c2 - base, u, used, newV))
        if c2 < base: break
    return res, stats, len(S1), len(xs)
if __name__ == '__main__':
    import sys
    st = store(sys.argv[1]); ids = sys.argv[2:]
    for pid in ids:
        p = P[pid]; V = vals(p, st[pid]['prog']); t0 = time.time()
        r = scan(p, V)
        if r is None: print(pid, 'derivation failed'); continue
        res, stats, n1, nx = r
        print(pid, FAM[pid], st[pid]['len'], 'S1', n1, 'xs', nx, dict(stats), [(d, u, used) for d, u, used, _ in res][:2], round(time.time() - t0, 1), flush=True)
