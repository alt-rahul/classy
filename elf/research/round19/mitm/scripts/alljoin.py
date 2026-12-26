"""All-solutions join (research/round19/multi NOTES section 5) on one program, plus the lambda measurement.

For every needed value X with a cut of MINCUT..MAXCUT: every distinct set of new values that rebuilds X from its pool
with |cut| + d new instructions (d = 0..EXTRA, depth <= 5; engine runs/mitmall, M holes exact at depth <= 4 and
skipped at depth 5, so counts are lower bounds). lambda(X) = number of distinct equal-cost (d = 0) new-value sets.
Join: a new value h shared by a solution for X1 (extra d1) and one for X2 (extra d2), X1 and X2 not in each other's
cut, with cone cost a(h) > d1 + d2, is a joint candidate of estimated gain a - d1 - d2. Every candidate is spliced
(both cuts out, both chains in, shared values once, dead code out), scheduled into 48 registers and checked.

usage: python3 alljoin.py PID [--prog F | --event] [--mincut 2] [--maxcut 5] [--extra 0] [--cap 20000]
                          [--threads 2] [--tries 300] [--log OUT.jsonl] [--plant N --seed S]
--event: start from the old program of moves' last >= 3 gain event on or after 2026-12-22 (multi's kill-test rule).
--plant N: positive control; plant N two-user hubs (see plant()) into the program and run the join on each.
"""
import sys, os, json, subprocess, time, argparse, random, collections
from progdag import Dag, common
import rebuild

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, '..', 'runs')
EVENTS = os.path.join(HERE, '..', '..', 'moves', 'runs', 'events.jsonl')


def run_all(D, qs, threads, cap, tpq=600):
    S = list(D.starts) + [v for v in D.order if v in D.needed]
    lines = ['%d %d %d %g' % (D.p.limit, threads, 0, tpq), '%d %s' % (len(S), ' '.join(map(str, S))), str(len(qs))]
    for i, (x, K, nc, pool, c) in enumerate(qs):
        lines.append('%d %d %d %d %s' % (i, x, K, len(pool), ' '.join(map(str, pool))))
    env = dict(os.environ, MITM_ALL=str(cap), MITM_KEEP=str(cap))
    errf = open(os.environ.get('MITM_ERR', os.path.join(BIN, 'alljoin_stderr.log')), 'a')
    r = subprocess.run(['nice', '-n', '10', os.path.join(BIN, 'mitmall')], input='\n'.join(lines) + '\n',
                       stdout=subprocess.PIPE, stderr=errf, text=True, env=env)
    errf.close()
    if r.returncode != 0:
        raise RuntimeError('mitmall rc %d' % r.returncode)
    info, sols = {}, collections.defaultdict(list)
    for ln in r.stdout.splitlines():
        f = ln.split()
        if f[0] == 'A':
            info[int(f[1])] = dict(X=int(f[2]), K=int(f[3]), nsol=int(f[4]), st=f[5], secs=float(f[6]))
        elif f[0] == 'S':
            q, m = int(f[1]), int(f[2])
            sols[q].append([(int(f[3 + 4 * i]), f[4 + 4 * i], int(f[5 + 4 * i]), int(f[6 + 4 * i])) for i in range(m)])
    return info, sols


def cones(chain):
    """value -> number of chain instructions in its cone inside the chain."""
    der = {v: (a, b) for v, op, a, b in chain}
    memo = {}
    def cone(v):
        if v in memo:
            return memo[v]
        out = {v}
        for o in der[v]:
            if o in der:
                out |= cone(o)
        memo[v] = out
        return out
    return {v: len(cone(v)) for v in der}


def alt_der(v, safe, L):
    """some derivation v = a op b with a, b in safe, or None"""
    for a in safe:
        if v > a and (v - a) in safe:
            return ('+', a, v - a)
        if a > v and (a - v) in safe:
            return ('-', a, a - v)
        if v + a <= L and (v + a) in safe:
            return ('-', v + a, a)
        if a >= 2 and v % a == 0 and (v // a) in safe:
            return ('*', a, v // a)
        if a >= 2 and v * a <= L and (v * a) in safe:
            return ('/', v * a, a)
        if v >= 2 and a % v == 0 and a // v >= 2 and (a // v) in safe:
            return ('/', a, a // v)
    return None


def joint_splice(D, items):
    """items: [(x, cut, chain)]; earlier chains win on shared values. Chain values whose recorded derivation would
    read a freed value or close a cycle are re-derived (one instruction) from values that are already safe."""
    rm = set()
    for x, c, ch in items:
        rm |= c
    der = {v: D.der[v] for v in D.needed if v not in rm}
    chainv = set()
    for x, c, ch in items:
        for v, op, a, b in ch:
            if v in D.sset or v in der:
                continue
            der[v] = (op, a, b)
            chainv.add(v)
    # closure: a value is safe once both operands are safe; chain values may switch derivation
    safe = set(D.sset)
    left = set(der)
    while left:
        prog = False
        for v in list(left):
            op, a, b = der[v]
            if a in safe and b in safe:
                safe.add(v); left.discard(v); prog = True
        if not prog:
            for v in list(left):
                if v in chainv:
                    d = alt_der(v, safe, D.p.limit)
                    if d is not None:
                        der[v] = d; safe.add(v); left.discard(v); prog = True
                        break
        if not prog:
            break
    need, stack = set(), [t for t in D.targets if t not in D.sset]
    while stack:
        v = stack.pop()
        if v in need:
            continue
        if v not in der or (v in left):
            return None
        need.add(v)
        op, a, b = der[v]
        for o in (a, b):
            if o not in D.sset and o not in need:
                stack.append(o)
    return {v: der[v] for v in need}


def try_joint(D, items, tl=20.0):
    der = joint_splice(D, items)
    if der is None:
        return None, None, 'missing operand'
    try:
        order = rebuild.topo(D, der, items[0][0], [c[0] for c in items[0][2]])
    except RuntimeError:
        return None, len(der), 'cycle'
    prog, info = rebuild.schedule(D, der, order, tl)
    if prog is None:
        return None, len(der), info
    err = common.check(D.p, prog)
    if err:
        return None, len(der), 'INVALID ' + err
    return prog, len(der), info


def join(D, qs, info, sols, tries, log):
    """returns (best program or None, stats)"""
    base = len(D.needed)
    idx = collections.defaultdict(list)          # h -> [(q, s, a, d)]
    singles = []
    for q, (x, K, nc, pool, c) in enumerate(qs):
        for s, ch in enumerate(sols.get(q, [])):
            d = len(ch) - nc
            if d < 0:
                singles.append((q, s))
            for h, a in cones(ch).items():
                if h != x and h not in D.sset:
                    idx[h].append((q, s, a, d))
    cands = []
    for h, L in idx.items():
        if len(L) < 2:
            continue
        byq = collections.defaultdict(list)
        for q, s, a, d in L:
            byq[q].append((d, -a, s))
        qq = sorted(byq)
        for i in range(len(qq)):
            for j in range(i + 1, len(qq)):
                q1, q2 = qq[i], qq[j]
                x1, x2 = qs[q1][0], qs[q2][0]
                if x1 == x2 or x1 in qs[q2][4] or x2 in qs[q1][4]:
                    continue
                d1, na1, s1 = min(byq[q1])
                d2, na2, s2 = min(byq[q2])
                g = max(-na1, -na2) - d1 - d2
                if g > 0:
                    # keep the smaller cone of h (first item wins on shared values)
                    first = (q1, s1) if -na1 <= -na2 else (q2, s2)
                    second = (q2, s2) if first[0] == q1 else (q1, s1)
                    cands.append((-g, h, first, second))
    cands.sort()
    st = collections.Counter()
    best = None
    seen = set()
    for q, s in singles:
        x, K, nc, pool, c = qs[q]
        prog, nval, inf = rebuild.try_chain(D, x, c, sols[q][s])
        st['single_' + ('ok' if prog else 'fail')] += 1
        if prog is not None and (best is None or len(prog) < len(best)):
            best = prog
    for negg, h, (q1, s1), (q2, s2) in cands:
        if len(seen) >= tries:
            break
        key = (q1, q2, s1, s2)
        if key in seen:
            continue
        seen.add(key)
        items = [(qs[q1][0], qs[q1][4], sols[q1][s1]), (qs[q2][0], qs[q2][4], sols[q2][s2])]
        prog, nval, inf = try_joint(D, items)
        ok = prog is not None and len(prog) < base
        st['tried'] += 1
        st['valid_shorter' if ok else ('valid_not_shorter' if prog is not None else ('unsched' if nval is not None and nval < base and str(inf).startswith('FAIL') else 'invalid_or_long'))] += 1
        if ok and (best is None or len(prog) < len(best)):
            best = prog
        if log is not None:
            log.append(dict(h=h, est=-negg, X1=qs[q1][0], X2=qs[q2][0], nvals=nval, info=str(inf), newlen=len(prog) if prog else None))
    st['cands'] = len(cands)
    return best, st


def plant(D, nplant, seed, threads):
    """Plant two-user hubs: delete a non-target value q (q not a start) with exactly 2 users t1, t2 whose cuts are
    {t1} and {t2} plus q shared; re-derive each user through its own fresh value u (t = u op w, u = a op b, all over
    values that stay), giving a valid program one instruction longer. Undoing it needs both users to switch back to
    q in the same move. Returns [(q, users, der)]"""
    rng = random.Random(seed)
    users = collections.defaultdict(set)
    for v, (op, a, b) in D.der.items():
        if v in D.needed:
            for o in (a, b):
                users[o].add(v)
    qsel = [q for q in D.order if q in D.needed and q not in D.targets and len(users[q]) == 2]
    rng.shuffle(qsel)
    out = []
    for q in qsel:
        if len(out) >= nplant:
            break
        t1, t2 = sorted(users[q])
        alts = []
        for t in (t1, t2):
            c = {t}
            excl = D.desc(t) | {t, q}
            pool = [v for v in D.starts] + [v for v in D.order if v in D.needed and v not in excl]
            qs = [(t, 2, 1, pool, c)]
            info, sols = run_all(D, qs, threads, 2000)
            good = []
            for ch in sols.get(0, []):
                if len(ch) != 2:
                    continue
                u = ch[0][0]
                if u in D.needed or u in D.sset or q in (ch[0][2], ch[0][3], ch[1][2], ch[1][3]):
                    continue
                good.append(ch)
            alts.append(good)
        if not all(alts):
            continue
        for _ in range(10):
            c1, c2 = rng.choice(alts[0]), rng.choice(alts[1])
            if c1[0][0] == c2[0][0]:
                continue
            der = {v: D.der[v] for v in D.needed if v != q}
            for ch in (c1, c2):
                for v, op, a, b in ch:
                    der[v] = (op, a, b)
            # check acyclic + complete via a dummy Dag replay
            try:
                prog = rebuild_prog(D, der)
            except Exception:
                continue
            if prog is None:
                continue
            out.append((q, (t1, t2), prog))
            break
    return out


def rebuild_prog(D, der):
    order = rebuild.topo(D, der)
    prog, info = rebuild.schedule(D, der, order, 10.0)
    if prog is None or common.check(D.p, prog):
        return None
    return prog


def run_one(D, a, rec_len, tag, logf):
    t0 = time.time()
    qs = []
    for x in D.order:
        if x not in D.needed:
            continue
        c = D.cut(x)
        if not (a.mincut <= len(c) <= a.maxcut):
            continue
        pool = D.pool(x, c)
        for d in range(a.extra + 1):
            K = len(c) + d
            if K <= 5:
                qs.append((x, K, len(c), pool, c))
    info, sols = run_all(D, qs, a.threads, a.cap)
    lam = collections.defaultdict(list)
    for q, (x, K, nc, pool, c) in enumerate(qs):
        if K == nc and q in info:
            lam[nc].append(info[q]['nsol'])
    jl = []
    best, st = join(D, qs, info, sols, a.tries, jl)
    row = dict(tag=tag, len=len(D.needed), rec=rec_len, nq=len(qs), secs=round(time.time() - t0, 1),
               capped=sum(1 for v in info.values() if v['st'] != 'complete'),
               lam={k: dict(n=len(v), median=sorted(v)[len(v) // 2], mean=round(sum(v) / len(v), 1), max=max(v),
                            ones=sum(1 for z in v if z <= 1)) for k, v in sorted(lam.items())},
               stats=dict(st), best=len(best) if best else None)
    print(json.dumps(row), flush=True)
    if logf:
        with open(logf, 'a') as f:
            f.write(json.dumps(row) + '\n')
    return best, row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid')
    ap.add_argument('--prog')
    ap.add_argument('--event', action='store_true')
    ap.add_argument('--mincut', type=int, default=2)
    ap.add_argument('--maxcut', type=int, default=5)
    ap.add_argument('--extra', type=int, default=0)
    ap.add_argument('--cap', type=int, default=20000)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--tries', type=int, default=300)
    ap.add_argument('--log')
    ap.add_argument('--plant', type=int, default=0)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    P = {p.id: p for p in common.load_puzzles()}
    p = P[a.pid]
    rec = common.load_store()[a.pid]['len']
    if a.event:
        prog = None
        for l in open(EVENTS):
            e = json.loads(l)
            if e['pid'] == a.pid and e['old']['len'] - e['new']['len'] >= 3 and e['date'] >= '2026-12-22':
                prog, pub = e['old']['prog'], e['new']['len']
        print('event start', len(prog), 'public', pub)
    else:
        prog = json.load(open(a.prog)) if a.prog else common.load_store()[a.pid]['prog']
    D = Dag(p, prog)
    if a.plant:
        pl = plant(D, a.plant, a.seed, a.threads)
        print('plants', len(pl), flush=True)
        for q, us, pprog in pl:
            D2 = Dag(p, pprog)
            best, row = run_one(D2, a, rec, 'plant q=%d bits=%d users=%s base=%d planted=%d' % (q, q.bit_length(), us, len(D.needed), len(pprog)), a.log)
            print('PLANT', q.bit_length(), 'planted', len(pprog), 'back to', len(best) if best else None, flush=True)
        return
    best, row = run_one(D, a, rec, a.pid + (' event' if a.event else ' record'), a.log)
    if best is not None and len(best) < rec and common.check(p, best) is None:
        out = os.path.join(HERE, '..', 'finds', '%s_%d.json' % (a.pid, len(best)))
        json.dump({a.pid: {'len': len(best), 'prog': best}}, open(out, 'w'))
        print('JACKPOT', a.pid, rec, '->', len(best), flush=True)


if __name__ == '__main__':
    main()
