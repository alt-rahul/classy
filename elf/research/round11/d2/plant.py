"""Planted stage 1 case: append a 6-instruction private chain for a new target T = (a+b)*k1 + (c+e)*k2 to a store program:
w1 = a+b, w2 = w1*k1, w3 = c*k2, w4 = w3+w2, w5 = e*k2, T = w4+w5 (5 private values + T). The depth-2 rebuild is
T = d1 + d2 with d1 = (a+b)*k1 and d2 = (c+e)*k2: 4 new values + T = 5 instructions (kind 1, c = 4 < f = 5).
Writes s1/plant/in_<pid>.txt (puzzle with the extra target) and s1/plant/meta.json."""
import sys, json, random, os
from mkin import P, st, pblock, D
sys.path.insert(0, '/home/user/classy/elf/src'); from common import check
os.makedirs(D + '/s1/plant', exist_ok=True); meta = {}
for pid, seed in (('scored_0660', 1), ('scored_0749', 2)):
    p = P[pid]; prog = [list(x) for x in st[pid]['prog']]; rnd = random.Random(seed)
    reg = list(p.sv) + [None] * (p.nreg - len(p.sv)); V = set(p.sv)
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]; reg[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; V.add(reg[d])
    live = [r for r in range(p.nreg) if reg[r] is not None]
    tail = None
    for _ in range(100000):
        ra, rb, rc, re, rk1, rk2 = [rnd.choice(live) for _ in range(6)]
        a, b, c, e, k1, k2 = (reg[r] for r in (ra, rb, rc, re, rk1, rk2))
        if min(k1, k2) < 2 or len({a, b, c, e}) < 4: continue
        w1 = a + b; w2 = w1 * k1; w3 = c * k2; w4 = w3 + w2; w5 = e * k2; T = w4 + w5
        u2 = c + e; d2 = u2 * k2
        ch = [w1, w2, w3, w4, w5, T, u2, d2]
        if T > p.limit or len(set(ch)) < 8 or any(v in V for v in ch) or not (p.limit / 1e5 < T): continue
        free = [r for r in range(p.nreg) if r not in (ra, rb, rc, re, rk1, rk2)]
        r1, r2, r3 = free[:3]
        tail = [['+', ra, rb, r1], ['*', r1, rk1, r1], ['*', rc, rk2, r2], ['+', r2, r1, r2], ['*', re, rk2, r3], ['+', r2, r3, r3]]
        break
    assert tail, pid
    newp = prog + tail
    class Q: pass
    q = Q(); q.sv = p.sv; q.targets = list(p.targets) + [T]; q.limit = p.limit; q.nreg = p.nreg
    err = check(q, newp); assert err is None, err
    open(D + '/s1/plant/in_%s.txt' % pid, 'w').write(pblock(pid, newp, [T]))
    meta[pid] = {'T': T, 'len': len(newp), 'chain': [w1, w2, w3, w4, w5, T], 'rebuild': [w1, w2, u2, d2, T], 'abcek': [a, b, c, e, k1, k2]}
    print(pid, 'len', len(newp), 'T', T, 'expected rebuild len', len(newp) - 1)
json.dump(meta, open(D + '/s1/plant/meta.json', 'w'), indent=1)
