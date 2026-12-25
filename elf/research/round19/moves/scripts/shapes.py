"""Shape of private (exclusive) cones in the current store: split sizes at the root, i.e. which MITM split would find them."""
import json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
P = load_puzzles()
cur = json.load(open(ROOT + '/store/best.json'))
H = collections.defaultdict(collections.Counter); CH = collections.Counter(); d2ok = collections.Counter(); leafn = collections.defaultdict(list); lv = collections.defaultdict(list)
for pid, rec in cur.items():
    p = P[pid]
    if rec['len'] < 100 or len(str(p['limit'])) < 13: continue
    S = set(p['sv']); tset = set(p['targets']) - S
    D, order = defs_of(rec['prog'], p['sv']); D = gc(D, tset, S); U = users_of(D)
    for t in tset:
        C = excl_cone(D, U, t, tset, S)
        k = len(C)
        if k < 4: continue
        def sz(v):
            return 1 + sum(sz(x) for x in set(D[v][1:]) if x in C) if v in C else 0
        a, b = D[t][1], D[t][2]
        s = tuple(sorted((sz(a), sz(b) if b != a else 0), reverse=True))
        # note: sizes can double count a private value used twice inside the cone (DAG, not tree)
        dagreuse = (1 + s[0] + s[1]) != k
        H[k][s if not dagreuse else ('reuse',)] += 1
        CH[k] += all(sum(1 for x in set(D[v][1:]) if x in C) <= 1 for v in C)
        d2ok[k] += (max(s) <= 2) or all(sum(1 for x in set(D[v][1:]) if x in C) <= 1 for v in C) and k <= 4
        leaves = {x for v in C for x in D[v][1:] if x not in C}
        leafn[k].append(len(leaves))
for k in sorted(H):
    n = sum(H[k].values())
    print('cone', k, 'n', n, 'pure chain %.0f%%' % (100 * CH[k] / n), 'mean leaves %.1f' % (sum(leafn[k]) / len(leafn[k])), [(s, '%.0f%%' % (100 * c / n)) for s, c in H[k].most_common(8)])
