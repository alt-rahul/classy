# marginal ops per target by bit class for independent hard puzzles (frontier), vs the single-cone floor 5/6/7
import sys, json, math, collections
sys.path.insert(0, '/home/user/classy/elf/research/round9/theory')
from lib import *
import numpy as np
P = load_puzzles('scored'); st = load_store()
rows = {r['id']: r for r in json.load(open('/home/user/classy/elf/research/round9/theory/rows.json'))}
for fam in ['independent', 'mixed', 'shared', 'multiplicative']:
    G = collections.defaultdict(list)
    for p in P:
        if FAM[p.id] != fam or len(p.targets) < 20: continue
        b = int(math.log2(p.limit)); cls = 40 if b < 45 else 50 if b < 55 else 60
        mb = sum(math.log2(t) for t in p.targets) / len(p.targets)
        G[cls].append((len(p.targets), st[p.id]['len'], mb, rows[p.id].get('peak', 0), len(p.sv)))
    for cls in sorted(G):
        A = np.array(G[cls], float); n = len(A)
        X = np.c_[np.ones(n), A[:, 0]]; co = np.linalg.lstsq(X, A[:, 1], rcond=None)[0]
        print('%-14s %d-bit puz %3d ops %6d  ops/t %.2f  bits/t %.1f  fit %.1f + %.2f*m  (m %.0f-%.0f)  peak mean %.1f  b/op %.2f' % (fam, cls, n, A[:, 1].sum(), A[:, 1].sum() / A[:, 0].sum(), (A[:, 2] * A[:, 0]).sum() / A[:, 0].sum(), co[0], co[1], A[:, 0].min(), A[:, 0].max(), A[:, 3].mean(), (A[:, 2] * A[:, 0]).sum() / A[:, 1].sum()))
