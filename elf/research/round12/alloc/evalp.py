# Time-split evaluation of improvement predictors. python3 evalp.py
import pickle, sys, time, calendar, collections
import numpy as np
import feats
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = pickle.load(open(S + 'alloc_panel.pkl', 'rb'))
F = feats.FEATS
X = np.array([r[5] for r in rows], float); T = np.array([r[1] for r in rows]); K = np.array([r[2] for r in rows])
C = np.array([r[3] for r in rows]); FM = np.array([r[4] for r in rows])
G24 = np.array([r[6] for r in rows]); G72 = np.array([np.nan if r[7] is None else r[7] for r in rows])
cats = ['pure', 'rand', 'small', 'shared', 'mixed', 'multiplicative', 'independent']
OH = np.array([[c == 'pure', c == 'rand', c == 'small', f == 'shared', f == 'mixed', f == 'multiplicative', f == 'independent'] for c, f in zip(C, FM)], float)
def ts(s): return calendar.timegm(time.strptime(s, '%Y-%m-%d %H'))
def logit(Xa, y, l2=1.0, it=300):
    w = np.zeros(Xa.shape[1])
    for _ in range(it):   # Newton
        p = 1 / (1 + np.exp(-Xa @ w)); g = Xa.T @ (p - y) + l2 * w; Hm = (Xa * (p * (1 - p))[:, None]).T @ Xa + l2 * np.eye(len(w))
        d = np.linalg.solve(Hm, g); w -= d
        if np.abs(d).max() < 1e-7: break
    return w
def auc(s, y):
    o = np.argsort(s, kind='stable'); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    # average ranks for ties
    for v in np.unique(s[np.isin(s, s)]) if False else []: pass
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    # tie handling by rank averaging
    us, inv, cnt = np.unique(s, return_inverse=True, return_counts=True); cs = np.cumsum(cnt); avg = cs - (cnt - 1) / 2
    r = avg[inv]
    return (r[y > 0].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
def lift(score, y, g, T, mask, fr, rng=None):
    """pooled over test times: share of events / of gain inside the top fr of puzzles (ranked per time) divided by fr"""
    he = hg = te = tg = 0.0
    for t in np.unique(T[mask]):
        m = mask & (T == t); s = score[m]; n = int(round(fr * m.sum()))
        o = np.argsort(-(s + 1e-9 * np.random.RandomState(int(t) % 99991).rand(len(s))))[:n]   # random tie-break
        he += (y[m][o] > 0).sum(); hg += g[m][o].sum(); te += (y[m] > 0).sum(); tg += g[m].sum()
    return (he / te / fr if te else np.nan), (hg / tg / fr if tg else np.nan), te
def run(name, tr_end, te_start, te_end, G, hor):
    y = (G > 0).astype(float); ok = ~np.isnan(G)
    tr = ok & (T + hor * 3600 <= tr_end) ; te = ok & (T >= te_start) & (T < te_end)
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
    Z = np.hstack([(X - mu) / sd, OH, np.ones((len(X), 1))])
    w = logit(Z[tr], y[tr], l2=3.0)
    sc = {'model': Z @ w}
    fi = {f: i for i, f in enumerate(F)}
    sc['recent_imp'] = -X[:, fi['h_imp']]; sc['recent_chg'] = -X[:, fi['h_chg']]; sc['n_imp'] = X[:, fi['n_imp']]; sc['n_imp72'] = X[:, fi['n_imp72']] + 1e-3 * X[:, fi['n_imp']]
    sc['len'] = X[:, fi['len']]; sc['resid'] = X[:, fi['resid']]; sc['ipt'] = X[:, fi['ipt']]
    sc['class'] = OH[:, 0] * 2 + OH[:, 1] + 1e-3 * X[:, fi['len']]
    sc['hand'] = X[:, fi['n_imp72']] * 2 + X[:, fi['n_imp']] - 0.5 * X[:, fi['h_imp']] + OH[:, 0]
    sc['random'] = np.random.RandomState(1).rand(len(X))
    print('\n== %s: horizon %dh, train rows %d (pos %.3f, %d times), test rows %d (pos %.3f, %d times), test events %d gain %d' % (
        name, hor, tr.sum(), y[tr].mean(), len(np.unique(T[tr])), te.sum(), y[te].mean(), len(np.unique(T[te])), y[te].sum(), G[te].sum()))
    print('%-11s %-6s %6s | lift(events) top5 top10 top20 | lift(gain) top5 top10 top20 | AUC' % ('score', 'class', 'events'))
    res = {}
    for nm, s in sc.items():
        for c in ('all', 'pure', 'rand'):
            m = te if c == 'all' else te & (C == c)
            L = [lift(s, y, G, T, m, fr) for fr in (.05, .1, .2)]
            A = np.nanmean([auc(s[m & (T == t)], y[m & (T == t)]) for t in np.unique(T[m])])
            print('%-11s %-6s %6d |   %5.2f %5.2f %5.2f           |  %5.2f %5.2f %5.2f         | %.3f' % (nm, c, L[0][2], L[0][0], L[1][0], L[2][0], L[0][1], L[1][1], L[2][1], A))
            res[(nm, c)] = L[1][0]
    print('weights:', ' '.join('%s=%.2f' % (f, x) for f, x in zip(F + cats + ['b'], w)))
    return w, mu, sd, sc, te, y
if __name__ == '__main__':
    TE = T.max() + 1
    for hor, G in ((24, G24), (72, G72)):
        run('A train<=Dec3 test Dec3+', ts('2026-12-03 00'), ts('2026-12-03 00'), TE, G, hor)
        if hor == 24:
            run('B train<=Dec5 test Dec5+', ts('2026-12-05 00'), ts('2026-12-05 00'), TE, G, hor)
            run('C train<=Dec1 test Dec1-3', ts('2026-12-01 00'), ts('2026-12-01 00'), ts('2026-12-03 00'), G, hor)
