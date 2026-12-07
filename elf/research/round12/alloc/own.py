# Our own 224-CPU session (store/kaggle_out/elf-t01_v1): hits per CPU-hour by class and by public-history features at launch time.
import json, sys, pickle, time, collections
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, FAM, cls
import feats
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
hist, vers = pickle.load(open(S + 'alloc_hist.pkl', 'rb'))
s = json.load(open('/home/user/classy/elf/store/kaggle_out/elf-t01_v1/stats.json'))
t0 = int(s['tag'].split('_')[-1]); print('launch', time.strftime('%d %b %H:%M', time.gmtime(t0)), 'elapsed h', s['elapsed_s'] / 3600)
ST = feats.static(P, FAM, cls); D = feats.at(hist, t0, vers[0][1]); feats.residuals(D, ST)
sp = s['spent_s']; tl = s['timeline']
arm_of = collections.defaultdict(set); gain = collections.Counter()
for sec, k, arm, a, b in tl: gain[k] += a - b; arm_of[k].add(arm)
print('timeline', len(tl), 'gain', sum(gain.values()), 'puzzles hit', len(gain), 'puzzles run', len(sp), 'CPU-h', sum(sp.values()) / 3600)
print('hit arms', collections.Counter(a for sec, k, a, x, y in tl))
def tab(label, f):
    g = collections.defaultdict(lambda: [0, 0.0, 0, 0])
    for k, c in sp.items():
        if k not in D: continue
        x = g[f(k)]; x[0] += 1; x[1] += c / 3600; x[2] += k in gain; x[3] += gain[k]
    print(label)
    for c, x in sorted(g.items(), key=lambda z: str(z[0])): print('   %-22s puzzles %4d CPU-h %7.1f hit puzzles %3d gain %3d  gain/CPU-h %.3f  hit/puzzle %.3f' % (c, x[0], x[1], x[2], x[3], x[3] / x[1], x[2] / x[0]))
tab('class', lambda k: ST[k]['cls']); tab('class,fam', lambda k: (ST[k]['cls'], ST[k]['fam']))
def b(v, cuts): return sum(v >= c for c in cuts)
for c in ('pure', 'rand'):
    print('---', c)
    m = lambda f: (lambda k: (c, f(k)) if ST[k]['cls'] == c else 'other')
    tab('hours since last public improvement: 0 <24, 1 24-72, 2 >72 or never', m(lambda k: b(D[k]['h_imp'], (24, 72))))
    tab('n public improvements so far (cap 3)', m(lambda k: min(D[k]['n_imp'], 3)))
    tab('resid tercile-ish (<-0.5, -0.5..0.5, >0.5)', m(lambda k: b(D[k]['resid'], (-.5, .5))))
    tab('len (<95, 95-110, >110)' if c == 'pure' else 'len (<150,150-200,>200)', m(lambda k: b(D[k]['len'], (95, 110) if c == 'pure' else (150, 200))))
    tab('last_jac (<0.3, 0.3-0.6, >0.6)', m(lambda k: b(D[k]['last_jac'], (.3, .6))))
import collections as _c
def dig(k):
    c = _c.Counter(len(str(x)) for x in P[k].targets); return max(c, key=c.get)
tab('pure by majority target digits (5-6, 7, 8-9, 10+)', lambda k: ('pure', '7' if dig(k) == 7 else '5-6' if dig(k) < 7 else '8-9' if dig(k) < 10 else '10+') if ST[k]['cls'] == 'pure' else 'other')
tab('pure by total public gain since 25 Nov (0, 1-2, 3+)', lambda k: ('pure', b(hist[k][0][2] - D[k]['len'], (1, 3))) if ST[k]['cls'] == 'pure' else 'other')
