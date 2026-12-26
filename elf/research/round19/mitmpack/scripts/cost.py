"""Per-variant cost on this container from the local tests' mw_variants_*.jsonl, a fitted cost model, and the projected
variants per Kaggle kernel for the two 20-puzzle lists (round 19 mitmpack).
Model: cpu_s = a * q5 * (n / 240)^2 + b * q4 + c, q5 = queries at depth 5 (cuts of 6+), q4 = at depth 4 (cuts of 5),
n = variant length. Kaggle: 4 workers x 1 thread, BUDGET worker-seconds each, a Kaggle vCPU with all 4 busy at
1/KF of a core here (round 16 sccap: KF 1.28-1.75, mid 1.45).
usage: python3 -B cost.py [runs dirs...]"""
import glob, json, os, statistics, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, '..')
dirs = sys.argv[1:] or sorted(glob.glob(os.path.join(M, 'runs', 't*')))
rows = []
for d in dirs:
    for f in glob.glob(os.path.join(d, 'kout', 'mw_variants_*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('err') or not r.get('nq'):
                continue
            q5 = sum(n for c, n in r['cuts'].items() if int(c) >= 6)
            q4 = r['cuts'].get('5', 0)
            rows.append((os.path.basename(d), r['pid'], r['tag'], r['vlen'], q5, q4, r['cpu'], r['wall']))
units = []
for d in dirs:
    for f in glob.glob(os.path.join(d, 'kout', 'mw_units_*.jsonl')):
        for l in open(f):
            u = json.loads(l)
            if u.get('walk', {}).get('cpu'):
                units.append(u['walk']['cpu'])
print('variants measured: %d (from %s)' % (len(rows), ', '.join(sorted(set(r[0] for r in rows)))))
by = {}
for r in rows:
    by.setdefault((r[1], r[3] if r[2] == 'rec' else None), []).append(r)
print('%-12s %4s %4s %4s %4s %7s %7s' % ('puzzle', 'n', 'var', 'q5', 'q4', 'cpu', 'cpu/q5'))
for pid in sorted(set(r[1] for r in rows)):
    rr = [r for r in rows if r[1] == pid]
    print('%-12s %4d %4d %4.1f %4.1f %7.1f %7.2f' % (pid, round(statistics.mean(r[3] for r in rr)), len(rr), statistics.mean(r[4] for r in rr),
                                                     statistics.mean(r[5] for r in rr), statistics.mean(r[6] for r in rr),
                                                     statistics.mean(r[6] / max(1, r[4]) for r in rr)))
X = np.array([[r[4] * (r[3] / 240.0) ** 2, r[5], 1.0] for r in rows])
y = np.array([r[6] for r in rows])
coef, *_ = np.linalg.lstsq(X, y, rcond=None)
pred = X @ coef
print('fit: cpu = %.2f * q5 * (n/240)^2 + %.2f * q4 + %.2f   (rms residual %.1f s, mean cpu %.1f s, median %.1f s)' % (
    coef[0], coef[1], coef[2], float(np.sqrt(np.mean((y - pred) ** 2))), float(y.mean()), float(np.median(y))))
walk = statistics.mean(units) if units else 15.0
print('walk CPU per walk: mean %.1f s over %d walks' % (walk, len(units)))
ids = json.load(open(os.path.join(M, 'data', 'ids40.json')))
top = {r['id']: r for r in ids['top']}
BUDGET = 38700.0
for name in ('kernel_a', 'kernel_b'):
    L = ids[name]
    c = [coef[0] * top[k]['n6'] * (top[k]['len'] / 240.0) ** 2 + coef[1] * top[k]['n5'] + coef[2] for k in L]
    per = statistics.mean(c) + walk / 17.0 + 0.5   # walk share per variant + Python per-variant overhead
    planned = len(L) * (1 + 3 * 17)
    for kf in (1.28, 1.45, 1.75):
        nv = 4 * BUDGET / (per * kf)
        print('%s: model CPU per variant here %.1f s (with walk share %.1f); Kaggle factor %.2f -> %.0f variants in 4 x %.0f s; '
              'planned 3 seeds = %d variants in %.1f h' % (name, statistics.mean(c), per, kf, nv, BUDGET, planned,
                                                           planned * per * kf / 4 / 3600))
