import numpy as np, json, sys, collections
NF = 28
FN = ['bl','bl_rel','nrel','k_sub','k_add','k_div','k_mul','k_sq','nTrel','nTd','nD1','lst','U','mxK','avK','mnD','ctz','dnear','nDiv','nSt','nM','cost','ncand','mxB','mnB','nT1','avI','cnt']
def load(name):
    X = np.fromfile('data/%s.feat' % name, dtype=np.float32).reshape(-1, 3 + NF)
    meta = json.load(open('data/%s.meta.json' % name))
    return X, meta
if __name__ == '__main__':
    X, meta = load(sys.argv[1])
    idx = X[:, 0].astype(int); y = X[:, 1]; ok = X[:, 2]
    ns = len(set(idx)); print('rows', len(X), 'states', ns, 'pos', int(y.sum()), 'base %.4f' % y.mean(), 'remOK %.3f' % ok.mean(), 'pos|remOK %.4f' % y[ok > 0].mean(), 'pos|!remOK %.4f' % y[ok == 0].mean())
    cl = np.array([meta[i]['cls'] for i in range(len(meta))]); src = np.array([meta[i]['src'] for i in range(len(meta))])
    for c in ('pure', 'rand'):
        for s_ in sorted(set(src)):
            m = (cl[idx] == c) & (src[idx] == s_)
            if m.sum(): print(c, s_, 'states', len(set(idx[m])), 'cands/state %.0f' % (m.sum() / len(set(idx[m]))), 'pos/state %.1f' % (y[m].sum() / len(set(idx[m]))), 'base %.4f' % y[m].mean(), 'pos|remOK %.4f' % y[m & (ok > 0)].mean(), 'remOK %.3f' % ok[m].mean())
    add = np.array([m['add'] for m in meta]); print('added values per pair: mean %.1f; of those reachable as candidates: %.1f (%.0f%%)' % (add[sorted(set(idx))].mean(), y.sum() / ns, 100 * y.sum() / add[sorted(set(idx))].sum()))
    print('univariate: feature value -> share of rows, positive rate / base')
    b = y.mean()
    for j, n in enumerate(FN):
        v = X[:, 3 + j]; qs = np.unique(np.quantile(v, [0, .1, .25, .5, .75, .9, .97, 1]))
        if len(qs) < 3: continue
        out = []
        for a, c in zip(qs[:-1], qs[1:]):
            m = (v >= a) & ((v < c) if c < qs[-1] else (v <= c))
            if m.sum(): out.append('[%g,%g) %.2f:%.2f' % (a, c, m.mean(), y[m].mean() / b))
        print('  %-7s' % n, '  '.join(out))
