import pickle
from lib import *
C = pickle.load(open('corpus.pkl', 'rb'))
rows = []
for pid in sorted(C):
    if cls(pid) != 'pure': continue
    L = list(C[pid].items())
    for B, (lb, tb, sb) in L:
        best = None
        for A, (la, ta, sa) in L:
            if la <= lb: continue
            d = len(A - B) + len(B - A)
            if best is None or d < best[0]: best = (d, la, len(A - B), len(B - A), A)
        if best: rows.append((pid, FAM[pid], lb, best[1], best[2], best[3], sb, B, best[4]))
pickle.dump(rows, open('pairs.pkl', 'wb'))
print(len(rows))
h = collections.Counter()
for r in rows: h[(r[3] - r[2], min(r[5], 12))] += 1
for k in sorted(h): print(k, h[k])
