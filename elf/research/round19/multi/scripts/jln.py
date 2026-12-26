"""JLN: joint lateral-neighbourhood re-synthesis (round 19, agent multi).
Universe = all values of the program + fresh values reachable by derivations with <= 2 fresh values of any
current value; CP-SAT picks the smallest closed, acyclic sub-DAG that contains all targets."""
import sys, json, time, collections
sys.path.insert(0, '/tmp/claude-0/s/149967386956/scratchpad/pylib')
sys.path.insert(0, '/home/user/classy/elf/research/round19/moves/scripts')
sys.path.insert(0, '/home/user/classy/elf/src')
import numpy as np
from dag import load_puzzles, defs_of, gc
import sched

def inv(t, z, limit):
    """all (op, a, b, u) with a op b == t, one operand z (array), the other u (returned). yields (form, u array, mask)"""
    z = np.asarray(z, dtype=np.int64)
    out = []
    u = t - z; out.append(('+', 'uz', u, u > 0))            # t = u + z
    m = z <= limit - t; out.append(('-', 'uz', np.where(m, t + z, 0), m))   # t = u - z
    u = z - t; out.append(('-', 'zu', u, u > 0))            # t = z - u
    m = (t % z == 0); out.append(('*', 'uz', np.where(m, t // z, 0), m))     # t = u * z
    m = z <= limit // t; out.append(('/', 'uz', np.where(m, t * z, 0), m))  # t = u / z
    m = (z % t == 0) ; out.append(('/', 'zu', np.where(m, z // t, 0), m))    # t = z / u
    return out

def build_universe(sv, D, targets, limit, cap3=150, cap4=150, log=print):
    S = sorted(set(sv)); pool = np.array(S + sorted(D), dtype=np.int64); N = len(pool)
    pset = set(int(v) for v in pool); Sset = set(S)
    # S1: all pool x pool results
    A = np.repeat(pool, N); B = np.tile(pool, N)
    res = []
    m = (A <= B) & (A <= limit - B); res.append((0, A[m], B[m], A[m] + B[m]))
    m = A > B; res.append((1, A[m], B[m], A[m] - B[m]))
    m = (A <= B) & (A <= limit // B); res.append((2, A[m], B[m], A[m] * B[m]))
    m = (A > B) & (A % B == 0) & (B > 1); res.append((3, A[m], B[m], A[m] // B[m]))
    OPS = '+-*/'
    allv = np.concatenate([r[3] for r in res]); alla = np.concatenate([r[1] for r in res])
    allb = np.concatenate([r[2] for r in res]); allo = np.concatenate([np.full(len(r[3]), r[0], dtype=np.int8) for r in res])
    o = np.argsort(allv, kind='stable'); allv, alla, allb, allo = allv[o], alla[o], allb[o], allo[o]
    s1u = np.unique(allv)
    infresh = ~np.isin(s1u, pool)
    s1f = s1u[infresh]                         # fresh level-1 values
    log('pool %d, S1 distinct %d, fresh %d' % (N, len(s1u), len(s1f)))
    def s1_recipes(v, k=6):
        i = np.searchsorted(allv, v); out = []
        while i < len(allv) and allv[i] == v and len(out) < k:
            out.append((OPS[allo[i]], int(alla[i]), int(allb[i]))); i += 1
        return out
    def in_s1f(u):
        i = np.searchsorted(s1f, u); i[i >= len(s1f)] = 0
        return s1f[i] == u
    def triv(t):
        """sorted values that have a pool-pair recipe with t as an operand, with counts"""
        o = [t + pool[pool <= limit - t], t - pool[pool < t], pool[pool > t] - t, t * pool[pool <= limit // t],
             pool[(pool % t == 0) & (pool > t)] // t if t > 1 else pool[:0], (t // pool[(t % pool == 0) & (pool > 1) & (pool < t)])]
        return np.unique(np.concatenate(o), return_counts=True)
    def fresh_ok(t, u, tv):
        """u (array) is a fresh level-1 value that has a pool-pair recipe without t"""
        ok = in_s1f(u)
        if not ok.any(): return ok
        uu = u[ok]
        ca = np.searchsorted(allv, uu, 'right') - np.searchsorted(allv, uu, 'left')
        i = np.searchsorted(tv[0], uu); i[i >= len(tv[0])] = 0
        ct = np.where(tv[0][i] == uu, tv[1][i], 0)
        ok[ok] = ca > ct
        return ok
    rec = collections.defaultdict(set)         # node -> set of (op, a, b)
    for v, d in D.items(): rec[v].add(tuple(d))
    R2 = collections.defaultdict(list); cnt = collections.Counter()
    Dl = sorted(D)
    def mk(form, op, u, z):
        return (op, u, z) if form == 'uz' else (op, z, u)
    def canon(r):
        op, a, b = r
        if op in '+*' and a > b: a, b = b, a
        return (op, a, b)
    # R1: alternative recipes of current values from pool pairs
    for t in Dl:
        for r in s1_recipes(t, 50):
            rec[t].add(canon(r)); cnt['R1'] += 1
    # R2: one fresh value
    h = collections.defaultdict(set)
    TV = {}
    for t in Dl:
        tv = TV[t] = triv(t)
        for op, form, u, m in inv(t, pool, limit):
            m = m & (pool != t)
            m[m] = fresh_ok(t, u[m], tv)
            for uu, zz in zip(u[m].tolist(), pool[m].tolist()):
                R2[t].append(canon(mk(form, op, uu, zz))); h[uu].add(t)
    for t in Dl:
        for r in R2[t]: rec[t].add(r); cnt['R2'] += 1
    hub = np.array(sorted(h), dtype=np.int64)
    log('R2 recipes %d, fresh values with a 1-fresh use %d, with 2+ roots %d' % (cnt['R2'], len(h), sum(len(x) >= 2 for x in h.values())))
    # R3: t = u1 o u2, both fresh S1. kept when both have a 1-fresh use (h), ranked by h
    # R4: t = w o z, w = u o z2 (w fresh, not S1), u fresh S1 with h >= 1
    inter = {}
    for t in Dl:
        c3 = []; tv = TV[t]
        if len(hub):
            for op, form, u, m in inv(t, hub, limit):
                m = m & fresh_ok(t, hub, tv); m[m] = np.isin(u[m], hub)
                m[m] = fresh_ok(t, u[m], tv)
                for uu, zz in zip(u[m].tolist(), hub[m].tolist()):
                    if uu == t or zz == t: continue
                    c3.append((len(h[uu] - {t}) + len(h[zz] - {t}), canon(mk(form, op, uu, zz))))
        c3 = sorted(set(c3), reverse=True)[:cap3]
        for _, r in c3: rec[t].add(r); cnt['R3'] += 1
        c4 = []
        for op, form, w, m in (inv(t, pool, limit) if cap4 else []):
            m = m & (pool != t)
            ws = w[m]; zs = pool[m]
            keep = ~np.isin(ws, pool) & ~np.isin(ws, s1u[~np.isin(s1u, tv[0])])
            for ww, zz in zip(ws[keep].tolist(), zs[keep].tolist()):
                for op2, form2, u, m2 in inv(ww, pool, limit):
                    m2 = m2 & (pool != t); m2[m2] = np.isin(u[m2], hub)
                    m2[m2] = fresh_ok(t, u[m2], tv)
                    for uu, z2 in zip(u[m2].tolist(), pool[m2].tolist()):
                        if z2 == t: continue
                        c4.append((len(h[uu] - {t}), canon(mk(form, op, ww, zz)), ww, canon(mk(form2, op2, uu, z2))))
        c4 = sorted(set(c4), reverse=True)[:cap4]
        for _, r, ww, r2 in c4:
            rec[t].add(r); rec[ww].add(r2); cnt['R4'] += 1
    # recipes of fresh S1 nodes
    nodes = set(rec)
    for n in list(rec):
        for op, a, b in rec[n]:
            for x in (a, b):
                if x not in pset and x not in rec: nodes.add(x)
    todo = [n for n in nodes if n not in rec or (n not in D and n not in inter)]
    for n in nodes:
        if n in D: continue
        for r in s1_recipes(n, 12): rec[n].add(canon(r))
    # sanity
    for n in rec:
        for op, a, b in rec[n]:
            v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else (a // b if a % b == 0 else -1)
            assert v == n and 1 <= v <= limit, (n, op, a, b)
            for x in (a, b): assert x in Sset or x in rec, (n, op, a, b, x)
    log('universe: nodes %d (current %d), recipes %d, counts %s' % (len(rec), len(D), sum(len(x) for x in rec.values()), dict(cnt)))
    return rec

def solve(sv, D, targets, rec, tl=300, workers=1, log=print, fix=None):
    from ortools.sat.python import cp_model
    Sset = set(sv); M = len(D) + 2
    if fix is not None:           # fix = set of current values that keep their recipe; only the others may change
        use = set(D); st_ = []
        for n in D:
            if n in fix: continue
            for r in rec[n]: st_ += [q for q in r[1:] if q not in Sset]
        while st_:
            q = st_.pop()
            if q in use: continue
            use.add(q)
            for r in rec[q]: st_ += [z for z in r[1:] if z not in Sset]
        rec = {n: ({tuple(D[n])} if n in fix else rec[n]) for n in use}
    nodes = sorted(rec)
    m = cp_model.CpModel()
    x = {n: m.NewBoolVar('x') for n in nodes}
    lv = {n: m.NewIntVar(1, M, 'l') for n in nodes}
    ys = {}
    for n in nodes:
        yl = []
        for r in sorted(rec[n]):
            op, a, b = r
            if a == n or b == n: continue
            y = m.NewBoolVar('y'); ys[(n, r)] = y; yl.append(y)
            m.AddImplication(y, x[n])
            for q in {a, b}:
                if q in Sset: continue
                m.AddImplication(y, x[q])
                m.Add(lv[n] >= lv[q] + 1).OnlyEnforceIf(y)
        m.AddBoolOr(yl + [x[n].Not()])
    for t in targets:
        if t not in Sset: m.Add(x[t] == 1)
    m.Minimize(sum(x.values()))
    # hint = current program
    lvl = {}
    def L(v):
        if v in Sset: return 0
        if v not in lvl: lvl[v] = 1 + max(L(q) for q in D[v][1:])
        return lvl[v]
    for n in nodes:
        m.AddHint(x[n], 1 if n in D else 0)
        if n in D: m.AddHint(lv[n], L(n))
    for (n, r), y in ys.items():
        m.AddHint(y, 1 if (n in D and tuple(D[n]) == r) else 0)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = tl; s.parameters.num_search_workers = workers
    st = s.Solve(m)
    if log: log('cp-sat status %s obj %s bound %s time %.0fs' % (s.StatusName(st), s.ObjectiveValue(), s.BestObjectiveBound(), s.WallTime()))
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, s.StatusName(st), None
    newD = {}
    for n in nodes:
        if s.Value(x[n]):
            cands = [(s.Value(lv[n]), r) for (nn, r), y in ys.items() if nn == n and s.Value(y)]
            newD[n] = cands[0][1]
    newD = gc(newD, targets, Sset)
    return newD, s.StatusName(st), s.BestObjectiveBound()

def to_prog(sv, newD, base_order, nreg, seed=0):
    return sched.schedule(newD, base_order, sv, nreg, iters=20000, seed=seed)

def run(pid, prog, P, tl=300, log=print, caps=(150, 150)):
    from common import Puzzle
    p = P[pid]; S = set(p['sv'])
    D, order = defs_of(prog, p['sv'], p['nreg']); D = gc(D, p['targets'], S)
    t0 = time.time()
    rec = build_universe(p['sv'], D, p['targets'], p['limit'], caps[0], caps[1], log)
    t1 = time.time()
    newD, status, bound = solve(p['sv'], D, p['targets'], rec, tl, 1, log)
    out = dict(pid=pid, old_len=len(prog), old_vals=len(D), nodes=len(rec), recipes=sum(len(v) for v in rec.values()),
               status=status, bound=bound, t_enum=t1 - t0, t_solve=time.time() - t1)
    if newD is None: return out, None
    out['new_vals'] = len(newD); out['fresh_used'] = len([v for v in newD if v not in D])
    out['redef'] = len([v for v in newD if v in D and tuple(D[v]) != tuple(newD[v])])
    np_ = None
    if len(newD) < len(D):
        np_ = to_prog(p['sv'], newD, order, p['nreg'])
        out['sched_ok'] = np_ is not None
    return out, np_

def neighbourhood(D, Sset, centre, K):
    from dag import users_of
    U = users_of(D); seen = [centre]; ss = {centre}; i = 0
    while i < len(seen) and len(seen) < K:
        v = seen[i]; i += 1
        nb = [q for q in D[v][1:] if q not in Sset] + sorted(U.get(v, ()))
        for q in nb:
            if q not in ss and len(seen) < K: ss.add(q); seen.append(q)
    return ss

def sweep(sv, D, targets, rec, K=40, tl=8, log=print, centres=None, stop_first=False, seed=0):
    """exact CP-SAT on every K-value neighbourhood; returns (best newD or None, stats)"""
    import random
    Sset = set(sv); cs = sorted(D) if centres is None else list(centres)
    random.Random(seed).shuffle(cs)
    stats = collections.Counter(); best = None; t0 = time.time(); seen = set()
    for c in cs:
        nb = frozenset(neighbourhood(D, Sset, c, K))
        if nb in seen: continue
        seen.add(nb)
        newD, status, bound = solve(sv, D, targets, rec, tl, 1, None, fix=set(D) - nb)
        stats[status] += 1; stats['n'] += 1
        if newD is not None and len(newD) < len(D):
            stats['gain_nb'] += 1
            if best is None or len(newD) < len(best): best = newD
            if log: log('gain %d at centre %d (%.0fs)' % (len(D) - len(newD), c, time.time() - t0))
            if stop_first: break
        elif newD is not None and any(v not in D or tuple(D[v]) != tuple(newD[v]) for v in newD): stats['lateral_nb'] += 1
    stats['secs'] = round(time.time() - t0)
    return best, dict(stats)
