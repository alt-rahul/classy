# Walk-forward evaluation at non-overlapping daily decision times (00:00 UTC, 29 Nov .. 6 Dec), label = improved by anyone in the next 24 h.
# The model for day d is trained on all panel rows whose label window ended before d. Lift = share of events in the top fraction / fraction.
import pickle, sys, time, calendar, collections
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P
import feats
from evalp import logit, auc
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = pickle.load(open(S + 'alloc_panel.pkl', 'rb')); fi = {f: i for i, f in enumerate(feats.FEATS)}
def dig(k):
    c = collections.Counter(len(str(x)) for x in P[k].targets); return max(c, key=c.get)
DG = {k: dig(k) for k in P}
T = np.array([r[1] for r in rows]); K = np.array([r[2] for r in rows]); C = np.array([r[3] for r in rows]); FM = np.array([r[4] for r in rows])
X0 = np.array([r[5] for r in rows], float); G = np.array([r[6] for r in rows], float); Y = (G > 0).astype(float)
pure = (C == 'pure') * 1.0; rand = (C == 'rand') * 1.0; himp = np.expm1(X0[:, fi['h_imp']]); nimp = X0[:, fi['n_imp']]; res = X0[:, fi['resid']]
d7 = np.array([DG[k] == 7 for k in K]) * pure; d6 = np.array([DG[k] == 6 for k in K]) * pure
Xc = np.column_stack([pure, rand, himp < 12, (himp < 24), (himp < 72), nimp, pure * nimp, res, pure * res, d7, d6, FM == 'mixed', FM == 'shared', FM == 'multiplicative',
                      X0[:, fi['n_imp72']], X0[:, fi['last_jac']], X0[:, fi['len']], np.ones(len(K))]).astype(float)
names = 'pure rand rec12 rec24 rec72 lnimp pure*lnimp resid pure*resid pure7dig pure6dig mixed shared mult n_imp72 last_jac loglen b'.split()
def ts(s): return calendar.timegm(time.strptime(s, '%Y-%m-%d %H'))
vt = np.unique(T)
days = [ts('2026-11-29 00') + 86400 * i for i in range(8)]
dec = [vt[vt >= d][0] for d in days]   # first version at or after 00:00
score = {n: np.full(len(K), np.nan) for n in ('model', 'recency', 'n_imp', 'resid', 'len', 'class:pure first', 'class:rand first', 'rand+recency', 'pure rule', 'random')}
rs = np.random.RandomState(7)
for d, t in zip(days, dec):
    m = T == t; tr = T + 86400 <= t
    w = logit(Xc[tr], Y[tr], l2=3.0); score['model'][m] = Xc[m] @ w
    score['recency'][m] = -himp[m]; score['n_imp'][m] = nimp[m]; score['resid'][m] = res[m]; score['len'][m] = X0[m, fi['len']]
    score['class:pure first'][m] = pure[m] + 1e-3 * rs.rand(m.sum()); score['class:rand first'][m] = rand[m] + 1e-3 * rs.rand(m.sum())
    score['rand+recency'][m] = rand[m] * 0.05 + 0.4 * (himp[m] < 12) + 0.1 * (himp[m] < 24) + 1e-4 * rs.rand(m.sum())
    score['pure rule'][m] = 1.0 * d7[m] + 0.5 * d6[m] + 0.5 * nimp[m] + 0.3 * np.clip(res[m], -2, 2) + 1.0 * (himp[m] < 24)   # fixed rule from the 27-28 Nov window
    score['random'][m] = rs.rand(m.sum())
    if d == days[-1]: print('last model weights:', ' '.join('%s=%.2f' % z for z in zip(names, w)))
def lift(s, sel, fr):
    he = te = hg = tg = 0
    for t in dec:
        m = sel & (T == t)
        if not m.any(): continue
        n = max(1, int(round(fr * m.sum()))); o = np.argsort(-s[m], kind='stable')[:n]
        he += Y[m][o].sum(); te += Y[m].sum(); hg += G[m][o].sum(); tg += G[m].sum()
    return he / te / fr if te else np.nan, hg / tg / fr if tg else np.nan, int(te), int(tg)
def boot(s, sel, fr, B=300):
    ks = np.unique(K[sel]); idx = {k: np.where(sel & (K == k))[0] for k in ks}; out = []
    r = np.random.RandomState(3)
    # cluster bootstrap over puzzles: weights per puzzle
    for _ in range(B):
        wgt = collections.Counter(r.choice(len(ks), len(ks)))
        he = te = 0
        for t in dec:
            m = np.where(sel & (T == t))[0]
            if not len(m): continue
            n = max(1, int(round(fr * len(m)))); o = m[np.argsort(-s[m], kind='stable')]
            ww = np.array([wgt.get(KI[k], 0) for k in K[o]]); cw = np.cumsum(ww); top = cw <= fr * ww.sum()
            he += (Y[o] * ww * top).sum(); te += (Y[o] * ww).sum()
        if te: out.append(he / te / fr)
    return np.percentile(out, [5, 95])
KI = {k: i for i, k in enumerate(np.unique(K))}
periods = [('29-30 Nov', days[0], days[2]), ('1-2 Dec', days[2], days[4]), ('3-4 Dec', days[4], days[6]), ('5-6 Dec', days[6], days[8] if len(days) > 8 else days[7] + 86400),
           ('LATER: 3-6 Dec', days[4], days[7] + 86400), ('1-6 Dec', days[2], days[7] + 86400)]
for pn, a, b in periods:
    inp = (T >= a) & (T < b) & np.isin(T, dec)
    for c in ('all', 'pure', 'rand'):
        sel = inp & ((C == c) if c != 'all' else True)
        print('\n%s  class %s: decision days %d, puzzles/day %d, events %d (gain %d)' % (pn, c, len(np.unique(T[sel])), sel.sum() / max(1, len(np.unique(T[sel]))), Y[sel].sum(), G[sel].sum()))
        print('   %-18s lift(events) top5 top10 top20 | lift(gain) top10 |  AUC  | 90%% CI of top10 event lift (puzzle bootstrap)' % 'score')
        for nm, s in score.items():
            if c != 'all' and nm.startswith(('class', 'rand+')): continue
            L = [lift(s, sel, fr) for fr in (.05, .1, .2)]
            A = np.nanmean([auc(s[sel & (T == t)], Y[sel & (T == t)]) for t in np.unique(T[sel])])
            ci = boot(s, sel, .1) if pn.startswith(('LATER', '1-6')) and nm in ('model', 'recency', 'rand+recency', 'pure rule', 'n_imp') else None
            print('   %-18s        %5.2f %5.2f %5.2f       |    %5.2f     | %.3f | %s' % (nm, L[0][0], L[1][0], L[2][0], L[1][1], A, '' if ci is None else '%.2f - %.2f' % tuple(ci)))
