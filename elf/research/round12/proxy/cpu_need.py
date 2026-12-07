# CPU needed per variant: over all subsets of n puzzles (n x 60 CPU-s per variant), the share of variant pairs whose known
# win counts differ by >= RATIO that the proxy orders like the wins (and the same for own win counts on the same runs)
# usage: python3 cpu_need.py CONTROL KEY [RATIO]
import sys, itertools
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxsum import load, table
from known import known
ctl, key = sys.argv[1], sys.argv[2]; ratio = float(sys.argv[3]) if len(sys.argv) > 3 else 1.4
K = known(); W = {v: np.mean([sum(r.values()) for r in runs]) for v, runs in K.items()}
runs = load(ctl, '1'); vs = [v for v in runs if v in W]
common = sorted(set.intersection(*[set(runs[v]) for v in vs]))
T = table({v: runs[v] for v in vs}, pids=set(common))
x = {v: {p: T[v]['pp'][p][key] for p in common} for v in vs}
pairs = [(a, b) for a, b in itertools.permutations(vs, 2) if W[a] >= ratio * W[b]]
print(ctl, key, 'puzzles', len(common), 'pairs with known wins ratio >= %.1f:' % ratio, len(pairs))
for n in range(1, len(common) + 1):
    ok = tot = 0
    for S in itertools.combinations(common, n):
        for a, b in pairs:
            pa = sum(x[a][p] for p in S); pb = sum(x[b][p] for p in S); tot += 1; ok += (pa > pb) + 0.5 * (pa == pb)
    print('  %d puzzle-runs (%d CPU-min per variant): proxy orders %.0f%% of the pairs like the wins' % (n, n, 100 * ok / tot))
