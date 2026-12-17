"""Global exact selection over a designed universe (set level), for small random-like puzzles.
usage: gsel.py PID [--seed-frontier] [--time T] [--slack S] [--rounds R]"""
import sys, time, argparse, itertools, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from ortools.sat.python import cp_model

def ops_results(a, b, limit):
    """all valid results of unordered pair (a,b), a,b>=1: yields (r, op, x, y) meaning r = x op y"""
    out = []
    s = a + b
    if s <= limit: out.append((s, '+', a, b))
    if a != b:
        hi, lo = (a, b) if a > b else (b, a)
        out.append((hi - lo, '-', hi, lo))
        if lo > 1 and hi % lo == 0: out.append((hi // lo, '/', hi, lo))
    m = a * b
    if m <= limit and a > 1 and b > 1: out.append((m, '*', a, b))
    return out

def levels(base, limit, maxc, cap=3_000_000):
    """solo tree cost from base (no sharing): cost dict up to maxc."""
    c = {v: 0 for v in base}
    by = {0: list(c)}
    for k in range(1, maxc + 1):
        new = {}
        for i in range(0, (k - 1) // 2 + 1):
            j = k - 1 - i
            A, B = by.get(i, []), by.get(j, [])
            if len(A) * len(B) > 60_000_000: continue
            for a in A:
                for b in B:
                    if i == j and b > a: continue
                    for r, op, x, y in ops_results(a, b, limit):
                        if r not in c and r not in new: new[r] = k
                if len(new) > cap: break
        c.update(new); by[k] = list(new)
    return c, by

def decomps(t, c, limit, cmax):
    """all (cost, op, x, y) with t = x op y, x,y in c, c[x]+c[y]+1 <= cmax."""
    out = []
    for a, ca in c.items():
        if ca + 1 > cmax: continue
        cands = []
        if a < t: cands.append(('+', a, t - a))
        cands.append(('-', t + a, a))          # t = (t+a) - a
        if a > t: cands.append(('-', a, a - t))
        if a > 1 and t % a == 0 and t // a > 1: cands.append(('*', a, t // a))
        if a > 1 and t * a <= limit: cands.append(('/', t * a, a))
        if a > t and a % t == 0 and t > 0: cands.append(('/', a, a // t))
        for op, x, y in cands:
            o = y if x == a else x
            if o == a and op in '+*' : pass
            co = c.get(o)
            if co is None or x > limit or y > limit: continue
            if op in '+*' and x > y: continue   # dedupe commutative
            if ca + co + 1 <= cmax: out.append((ca + co + 1, op, x, y))
    return list(set(out))

def build_universe(p, base, c, slack, K, K2):
    U = set()
    def expand(v, depth=0):
        if v in U or c.get(v, 99) == 0: return
        U.add(v)
        ds = sorted(decomps(v, c, p.limit, c[v]))[:K2]
        for _, op, x, y in ds:
            expand(x, depth + 1); expand(y, depth + 1)
    tc = {}
    for t in p.targets:
        if t in base: continue
        cm = None
        for cmax in range(1, 9):
            ds = decomps(t, c, p.limit, cmax)
            if ds: cm = cmax; break
        if cm is None: raise SystemExit('target unreachable at cost 8: %d' % t)
        tc[t] = cm
        ds = sorted(decomps(t, c, p.limit, cm + slack))[:K]
        U.add(t)
        for _, op, x, y in ds:
            expand(x); expand(y)
    return U, tc

def all_derivs(U, base, limit):
    vals = sorted(set(U) | set(base))
    Us = set(U)
    D = {}
    for i, a in enumerate(vals):
        for b in vals[:i + 1]:
            for r, op, x, y in ops_results(a, b, limit):
                if r in Us: D.setdefault(r, []).append((op, x, y))
    return D

def solve(p, U, D, base, tl, hint=None, workers=1, ub=None):
    m = cp_model.CpModel()
    base = set(base)
    U = [v for v in U if v in D]         # underivable values are useless
    Uset = set(U)
    changed = True
    while changed:                        # drop derivations using removed values
        changed = False
        for v in list(Uset):
            D[v] = [d for d in D[v] if (d[1] in base or d[1] in Uset) and (d[2] in base or d[2] in Uset)]
            if not D[v]: Uset.discard(v); changed = True
    U = sorted(Uset)
    for t in p.targets:
        if t not in base and t not in Uset: return None
    x = {v: m.NewBoolVar('x%d' % v) for v in U}
    N = min(len(U), ub or 10**9)
    rk = {v: m.NewIntVar(1, N, 'r%d' % v) for v in U}
    nd = 0
    for v in U:
        ds = []
        for op, a, b in D[v]:
            d = m.NewBoolVar(''); nd += 1
            ds.append(d)
            for o in {a, b}:
                if o in base: continue
                m.AddImplication(d, x[o])
                m.Add(rk[v] >= rk[o] + 1).OnlyEnforceIf(d)
        m.AddBoolOr(ds + [x[v].Not()])
    for t in p.targets:
        if t not in base: m.Add(x[t] == 1)
    m.Minimize(sum(x.values()))
    if ub: m.Add(sum(x.values()) <= ub)
    if hint:
        for v in U: m.AddHint(x[v], 1 if v in hint else 0)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = tl; s.parameters.num_workers = workers
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return dict(status=s.StatusName(st), nU=len(U), nd=nd)
    chosen = sorted((s.Value(rk[v]), v) for v in U if s.Value(x[v]))
    return dict(status=s.StatusName(st), obj=len(chosen), bound=s.BestObjectiveBound(), chosen=[v for _, v in chosen], nU=len(U), nd=nd)

def to_program(p, chosen, D):
    """order by dependency, one register per value (requires len<=free regs) else simple last-use reuse."""
    have = set(p.sv); order = []; rem = list(chosen)
    while rem:
        prog = False
        for v in list(rem):
            for op, a, b in D[v]:
                if a in have and b in have:
                    order.append((v, op, a, b)); have.add(v); rem.remove(v); prog = True; break
        if not prog: raise SystemExit('cyclic selection')
    # prune values not needed
    need = set(p.targets); keep = []
    for v, op, a, b in reversed(order):
        if v in need: keep.append((v, op, a, b)); need.add(a); need.add(b)
    order = keep[::-1]
    last = {}
    for k, (v, op, a, b) in enumerate(order): last[a] = k; last[b] = k
    reg = {}; free = list(range(len(p.sv), p.nreg))[::-1]
    for i, s in enumerate(p.sv): reg.setdefault(s, i)
    out = []
    for k, (v, op, a, b) in enumerate(order):
        ra, rb = reg[a], reg[b]
        for o in {a, b}:
            if last.get(o) == k and o in reg and reg[o] >= 0:
                free.append(reg[o]); del reg[o]
        if not free: raise SystemExit('out of registers')
        d = free.pop(); reg[v] = d
        if v not in last: free.append(d); del reg[v]
        out.append([op, ra, rb, d])
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('--seed-frontier', action='store_true'); ap.add_argument('--time', type=float, default=120)
    ap.add_argument('--slack', type=int, default=1); ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--K', type=int, default=200); ap.add_argument('--K2', type=int, default=6); ap.add_argument('--maxc', type=int, default=3)
    ap.add_argument('--store', default=None); ap.add_argument('--workers', type=int, default=1); ap.add_argument('--all1', action='store_true'); ap.add_argument('--regoal', action='store_true'); ap.add_argument('--out', default=None)
    a = ap.parse_args()
    P = {p.id: p for p in load_puzzles()}; p = P[a.pid]
    st = json.load(open(a.store)) if a.store else load_store()
    fl = st[p.id]['len']; fvals = [v[0] for v in values(p, st[p.id]['prog'])]
    t0 = time.time()
    base = list(dict.fromkeys(p.sv))
    c, by = levels(base, p.limit, a.maxc)
    print(p.id, 'n=%d limit=%d starts=%d frontier=%d' % (len(p.targets), p.limit, len(base), fl), 'levels', {k: len(v) for k, v in by.items()}, 't=%.0fs' % (time.time() - t0), flush=True)
    best = None; bestD = None
    if a.seed_frontier:
        U = set(fvals) - set(base); best = dict(obj=len(U), chosen=sorted(U))
        print(' seed length', len(U), flush=True)
    else:
        U, tc = build_universe(p, base, c, a.slack, a.K, a.K2)
        print(' solo target costs', sorted(tc.values()), 'sum', sum(tc.values()), '|U|=%d' % len(U), flush=True)
    def expand(pool_vals):
        add = set()
        pool = base + list(pool_vals)
        c2, by2 = levels(pool, p.limit, 1)
        add |= set(by2[1]) if a.all1 else set()
        goals = [t for t in p.targets if t not in base] + ([v for v in pool_vals] if a.regoal else [])
        for t in goals:
            for cmax in (1, 2, 3):
                ds = decomps(t, c2, p.limit, cmax)
                for _, op, x, y in sorted(ds)[:a.K]:
                    for o in (x, y):
                        if c2[o] > 0: add.add(o)
                if len(ds) >= a.K: break
        return add - set(base)
    for rnd in range(a.rounds):
        if best: U = set(best['chosen']) | expand(best['chosen'])
        D = all_derivs(U, base, p.limit)
        r = solve(p, U, D, base, a.time, hint=set(best['chosen']) if best else None, ub=best['obj'] if best else None, workers=a.workers)
        if r is None or 'obj' not in r: print(' round', rnd, 'no solution', r); break
        print(' round %d |U|=%d derivs=%d -> obj %d (bound %.1f, %s) t=%.0fs' % (rnd, r['nU'], r['nd'], r['obj'], r['bound'], r['status'], time.time() - t0), flush=True)
        stop = best is not None and r['obj'] >= best['obj'] and set(r['chosen']) == set(best['chosen'])
        if best is None or r['obj'] <= best['obj']: best = r; bestD = D
        if stop: break
    if best and bestD:
        prog = to_program(p, best['chosen'], bestD)
        err = check(p, prog)
        print('RESULT', p.id, 'len', len(prog), 'frontier', fl, 'check', err, 'seeded' if a.seed_frontier else 'scratch', 'cpu %.0fs' % (time.time() - t0))
        if a.out and not err: json.dump({p.id: prog}, open(a.out, 'w'))
main()
