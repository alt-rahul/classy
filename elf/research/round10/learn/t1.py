from lib import *
old = store('1d32806'); new = store('work')
c = collections.Counter(); g = collections.Counter(); rows = []
for pid in sorted(P):
    k = cls(pid); c[k] += 1
    d = old[pid]['len'] - new[pid]['len']
    g[k] += d
    if k == 'pure':
        c['pure_' + FAM[pid]] += 1; g['pure_' + FAM[pid]] += d
        if d > 0:
            c['imp_' + FAM[pid]] += 1
            O = vals(P[pid], old[pid]['prog']); N = vals(P[pid], new[pid]['prog'])
            rows.append((pid, FAM[pid], old[pid]['len'], d, len(O - N), len(N - O), new[pid]['tag']))
print(c); print(g)
import statistics
for r in rows: print(*r)
