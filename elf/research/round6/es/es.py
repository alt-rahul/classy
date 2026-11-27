"""Exact shrink: given a superset V of values for a puzzle (union of several programs, or an annealer's spare-value set),
find with CP-SAT the smallest acyclic subset that derives every target from the starts, then schedule into 48 registers.
usage: python3 es.py <id> <tl> prog_json_file [prog_json_file ...]   (each file: {id: program} or [[id, program], ...])
"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../src')); sys.path.insert(0, os.path.join(HERE, '../../round4/beyond'))
from common import load_puzzles, check
from ortools.sat.python import cp_model
import wlib

def values_of(p, prog):
    regs = [0] * p.nreg
    for i, v in enumerate(p.sv): regs[i] = v
    out = []
    for op, a, b, d in prog:
        x, y = regs[a], regs[b]; r = {'+': x + y, '-': x - y, '*': x * y, '/': x // y}[op]; regs[d] = r; out.append(r)
    return out

def recipes(p, V):
    S = set(p.sv); allv = sorted(set(V) | S); Vs = set(V) - S
    rec = {v: [] for v in Vs}
    for i, a in enumerate(allv):
        for b in allv[i:]:
            for op, r in (('+', a + b), ('*', a * b), ('-', b - a), ('/', b // a if a and b % a == 0 else 0)):
                if r in rec:
                    if op == '-': rec[r].append(('-', b, a))
                    elif op == '/': rec[r].append(('/', b, a))
                    else: rec[r].append((op, a, b))
            if a == b: continue
            if b and a % b == 0 and (a // b) in rec: rec[a // b].append(('/', a, b))
    if 1 in rec and 1 not in S: rec[1].append(('/', allv[0], allv[0]))
    for v in rec: rec[v] = [r for r in set(rec[v]) if r[1] != v and r[2] != v]
    return rec

def solve(p, V, hint=None, tl=60.0, ub=None):
    S = set(p.sv); rec = recipes(p, V); T = set(p.targets) - S
    m = cp_model.CpModel(); n = len(rec)
    x = {v: m.NewBoolVar('') for v in rec}; lev = {v: m.NewIntVar(1, n, '') for v in rec}
    y = {}
    for v, rs in rec.items():
        ys = []
        for r in rs:
            b = m.NewBoolVar(''); y[v, r] = b; ys.append(b)
            for u in (r[1], r[2]):
                if u not in S: m.AddImplication(b, x[u]); m.Add(lev[v] >= lev[u] + 1).OnlyEnforceIf(b)
        m.Add(sum(ys) == x[v]) if ys else m.Add(x[v] == 0)
    for t in T:
        if t not in x: return None
        m.Add(x[t] == 1)
    obj = sum(x.values()); m.Minimize(obj)
    if ub is not None: m.Add(obj <= ub)
    if hint:   # hint = best program as an ordered list of (value, (op, a, b))
        hv = {}; order = {}
        for i, (v, r) in enumerate(hint):
            if v in x and v not in hv: hv[v] = r; order[v] = i + 1
        for v in x: m.AddHint(x[v], 1 if v in hv else 0); m.AddHint(lev[v], order.get(v, 1))
        for (v, r), b in y.items(): m.AddHint(b, 1 if hv.get(v) == r or (hv.get(v) and r[0] in '+*' and hv[v] == (r[0], r[2], r[1])) else 0)
    sv = cp_model.CpSolver(); sv.parameters.max_time_in_seconds = tl; sv.parameters.num_workers = 1
    st = sv.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    nn = {}
    for (v, r), b in y.items():
        if sv.Value(b): nn[v] = r
    return nn, sv.StatusName(st), sv.ObjectiveValue(), sv.BestObjectiveBound()

def emit(p, nn):
    lev = {}
    def L(v):
        if v in p.sv: return 0
        if v in lev: return lev[v]
        op, a, b = nn[v]; lev[v] = 1 + max(L(a), L(b)); return lev[v]
    od = sorted(nn, key=L)
    return wlib.try_emit5(p, nn, [od], tl=30.0)

if __name__ == '__main__':
    pid = sys.argv[1]; tl = float(sys.argv[2]); P = {p.id: p for p in load_puzzles('scored')}; p = P[pid]
    V = set(); progs = []
    for f in sys.argv[3:]:
        d = json.load(open(f)); d = dict(d) if isinstance(d, list) else d
        pr = d.get(pid); pr = pr['prog'] if isinstance(pr, dict) else pr
        if pr and check(p, pr) is None: progs.append(pr); V |= set(values_of(p, pr))
    best = min(len(x) for x in progs); bp = min(progs, key=len)
    regs = [0] * p.nreg
    for i, v in enumerate(p.sv): regs[i] = v
    hint = []
    for op, a, b, d in bp:
        xx, yy = regs[a], regs[b]; rr = {'+': xx + yy, '-': xx - yy, '*': xx * yy, '/': xx // yy}[op]; regs[d] = rr; hint.append((rr, (op, xx, yy)))
    t0 = time.time(); r = solve(p, V, hint, tl, ub=best)
    if r is None: print(pid, 'no solution', len(V)); sys.exit()
    nn, status, obj, bound = r
    prog = emit(p, nn) if obj < best else None
    print(pid, 'union', len(V), 'best', best, 'cpsat', int(obj), status, 'bound', int(bound), '%.0fs' % (time.time() - t0),
          'emitted', len(prog) if prog else None, 'valid', (check(p, prog) is None) if prog else None)
    if prog and check(p, prog) is None and len(prog) < best:
        json.dump(prog, open(os.path.join(HERE, f'es_{pid}.json'), 'w'))
