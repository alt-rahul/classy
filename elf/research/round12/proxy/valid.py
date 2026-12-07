# validation: rank correlation of each proxy (per CPU-s, summed over puzzles) with known 20 Nov win counts
# usage: python3 valid.py [--excl S]
import sys, itertools
import numpy as np
from scipy.stats import spearmanr, kendalltau
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxsum import load, table, KEYS
from known import known
excl = float(sys.argv[sys.argv.index('--excl') + 1]) if '--excl' in sys.argv else 0.0
K = known(); W = {v: np.mean([sum(r.values()) for r in runs]) for v, runs in K.items()}
print('known wins (12 puzzles x 60 s, mean of runs):', {v: round(w, 1) for v, w in W.items()})
for ctl in ('in20', 'in28'):
    runs = load(ctl, '1')
    if not runs: continue
    # use only puzzles finished by every variant that has a known count
    vs = [v for v in runs if v in W]
    common = set.intersection(*[set(runs[v]) for v in vs]) if vs else set()
    if len(vs) < 3 or not common: print(ctl, 'not enough data', {v: len(runs[v]) for v in runs}); continue
    T = table({v: runs[v] for v in vs}, excl, pids=common)
    print('\n== %s: %d variants, %d common puzzles %s' % (ctl, len(vs), len(common), sorted(p[-4:] for p in common)))
    print('%-8s %6s %5s' % ('variant', 'known', 'own') + ''.join('%11s' % k for k in KEYS))
    for v in sorted(vs, key=lambda v: -W[v]):
        t = T[v]; print('%-8s %6.1f %5d' % (v, W[v], t['wins']) + ''.join('%11.3f' % (t[k] / t['cpu']) for k in KEYS))
    w = [W[v] for v in vs]
    print('%-20s' % 'Spearman vs known' + ''.join('%11.2f' % spearmanr(w, [T[v][k] / T[v]['cpu'] for v in vs]).correlation for k in KEYS))
    if ctl == 'in20':
        ow = [T[v]['wins'] for v in vs]
        print('%-20s' % 'Spearman vs own wins' + ''.join('%11.2f' % spearmanr(ow, [T[v][k] / T[v]['cpu'] for v in vs]).correlation for k in KEYS))
        print('own wins vs known: Spearman %.2f' % spearmanr(w, ow).correlation)
