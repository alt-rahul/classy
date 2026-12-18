"""Value of a second pass on round-1 puzzles from the same start: seed lottery model. python3 -I rerun.py
Cut values of the 8 seeds of a puzzle ~ Normal(mu, sd) rounded (sd floored at 0.5 unless all 8 are equal -> point mass);
the resumed seeds drop by the empirical cut->end distribution. Checked by a 4 / 4 split of the observed seeds."""
import json, os, random, statistics as S, math, collections
H = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(H, '../data/round1_rows.json')))
random.seed(7)
DROPS = [d for r in R for d in r['drops']]
def fit(a):
    mu = S.mean(a); sd = S.stdev(a) if len(a) > 1 else 0
    return mu, (0.0 if max(a) == min(a) else max(sd, 0.5))
def draw(mu, sd, n): return [round(random.gauss(mu, sd)) if sd else round(mu) for _ in range(n)]
def eg(mu, sd, rec, n=8, keep=2, it=4000):
    """Expected gain and hit probability of n new seeds against rec, best `keep` resumed."""
    g = h = 0
    for _ in range(it):
        a = sorted(draw(mu, sd, n)); fin = min([a[0]] + [x - random.choice(DROPS) for x in a[:keep]]) if sd else a[0]
        if fin < rec: g += rec - fin; h += 1
    return g / it, h / it
# check 1: 4/4 split: fit on 4, predict P(min of other 4 <= rec - 1) at the cut (no drop)
pred = act = 0; n = 0; bins = collections.defaultdict(lambda: [0, 0.0, 0])
for r in R:
    for _ in range(200):
        a = r['a'][:]; random.shuffle(a); f, o = a[:4], a[4:]
        mu, sd = fit(f)
        if sd == 0: p = 1.0 if mu <= r['rec'] - 1 else 0.0
        else:
            z = (r['rec'] - 0.5 - mu) / sd; p1 = 0.5 * (1 + math.erf(z / math.sqrt(2))); p = 1 - (1 - p1) ** 4
        y = min(o) <= r['rec'] - 1
        pred += p; act += y; n += 1
        b = bins[min(int(p * 5), 4)]; b[0] += 1; b[1] += p; b[2] += y
print('split check (fit on 4 seeds, predict whether the other 4 hold a value below the record at the cut): predicted %.3f, actual %.3f' % (pred / n, act / n))
for b in sorted(bins): v = bins[b]; print('   predicted bin %d: n %5d  mean predicted %.3f  actual %.3f' % (b, v[0], v[1] / v[0], v[2] / v[0]))
# check 2: in-sample total
tot = sum(eg(*fit(r['a']), r['rec'])[0] for r in R)
print('model expected gain of round 1 itself (in sample): %.1f (actual 17)' % tot)
# rerun value against the record after round 1
rows = []
for r in R:
    mu, sd = fit(r['a']); newrec = r['rec'] - r['gain']
    g, h = eg(mu, sd, newrec); g4, h4 = eg(mu, sd, newrec, n=4, keep=1)
    rows.append((g, h, g4, h4, r, mu, sd, newrec))
rows.sort(key=lambda x: -x[0])
print('rerun, same start, 8 new seeds (4.4 CPU-h): expected gain per puzzle against the record after round 1')
cum = 0
for i, (g, h, g4, h4, r, mu, sd, nr) in enumerate(rows):
    cum += g
    print('  %2d %s ipt %.2f rec %d->%d cut mean %+.1f sd %.1f | E gain %.2f  P(hit) %.2f  per CPU-h %.3f | 4 seeds keep 1 (2.2 h): %.2f  %.3f/h | cum per CPU-h %.3f' % (
        i + 1, r['k'], r['ipt'], r['rec'], nr, mu - nr, sd, g, h, g / 4.4, g4, g4 / 2.2, cum / (4.4 * (i + 1))))
json.dump([{'k': r['k'], 'E_gain8': round(g, 3), 'p_hit8': round(h, 3), 'newrec': nr, 'cut_mean_minus_newrec': round(mu - nr, 2), 'cut_sd': round(sd, 2), 'r1_src': r['src']} for g, h, g4, h4, r, mu, sd, nr in rows],
          open(os.path.join(H, '../data/rerun_value.json'), 'w'), indent=0)
