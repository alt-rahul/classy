# bootstrap over puzzles (resample the 6 puzzle-runs with replacement) of the Spearman rho between proxy totals and known wins
import sys
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxsum import load, table
from known import known
K = known(); W = {v: np.mean([sum(r.values()) for r in runs]) for v, runs in K.items()}
rng = np.random.default_rng(1)
for ctl in ('in20', 'in28'):
    runs = load(ctl, '1'); vs = [v for v in runs if v in W]
    common = sorted(set.intersection(*[set(runs[v]) for v in vs]))
    T = table({v: runs[v] for v in vs}, pids=set(common)); w = [W[v] for v in vs]
    for key in ('inc_e1_k5', 'inc_e1_k10', 'inc_e0_k5', 'reg_sh', 'reg_full', 'st_e1_k5'):
        X = np.array([[T[v]['pp'][p][key] for p in common] for v in vs], float)
        r0 = spearmanr(w, X.sum(1)).correlation; bs = []
        for _ in range(2000):
            idx = rng.integers(0, len(common), len(common)); s = X[:, idx].sum(1)
            if np.ptp(s) > 0: bs.append(spearmanr(w, s).correlation)
        bs = np.array(bs)
        print('%s %-10s rho %+.2f  bootstrap 90%% interval [%+.2f, %+.2f]  P(rho > 0) %.2f' % (ctl, key, r0, *np.quantile(bs, [0.05, 0.95]), (bs > 0).mean()))
