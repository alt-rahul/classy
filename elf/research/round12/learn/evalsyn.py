# pairs-trained compact model evaluated on the synthetic walk states (label: member of the walk's next best set)
import numpy as np, sys
from an1 import load
from train import lift, split
from export import fit
g, F, y, te, idx, ok, metas = fit(['pairs'])
X, meta = load('syn'); i2 = X[:, 0].astype(int); y2 = X[:, 1]; ok2 = X[:, 2] > 0; s = g.decision_function(X[:, 3:]); te2 = split(meta, i2)
togo = np.array([m['togo'] for m in meta])[i2]; up = np.array([m['up'] for m in meta])[i2]; tag = np.array([m['src'] for m in meta])[i2]
print('syn states', len(meta), 'puzzles', len({m['pid'] for m in meta}), 'held-out puzzles', len({m['pid'] for k, m in enumerate(meta) if te2[i2 == k][:1].any()}))
for lab, m in (('all', y2 >= 0), ('held-out puzzles', te2), ('remOK', ok2), ('remOK held-out', ok2 & te2), ('not remOK', ~ok2), ('at a best (B)', tag == 'synB'), ('B remOK', (tag == 'synB') & ok2),
               ('togo < 5k acc', togo < 5000), ('togo 5k-30k', (togo >= 5000) & (togo < 30000)), ('togo >= 30k', togo >= 30000), ('togo >= 30k remOK', (togo >= 30000) & ok2), ('togo 5k-30k remOK', (togo >= 5000) & (togo < 30000) & ok2)):
    if y2[m].sum() > 20: print('  %-20s states %4d pos %5d base %.4f lift@5/10/20%%: %s' % (lab, len(set(i2[m])), y2[m].sum(), y2[m].mean(), ' '.join('%.2f' % v for v in lift(i2[m], y2[m], s[m]))))
