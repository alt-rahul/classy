#!/usr/bin/env python3
"""fit48: fit a value set into the register limit by choosing order + one recipe per value.

Input: a puzzle id and a value set, given as one of
  --prog FILE    a JSON register program (list of [op, i, j, d]); registers may exceed 48
                 (use --nreg-in to say how many it was written for); repeated values are merged
  --steps FILE   JSON list of [value, op, a, b] (operands by value), or {"steps": [...]} / {pid: {...}}
  --values FILE  JSON list of values (recipes are found inside the set)
The set may be shorter than the store but need more than 48 registers.

It runs the C++ annealer (fit48.cpp: shift / drag / recipe-switch moves over ALL recipes
a op b = v inside the set; targets need not stay live) for several seeds/rounds. Output: best peak
and the number of steps at it; if it fits, the program is validated with common.check and, with
--offer, inserted into store/best.json via common.offer + save_store. If it does not fit, the next
step is walk.py (equal-length value exchanges scheduled by the same annealer).

Example:
  nice -n 10 python3 research/round9/regwall/fit48.py scored_0774 --steps set.json --secs 60 --rounds 4
"""
import argparse, json, os, subprocess, sys, time, random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from valueset import ROOT, prog_values, steps_to_valueset, all_recipes, peak, to_program  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa: E402

BIN = os.path.join(HERE, 'fit48_bin')
BEAM = os.path.join(HERE, 'beam48_bin')


def build_bin():
    for b, src in ((BIN, 'fit48.cpp'), (BEAM, 'beam48.cpp')):
        src = os.path.join(HERE, src)
        if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(src):
            subprocess.run(['g++', '-O2', '-march=native', '-o', b, src], check=True)


def initial_recipes(sv, vals, alts, given=None):
    """Return (order, recipe) with every value derivable in order. Uses the given recipes/order if
    they are topological, otherwise a greedy availability order."""
    if given is not None:
        have = set(sv)
        ok = True
        for v in vals:
            op, a, b = given[v]
            if a not in have or b not in have:
                ok = False
                break
            have.add(v)
        if ok:
            return list(vals), dict(given)
    have = set(sv)
    left = list(vals)
    order, rec = [], {}
    while left:
        nxt = []
        prog = False
        for v in left:
            r = None
            if given is not None and v in given:
                op, a, b = given[v]
                if a in have and b in have:
                    r = given[v]
            if r is None:
                for (op, a, b) in alts[v]:
                    if a in have and b in have:
                        r = (op, a, b)
                        break
            if r is None:
                nxt.append(v)
            else:
                rec[v] = r
                order.append(v)
                have.add(v)
                prog = True
        if not prog:
            raise SystemExit('value set not derivable from starts: %d values stuck' % len(nxt))
        left = nxt
    return order, rec


def make_input(sv, targets, order, recipe, alts, nreg, free=()):
    k = len(sv)
    idx = {v: i for i, v in enumerate(sv)}
    for j, v in enumerate(order):
        idx[v] = k + j
    lines = ['%d %d %d' % (k, len(order), nreg)]
    T = set(targets)
    for v in order:
        al = alts[v]
        cur = al.index(recipe[v]) if recipe[v] in al else None
        if cur is None:  # commuted
            op, a, b = recipe[v]
            cur = al.index((op, b, a))
        lines.append('%d %d %d' % (1 if v in T else 0, len(al), cur))
        lines.append(' '.join('%s %d %d' % (op, idx[a], idx[b]) for op, a, b in al))
    lines.append(' '.join(str(k + j) for j in range(len(order))))
    if free:   # analysis: these values cost no register
        lines.append('%d %s' % (len(free), ' '.join(str(idx[v]) for v in free)))
    return '\n'.join(lines) + '\n'


def parse_out(sv, order, lines, M):
    val = list(sv) + list(order)
    new_order, new_rec = [], {}
    for ln in lines[:M]:
        u, op, a, b = ln.split()
        v = val[int(u)]
        new_order.append(v)
        new_rec[v] = (op, val[int(a)], val[int(b)])
    return new_order, new_rec


def run_beam(sv, targets, order, recipe, alts, nreg, width, seed, noise=0.0, cap=999):
    """Beam search over orders with the given recipes. Returns (peak, order, recipe) or None."""
    build_bin()
    inp = make_input(sv, targets, order, recipe, alts, nreg)
    res = subprocess.run([BEAM, str(width), str(seed), str(noise), str(cap)], input=inp,
                         capture_output=True, text=True)
    out = res.stdout.split('\n')
    if res.returncode != 0 or out[0].startswith('FAIL'):
        return None
    pk = int(out[0])
    o, rc = parse_out(sv, order, out[1:], len(order))
    return pk, o, rc


def run_sa(sv, targets, order, recipe, alts, nreg, secs, seed, args=(), free=(), binary=None):
    inp = make_input(sv, targets, order, recipe, alts, nreg, free)
    res = subprocess.run([binary or BIN, str(secs), str(seed)] + [str(a) for a in args], input=inp,
                         capture_output=True, text=True, check=True)
    out = res.stdout.split('\n')
    head = out[0].split()
    pk, M = int(head[0]), int(head[1])
    run_sa.last = [float(x) for x in head[2:]]   # over, npeak, energy (newer binary)
    new_order, new_rec = parse_out(sv, order, out[1:], M)
    return pk, new_order, new_rec, res.stderr


def load_set(p, a):
    if a.prog:
        prog = json.load(open(a.prog))
        steps = prog_values(p.sv, prog, a.nreg_in)
        vals, rec = steps_to_valueset(p.sv, steps)
    elif a.steps:
        d = json.load(open(a.steps))
        if isinstance(d, dict):
            d = d.get(p.id, d)
            d = d['steps'] if isinstance(d, dict) else d
        steps = [tuple(s) for s in d]
        for v, op, x, y in steps:
            r = {'+': x + y, '-': x - y, '*': x * y, '/': x // y if y else -1}[op]
            assert r == v and 1 <= v <= p.limit and (op != '/' or x % y == 0), ('bad step', v, op, x, y)
        vals, rec = steps_to_valueset(p.sv, steps)
    else:
        vals = [v for v in json.load(open(a.values)) if v not in set(p.sv)]
        vals = list(dict.fromkeys(vals))
        rec = None
    return vals, rec


def random_topo(sv, order, recipe, seed):
    rnd = random.Random(seed)
    have = set(sv)
    left = list(order)
    out = []
    while left:
        ready = [v for v in left if recipe[v][1] in have and recipe[v][2] in have]
        v = rnd.choice(ready)
        out.append(v)
        have.add(v)
        left.remove(v)
    return out


def fit(p, vals, rec, nreg=48, secs=30, rounds=4, seed=1, log=print, sa_args=(), random_start=False):
    """Returns (peak, order, recipe) of the best schedule found."""
    build_bin()
    alts = all_recipes(p.sv, vals, p.limit)
    targets = set(p.targets) - set(p.sv)
    miss = targets - set(vals)
    if miss:
        raise SystemExit('value set misses %d targets' % len(miss))
    order, recipe = initial_recipes(p.sv, vals, alts, rec)
    if random_start:
        order = random_topo(p.sv, order, recipe, seed)
    pk0 = peak(p.sv, order, recipe)
    best = ((pk0[0], len(order), pk0[2]), order, recipe)
    log('start: %d values, peak %d at %d steps (given order)' % (len(order), pk0[0], pk0[2]))
    cur_order, cur_rec = order, recipe
    for r in range(rounds):
        pk, o, rc, err = run_sa(p.sv, targets, cur_order, cur_rec, alts, nreg, secs, seed + r, sa_args)
        chk = peak(p.sv, o, rc)
        assert chk[0] == pk, (chk, pk)
        key = (pk, len(o), chk[2])
        log('round %d seed %d: peak %d at %d steps, %d values  (%s)' % (r, seed + r, pk, chk[2], len(o),
                                                                   err.strip().split('\n')[-1]))
        if key < best[0]:
            best = (key, o, rc)
        if best[0][0] <= nreg:
            break
        # restart the next round from the best so far half of the time
        if random.Random(seed + r).random() < 0.5:
            cur_order, cur_rec = best[1], best[2]
        else:
            cur_order, cur_rec = o, rc
    return best[0][0], best[1], best[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--prog'); g.add_argument('--steps'); g.add_argument('--values')
    ap.add_argument('--nreg-in', type=int, default=64)
    ap.add_argument('--nreg', type=int, default=48)
    ap.add_argument('--secs', type=float, default=30)
    ap.add_argument('--rounds', type=int, default=4)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--sa', default='', help='extra annealer args: base T0 T1 cycles')
    ap.add_argument('--out', help='write best schedule (steps JSON) here')
    ap.add_argument('--random-start', action='store_true', help='start from a random topological order')
    ap.add_argument('--offer', action='store_true', help='insert into the store if it fits and is shorter')
    ap.add_argument('--tag', default='regwall')
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    vals, rec = load_set(p, a)
    pk, order, recipe = fit(p, vals, rec, a.nreg, a.secs, a.rounds, a.seed, sa_args=a.sa.split(),
                            random_start=a.random_start)
    print('%s: %d instructions, best peak %d (limit %d)' % (p.id, len(order), pk, a.nreg))
    if a.out:
        json.dump({'pid': p.id, 'peak': pk, 'steps': [[v] + list(recipe[v]) for v in order]}, open(a.out, 'w'))
    if pk <= a.nreg:
        prog = to_program(p.sv, order, recipe, a.nreg)
        err = common.check(p, prog)
        print('validate:', err or 'OK', len(prog))
        if not err and a.offer:
            st = common.load_store()
            old = st[p.id]['len'] if p.id in st else None
            if common.offer(st, p, prog, a.tag):
                common.save_store(st)
                print('STORE: %s %s -> %d' % (p.id, old, len(prog)))
            else:
                print('store not improved (store has %d)' % st[p.id]['len'])


if __name__ == '__main__':
    main()
