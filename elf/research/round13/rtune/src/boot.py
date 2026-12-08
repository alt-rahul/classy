# boot.py A1,A2 B1,B2 : bootstrap over puzzles of (sum over runs of arm B) / (sum of arm A); prefixes as in summ.py
import sys, random
sys.path.insert(0, '/home/user/classy/elf/research/round13/rtune/src')
from summ import runs
def tot(prefs):
    d = {}
    for p in prefs.split(','):
        for k, v in runs(p).items(): d[k] = d.get(k, 0) + (v[0] or 0)
    return d
A = tot(sys.argv[1]); B = tot(sys.argv[2]); ks = sorted(set(A) & set(B))
a = sum(A[k] for k in ks); b = sum(B[k] for k in ks)
print('puzzles %d  A %d  B %d  ratio %.2f' % (len(ks), a, b, b / max(a, 1e-9)))
rs = []; rnd = random.Random(1)
for _ in range(20000):
    s = [rnd.choice(ks) for _ in ks]; x = sum(A[k] for k in s); y = sum(B[k] for k in s)
    rs.append((y + 0.5) / (x + 0.5))
rs.sort(); print('bootstrap over puzzles (+0.5 smoothing): 5%% %.2f  median %.2f  95%% %.2f  P(ratio<=1) %.3f  P(ratio<1.2) %.3f' % (rs[1000], rs[10000], rs[19000], sum(r <= 1 for r in rs) / 2e4, sum(r < 1.2 for r in rs) / 2e4))
better = sum(B[k] > A[k] for k in ks); worse = sum(B[k] < A[k] for k in ks); print('puzzles better / worse / tied:', better, worse, len(ks) - better - worse)
