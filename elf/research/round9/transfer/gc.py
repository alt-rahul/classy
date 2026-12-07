# group exclusive cones vs single-cone floor on the current frontier (lever-B potential re-measured)
import sys, json, math, collections, itertools
sys.path.insert(0, '/home/user/classy/elf/research/round9/theory')
from lib import *
P = load_puzzles('scored'); st = load_store()
FL = {40: 5, 50: 6, 60: 7}
res = collections.defaultdict(lambda: [0, 0, 0, collections.Counter()])
for p in P:
    fam = FAM[p.id]
    if fam not in ('independent', 'mixed') or len(p.targets) < 20: continue
    b = int(math.log2(p.limit)); cls = 40 if b < 45 else 50 if b < 55 else 60
    s = ssa(p, st[p.id]['prog']); idx = {v: i for i, (v, op, x, y) in enumerate(s)}
    T = [t for t in p.targets if t in idx]; tix = {t: i for i, t in enumerate(T)}
    mask = [0] * len(s)
    for i in range(len(s) - 1, -1, -1):
        v, op, x, y = s[i]
        if v in tix: mask[i] |= 1 << tix[v]
        for u in (x, y):
            if u in idx: mask[idx[u]] |= mask[i]
    cnt = collections.Counter(mask); items = list(cnt.items())
    def JC(A): return sum(c for m, c in items if m and (m & ~A) == 0)
    # per-target floor: independent targets use the class floor; (mixed: same floor, only an upper bound on potential)
    f = FL[cls]; free = set(range(len(T))); tot = 0; r = res[(fam, cls)]
    while free:
        best = None
        for seed in free:
            A = 1 << seed; cur = JC(A) - f; grp = [seed]; bestA = (cur, A, [seed])
            cand = free - {seed}
            while cand and len(grp) < 8:
                g, j = max((JC(A | 1 << j), j) for j in cand)
                A |= 1 << j; grp.append(j); cand.discard(j); cur = g - f * len(grp)
                if cur > bestA[0]: bestA = (cur, A, list(grp))
            if best is None or bestA[0] > best[0]: best = bestA
        if best[0] <= 0: break
        tot += best[0]; r[3][len(best[2])] += 1; free -= set(best[2])
    r[0] += 1; r[1] += tot; r[2] += len(s)
for k in sorted(res):
    n, tot, ops, sizes = res[k]; print(k, 'puzzles', n, 'ops', ops, 'group excess over floor (sum, disjoint greedy groups <= 8):', tot, 'group sizes', dict(sorted(sizes.items())))
