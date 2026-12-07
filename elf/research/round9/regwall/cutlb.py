#!/usr/bin/env python3
"""Lower bound on the register peak of a value set: in any order, the prefix D of size s (a
down-closed set) has boundary B(D) = {x in D or starts : x has a reader outside D}, and the step
that completes D needs at least |B(D)| registers. So peak >= max_s min_{D, |D|=s} |B(D)|.
With --recipes, the recipe of every value may be chosen per D (a weaker but valid bound for the
joint problem). CP-SAT, 1 worker.

usage: python3 cutlb.py PID STEPS_JSON [--recipes] [--s a:b:step]
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from valueset import ROOT, steps_to_valueset, all_recipes  # noqa
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa
from ortools.sat.python import cp_model


def min_boundary(sv, vals, alts, targets, s, use_recipes, tlim=60.0, need=None):
    """need: if given, stop as soon as a D with boundary < need is found (feasibility)."""
    m = cp_model.CpModel()
    y = {v: m.NewBoolVar('y%d' % i) for i, v in enumerate(vals)}
    for v in sv:
        y[v] = 1
    m.Add(sum(y[v] for v in vals) == s)
    readers = {}  # x -> list of (reader, literal that the reader uses x)
    for v in vals:
        rs = alts[v]
        if use_recipes and len(rs) > 1:
            z = [m.NewBoolVar('') for _ in rs]
            m.AddExactlyOne(z)
            for zj, (op, a, b) in zip(z, rs):
                for x in {a, b}:
                    if not isinstance(y[x], int):
                        m.AddBoolOr([y[x], zj.Not(), y[v].Not()])
                    readers.setdefault(x, []).append((v, zj))
        else:
            op, a, b = rs[0]
            for x in {a, b}:
                if not isinstance(y[x], int):
                    m.AddImplication(y[v], y[x])
                readers.setdefault(x, []).append((v, None))
    bvars = []
    for x, lst in readers.items():
        bx = m.NewBoolVar('')
        bvars.append(bx)
        yx = y[x]
        for r, lit in lst:
            # x in D, r not in D, r uses x -> bx
            cond = []
            if not isinstance(yx, int):
                cond.append(yx)
            cond.append(y[r].Not())
            if lit is not None:
                cond.append(lit)
            m.AddBoolOr([bx] + [c.Not() for c in cond])
    obj = sum(bvars)
    if need is not None:
        m.Add(obj <= need - 1)
    else:
        m.Minimize(obj)
    sol = cp_model.CpSolver()
    sol.parameters.num_workers = 1
    sol.parameters.max_time_in_seconds = tlim
    st = sol.Solve(m)
    if need is not None:
        return {cp_model.FEASIBLE: 'feasible', cp_model.OPTIMAL: 'feasible', cp_model.INFEASIBLE: 'INFEASIBLE'}.get(st, 'unknown')
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return int(sol.ObjectiveValue()), int(sol.BestObjectiveBound()), st == cp_model.OPTIMAL
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('steps')
    ap.add_argument('--recipes', action='store_true')
    ap.add_argument('--s', default='')
    ap.add_argument('--tlim', type=float, default=30)
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    steps = [tuple(x) for x in json.load(open(a.steps))]
    vals, rec = steps_to_valueset(p.sv, steps)
    if a.recipes:
        alts = all_recipes(p.sv, vals, p.limit)
    else:
        alts = {v: [rec[v]] for v in vals}
    T = set(p.targets)
    if a.s:
        lo, hi, st = map(int, a.s.split(':'))
        ss = range(lo, hi, st)
    else:
        ss = range(10, len(vals), 10)
    best = 0
    for s in ss:
        r = min_boundary(p.sv, vals, alts, T, s, a.recipes, a.tlim)
        print('s=%d min boundary %s' % (s, r), flush=True)
        if r and r[2]:
            best = max(best, r[0])
    print('lower bound on peak (optimal cuts only):', best)


if __name__ == '__main__':
    main()
