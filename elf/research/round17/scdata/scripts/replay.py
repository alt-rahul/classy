"""python3 -I scripts/replay.py : replay cheaper recipes on the recorded cut values (a) and end values (b).
A seed's A cost = cpuA / seeds of the pass, a resumed seed's B cost = cpuB / kept. Reheat CPU is dropped in every replay.
Policies: nA = seeds run to the cut (expectation over all subsets of the recorded seeds, or 400 random ones),
keep = seeds resumed (best at the cut, only if recorded as resumed; otherwise its cut value stands - conservative),
res = resume only seeds with cut value <= record + res (None = no rule)."""
import json, os, itertools, random, math, sys
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes_x.json')))
random.seed(1)
def subsets(n, m):
    if m >= n: return [tuple(range(n))]
    if math.comb(n, m) <= 2000: return list(itertools.combinations(range(n), m))
    return [tuple(random.sample(range(n), m)) for _ in range(400)]
def replay(r, nA, keep, res):
    S = r['seeds']; n = len(S); rec = r['rec']
    cA = r['cpuA'] / n; nk = sum(1 for s in S if s[3] is not None); cB = r['cpuB'] / nk if nk else 0.6 / 0.4 * cA
    g = c = 0.0; subs = subsets(n, nA)
    for sub in subs:
        ss = sorted((S[i] for i in sub), key=lambda s: s[1])
        c += cA * len(ss); best = ss[0][1]
        for s in ss[:keep]:
            if res is not None and s[1] - rec > res: continue
            c += cB
            if s[3] is not None: best = min(best, s[3])
        g += max(0, rec - best)
    return g / len(subs), c / len(subs)
POL = [('actual recipe as run', None), ('8 seeds, no resume', (8, 0, None)), ('8, keep 1', (8, 1, None)), ('8, keep 2, resume only cut <= rec', (8, 2, 0)), ('8, keep 1, resume only cut <= rec', (8, 1, 0)),
       ('8, keep 2, resume only cut < rec', (8, 2, -1)), ('8, keep 1, resume only cut <= rec+1', (8, 1, 1)),
       ('6 seeds, keep 1, cut <= rec', (6, 1, 0)), ('4 seeds, keep 2 (no rule)', (4, 2, None)), ('4 seeds, keep 1, cut <= rec', (4, 1, 0)), ('4 seeds, no resume', (4, 0, None)),
       ('2 seeds, keep 1, cut <= rec', (2, 1, 0)), ('2 seeds, no resume', (2, 0, None)), ('1 seed, no resume', (1, 0, None)), ('all recorded seeds, no resume', (99, 0, None)), ('all recorded, keep 1, cut <= rec', (99, 1, 0))]
def run(name, sel):
    rows = [r for r in R if sel(r)]
    if not rows: return
    G = sum(r['gain'] for r in rows); C = sum(r['cpu'] for r in rows); M = sum(r['merged'] for r in rows)
    print('\n### %s: %d passes, kernel gain %d, merged %d, %.1f CPU-h (A %.1f, B %.1f, reheat %.1f)\n' % (name, len(rows), G, M, C, sum(r['cpuA'] for r in rows), sum(r['cpuB'] for r in rows), C - sum(r['cpuA'] + r['cpuB'] for r in rows)))
    print('| recipe | kernel gain | CPU-h | gain per CPU-h | vs actual | gain kept | CPU used |'); print('|---|---:|---:|---:|---:|---:|---:|')
    base = G / C if C else 0
    for nm, p in POL:
        if p is None: g, c = G, C
        else:
            g = c = 0
            for r in rows:
                a, b = replay(r, *p); g += a; c += b
        print('| %s | %.1f | %.1f | %.3f | x%.2f | %.2f | %.2f |' % (nm, g, c, g / c if c else 0, (g / c) / base if base and c else 0, g / G if G else 0, c / C))
run('all passes', lambda r: 1)
run('not gated, 8 seeds recorded', lambda r: len(r['seeds']) == 8)
run('T 3600, ipt 3.9-5', lambda r: r['T'] == 3600 and 3.9 <= r['ipt'] < 5)
run('T 3600, ipt 3.9-5, launched 21 Dec or later', lambda r: r['T'] == 3600 and 3.9 <= r['ipt'] < 5 and r['t0'] >= 1797811200)
run('P layout (2nd = record, public record), ipt < 5, T 3600', lambda r: r['layout'] == '2nd=record' and not r['own'] and r['ipt'] < 5 and r['T'] == 3600)
run('2nd = record, any, T 3600', lambda r: r['layout'] == '2nd=record' and r['T'] == 3600)
run('ipt < 3.9 (all T)', lambda r: r['ipt'] < 3.9)
run('ipt 5+', lambda r: r['ipt'] >= 5)
run('launched 21 Dec or later, all', lambda r: r['t0'] >= 1797811200)
# phase decomposition
print('\n### where the kernel gain was made\n')
gc = sum(max(0, r['rec'] - min(s[1] for s in r['seeds'])) for r in R); G = sum(r['gain'] for r in R)
cA = sum(r['cpuA'] for r in R); cB = sum(r['cpuB'] for r in R)
print('at the cut: %d of %d in %.1f CPU-h (%.3f per CPU-h); resume phase: %d in %.1f CPU-h (%.3f)' % (gc, G, cA, gc / cA, G - gc, cB, (G - gc) / cB))
# B phase by cut value of the resumed seed
import collections
d = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for r in R:
    nk = sum(1 for s in r['seeds'] if s[3] is not None)
    m = min(s[1] for s in r['seeds'])
    for s in r['seeds']:
        if s[3] is None: continue
        key = max(-2, min(4, s[1] - r['rec'])); e = d[key]; e[0] += 1; e[1] += s[1] - s[3]; e[2] += (s[3] < min(m, r['rec'])); e[3] += r['cpuB'] / nk
print('\n| resumed seed: cut value minus record | resumed seeds | mean drop in the resume | ended below both the record and the best cut value | CPU-h |'); print('|---|---:|---:|---:|---:|')
for k in sorted(d): print('| %s%+d | %d | %.2f | %d | %.1f |' % ('<=' if k == -2 else '>=' if k == 4 else '', k, d[k][0], d[k][1] / d[k][0], d[k][2], d[k][3]))
