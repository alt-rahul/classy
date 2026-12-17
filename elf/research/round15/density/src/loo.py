"""Leave-one-out exact rebuild control (old store 531da57 vs current store, independent puzzles with L < 125):
for each target with a private cone of >= 2 values, drop the cone and ask reach3 for a strictly shorter exact rebuild
(<= min(cone-1, 4) new values) from the remaining values. Run from research/round15/density."""
import sys, json, subprocess, collections
sys.path.insert(0, 'src')
from lib import *
P = {p.id: p for p in load_puzzles()}; cur = load_store(); old = json.load(open('../../round14/frontier/data/store_531da57.json'))
def cones(p, prog):
    der = {}; order = []
    for r, op, a, b in values(p, prog):
        if r in der or r in p.sv: continue
        der[r] = (op, a, b); order.append(r)
    reach = collections.defaultdict(set)
    for t in p.targets:
        stack = [t]; seen = set()
        while stack:
            v = stack.pop()
            if v in seen or v not in der: continue
            seen.add(v); reach[v].add(t); stack += [der[v][1], der[v][2]]
    return order, reach
def loo(p, prog):
    order, reach = cones(p, prog); full = list(dict.fromkeys(p.sv + order)); q = []; cs = []
    for t in p.targets:
        cone = [v for v in order if reach[v] == {t}]
        if len(cone) < 2: continue
        pool = [v for v in full if v not in cone]; q.append((p.limit, pool, t, min(len(cone) - 1, 4))); cs.append(len(cone))
    if not q: return 0, 0, 0
    inp = '%d\n' % len(q) + ''.join('%d %d %d %d\n%s\n' % (lim, len(pool), tau, md, ' '.join(map(str, pool))) for lim, pool, tau, md in q)
    out = [int(l.split()[0]) for l in subprocess.run(['./reach3'], input=inp, capture_output=True, text=True).stdout.split('\n') if l.strip()]
    wins = [(c, d) for c, d in zip(cs, out) if d < c]
    return len(q), len(wins), sum(c - d for c, d in wins)
tot = collections.Counter()
for pid in [p.id for p in P.values() if cls(p) == 'rand' and FAM[p.id] == 'independent' and cur[p.id]['len'] < 125 and p.id in old]:
    p = P[pid]; a = loo(p, old[pid]['prog']); b = loo(p, cur[pid]['prog'])
    tot['n'] += 1; tot['old_q'] += a[0]; tot['old_wins'] += a[1]; tot['cur_q'] += b[0]; tot['cur_wins'] += b[1]
    tot['known_slack'] += old[pid]['len'] - cur[pid]['len']
print(dict(tot))
