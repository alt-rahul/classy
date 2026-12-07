from lib import *
import numpy as np
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = [r for r in json.load(open('rows.json'))]
old = json.load(open(S+'best_1d32806.json')); new = load_store()
P = {p.id: p for p in load_puzzles('scored')}
for fam in ['independent']:
    for dig in [12, 15, 18]:
        R = [r for r in rows if r['fam'] == fam and r['hard'] and r['dig'] == dig]
        X = np.array([[1, r['n'], r['tb'], r['ns'], math.log2(r['lim']) - math.log2(max(P[r['id']].targets))] for r in R])
        y0 = np.array([old[r['id']]['len'] for r in R]); y1 = np.array([new[r['id']]['len'] for r in R])
        for nm, y in (('28Nov', y0), ('7Dec', y1)):
            b, *_ = np.linalg.lstsq(X, y, rcond=None); res = y - X @ b
            print(fam, dig, nm, 'coef', np.round(b, 3), 'resid SD %.2f' % res.std(), 'min %.1f max %.1f' % (res.min(), res.max()))
            if nm == '28Nov': res0 = res
        g = y0 - y1
        print('   corr(resid 28Nov, gain) = %.2f ; mean gain top-quartile resid %.2f, bottom quartile %.2f' % (np.corrcoef(res0, g)[0, 1], g[res0 >= np.quantile(res0, .75)].mean(), g[res0 <= np.quantile(res0, .25)].mean()))
        # simpler: ops per target-bit
        e = y1 / np.array([r['tb'] for r in R]); print('   ops per 100 target bits: mean %.2f sd %.2f (%.1f%%) min %.2f max %.2f' % (100*e.mean(), 100*e.std(), 100*e.std()/e.mean(), 100*e.min(), 100*e.max()))
