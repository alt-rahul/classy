# Final tables: A/B per arm and seed (recovered, improved runs, rollbacks), noise, ratio vs old with a bootstrap over puzzles;
# run-length comparison on the 4 movers (120 s reference = seed-2 runs of pat and sh5, independent of the selection).
import sys, random, math
sys.path.insert(0, '/home/user/classy/elf/research/round12/bigctl/src')
from summ import table
res = table(['ab_old', 'ab_pat', 'ab_sh5', 'ab_cap1'])
ks = sorted({k for a, s, k in res})
def rec(a, s, k): d = res.get((a, s, k)); return None if d is None else d['start'] - d['best']
def poisson_ci(n, z=1.645):   # approximate 90% interval for a count
    lo = 0 if n == 0 else n * (1 - 1 / (9 * n) - z / (3 * math.sqrt(n))) ** 3
    hi = (n + 1) * (1 - 1 / (9 * (n + 1)) + z / (3 * math.sqrt(n + 1))) ** 3
    return lo, hi
print('\narm totals (12 puzzles x 2 seeds x 120 CPU-s):')
for a in ('ab_old', 'ab_pat', 'ab_sh5', 'ab_cap1'):
    t = [sum(rec(a, s, k) or 0 for k in ks) for s in (1, 2)]; n = sum(t)
    lo, hi = poisson_ci(n)
    print('%-8s seed1 %d seed2 %d total %d  90%% Poisson [%.1f, %.1f]  puzzles improved %d/%d runs' % (a, t[0], t[1], n, lo, hi,
          sum(1 for s in (1, 2) for k in ks if (rec(a, s, k) or 0) > 0), sum(1 for s in (1, 2) for k in ks if rec(a, s, k) is not None)))
random.seed(1)
for a in ('ab_pat', 'ab_sh5', 'ab_cap1', 'patfam'):
    arms = ['ab_pat', 'ab_sh5'] if a == 'patfam' else [a]
    per = {k: (sum(rec(x, s, k) or 0 for x in arms for s in (1, 2)) / len(arms), sum(rec('ab_old', s, k) or 0 for s in (1, 2))) for k in ks}
    B = []
    for _ in range(4000):
        smp = [random.choice(ks) for _ in ks]; num = sum(per[k][0] for k in smp); den = sum(per[k][1] for k in smp); B.append((num + 0.5) / (den + 0.5))
    B.sort(); num = sum(v[0] for v in per.values()); den = sum(v[1] for v in per.values())
    print('%-8s vs old: %.1f vs %d, ratio (x+0.5)/(y+0.5) %.1f, bootstrap over puzzles 5%%..95%% [%.1f, %.1f], P(ratio <= 1.3) %.3f' % (a, num, den, (num + .5) / (den + .5), B[200], B[3800], sum(1 for b in B if b <= 1.3) / len(B)))
# exact conditional test: given n = x_new + x_old events and CPU ratio c = cpu_new / cpu_old, under H0 "rate ratio = r"
# an event is old with probability p0 = 1 / (1 + r c); P(X_old <= x_old) under Binomial(n, p0).
def binom_cdf(x, n, p): return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))
print()
for arms, name in ((['ab_pat'], 'pat'), (['ab_sh5'], 'sh5'), (['ab_cap1'], 'cap1'), (['ab_pat', 'ab_sh5'], 'pat+sh5'), (['ab_pat', 'ab_sh5', 'ab_cap1'], 'all patched')):
    xn = sum(rec(a, s, k) or 0 for a in arms for s in (1, 2) for k in ks); xo = sum(rec('ab_old', s, k) or 0 for s in (1, 2) for k in ks)
    cn = sum(res[(a, s, k)]['cpu'] for a in arms for s in (1, 2) for k in ks if (a, s, k) in res); co = sum(res[('ab_old', s, k)]['cpu'] for s in (1, 2) for k in ks if ('ab_old', s, k) in res)
    n = xn + xo; c = cn / co
    print('%-12s %d events in %.0f CPU-s vs old %d in %.0f: P(old <= %d | ratio 1.0) = %.4f, | ratio 1.3) = %.4f' % (name, xn, cn, xo, co, xo, binom_cdf(xo, n, 1 / (1 + c)), binom_cdf(xo, n, 1 / (1 + 1.3 * c))))
