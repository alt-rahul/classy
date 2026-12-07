import pickle, sys, time, collections, math
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, FAM, cls
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
hist, vers = pickle.load(open(S + 'alloc_hist.pkl', 'rb'))
def d(t): return time.strftime('%m-%d', time.gmtime(t))
ev = []
for k, h in hist.items():
    last = None
    for i in range(1, len(h)):
        if h[i][2] < h[i - 1][2]:
            ev.append(dict(k=k, t=h[i][0], v=h[i][1], g=h[i - 1][2] - h[i][2], src=h[i][4], cls=cls(k), fam=FAM[k], len=h[i - 1][2], gap=None if last is None else (h[i][0] - last) / 3600,
                           jac=len(h[i][3] & h[i - 1][3]) / len(h[i][3] | h[i - 1][3])))
            last = h[i][0]
print('events', len(ev))
N = collections.Counter(cls(k) for k in hist if hist[k][-1][2] >= 20); print('puzzles by class (len>=20)', dict(N))
print('day    events gain | pure ev gain | rand ev gain | small | top sources')
for day in sorted({d(e['t']) for e in ev}):
    E = [e for e in ev if d(e['t']) == day]
    c = collections.Counter(); 
    for e in E: c[e['src']] += e['g']
    print(day, '%5d %5d | %4d %4d | %4d %4d | %3d |' % (len(E), sum(e['g'] for e in E), sum(e['cls'] == 'pure' for e in E), sum(e['g'] for e in E if e['cls'] == 'pure'),
          sum(e['cls'] == 'rand' for e in E), sum(e['g'] for e in E if e['cls'] == 'rand'), sum(e['cls'] == 'small' for e in E)), c.most_common(4))
L = [e for e in ev if e['t'] > vers[[v for v, t in vers].index(516)][1]]   # from 1 Dec
print('\nfrom 1 Dec: events', len(L), 'gain', sum(e['g'] for e in L), 'distinct puzzles', len({e['k'] for e in L}))
print('by class/fam:', sorted(collections.Counter((e['cls'], e['fam']) for e in L).items()))
print('puzzles per class/fam:', sorted(collections.Counter((cls(k), FAM[k]) for k in hist).items()))
print('events per puzzle hist:', sorted(collections.Counter(collections.Counter(e['k'] for e in L).values()).items()))
print('step hist', sorted(collections.Counter(e['g'] for e in L).items()))
print('jac quartiles', [round(sorted(e['jac'] for e in L)[int(q * (len(L) - 1))], 2) for q in (.1, .25, .5, .75, .9)])
print('gap h since previous improvement (quartiles)', [round(sorted(e['gap'] for e in L if e['gap'] is not None)[int(q * (len([e for e in L if e['gap'] is not None]) - 1))], 1) for q in (.1, .25, .5, .75, .9)], 'no previous:', sum(e['gap'] is None for e in L))
# hazard by recency bucket (per puzzle-day), from 1 Dec, by class
T1 = vers[[v for v, t in vers].index(516)][1]; TE = vers[-1][1]; T0 = vers[0][1]
bk = [0, 6, 12, 24, 48, 96, 192, 1e9]
for c in ('pure', 'rand'):
    expo = [0.0] * 7; hits = [0] * 7; gain = [0] * 7
    for k, h in hist.items():
        if cls(k) != c or h[-1][2] < 20: continue
        its = [(h[i][0], h[i - 1][2] - h[i][2]) for i in range(1, len(h)) if h[i][2] < h[i - 1][2]]
        # walk time in 1h steps
        t = T1
        while t < TE:
            prev = [x for x, _ in its if x <= t]
            age = (t - (prev[-1] if prev else T0 - 30 * 86400)) / 3600
            b = next(i for i in range(7) if bk[i] <= age < bk[i + 1])
            expo[b] += 1 / 24
            for x, g in its:
                if t < x <= t + 3600: hits[b] += 1; gain[b] += g
            t += 3600
    print(c, 'hazard per puzzle-day by hours since last improvement (never = last bucket):')
    for i in range(7): print('   %4s-%-5s h: puzzle-days %7.1f events %4d gain %4d  rate %.4f /day' % (bk[i], bk[i + 1] if i < 6 else 'never', expo[i], hits[i], gain[i], hits[i] / expo[i] if expo[i] else 0))
pickle.dump(ev, open(S + 'alloc_ev.pkl', 'wb'))
