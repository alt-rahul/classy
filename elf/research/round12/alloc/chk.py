import eval2 as e, numpy as np, collections
sel = (e.T >= e.days[4]) & np.isin(e.T, e.dec) & (e.C == 'pure'); s = e.score['pure rule']; fr = .1
he = te = 0
for t in e.dec:
    m = np.where(sel & (e.T == t))[0]
    if not len(m): continue
    o = m[np.argsort(-s[m], kind='stable')]; ww = np.ones(len(o)); cw = np.cumsum(ww); top = cw <= fr * ww.sum()
    print(t, len(m), top.sum(), (e.Y[o] * top).sum(), e.Y[o].sum(), [(k, round(float(x), 2)) for k, x, y in zip(e.K[o], s[o], e.Y[o]) if y][:5], round(float(s[o][int(fr * len(o))]), 2))
