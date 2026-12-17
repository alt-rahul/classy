"""HUBSCAN: constructive encoder for small random-like puzzles.
 plain : sequential exact insertion (cheapest target next, exact min new instructions <= 5 from the current pool).
 hubs  : before that, greedily choose shared hub values (each 1 instruction from the pool), each judged by a full
         rollout of the sequential insertion (a global criterion: total program length).
usage: hubscan.py PID [--hubs N] [--cand C] [--seed S] [--out F]"""
import sys, os, subprocess, random, argparse, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
HERE = os.path.dirname(os.path.abspath(__file__))
class Reach:
    def __init__(s):
        s.p = subprocess.Popen([os.path.join(HERE, '..', 'reach3')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        s.p.stdin.write('1000000000\n'); s.n = 0
    def q(s, limit, pool, tau, maxd):
        s.p.stdin.write('%d %d %d %d\n%s\n' % (limit, len(pool), tau, maxd, ' '.join(map(str, pool)))); s.p.stdin.flush(); s.n += 1
        f = s.p.stdout.readline().split()
        return int(f[0]), [tuple(map(int, x.split(':'))) for x in f[4:]]
R = None
def opof(v, a, b, limit):
    for op, x, y in (('+', a, b), ('*', a, b), ('-', a, b), ('-', b, a)):
        r = x + y if op == '+' else x * y if op == '*' else x - y
        if r == v: return (v, op, x, y)
    if b and a % b == 0 and a // b == v: return (v, '/', a, b)
    if a and b % a == 0 and b // a == v: return (v, '/', b, a)
    raise ValueError((v, a, b))
def one_op(pool, limit):
    out = {}
    for i, a in enumerate(pool):
        for b in pool[:i + 1]:
            for r, op, x, y in ((a + b, '+', a, b), (a * b, '*', a, b), (abs(a - b), '-', max(a, b), min(a, b))):
                if 1 <= r <= limit and r not in out: out[r] = (r, op, x, y)
            hi, lo = max(a, b), min(a, b)
            if lo > 1 and hi % lo == 0 and hi // lo not in out: out[hi // lo] = (hi // lo, '/', hi, lo)
    return out
def realize(path, pool, limit):
    steps = []; s1 = None
    for v, a, b in path:
        if a == 0:
            if s1 is None: s1 = one_op(pool, limit)
            steps.append(s1[v])
        else: steps.append(opof(v, a, b, limit))
    return steps
bridge_cap = 400
def rollout(p, steps0, maxd=5, order_seed=None):
    """sequential exact insertion from starts + steps0. returns full step list or None."""
    steps = list(steps0); pool = list(dict.fromkeys(p.sv + [s[0] for s in steps])); have = set(pool)
    rem = [t for t in p.targets if t not in have]
    rng = random.Random(order_seed) if order_seed is not None else None
    nb = [0]
    while rem:
        best = None
        cand = rem if rng is None else rng.sample(rem, len(rem))
        for md in (2, 3, 4, maxd):
            for t in cand:
                d, path = R.q(p.limit, pool, t, md)
                if d <= md and (best is None or d < best[0]): best = (d, t, path)
                if best and best[0] <= 1: break
            if best: break
        if best is None:
            # bridge: one extra pool value (1 instruction from the pool) that brings some target within 4 (i.e. depth 5-6 through it)
            c1 = [x for v, x in one_op(pool, p.limit).items() if v not in have]
            (rng or random.Random(0)).shuffle(c1)
            c1 = c1[:bridge_cap]
            for x in c1:
                for t in cand[:3]:
                    d, path = R.q(p.limit, pool + [x[0]], t, 4)
                    if d <= 4 and (best is None or d < best[0]): best = (d, t, path, x)
                if best and best[0] <= 3: break
            if best is None:
                lo = min(rem); c1.sort(key=lambda x: abs(x[0] * x[0] - lo))   # grow towards sqrt(target)
                if not c1: return None
                steps.append(c1[0]); pool.append(c1[0][0]); have.add(c1[0][0]); nb[0] += 1
                if nb[0] > 40: return None
                continue
            steps.append(best[3]); pool.append(best[3][0]); have.add(best[3][0])
        for st in realize(best[2], pool, p.limit):
            if st[0] not in have: steps.append(st); pool.append(st[0]); have.add(st[0])
        rem = [t for t in rem if t not in have]
    return steps
def prune(p, steps):
    need = set(p.targets); keep = []
    for st in reversed(steps):
        if st[0] in need: keep.append(st); need.add(st[2]); need.add(st[3])
    return keep[::-1]
def to_prog(p, steps):
    last = {}
    for k, (v, op, a, b) in enumerate(steps): last[a] = k; last[b] = k
    reg = {}; free = list(range(p.nreg))[::-1]
    for s in p.sv:
        if s not in reg: reg[s] = free.pop()
    free = [r for r in free if r >= len(p.sv)] 
    out = []
    for k, (v, op, a, b) in enumerate(steps):
        ra, rb = reg[a], reg[b]
        for o in {a, b}:
            if last.get(o) == k: free.append(reg.pop(o))
        d = free.pop(); out.append([op, ra, rb, d])
        if v in last: reg[v] = d
        else: free.append(d)
    return out
def main():
    global R
    ap = argparse.ArgumentParser(); ap.add_argument('pid'); ap.add_argument('--hubs', type=int, default=0); ap.add_argument('--cand', type=int, default=150)
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--orders', type=int, default=0); ap.add_argument('--out', default=None); ap.add_argument('--store', default=None)
    a = ap.parse_args(); R = Reach()
    P = {p.id: p for p in load_puzzles()}; p = P[a.pid]; st = json.load(open(a.store)) if a.store else load_store(); fl = st[p.id]['len']
    rng = random.Random(a.seed); t0 = time.time()
    base = rollout(p, []); base = prune(p, base) if base else None
    best = base; print(a.pid, 'frontier', fl, 'plain insertion', len(base) if base else None, 't=%.0fs' % (time.time() - t0), flush=True)
    for s in range(a.orders):          # random insertion orders (control for the value of order)
        r = rollout(p, [], order_seed=s)
        if r:
            r = prune(p, r)
            if best is None or len(r) < len(best): best = r
    if a.orders: print(' best of %d random orders: %d' % (a.orders, len(best)), 't=%.0fs' % (time.time() - t0), flush=True)
    hubs = []; cur = len(best) if best else 10**9
    for h in range(a.hubs):
        pool = list(dict.fromkeys(p.sv + [s[0] for s in hubs]))
        c1 = [s for v, s in one_op(pool, p.limit).items() if v not in pool]
        if len(c1) > a.cand: c1 = rng.sample(c1, a.cand)
        bh = None
        for s in c1:
            r = rollout(p, hubs + [s], maxd=4 if cur < 10**9 else 5)
            if r is None: continue
            r = prune(p, r)
            if bh is None or len(r) < bh[0]: bh = (len(r), s, r)
        if bh is None: break
        print('  hub step %d: best candidate %s -> %d (current %d) t=%.0fs queries=%d' % (h, bh[1], bh[0], cur, time.time() - t0, R.n), flush=True)
        if bh[0] > cur: break
        hubs.append(bh[1])
        if bh[0] < cur or best is None: best = bh[2]
        cur = min(cur, bh[0])
    prog = to_prog(p, best); err = check(p, prog)
    print('RESULT', a.pid, 'hubscan', len(prog), 'plain', len(base) if base else None, 'frontier', fl, 'check', err, 'cpu %.0fs' % (time.time() - t0), flush=True)
    if a.out and not err: json.dump({p.id: prog}, open(a.out, 'w'))
main()
