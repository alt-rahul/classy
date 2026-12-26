"""K1 correctness: planted chains. Pool = all values of a real record; plant a random tree of k new instructions over
pool leaves; ask the engine for depth <= k; the answer must be found with k' <= k and replay exactly.

usage: python3 planted.py PUZZLE_ID K NTREES [seed] [threads] [bloom]
"""
import sys, os, random, subprocess, json
from progdag import Dag, common
HERE = os.path.dirname(os.path.abspath(__file__))


def ev(op, a, b, L):
    if op == '+': r = a + b
    elif op == '-':
        if a <= b: return None
        r = a - b
    elif op == '*': r = a * b
    else:
        if b == 0 or a % b: return None
        r = a // b
    return r if 1 <= r <= L else None


def plant(rng, pool, k, L, pset):
    """random tree with k internal nodes; returns (value, list of (v, op, a, b))."""
    for _ in range(10000):
        # random binary tree shape: split k-1 among children recursively
        def build(m):
            if m == 0:
                return rng.choice(pool), []
            l = rng.randint(0, m - 1)
            r = m - 1 - l
            for _ in range(50):
                va, ia = build(l)
                vb, ib = build(r)
                op = rng.choice('++--**/')
                if rng.random() < 0.5:
                    va, vb, ia, ib = vb, va, ib, ia
                v = ev(op, va, vb, L)
                if v is not None and v not in pset:
                    return v, ia + ib + [(v, op, va, vb)]
            raise ValueError
        try:
            v, ins = build(k)
        except (ValueError, RecursionError):
            continue
        vals = [i[0] for i in ins]
        if len(set(vals)) == k:
            return v, ins
    return None


def main():
    pid, K, NT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    th = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    bloom = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    rng = random.Random(seed)
    P = {p.id: p for p in common.load_puzzles()}
    p = P[pid]
    D = Dag(p, common.load_store()[pid]['prog'])
    pool = list(D.starts) + [v for v in D.order if v in D.needed]
    pset = set(pool)
    L = p.limit
    qs = []
    while len(qs) < NT:
        r = plant(rng, pool, K, L, pset)
        if r:
            qs.append(r)
    lines = ['%d %d %d %g' % (L, th, bloom, 3600), '%d %s' % (len(pool), ' '.join(map(str, pool))), str(len(qs))]
    for i, (v, ins) in enumerate(qs):
        lines.append('%d %d %d %d %s' % (i, v, K, len(pool), ' '.join(map(str, pool))))
    r = subprocess.run(['nice', '-n', '10', os.path.join(HERE, '..', 'runs', 'mitm')], input='\n'.join(lines) + '\n', capture_output=True, text=True)
    res = {}; cur = None
    for ln in r.stdout.splitlines():
        f = ln.split()
        if f[0] == 'R':
            cur = {'status': f[3], 'k': int(f[4]), 'secs': float(f[5]), 'chain': [], 'X': int(f[2])}; res[int(f[1])] = cur
        else:
            cur['chain'].append((int(f[1]), f[2], int(f[3]), int(f[4])))
    ok = bad = 0
    for i, (v, ins) in enumerate(qs):
        c = res.get(i)
        good = c is not None and c['status'] == 'found' and c['k'] <= K
        if good:   # replay: every operand must be pool or an earlier chain value, values exact
            have = set(pset)
            for (w, op, a, b) in c['chain']:
                if a not in have or b not in have or ev(op, a, b, L) != w:
                    good = False
                    break
                have.add(w)
            good = good and c['chain'][-1][0] == v
        ok += good; bad += (not good)
        print(i, 'planted', ins, '->', c['status'] if c else None, c['k'] if c else None, '%.2fs' % c['secs'] if c else '', 'OK' if good else 'FAIL', flush=True)
    print('K', K, 'ok', ok, 'fail', bad)
    sys.stderr.write(r.stderr[-1500:])


if __name__ == '__main__':
    main()
