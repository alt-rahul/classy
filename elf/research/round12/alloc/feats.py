# Feature builder shared by the evaluation (panel.py) and score.py.
# hist: {pid: [(t, v, len, frozenset(values), src)]} program changes in time order; features at time t use entries with time <= t only.
import math, collections
FEATS = ['len', 'ntar', 'bits', 'ipt', 'h_imp', 'h_chg', 'n_imp', 'n_imp24', 'n_imp72', 'gain72', 'last_drop', 'last_jac', 'n_src', 'n_lat',
         'resid', 'fam_rate24', 'never']
def static(P, FAM, cls):
    out = {}
    for k, p in P.items():
        out[k] = dict(cls=cls(k), fam=FAM.get(k, '?'), ntar=len(p.targets), bits=math.log2(max(p.targets)), vbits=math.log2(p.limit))
    return out
def at(hist, t, T0):
    """dynamic state per puzzle at time t. T0 = start of the history (censoring point)."""
    D = {}
    for k, h in hist.items():
        hh = [e for e in h if e[0] <= t]
        if not hh: continue
        imp = [(hh[i][0], hh[i - 1][2] - hh[i][2], i) for i in range(1, len(hh)) if hh[i][2] < hh[i - 1][2]]
        lat = sum(1 for i in range(1, len(hh)) if hh[i][2] == hh[i - 1][2])
        d = dict(len=hh[-1][2], n_imp=len(imp), n_lat=lat, n_src=len({e[4] for e in hh}), src=hh[-1][4],
                 h_chg=(t - (hh[-1][0] if len(hh) > 1 else T0)) / 3600, never=0 if imp else 1,
                 n_imp24=sum(1 for e in imp if e[0] > t - 86400), n_imp72=sum(1 for e in imp if e[0] > t - 3 * 86400),
                 gain72=sum(e[1] for e in imp if e[0] > t - 3 * 86400))
        if imp:
            ti, dr, i = imp[-1]; O, N = hh[i - 1][3], hh[i][3]
            d.update(h_imp=(t - ti) / 3600, last_drop=dr, last_jac=len(O & N) / max(1, len(O | N)))
        else: d.update(h_imp=(t - T0) / 3600, last_drop=0, last_jac=1.0)
        D[k] = d
    return D
def residuals(D, ST):
    """slack proxy: residual of len against a per-family least-squares fit len ~ a + b * ntar * bits (instructions vs target bits)."""
    g = collections.defaultdict(list)
    for k in D: g[ST[k]['fam']].append(k)
    for f, ks in g.items():
        x = [ST[k]['ntar'] * ST[k]['bits'] for k in ks]; y = [D[k]['len'] for k in ks]; n = len(ks)
        mx, my = sum(x) / n, sum(y) / n; sxx = sum((a - mx) ** 2 for a in x) or 1.0
        b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx; a0 = my - b * mx
        r = [c - a0 - b * a for a, c in zip(x, y)]; sd = (sum(e * e for e in r) / n) ** .5 or 1.0
        for k, e in zip(ks, r): D[k]['resid'] = e / sd
def row(k, D, ST, famrate):
    d, s = D[k], ST[k]
    return [math.log(d['len']), s['ntar'], s['bits'], d['len'] / s['ntar'], math.log1p(d['h_imp']), math.log1p(d['h_chg']), math.log1p(d['n_imp']),
            d['n_imp24'], d['n_imp72'], math.log1p(d['gain72']), math.log1p(d['last_drop']), d['last_jac'], d['n_src'], math.log1p(d['n_lat']),
            d['resid'], famrate.get((s['cls'], s['fam']), 0.0), d['never']]
def fam_rates(D, ST):
    c = collections.defaultdict(lambda: [0, 0])
    for k, d in D.items():
        x = c[(ST[k]['cls'], ST[k]['fam'])]; x[0] += d['n_imp24'] > 0; x[1] += 1
    return {g: a / b for g, (a, b) in c.items()}
