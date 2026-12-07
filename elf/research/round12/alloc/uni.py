# Univariate hazards inside the random-like class, 1-5 Dec (train) vs 5-7 Dec (test): events per puzzle-day by feature tercile / category.
import pickle, sys, time, collections, math, calendar
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, FAM, cls
import feats
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
hist, vers = pickle.load(open(S + 'alloc_hist.pkl', 'rb')); ev = pickle.load(open(S + 'alloc_ev.pkl', 'rb'))
def ts(s): return calendar.timegm(time.strptime(s, '%Y-%m-%d %H'))
T0 = vers[0][1]; ST = feats.static(P, FAM, cls)
W = [('27 Nov 21h-29 Nov', ts('2026-11-27 21'), ts('2026-11-29 00')), ('29 Nov-1 Dec', ts('2026-11-29 00'), ts('2026-12-01 00')), ('1-5 Dec', ts('2026-12-01 00'), ts('2026-12-05 00')), ('5-7 Dec', ts('2026-12-05 00'), vers[-1][1])]
C = sys.argv[1] if len(sys.argv) > 1 else 'rand'
def dig(k):
    c = collections.Counter(len(str(x)) for x in P[k].targets); return max(c, key=c.get)
for name, a, b in W:
    D = feats.at(hist, a, T0); feats.residuals(D, ST)
    ks = [k for k in D if ST[k]['cls'] == C and D[k]['len'] >= 20]
    n = collections.Counter(e['k'] for e in ev if a < e['t'] <= b)
    days = (b - a) / 86400
    print('\n%s (%s): %d puzzles, %d events on %d puzzles, base %.4f /puzzle-day' % (name, C, len(ks), sum(n[k] for k in ks), sum(n[k] > 0 for k in ks), sum(n[k] for k in ks) / len(ks) / days))
    def show(label, f, cat=False):
        if cat:
            g = collections.defaultdict(list)
            for k in ks: g[f(k)].append(k)
            print('  %-10s' % label, '  '.join('%s: n=%d rate %.3f' % (c, len(v), sum(n[k] for k in v) / len(v) / days) for c, v in sorted(g.items(), key=lambda z: -len(z[1]))[:7]))
        else:
            o = sorted(ks, key=f); m = len(o) // 4
            qs = [o[i * m:(i + 1) * m if i < 3 else len(o)] for i in range(4)]
            print('  %-10s' % label, '  '.join('q%d[%.3g..%.3g] %.3f' % (i + 1, f(q[0]), f(q[-1]), sum(n[k] for k in q) / len(q) / days) for i, q in enumerate(qs)))
    show('fam', lambda k: ST[k]['fam'], 1); show('src', lambda k: D[k]['src'], 1); show('digits', dig, 1); show('ntar', lambda k: ST[k]['ntar'], 1)
    show('n_imp', lambda k: min(D[k]['n_imp'], 4), 1); show('vbits', lambda k: round(ST[k]['vbits']), 1)
    show('len', lambda k: D[k]['len']); show('bits', lambda k: ST[k]['bits']); show('ipt', lambda k: D[k]['len'] / ST[k]['ntar']); show('resid', lambda k: D[k]['resid'])
    show('h_imp', lambda k: D[k]['h_imp']); show('last_jac', lambda k: D[k]['last_jac']); show('last_drop', lambda k: D[k]['last_drop']); show('gain_all', lambda k: hist[k][0][2] - D[k]['len'])
    show('relgain', lambda k: (hist[k][0][2] - D[k]['len']) / hist[k][0][2])
