# the walk model (trained without the control puzzles) on the 12 control states: 20 Nov program -> current frontier program
import numpy as np
from an1 import load
from train import lift
from export import fit
g, F, y, te, idx, ok, metas = fit(['pairs', 'syn'])
X, meta = load('ctl'); i2 = X[:, 0].astype(int); y2 = X[:, 1]; ok2 = X[:, 2] > 0; s = g.decision_function(X[:, 3:])
print('control states', len(meta), 'cands/state %.0f' % (len(X) / len(meta)), 'oracle members among candidates/state %.1f (%.2f%%)' % (y2.sum() / len(meta), 100 * y2.mean()), 'values to add/state %.1f' % np.mean([m['add'] for m in meta]))
print('model lift@5/10/20%% all: %s ; within swap-feasible: %s' % (' '.join('%.2f' % v for v in lift(i2, y2, s)), ' '.join('%.2f' % v for v in lift(i2[ok2], y2[ok2], s[ok2]))))
base = y[~te].mean(); L = np.exp(s - np.log(base / (1 - base))); a = np.minimum(1, 0.1 * L)
print('share of oracle members among proposals kept by the filter: uniform %.3f, learned (c=0.1) %.3f, oracle filter (c=0.1) %.3f' % (y2.mean(), (a * y2).sum() / a.sum(), y2.sum() / (y2.sum() + 0.1 * (1 - y2).sum())))
