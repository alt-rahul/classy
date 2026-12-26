"""Single-target rebuild driver (round 19 mitm).

For one program: list the values X with a cut of at least MINCUT, ask the C++ engine (src/mitm.cpp) for the shortest
chain of new instructions that makes X from its pool, splice every chain that is shorter than the cut, prune, schedule
into 48 registers (src/sched.cpp) and validate with the referee (common.check).

usage: python3 rebuild.py PUZZLE_ID [--prog file.json] [--mincut 6] [--maxdepth 5] [--threads 2] [--bloom 34]
                          [--tpq 600] [--only X] [--log out.jsonl]
"""
import sys, os, json, subprocess, time, argparse, heapq
from progdag import Dag, common

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, '..', 'runs')


def subcuts(D, x, cut, minfree):
    """Sub-cuts of X's cut: keep the cone (inside the cut) of some values of the cut, free the rest.
    Returns [(freed set, kept list)], the full cut first. The kept values join the pool."""
    inner = [v for v in cut if v != x]
    def cone(v):
        out = set(); st = [v]
        while st:
            w = st.pop()
            if w in out or w not in cut:
                continue
            out.add(w)
            op, a, b = D.der[w]
            st.extend((a, b))
        return out
    cones = {v: cone(v) for v in inner}
    res = {frozenset(cut): ()}
    # keep one or two roots (enough for cones of <= 8; deeper keeps free too little to matter)
    for i, r1 in enumerate(inner):
        for r2 in [None] + inner[i + 1:]:
            kept = cones[r1] | (cones[r2] if r2 else set())
            freed = frozenset(cut - kept)
            if len(freed) < minfree or freed in res:
                continue
            res[freed] = tuple(sorted(kept))
    out = sorted(res.items(), key=lambda kv: -len(kv[0]))
    return [(set(f), list(k)) for f, k in out]


def queries(D, mincut, maxdepth, only=None, sub=False, minfree=None):
    out = []
    for x in D.order:
        if x not in D.needed:
            continue
        if only is not None and x != only:
            continue
        c = D.cut(x)
        if len(c) < mincut:
            continue
        pool0 = D.pool(x, c)
        for freed, kept in (subcuts(D, x, c, minfree or mincut) if sub else [(c, [])]):
            K = min(len(freed) - 1, maxdepth)
            out.append((x, K, len(freed), pool0 + kept, freed))
    return out


def run_engine(D, qs, threads, bloom, tpq):
    if len(qs) > 64:
        res, err, wall = {}, '', 0.0
        for c0 in range(0, len(qs), 64):
            r, e, w = run_engine(D, qs[c0:c0 + 64], threads, bloom, tpq)
            for k, v in r.items():
                res[c0 + k] = v
            wall += w
        return res, err, wall
    return _run_engine(D, qs, threads, bloom, tpq)


def _run_engine(D, qs, threads, bloom, tpq):
    S = list(D.starts) + [v for v in D.order if v in D.needed]
    lines = ['%d %d %d %g' % (D.p.limit, threads, bloom, tpq), '%d %s' % (len(S), ' '.join(map(str, S))), str(len(qs))]
    for i, (x, K, nc, pool, c) in enumerate(qs):
        lines.append('%d %d %d %d %s' % (i, x, K, len(pool), ' '.join(map(str, pool))))
    t0 = time.time()
    errf = open(os.environ.get('MITM_ERR', os.path.join(BIN, 'mitm_stderr.log')), 'a')
    r = subprocess.run(['nice', '-n', '10', os.path.join(BIN, os.environ.get('MITM_BIN', 'mitm'))], input='\n'.join(lines) + '\n', stdout=subprocess.PIPE, stderr=errf, text=True)
    errf.close()
    r.stderr = ''
    if r.returncode != 0:
        raise RuntimeError('mitm failed rc %d' % r.returncode)
    res = {}
    cur = None
    for ln in r.stdout.splitlines():
        f = ln.split()
        if f[0] == 'R':
            cur = {'qid': int(f[1]), 'X': int(f[2]), 'status': f[3], 'k': int(f[4]), 'secs': float(f[5]), 'look': int(f[6]), 'chain': []}
            res[cur['qid']] = cur
        elif f[0] == 'I':
            cur['chain'].append((int(f[1]), f[2], int(f[3]), int(f[4])))
    return res, r.stderr, time.time() - t0


def splice(D, x, cut, chain):
    """New derivation map: old needed values minus the cut, plus the chain (its last instruction makes x)."""
    der = {v: D.der[v] for v in D.needed if v not in cut}
    for v, op, a, b in chain:
        if v in D.sset or v in der:
            continue
        der[v] = (op, a, b)
    # dead-code elimination from the targets
    need = set()
    stack = [t for t in D.targets if t not in D.sset]
    while stack:
        v = stack.pop()
        if v in need:
            continue
        need.add(v)
        op, a, b = der[v]
        for o in (a, b):
            if o not in D.sset and o not in need:
                stack.append(o)
    return {v: der[v] for v in need}


def topo(D, der, x=None, chainvals=()):
    """Topological order; priority = old program position, chain values just before x's old slot."""
    pos = {v: i for i, v in enumerate(D.order)}
    base = pos.get(x, len(D.order))
    cpos = {v: base - 0.5 + 0.001 * i for i, v in enumerate(chainvals)}
    pri = {v: (pos[v] if v in pos and v not in cpos else cpos.get(v, base)) for v in der}
    indeg = {}
    users = {}
    for v, (op, a, b) in der.items():
        deps = {o for o in (a, b) if o in der}
        indeg[v] = len(deps)
        for o in deps:
            users.setdefault(o, []).append(v)
    h = [(pri[v], v) for v in der if indeg[v] == 0]
    heapq.heapify(h)
    out = []
    while h:
        _, v = heapq.heappop(h)
        out.append(v)
        for u in users.get(v, []):
            indeg[u] -= 1
            if indeg[u] == 0:
                heapq.heappush(h, (pri[u], u))
    if len(out) != len(der):
        raise RuntimeError('cycle')
    return out


def schedule(D, der, order, tl=20.0, seed=1):
    p = D.p
    sreg = {}
    for i, v in enumerate(p.sv):
        sreg.setdefault(v, i)
    NS = len(p.sv)
    idx = {v: NS + k for k, v in enumerate(order)}
    lines = ['%d %d %d %g %d' % (48, NS, len(order), tl, seed)]
    for v in order:
        op, a, b = der[v]
        ia = sreg[a] if a in sreg else idx[a]
        ib = sreg[b] if b in sreg else idx[b]
        lines.append('%s %d %d' % (op, ia, ib))
    r = subprocess.run(['nice', '-n', '10', os.path.join(BIN, 'sched')], input='\n'.join(lines) + '\n', capture_output=True, text=True)
    f = r.stdout.split('\n')
    if not f[0].startswith('OK'):
        return None, f[0]
    prog = []
    for ln in f[1:]:
        t = ln.split()
        if len(t) == 4:
            prog.append([t[0], int(t[1]), int(t[2]), int(t[3])])
    return prog, f[0]


def try_chain(D, x, cut, chain, tl=20.0):
    der = splice(D, x, cut, chain)
    order = topo(D, der, x, [c[0] for c in chain])
    prog, info = schedule(D, der, order, tl)
    if prog is None:
        return None, len(der), info
    err = common.check(D.p, prog)
    if err:
        return None, len(der), 'INVALID ' + err
    return prog, len(der), info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid')
    ap.add_argument('--prog')
    ap.add_argument('--mincut', type=int, default=6)
    ap.add_argument('--maxdepth', type=int, default=5)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--bloom', type=int, default=0)
    ap.add_argument('--tpq', type=float, default=600)
    ap.add_argument('--only', type=int)
    ap.add_argument('--log')
    a = ap.parse_args()
    P = {p.id: p for p in common.load_puzzles()}
    p = P[a.pid]
    prog = json.load(open(a.prog)) if a.prog else common.load_store()[a.pid]['prog']
    D = Dag(p, prog)
    qs = queries(D, a.mincut, a.maxdepth, a.only)
    print('%s len %d needed %d queries %d' % (a.pid, len(prog), len(D.needed), len(qs)), flush=True)
    if not qs:
        return
    res, err, wall = run_engine(D, qs, a.threads, a.bloom, a.tpq)
    best = None
    for i, (x, K, nc, pool, c) in enumerate(qs):
        r = res[i]
        line = {'pid': a.pid, 'len': len(prog), 'X': x, 'cut': nc, 'K': K, 'n': len(pool), 'status': r['status'], 'k': r['k'],
                'secs': r['secs'], 'look': r['look']}
        if r['status'] == 'found' and r['k'] < nc:
            newp, nval, info = try_chain(D, x, c, r['chain'])
            line['newvals'] = nval
            line['sched'] = info
            if newp is not None:
                line['newlen'] = len(newp)
                if len(newp) < len(prog) and (best is None or len(newp) < len(best)):
                    best = newp
        print(json.dumps(line), flush=True)
        if a.log:
            with open(a.log, 'a') as f:
                f.write(json.dumps(line) + '\n')
    sys.stderr.write(err[-3000:])
    print('wall %.1f s' % wall)
    if best is not None:
        print('GAIN %s %d -> %d' % (a.pid, len(prog), len(best)))
        os.makedirs(os.path.join(HERE, '..', 'runs', 'cands'), exist_ok=True)
        out = os.path.join(HERE, '..', 'runs', 'cands', 'cand_%s_%d.json' % (a.pid, len(best)))
        json.dump({a.pid: {'len': len(best), 'prog': best}}, open(out, 'w'))
        rec = common.load_store()[a.pid]['len']
        if len(best) < rec and common.check(p, best) is None:
            print('JACKPOT %s record %d new %d' % (a.pid, rec, len(best)))
            json.dump({a.pid: {'len': len(best), 'prog': best}}, open(os.path.join(HERE, '..', 'finds', '%s_%d.json' % (a.pid, len(best))), 'w'))


if __name__ == '__main__':
    main()
