# Panel: one row per (version time t, puzzle) with features at t and labels improved in (t, t+24h], (t, t+72h].
import sys, pickle, bisect
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, FAM, cls
import feats
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
hist, vers = pickle.load(open(S + 'alloc_hist.pkl', 'rb'))
T0 = vers[0][1]; TE = vers[-1][1]; ST = feats.static(P, FAM, cls)
def length(k, t):
    l = None
    for e in hist[k]:
        if e[0] <= t: l = e[2]
        else: break
    return l
rows = []
for v, t in vers:
    if v < 260 or t + 86400 > TE: continue
    D = feats.at(hist, t, T0); feats.residuals(D, ST); fr = feats.fam_rates(D, ST)
    for k in D:
        if D[k]['len'] < 20: continue
        l24 = length(k, t + 86400); l72 = length(k, t + 3 * 86400) if t + 3 * 86400 <= TE else None
        rows.append((v, t, k, ST[k]['cls'], ST[k]['fam'], feats.row(k, D, ST, fr), D[k]['len'] - l24, None if l72 is None else D[k]['len'] - l72, D[k]['src']))
pickle.dump(rows, open(S + 'alloc_panel.pkl', 'wb'))
print(len(rows), 'rows', len({r[0] for r in rows}), 'times')
