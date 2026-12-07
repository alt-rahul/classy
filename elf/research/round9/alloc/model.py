# Monte Carlo projection of our lead over the public frontier at the deadline, under the current and the proposed
# allocation. Every parameter is labelled M (measured here), X (measured by another team) or A (assumed).
import random, math, json, csv, sys
from lib import W
rng = random.Random(7)
DAYS = 52                      # 7 Dec -> 28 Jan
def tri(a, m, b): return rng.triangular(a, b, m)
def logn(med, s): return med * math.exp(rng.gauss(0, s))

def draw():
    p = {}
    # compute per week (CPU-h). M: 400 CPU-h per 2 h TPU session, 10 sessions = the weekly quota. A: sessions actually run.
    p['tpu_sessions'] = tri(2, 5, 9)
    p['cpu_runs'] = tri(5, 12, 24)            # 11 h x 4 core kernel runs per week over both slots (max ~30; casmi contention)
    p['local'] = 300
    # gross yield on the converged frontier, instructions per CPU-h.  M: 23 hits x 2.17 in 176 CPU-h (pure), 4 x 1.25 in 198 (rand)
    p['y_pure'] = rng.gammavariate(23.5, 1 / 176.0) * 2.17
    p['y_rand'] = rng.gammavariate(4.5, 1 / 198.0) * 1.25
    p['age'] = logn(0.5, 0.5)                 # A: today's frontier vs the 28 Nov one (public shared-pure pace fell 77 -> 3.5 per day)
    p['alpha'] = min(1.0, max(0.4, rng.gauss(0.76, 0.12)))   # X: Su-YongAn power-law decay of yield in cumulative CPU
    p['cap_pure'] = rng.uniform(120, 400)     # A: pure slack reachable (red team 100-300; a -1,263 team held 89 on pure classes)
    p['q_pure'] = rng.uniform(0.10, 0.30)     # M/X: gross gain per first pass on a new public version (ours 4 hits x 2.25 in 42 runs)
    p['q_rand'] = rng.uniform(0.01, 0.06)     # M: no hit of ours on a fresh random-like program; 0 of 52 first runs on converged ones
    # public
    p['ev_day'] = logn(20, 0.5)               # M: 15 (event log 1-4 Dec) to 37 (notebook titles 3-7 Dec) instructions per day now
    p['t0'] = rng.uniform(10, 30)             # A: grind decays as t0 / (t0 + t)
    p['sel'] = rng.uniform(2, 4)              # M: public drop on the puzzles we worked was 2.7-5x the class average
    p['dump_rate'] = rng.uniform(0.08, 0.30)  # A: releases of a private bank per week (one in the last 2.5 weeks: 30 Nov)
    nd = 0; t = 0.0; p['dumps'] = []
    while True:
        t += rng.expovariate(p['dump_rate'] / 7.0)
        if t > DAYS: break
        p['dumps'].append((t, rng.uniform(300, 1500)))
    return p

def grind_int(p, a, b):                       # integral of the decay factor from day a to day b
    return p['t0'] * math.log((p['t0'] + b) / (p['t0'] + a))

def retention(p, cls, day, fresh=False):
    """share of a gain made on `day` that is still below the public at the deadline"""
    # M: public events per puzzle per day now: pure 0.0096, rand 0.025 (1-4 Dec), scaled to ev_day; x selection; x 2 on hot puzzles
    base = (0.0096 if cls == 'pure' else 0.025) * p['ev_day'] / 15.0 * p['sel'] * 0.7
    if fresh: base *= 2
    r = math.exp(-base * grind_int(p, day, DAYS))
    for t, size in p['dumps']:
        if t > day:
            hit = min(1.0, (0.12 if cls == 'pure' else 0.70) * (size / 1300.0) * (2 if cls == 'pure' else 1.2))   # M: 30 Nov release
            r *= 1 - hit * (0.65 if cls == 'pure' else 0.95)
    return r

def run(p, policy, engine_mult=1.0):
    C = {'pure': 176.0, 'rand': 198.0}; C0 = dict(C); got = {'pure': 0.0, 'rand': 0.0}
    lead = 0.0; gross = 0.0; bycls = {'pure': 0.0, 'rand': 0.0}
    for wk in range(8):
        d0 = wk * 7; d1 = min(DAYS, d0 + 7); frac = (d1 - d0) / 7.0
        if frac <= 0: break
        mid = (d0 + d1) / 2
        tpu = 400 * p['tpu_sessions'] * frac; cpu = 44 * p['cpu_runs'] * frac + p['local'] * frac
        if wk == 0 and policy['b1']: tpu = max(0, tpu - policy['b1'])
        sh = policy['late'] if DAYS - mid <= policy.get('late_days', 0) else policy
        alloc = {c: tpu * sh['tpu'][c] + cpu * sh['cpu'][c] for c in ('pure', 'rand')}
        # first passes on new public versions (cheap: 0.4 CPU-h each); the policy decides which classes get them
        ev = p['ev_day'] * p['t0'] / (p['t0'] + mid) / 1.3 * 7 * frac
        nf = {'pure': 0.25 * ev, 'rand': 0.75 * ev}
        for t, size in p['dumps']:
            if d0 <= t < d1: nf['pure'] += 50 * size / 1300; nf['rand'] += 300 * size / 1300
        for c in ('pure', 'rand'):
            if not sh['fresh'][c]: continue
            g = nf[c] * p['q_' + c] * engine_mult; alloc[c] = max(0, alloc[c] - 0.4 * nf[c])
            gross += g; bycls[c] += g; lead += g * retention(p, c, mid, fresh=True)
        for c in ('pure', 'rand'):
            y0 = p['y_' + c] * p['age'] * engine_mult; a = p['alpha']
            g = y0 * C0[c] ** a * ((C[c] + alloc[c]) ** (1 - a) - C[c] ** (1 - a)) / (1 - a) if a < 1 else y0 * C0[c] * math.log((C[c] + alloc[c]) / C[c])
            if c == 'pure': g = min(g, max(0.0, p['cap_pure'] - got['pure']))
            C[c] += alloc[c]; got[c] += g
            gross += g; bycls[c] += g; lead += g * retention(p, c, mid)
    return lead, gross, bycls

CUR = dict(tpu={'pure': 0.53, 'rand': 0.35}, cpu={'pure': 0.78, 'rand': 0.11}, fresh={'pure': True, 'rand': True}, b1=180)   # simq.py
NEW = dict(tpu={'pure': 0.95, 'rand': 0.05}, cpu={'pure': 0.95, 'rand': 0.05}, fresh={'pure': True, 'rand': False}, b1=60,
           late_days=10, late=dict(tpu={'pure': 0.90, 'rand': 0.10}, cpu={'pure': 0.90, 'rand': 0.10}, fresh={'pure': True, 'rand': True}))
RANDLATE = dict(NEW, late_days=14, late=dict(tpu={'pure': 0.3, 'rand': 0.7}, cpu={'pure': 0.3, 'rand': 0.7}, fresh={'pure': True, 'rand': True}))
RANDNOW = dict(tpu={'pure': 0.3, 'rand': 0.7}, cpu={'pure': 0.3, 'rand': 0.7}, fresh={'pure': True, 'rand': True}, b1=60)
def q(xs, f): xs = sorted(xs); return xs[min(len(xs) - 1, int(f * len(xs)))]
N = 4000
ps = [draw() for _ in range(N)]
res = {}
print('%-46s %21s %21s %10s' % ('policy', 'lead at deadline', 'gross gain', 'pure share'))
print('%-46s %21s %21s' % ('', 'p10 / p50 / p90', 'p10 / p50 / p90'))
for name, pol, em in (('(a) current config', CUR, 1.0), ('(b) proposed (pure 95%, rand late probe)', NEW, 1.0),
                      ('(c) proposed, but random-like 70% in last 14 d', RANDLATE, 1.0), ('(d) random-like 70% from now', RANDNOW, 1.0),
                      ('(b+) proposed, new engine first passes x1.8', NEW, 1.8)):
    out = [run(p, pol, em) for p in ps]
    L = [o[0] for o in out]; G = [o[1] for o in out]
    res[name] = L
    print('%-46s %6.0f /%5.0f /%5.0f %8.0f /%5.0f /%5.0f %9.0f%%' % (name, q(L, .1), q(L, .5), q(L, .9), q(G, .1), q(G, .5), q(G, .9),
          100 * sum(o[2]['pure'] for o in out) / max(1e-9, sum(o[1] for o in out))))
# public frontier and leaderboard lines at the deadline.
# M: gap of #10 to the public frontier 1,067 (30 Nov, after the release) -> 1,438 (7 Dec) = +53 per day; gold gap 727 -> 1,081.
# M: the 30 Nov release (1,317) took 34% of the #10 gap and 43% of the gold gap; #10 itself fell 750 that day.
# A: gap growth decays as t1 / (t1 + t); a release closes 20-45% of the gap at its date.
pub = []; r10 = []; gold = []; need10 = []; needg = []
for p in ps:
    t1 = rng.uniform(8, 30); r = rng.uniform(35, 65)
    g10 = 1438.0; gg = 1081.0; pubv = 125076.0; last = 0.0
    evs = sorted(p['dumps']) + [(DAYS, None)]
    for t, size in evs:
        grow = t1 * math.log((t1 + t) / (t1 + last))
        g10 += r * grow; gg += r * 0.85 * grow; pubv -= p['ev_day'] * grind_int(p, last, t); last = t
        if size is not None:
            f = min(0.6, 0.33 * size / 900.0)      # size 300-1500 -> 11-55% of the gold gap
            pubv -= f * gg; g10 -= 0.8 * f * gg; gg -= f * gg
    pub.append(pubv); need10.append(g10); needg.append(gg); r10.append(pubv - g10); gold.append(pubv - gg)
print('\npublic frontier on 28 Jan: p10 %.0f  p50 %.0f  p90 %.0f   (releases per run: mean %.2f, P(none) %.2f)' % (
    q(pub, .1), q(pub, .5), q(pub, .9), sum(len(p['dumps']) for p in ps) / N, sum(not p['dumps'] for p in ps) / N))
print('#10 on 28 Jan:            p10 %.0f  p50 %.0f  p90 %.0f' % (q(r10, .1), q(r10, .5), q(r10, .9)))
print('gold line on 28 Jan:      p10 %.0f  p50 %.0f  p90 %.0f' % (q(gold, .1), q(gold, .5), q(gold, .9)))
print('lead needed for #10: p10 %.0f p50 %.0f p90 %.0f; for gold: p10 %.0f p50 %.0f p90 %.0f' % (q(need10, .1), q(need10, .5), q(need10, .9), q(needg, .1), q(needg, .5), q(needg, .9)))
for name, L in res.items():
    sc = [a - l for a, l in zip(pub, L)]
    # A: silver needs a lead of 10-80 at the end (today 7; -54..31 over the last 14 days), bronze about 0 (-10..20)
    sil = sum(l > rng.uniform(10, 80) for l in L) / N; top10 = sum(l > n for l, n in zip(L, need10)) / N; gd = sum(l > n for l, n in zip(L, needg)) / N
    print('%-46s final score p10 %.0f p50 %.0f p90 %.0f | P(lead > silver margin) %.2f  P(gold) %.3f  P(top 10) %.3f  max lead/need10 %.2f' % (
        name, q(sc, .1), q(sc, .5), q(sc, .9), sil, gd, top10, max(l / n for l, n in zip(L, need10))))
# sensitivity: rank correlation of the lead under (b) with each sampled parameter
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
    for j, i in enumerate(o): r[i] = j
    return r
def corr(a, b):
    ma = sum(a) / len(a); mb = sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
Lb = res['(b) proposed (pure 95%, rand late probe)']; rl = rank(Lb)
print('\nwhat drives the lead under (b) (rank correlation):')
for k in ('y_pure', 'age', 'alpha', 'cap_pure', 'q_pure', 'tpu_sessions', 'cpu_runs', 'ev_day', 'sel', 't0', 'dump_rate', 'y_rand'):
    print('  %-13s %+.2f' % (k, corr(rank([p[k] for p in ps]), rl)))
print('  %-13s %+.2f' % ('n releases', corr(rank([len(p['dumps']) for p in ps]), rl)))
for lab, sel in (('no release', lambda p: not p['dumps']), ('>= 1 release', lambda p: p['dumps'])):
    for name in ('(a) current config', '(b) proposed (pure 95%, rand late probe)'):
        L = [l for l, p in zip(res[name], ps) if sel(p)]
        print('  %-13s %-42s lead p10 %.0f p50 %.0f p90 %.0f' % (lab, name, q(L, .1), q(L, .5), q(L, .9)))
# where our best submission stands today
import zipfile, io
Z = zipfile.ZipFile(W + '/../scout9/ds/lbhist/d.zip'); n = sorted(x for x in Z.namelist() if x.startswith('snapshots/'))[-1]
sc = sorted(float(r['Score']) for r in csv.DictReader(io.TextIOWrapper(Z.open(n), 'utf-8-sig')))
print('\nour best submission 133,862 would be rank %d of %d on 7 Dec; the store (125,076) rank %d' % (1 + sum(x < 133862 for x in sc), len(sc), 1 + sum(x < 125076 for x in sc)))
