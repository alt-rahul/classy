import sys, time, pickle
from hubscan import *
rev = sys.argv[1]; which = sys.argv[2]
st = store(rev); o28 = store('1d32806'); cur = store('work')
ids = [pid for pid in sorted(P) if cls(pid) == 'pure' and (which == 'all' or o28[pid]['len'] > cur[pid]['len'])]
tot = collections.Counter(); found = []
for pid in ids:
    p = P[pid]; V = vals(p, st[pid]['prog']); t0 = time.time()
    r = scan(p, V, maxver=300)
    if r is None: tot['fail'] += 1; continue
    res, stats, n1, nx = r; tot['puzzles'] += 1; tot['sec'] += time.time() - t0; tot['S1'] += n1; tot['xs'] += nx
    for k, v in stats.items(): tot[k] += v
    if res:
        d, u, used, newV = res[0]; tot['gain_puzzles'] += 1; tot['gain'] += -d; found.append((pid, d, u, used, sorted(newV)))
        print('GAIN', pid, FAM[pid], d, u, used, flush=True)
print(rev, which, dict(tot))
pickle.dump(found, open('scan_%s_%s.pkl' % (rev, which), 'wb'))
