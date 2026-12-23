"""python3 -I scripts/boot.py : 90% bootstrap intervals (over passes) for the replayed recipes."""
import json, os, random, itertools, math
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes_x.json')))
random.seed(5)
def rp(r, keep, res, starts=None):
    S = [s for s in r['seeds'] if starts is None or s[2] in starts]; n = len(r['seeds']); rec = r['rec']
    cA = r['cpuA'] / n; nk = sum(1 for s in r['seeds'] if s[3] is not None); cB = r['cpuB'] / nk if nk else 1.5 * cA
    ss = sorted(S, key=lambda s: s[1]); c = cA * len(ss); best = ss[0][1]
    for s in ss[:keep]:
        if res is not None and s[1] - rec > res: continue
        c += cB
        if s[3] is not None: best = min(best, s[3])
    return max(0, rec - best), c
def ci(rows, f, n=3000):
    v = sorted(f([random.choice(rows) for _ in rows]) for _ in range(n)); return f(rows), v[int(.05 * n)], v[int(.95 * n)]
def ratio(pol):
    def f(s):
        g = c = G = C = 0
        for r in s:
            a, b = rp(r, *pol); g += a; c += b; G += r['gain']; C += r['cpu']
        return (g / c) / (G / C) if G and c else 0
    return f
sets = [('all passes', lambda r: 1), ('T 3,600 s, ipt 3.9-5', lambda r: r['T'] == 3600 and 3.9 <= r['ipt'] < 5),
        ('second start = record, T 3,600 s, ipt 3.9+', lambda r: r['layout'] == '2nd=record' and r['T'] == 3600 and r['ipt'] >= 3.9),
        ('P in-cell (public record, ipt 3.9-5)', lambda r: r['layout'] == '2nd=record' and not r['own'] and r['T'] == 3600 and 3.9 <= r['ipt'] < 5)]
print('| passes | recipe (all recorded seeds to the cut) | yield vs as run | 90% interval |'); print('|---|---|---:|---|')
for nm, sel in sets:
    rows = [r for r in R if sel(r)]
    for pn, pol in (('no resume', (0, None)), ('keep 1, resume only if cut <= record', (1, 0)), ('keep 2, resume only if cut <= record', (2, 0)), ('keep 2, resume only if cut <= record + 1', (2, 1))):
        m, lo, hi = ci(rows, ratio(pol)); print('| %s (%d) | %s | x%.2f | x%.2f-%.2f |' % (nm, len(rows), pn, m, lo, hi))
# record seeds only vs both starts, equal seed count, 16-seed passes: 8 record vs 4+4 (expectation over subsets)
def e_sub(v0, v1, k0, k1, rec, n=300):
    t = 0
    for _ in range(n): t += max(0, rec - min(random.sample(v0, k0) + random.sample(v1, k1)))
    return t / n
print('\ncut gain per pass, record seeds only vs half and half, same number of seeds (90% interval of the ratio over passes)')
for nm, sel, k in (('16-seed two-start-record passes, ipt 3.9+: 8 record vs 4 + 4', lambda r: r['layout'] == '2nd=record' and r['T'] == 3600 and r['ipt'] >= 3.9 and r['nseeds'] == 16, 8),
                   ('all two-start-record passes, ipt 3.9+: 4 record vs 2 + 2', lambda r: r['layout'] == '2nd=record' and r['T'] == 3600 and r['ipt'] >= 3.9, 4),
                   ('P in-cell: 4 record vs 2 + 2', lambda r: r['layout'] == '2nd=record' and not r['own'] and r['T'] == 3600 and 3.9 <= r['ipt'] < 5, 4)):
    rows = []
    for r in R:
        if not sel(r): continue
        v0 = [s[1] for s in r['seeds'] if s[2] == 0]; v1 = [s[1] for s in r['seeds'] if s[2] == 1]
        if len(v0) >= k and len(v1) >= k: rows.append((e_sub(v0, v1, 0, k, r['rec']), e_sub(v0, v1, k // 2, k // 2, r['rec'])))
    f = lambda s: sum(a for a, _ in s) / max(1e-9, sum(b for _, b in s))
    m, lo, hi = ci(rows, f); print('  %s: %d passes, %.3f vs %.3f per pass, ratio x%.2f (x%.2f-%.2f)' % (nm, len(rows), sum(a for a, _ in rows) / len(rows), sum(b for _, b in rows) / len(rows), m, lo, hi))
