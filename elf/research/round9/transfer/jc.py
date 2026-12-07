# exclusive cones in frontier programs: single targets and pairs (own derivation DAG of the stored program)
import sys, json, math, collections, itertools
sys.path.insert(0, '/home/user/classy/elf/research/round9/theory')
from lib import *
P = load_puzzles('scored'); st = load_store()
H1 = collections.defaultdict(collections.Counter); H2 = collections.defaultdict(collections.Counter); NP = collections.Counter(); best2 = collections.defaultdict(list)
for p in P:
    if FAM[p.id] != 'independent' or len(p.targets) < 20: continue
    b = int(math.log2(p.limit)); cls = 40 if b < 45 else 50 if b < 55 else 60
    s = ssa(p, st[p.id]['prog']); idx = {v: i for i, (v, op, x, y) in enumerate(s)}
    T = [t for t in p.targets if t in idx]; tix = {t: i for i, t in enumerate(T)}
    # mask of targets depending on each value (a target depends on itself)
    mask = [0] * len(s)
    for i in range(len(s) - 1, -1, -1):
        v, op, x, y = s[i]
        if v in tix: mask[i] |= 1 << tix[v]
        for u in (x, y):
            if u in idx: mask[idx[u]] |= mask[i]
    cnt = collections.Counter(mask)
    single = [cnt[1 << i] for i in range(len(T))]
    for c in single: H1[cls][c] += 1
    NP[cls] += 1
    pj = []
    for i, j in itertools.combinations(range(len(T)), 2):
        jc = single[i] + single[j] + cnt[(1 << i) | (1 << j)]
        H2[cls][jc] += 1; pj.append((jc, i, j))
    # greedy disjoint pairs by JC
    pj.sort(reverse=True); used = set(); g = []
    for jc, i, j in pj:
        if i in used or j in used: continue
        used |= {i, j}; g.append(jc)
    best2[cls].append(g)
for cls in sorted(H1):
    n = sum(H1[cls].values()); print(cls, 'puzzles', NP[cls], 'targets', n)
    print('  single exclusive cone: mean %.2f ' % (sum(k * v for k, v in H1[cls].items()) / n), dict(sorted(H1[cls].items())))
    tot = sum(H2[cls].values()); print('  pair JC: mean %.2f ' % (sum(k * v for k, v in H2[cls].items()) / tot), {k: v for k, v in sorted(H2[cls].items()) if k >= 6})
    for thr in range(7, 16):
        print('   disjoint pairs/puzzle with JC >= %d: %.2f' % (thr, sum(sum(1 for x in g if x >= thr) for g in best2[cls]) / NP[cls]), end=';')
    print()
