# public frontier velocity per class over time (store snapshots + public event log)
import collections, datetime as dt
from lib import *
S = {h: snap(h) for h, _ in SNAPS}
C = collections.defaultdict(list)
for k in PZ: C[cls(k)].append(k)
order = ['indep12', 'indep15', 'indep18', 'mixed-rand', 'shared-rand', 'multiplicative-rand', 'mixed-pure', 'shared-pure', 'multiplicative-pure', 'small']
now = S['HEAD']
print('totals', {h: sum(S[h].values()) for h in S})
print('%-20s %4s %7s %6s | %8s %8s %8s | per puzzle 28Nov-7Dec: mean  P>=1  P>=2  P>=3  P>=5' % ('class', 'n', 'len', 'share', '20-27Nov', '27-28Nov', '28N-7Dec'))
rows = {}
for c in order:
    ks = C[c]; L = sum(now[k] for k in ks)
    a, b, m, e = (sum(S[h][k] for k in ks) for h in ('bd31540', '667991c', '1d32806', 'HEAD'))
    d = [S['1d32806'][k] - now[k] for k in ks]
    rows[c] = dict(n=len(ks), L=L, d9=m - e, pd=[sum(x >= j for x in d) / len(d) for j in (1, 2, 3, 5)], mean=sum(d) / len(d))
    print('%-20s %4d %7d %5.1f%% | %7.2f%% %7.2f%% %7.2f%% |  %5.2f  %4.2f  %4.2f  %4.2f  %4.2f   drop %d' % (
        c, len(ks), L, 100 * L / sum(now.values()), 100 * (b / a - 1), 100 * (m / b - 1), 100 * (e / m - 1),
        sum(d) / len(d), *rows[c]['pd'], m - e))
# event log: per period, per class, instructions per day
ev = events()
print('\nevents', len(ev), ev[0][0], ev[-1][0])
per = [('11-19', '11-21'), ('11-21', '11-24'), ('11-24', '11-27'), ('11-27', '11-30'), ('11-30', '12-01'), ('12-01', '12-05')]
print('public instructions per day by class and period (event log; 30 Nov = one release, Su-YongAn)')
print('%-20s' % 'class' + ''.join('%14s' % ('%s..%s' % p) for p in per))
tot = collections.defaultdict(float)
grid = collections.defaultdict(float)
for u, k, o, n, a in ev:
    d = u[5:10]
    for i, (lo, hi) in enumerate(per):
        if lo <= d < hi: grid[(cls(k), i)] += o - n
def days(p):
    f = lambda s: dt.date(2026, int(s[:2]), int(s[3:]))
    return (f(p[1]) - f(p[0])).days
for c in order:
    print('%-20s' % c + ''.join('%14.1f' % (grid[(c, i)] / days(p)) for i, p in enumerate(per)))
print('%-20s' % 'all' + ''.join('%14.1f' % (sum(grid[(c, i)] for c in order) / days(p)) for i, p in enumerate(per)))
print('share rand-like:' + ''.join('%14.2f' % (sum(grid[(c, i)] for c in order[:6]) / max(1, sum(grid[(c, i)] for c in order))) for i, p in enumerate(per)))
# event sizes and inter-event statistics, 24 Nov - 4 Dec excluding 30 Nov
sz = collections.Counter(); 
for u, k, o, n, a in ev:
    if '11-24' <= u[5:10] and u[5:10] != '11-30': sz[min(o - n, 5)] += 1
print('event size distribution 24 Nov - 4 Dec without 30 Nov:', sorted(sz.items()))
sz = collections.Counter()
for u, k, o, n, a in ev:
    if u[5:10] == '11-30': sz[min(o - n, 8)] += 1
print('event sizes on 30 Nov:', sorted(sz.items()))
# 30 Nov dump by class: puzzles hit and mean size
hit = collections.defaultdict(lambda: collections.defaultdict(int))
for u, k, o, n, a in ev:
    if u[5:10] == '11-30': hit[cls(k)][k] += o - n
print('30 Nov release (Su-YongAn, -1,3xx): share of puzzles hit / mean drop on hit, by class')
for c in order: print('  %-20s %4.2f  %.2f' % (c, len(hit[c]) / len(C[c]), sum(hit[c].values()) / max(1, len(hit[c]))))
