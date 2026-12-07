#!/usr/bin/env python3
"""Equal-length value exchanges evaluated by the register scheduler (regwall).

A single exchange removes one non-target value w from the set and adds a new value w' (not in the
set) so that every value is still derivable: w' = a op b from values that do not need w, and the
values that needed w are derivable once w' is there. The program length stays the same; only the
48-register fit can change. Each new set is scheduled with the fit48 annealer (warm start from the
current best order) and scored by (peak, steps at peak).

usage: nice -n 10 python3 exch.py PID STEPS_JSON [--secs 1] [--levels 2] [--beam 4] [--offer]
"""
import argparse, json, os, sys, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from valueset import ROOT, steps_to_valueset, all_recipes, peak, to_program  # noqa
import fit48  # noqa
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa


def closure(sv, vals, alts, excl=()):
    have = set(sv)
    ex = set(excl)
    left = [v for v in vals if v not in ex]
    ch = True
    while ch:
        ch = False
        nxt = []
        for v in left:
            ok = False
            for op, a, b in alts[v]:
                if a in have and b in have:
                    ok = True
                    break
            if ok:
                have.add(v)
                ch = True
            else:
                nxt.append(v)
        left = nxt
    return have


def derivable_from(x, pool, limit):
    """some a op b = x with a, b in pool (a set)."""
    for b in pool:
        if x - b in pool and x - b >= 1:
            return True
        if x + b in pool:
            return True
        if x % b == 0 and x // b in pool:
            return True
        if x * b <= limit and x * b in pool:
            return True
    return False


def candidates_for(m, pool, limit):
    """values w' such that m = w' op y or y op w' (y in pool) or w' op w'."""
    out = set()
    for y in pool:
        if m - y >= 1: out.add(m - y)
        out.add(m + y)
        if y - m >= 1: out.add(y - m)
        if m % y == 0: out.add(m // y)
        if y % m == 0: out.add(y // m)
        if m * y <= limit: out.add(m * y)
    if m % 2 == 0: out.add(m // 2)
    r = int(round(m ** 0.5))
    for q in (r - 1, r, r + 1):
        if q > 0 and q * q == m: out.add(q)
    return {c for c in out if 1 <= c <= limit}


def single_exchanges(sv, vals, alts, targets, limit, restrict=None):
    """Yield (w, w2, new_vals). restrict: optional set of w to try."""
    S = set(sv) | set(vals)
    T = set(targets)
    for w in vals:
        if w in T or (restrict is not None and w not in restrict):
            continue
        C = closure(sv, vals, alts, excl=[w])
        miss = [v for v in vals if v not in C and v != w]
        if not miss:
            continue  # w removable: a shorter set (reported by the caller)
        # direct orphans: missing values with a recipe that uses w and otherwise C
        direct = [m for m in miss if any((w in (a, b)) and (a in C or a == w) and (b in C or b == w)
                                         for op, a, b in alts[m])]
        if not direct:
            continue
        cand = candidates_for(direct[0], C, limit)
        cand -= S
        for w2 in cand:
            if not derivable_from(w2, C, limit):
                continue
            newv = [w2 if v == w else v for v in vals]
            # full closure check with recipes recomputed for the touched values only
            pool = C | {w2}
            left = list(miss)
            ch = True
            while left and ch:
                ch = False
                nxt = []
                for m in left:
                    if derivable_from(m, pool, limit):
                        pool.add(m)
                        ch = True
                    else:
                        nxt.append(m)
                left = nxt
            if left:
                continue
            yield w, w2, newv


def l1_witness(pool, limit):
    """dict x -> list of (a, b) with a op b = x, a, b in pool (one-step values of the pool)."""
    P = sorted(pool)
    W = {}
    for i, a in enumerate(P):
        for b in P[i:]:
            for x in (a + b, a * b):
                if x <= limit:
                    W.setdefault(x, []).append((a, b))
            if b > a:
                W.setdefault(b - a, []).append((b, a))
                if b % a == 0:
                    W.setdefault(b // a, []).append((b, a))
    return W


def chain_exchanges(sv, vals, alts, targets, limit, pairs, W=None):
    """2-for-2 exchanges: remove w1, w2 and add w1' (one step from the rest) and w2' (one step
    from the rest plus w1'), so that every value is derivable again. pairs: iterable of (w1, w2).
    W: l1_witness of the full pool (reused). Yields (w1, w2, w1', w2', new_vals)."""
    S = set(sv) | set(vals)
    T = set(targets)
    if W is None:
        W = l1_witness(S, limit)

    def in_l1(x, C):
        for a, b in W.get(x, ()):
            if a in C and b in C:
                return True
        return False
    for w1, w2 in pairs:
        if w1 in T or w2 in T or w1 == w2:
            continue
        C = closure(sv, vals, alts, excl=[w1, w2])
        miss = [v for v in vals if v not in C and v not in (w1, w2)]
        if not miss:
            continue   # both removable at once: shorter set (left to the caller)
        # an orphan that reads w2 directly fixes the candidates for its replacement x2
        d2 = [mm for mm in miss if any(w2 in (a, b) and (a in C or a == w2) and (b in C or b == w2)
                                       for op, a, b in alts[mm])]
        if not d2:
            continue
        cand2 = candidates_for(d2[0], C, limit) - S
        seen1 = set()
        for x2 in cand2:
            if in_l1(x2, C):
                continue      # one new value would do: that is a single exchange (or shorter)
            # x2 = x1 op z with z in C, or x1 op x1
            opts = set()
            for z in C:
                for x1 in (x2 - z, x2 + z, z - x2):
                    if x1 >= 1:
                        opts.add(x1)
                if x2 % z == 0:
                    opts.add(x2 // z)
                if z % x2 == 0:
                    opts.add(z // x2)
                if x2 * z <= limit:
                    opts.add(x2 * z)
            if x2 % 2 == 0:
                opts.add(x2 // 2)
            for x1 in opts:
                if x1 in S or x1 == x2 or not in_l1(x1, C):
                    continue
                if (x1, x2) in seen1:
                    continue
                seen1.add((x1, x2))
                pool = C | {x1, x2}
                left = list(miss)
                ch = True
                while left and ch:
                    ch = False
                    nxt = []
                    for m in left:
                        if derivable_from(m, pool, limit):
                            pool.add(m)
                            ch = True
                        else:
                            nxt.append(m)
                    left = nxt
                if left:
                    continue
                newv = [x1 if v == w1 else (x2 if v == w2 else v) for v in vals]
                yield w1, w2, x1, x2, newv


def warm_order(sv, vals, alts, prio, prec):
    """Topological order + recipes for vals, following prio (value -> rank) where possible."""
    have = set(sv)
    remaining = set(vals)
    order, rec = [], {}
    import heapq
    # simple O(n^2) list scheduler; n ~ 250 so this is fine
    while remaining:
        best = None
        for v in remaining:
            r = None
            pr = prec.get(v)
            if pr is not None and pr[1] in have and pr[2] in have:
                r = pr
            else:
                for (op, a, b) in alts[v]:
                    if a in have and b in have:
                        r = (op, a, b)
                        break
            if r is not None and (best is None or prio[v] < best[0]):
                best = (prio[v], v, r)
        if best is None:
            raise ValueError('not derivable')
        _, v, r = best
        order.append(v); rec[v] = r; have.add(v); remaining.discard(v)
    return order, rec


def evaluate(p, vals, base_order, base_rec, w, w2, secs, seed, alts=None):
    if alts is None:
        alts = all_recipes(p.sv, vals, p.limit)
    prio = {v: i for i, v in enumerate(base_order)}
    if w is not None:
        prio[w2] = prio[w] - 0.5
    prec = {v: r for v, r in base_rec.items() if w not in (r[1], r[2])}
    prec = {v: r for v, r in prec.items() if v in alts and (r in alts[v] or (r[0], r[2], r[1]) in alts[v])}
    order, rec = warm_order(p.sv, vals, alts, prio, prec)
    # normalise recipes to the alts spelling
    for v in order:
        if rec[v] not in alts[v]:
            rec[v] = (rec[v][0], rec[v][2], rec[v][1])
    pk, o, rc, err = fit48.run_sa(p.sv, set(p.targets) - set(p.sv), order, rec, alts, 48, secs, seed)
    pk2 = peak(p.sv, o, rc)
    return (pk2[0], pk2[2], len(o)), o, rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('steps')
    ap.add_argument('--secs', type=float, default=1.0)
    ap.add_argument('--levels', type=int, default=1)
    ap.add_argument('--beam', type=int, default=3)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--maxeval', type=int, default=100000)
    ap.add_argument('--offer', action='store_true')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    fit48.build_bin()
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    steps = [tuple(x) for x in json.load(open(a.steps))]
    vals, rec = steps_to_valueset(p.sv, steps)
    T = set(p.targets) - set(p.sv)
    alts = all_recipes(p.sv, vals, p.limit)
    order, recipe = fit48.initial_recipes(p.sv, vals, alts, rec)
    key, o, rc = evaluate(p, vals, order, recipe, None, None, max(a.secs, 2.0), a.seed, alts)
    print('base', key, flush=True)
    beam = [(key, vals, o, rc, ())]
    seen = {frozenset(vals)}
    nev = 0
    t0 = time.time()
    found = None
    for lev in range(a.levels):
        pool = []
        for bkey, bvals, bo, brc, hist in beam:
            balts = all_recipes(p.sv, bvals, p.limit)
            n = 0
            for w, w2, newv in single_exchanges(p.sv, bvals, balts, T, p.limit):
                fs = frozenset(newv)
                if fs in seen:
                    continue
                seen.add(fs)
                n += 1
                nev += 1
                k2, o2, rc2 = evaluate(p, newv, bo, brc, w, w2, a.secs, a.seed + nev)
                pool.append((k2, newv, o2, rc2, hist + ((w, w2),)))
                if k2 < bkey or k2[0] <= 48:
                    print('  lev %d %s: %d -> %d : %s  (evals %d, %.0fs)' % (lev, hist, w, w2, k2, nev, time.time() - t0), flush=True)
                if k2[0] <= 48 or k2[2] < len(vals):
                    found = (k2, newv, o2, rc2, hist + ((w, w2),))
                    break
                if nev >= a.maxeval:
                    break
            print('lev %d from %s: %d exchanges evaluated (%.0fs)' % (lev, bkey, n, time.time() - t0), flush=True)
            if found or nev >= a.maxeval:
                break
        if found or not pool:
            break
        pool.sort(key=lambda x: x[0])
        print('lev %d best keys:' % lev, [x[0] for x in pool[:10]], flush=True)
        beam = pool[:a.beam]
    if found:
        k2, newv, o2, rc2, hist = found
        print('FIT', k2, hist)
        if a.out:
            json.dump({'pid': p.id, 'peak': k2[0], 'steps': [[v] + list(rc2[v]) for v in o2], 'hist': hist},
                      open(a.out, 'w'))
        prog = to_program(p.sv, o2, rc2, 48)
        err = common.check(p, prog)
        print('validate', err or 'OK', len(prog))
        if not err and a.offer:
            st = common.load_store()
            old = st[p.id]['len']
            if common.offer(st, p, prog, 'regwall:exch'):
                common.save_store(st)
                print('STORE %s %d -> %d' % (p.id, old, len(prog)))


if __name__ == '__main__':
    main()
