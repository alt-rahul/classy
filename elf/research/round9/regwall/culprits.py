#!/usr/bin/env python3
"""Bottleneck analysis: for each value x of a set, schedule with x costing no register.
Values whose removal from the register count makes the set fit (or cuts the excess most) are
the ones an exchange or a different derivation has to get rid of.

usage: nice -n 10 python3 culprits.py PID STEPS_JSON [--secs 1] [--only-alive]
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from valueset import ROOT, steps_to_valueset, all_recipes, peak  # noqa
import fit48  # noqa
from walk import relevant  # noqa
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('steps')
    ap.add_argument('--secs', type=float, default=1.0)
    ap.add_argument('--all', action='store_true', help='try every value, not only the relevant ones')
    ap.add_argument('--bin', default=None)
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    steps = [tuple(x) for x in json.load(open(a.steps))]
    vals, rec = steps_to_valueset(p.sv, steps)
    alts = all_recipes(p.sv, vals, p.limit)
    order, recipe = fit48.initial_recipes(p.sv, vals, alts, rec)
    T = set(p.targets) - set(p.sv)
    pk, o, rc, err = fit48.run_sa(p.sv, T, order, recipe, alts, 48, 3.0, 1, binary=a.bin)
    base = fit48.run_sa.last
    print('base peak', pk, 'over/npeak/E', base, flush=True)
    cand = list(p.sv) + list(vals) if a.all else relevant(p, o, rc) + [v for v in p.sv]
    if not a.all:
        # relevant() drops targets/starts; add back alive targets/starts too
        cand = list(dict.fromkeys(cand + [v for v in vals if v in T]))
    res = []
    for x in cand:
        pk2, o2, rc2, err = fit48.run_sa(p.sv, T, o, rc, alts, 48, a.secs, 7, free=[x], binary=a.bin)
        over, npk, E = fit48.run_sa.last
        res.append((over, E, x))
        if over < base[0]:
            print('  free %d: over %d peak %d' % (x, over, pk2), flush=True)
    res.sort()
    print('best:', res[:15])


if __name__ == '__main__':
    main()
