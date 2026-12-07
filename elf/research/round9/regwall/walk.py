#!/usr/bin/env python3
"""Register-aware value walk (regwall): tabu walk over equal-length value sets using single
exchanges (exch.single_exchanges), each set scheduled by the fit48 annealer. Score: (sum of
excess over the register limit across steps, annealer energy). Stops when a set fits 48 (or a
shorter set appears), then validates and optionally offers it to the store.

usage: nice -n 10 python3 walk.py PID STEPS_JSON [--secs 1] [--hours 1] [--offer] [--out F]
"""
import argparse, json, os, sys, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from valueset import ROOT, steps_to_valueset, all_recipes, peak, to_program  # noqa
import fit48  # noqa
from exch import single_exchanges, chain_exchanges, l1_witness, warm_order  # noqa
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa


def schedule(p, vals, base_order, base_rec, repl, secs, seed):
    """repl: dict removed value -> new value (placed where the removed one was)."""
    alts = all_recipes(p.sv, vals, p.limit)
    prio = {v: i for i, v in enumerate(base_order)}
    for w, w2 in repl.items():
        prio[w2] = prio[w] - 0.5
    gone = set(repl)
    prec = {}
    for v, r in base_rec.items():
        if v in alts and r[1] not in gone and r[2] not in gone:
            if r in alts[v]:
                prec[v] = r
            elif (r[0], r[2], r[1]) in alts[v]:
                prec[v] = (r[0], r[2], r[1])
    order, rec = warm_order(p.sv, vals, alts, prio, prec)
    for v in order:
        if rec[v] not in alts[v]:
            rec[v] = (rec[v][0], rec[v][2], rec[v][1])
    pk, o, rc, err = fit48.run_sa(p.sv, set(p.targets) - set(p.sv), order, rec, alts, 48, secs, seed)
    over, npk, E = fit48.run_sa.last
    # E is noisy in its low digits (annealer randomness): compare on a coarse grid
    return (int(over), round(E * 2) / 2, len(o)), pk, o, rc


def relevant(p, order, rec, nreg=48):
    """Non-target values worth exchanging: alive across, or computed at, an overflow step, plus
    the later readers of the values alive there."""
    T = set(p.targets)
    last, readers = {}, {}
    for i, v in enumerate(order):
        _, a, b = rec[v]
        for x in {a, b}:
            last[x] = i
            readers.setdefault(x, []).append(i)
    alive = set(v for v in p.sv if v in last)
    rel = {}
    for i, v in enumerate(order):
        _, a, b = rec[v]
        for x in {a, b}:
            if last[x] == i:
                alive.discard(x)
        if len(alive) + 1 > nreg:
            rel[v] = rel.get(v, 0) + 2
            for x in alive:
                rel[x] = rel.get(x, 0) + 1
                for j in readers[x]:
                    if j > i:
                        u = order[j]
                        rel[u] = rel.get(u, 0) + 1
                        # the other operand of a late reader: exchanging it can give the
                        # reader a recipe that does not read x
                        for y in rec[u][1:]:
                            if y != x and y in readers:
                                rel[y] = rel.get(y, 0) + 0.5
        if last.get(v, -1) > i:
            alive.add(v)
    return [v for v in sorted(rel, key=lambda x: -rel[x]) if v not in T and v not in set(p.sv)]


def targeted(p, order, rec, nreg=48, maxlate=3):
    """Exchanges aimed at the values alive across EVERY overflow step (the bottleneck): for such a
    value x, its readers after the last overflow step and the other operands of those readers.
    Returns [(w, x, late_readers)] with w the value to exchange."""
    last, readers = {}, {}
    for i, v in enumerate(order):
        _, a, b = rec[v]
        for x in {a, b}:
            last[x] = i
            readers.setdefault(x, []).append(i)
    alive = set(v for v in p.sv if v in last)
    common_alive, steps = None, []
    for i, v in enumerate(order):
        _, a, b = rec[v]
        for x in {a, b}:
            if last[x] == i:
                alive.discard(x)
        if len(alive) + 1 > nreg:
            steps.append(i)
            common_alive = set(alive) if common_alive is None else common_alive & alive
        if last.get(v, -1) > i:
            alive.add(v)
    if not steps:
        return []
    hi = steps[-1]
    T = set(p.targets)
    S = set(p.sv)
    out = []
    for x in common_alive:
        late = [order[j] for j in readers[x] if j > hi]
        if not late or len(late) > maxlate:
            continue
        ws = set()
        for r in late:
            if r not in T:
                ws.add(r)
            for y in rec[r][1:]:
                if y != x and y not in T and y not in S:
                    ws.add(y)
        for w in ws:
            out.append((w, x, late))
    return out


def all_recipes_one(v, pool, limit):
    """recipes a op b = v with a, b in pool (a set)."""
    out = []
    for b in pool:
        if b == v:
            continue
        a_ = v - b
        if a_ >= b and a_ in pool and a_ != v:
            out.append(('+', a_, b))
        a_ = v + b
        if a_ in pool:
            out.append(('-', a_, b))
        if v % b == 0:
            a_ = v // b
            if a_ >= b and a_ in pool and a_ != v:
                out.append(('*', a_, b))
        a_ = v * b
        if a_ <= limit and a_ in pool and a_ != v:
            out.append(('/', a_, b))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('steps')
    ap.add_argument('--secs', type=float, default=1.0)
    ap.add_argument('--hours', type=float, default=1.0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--per-w', type=int, default=6, help='max exchanges evaluated per removed value')
    ap.add_argument('--chains', action='store_true', help='also 2-for-2 chain exchanges')
    ap.add_argument('--scan', type=int, default=40, help='neighbours per step before taking the best one')
    ap.add_argument('--offer', action='store_true')
    ap.add_argument('--tag', default='regwall:walk', help='store tag, e.g. regwall:<source>')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    fit48.build_bin()
    rnd = random.Random(a.seed)
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    steps = [tuple(x) for x in json.load(open(a.steps))]
    vals, rec = steps_to_valueset(p.sv, steps)
    T = set(p.targets) - set(p.sv)
    alts = all_recipes(p.sv, vals, p.limit)
    order, recipe = fit48.initial_recipes(p.sv, vals, alts, rec)
    key, pk, o, rc = schedule(p, vals, order, recipe, {}, 3.0, a.seed)
    cur = (key, vals, o, rc, ())
    best = cur
    print('start', key, 'peak', pk, flush=True)
    seen = {frozenset(vals)}
    t0 = time.time()
    nev = 0
    it = 0
    found = None
    while time.time() - t0 < a.hours * 3600 and not found:
        it += 1
        ckey, cvals, co, crc, hist = cur
        calts = all_recipes(p.sv, cvals, p.limit)
        rel = relevant(p, co, crc)
        rnd.shuffle(rel)
        # bottleneck-targeted exchanges first (all of them, no per-value cap)
        tg = targeted(p, co, crc)
        rnd.shuffle(tg)
        tmap = {}
        for w, x, late in tg:
            tmap.setdefault(w, []).append((x, late))
        order_w = list(tmap) + [w for w in rel if w not in tmap]
        nbest = None
        improved = False
        nn = 0
        W = l1_witness(set(p.sv) | set(cvals), p.limit) if a.chains else None
        for w in order_w:
            cands = [({w_: w2}, newv) for w_, w2, newv in single_exchanges(p.sv, cvals, calts, T, p.limit, restrict={w})]
            if w in tmap:
                # keep exchanges after which some late reader of a bottleneck value no longer
                # has to read it (it is removed or has a recipe without it)
                keep = []
                for repl, newv in cands:
                    nv = set(newv) | set(p.sv)
                    ok = False
                    for x, late in tmap[w]:
                        for r in late:
                            if r not in nv:
                                ok = True
                            elif any(x not in (aa, bb) and aa in nv and bb in nv
                                     for op, aa, bb in all_recipes_one(r, nv, p.limit)):
                                ok = True
                    if ok:
                        keep.append((repl, newv))
                rest = [c for c in cands if c not in keep]
                rnd.shuffle(keep)
                rnd.shuffle(rest)
                cands = keep + rest          # all of them, the targeted ones first
                if a.chains:                 # 2-for-2 only around the bottleneck (slow in Python)
                    pairs = [(x, w) for x in set(crc[w][1:]) if x in calts and x not in T]
                    pairs += [(w, r) for r in cvals if r not in T and w in crc[r][1:]]
                    ch = [({w1: x1, w2: x2}, newv) for w1, w2, x1, x2, newv in
                          chain_exchanges(p.sv, cvals, calts, T, p.limit, pairs, W)]
                    rnd.shuffle(ch)
                    cands += ch
                cap = len(cands)
            else:
                rnd.shuffle(cands)
                cap = a.per_w
            for repl, newv in cands[:cap]:
                fs = frozenset(newv)
                if fs in seen:
                    continue
                seen.add(fs)
                nev += 1
                nn += 1
                k2, pk2, o2, rc2 = schedule(p, newv, co, crc, repl, a.secs, a.seed * 1000003 + nev)
                cand = (k2, newv, o2, rc2, hist + (tuple(repl.items()),))
                if pk2 <= 48 or k2[2] < len(vals):
                    found = cand
                    break
                if nbest is None or k2 < nbest[0]:
                    nbest = cand
                if k2 < ckey:
                    improved = True
                    break
            if found or improved or nn >= a.scan:
                break
            if time.time() - t0 > a.hours * 3600:
                break
        if found:
            break
        if nbest is None:
            print('no unseen neighbours; stop', flush=True)
            break
        # tabu walk: move to the best neighbour found (improving or not)
        cur = nbest
        if cur[0] < best[0]:
            best = cur
        print('it %d: %s -> %s (best %s) nbrs %d evals %d depth %d %.0fs' % (
            it, ckey, cur[0], best[0], nn, nev, len(cur[4]), time.time() - t0), flush=True)
        if a.out:
            k, v_, o_, r_, h_ = best
            json.dump({'pid': p.id, 'key': k, 'steps': [[v] + list(r_[v]) for v in o_], 'hist': h_},
                      open(a.out + '.best', 'w'))
    if found:
        k2, newv, o2, rc2, hist = found
        print('FIT', k2, hist, flush=True)
        if a.out:
            json.dump({'pid': p.id, 'steps': [[v] + list(rc2[v]) for v in o2], 'hist': hist}, open(a.out, 'w'))
        prog = to_program(p.sv, o2, rc2, 48)
        err = common.check(p, prog)
        print('validate', err or 'OK', len(prog), flush=True)
        if not err and a.offer:
            st = common.load_store()
            old = st[p.id]['len']
            if common.offer(st, p, prog, a.tag):
                common.save_store(st)
                print('STORE %s %d -> %d' % (p.id, old, len(prog)), flush=True)


if __name__ == '__main__':
    main()
