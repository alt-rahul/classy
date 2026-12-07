# live-register profile of stored programs + lifetime stats
from lib import *
P = load_puzzles('scored'); st = load_store()
rows = {r['id']: r for r in json.load(open('rows.json'))}
agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
for p in P:
    r = rows[p.id]
    if not r['hard']: continue
    prog = st[p.id]['prog']; n = len(prog)
    lastuse = {}
    # value-instance liveness by register def index
    defi = {i: -1 for i in range(len(p.sv))}; life = []  # (def, last)
    cur = {}
    for i in range(len(p.sv)): cur[i] = [-1, -1]
    for k, (op, a, b, d) in enumerate(prog):
        cur[a][1] = k; cur[b][1] = k
        if d in cur: life.append(cur[d])
        cur[d] = [k, k]
    life += list(cur.values())
    live = [0]*(n+1)
    for s, e in life:
        for t in range(s+1, e+1): live[t] += 1
    full = sum(1 for t in range(n) if live[t] >= 47)
    longl = sum(1 for s, e in life if e - s > n/3)
    a = agg[r['fam']]
    a[0] += 1; a[1] += n; a[2] += full; a[3] += longl; a[4] += sum(live)/max(n,1); a[5] += (r['peak'] >= 48)
for k, a in sorted(agg.items()):
    print(k, 'puz', a[0], 'ops', a[1], 'frac steps with >=47 live: %.2f' % (a[2]/a[1]), 'long-lived values per puzzle: %.1f' % (a[3]/a[0]), 'mean live %.1f' % (a[4]/a[0]), 'peak48', a[5])
