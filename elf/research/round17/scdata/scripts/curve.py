"""python3 -I scripts/curve.py : gain at the cut as a function of the number of seeds per start (expectation over subsets),
two-start passes with the record as second start. Also the equal-CPU comparison k record seeds vs k/2 + k/2."""
import json, os, itertools, math, random, collections
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes_x.json')))
random.seed(2)
def eg(vals, k, rec):   # E[max(0, rec - min of k of vals)], P(hit)
    if k > len(vals): return None
    subs = list(itertools.combinations(vals, k)) if math.comb(len(vals), k) <= 3000 else [random.sample(vals, k) for _ in range(1000)]
    return sum(max(0, rec - min(s)) for s in subs) / len(subs), sum(min(s) < rec for s in subs) / len(subs)
def eg2(v0, v1, k0, k1, rec):
    tot = h = 0; n = 600
    for _ in range(n):
        m = min(random.sample(v0, k0) + random.sample(v1, k1)); tot += max(0, rec - m); h += m < rec
    return tot / n, h / n
def grp(name, sel, kmax):
    rr = [r for r in R if sel(r)]
    v = [([s[1] for s in r['seeds'] if s[2] == 0], [s[1] for s in r['seeds'] if s[2] == 1], r['rec'], r['cpuA'] / len(r['seeds'])) for r in rr]
    v = [x for x in v if len(x[0]) >= kmax and len(x[1]) >= kmax]
    if not v: return
    cs = sum(x[3] for x in v) / len(v)
    print('\n### %s: %d passes with %d+ seeds per start; one seed to the cut costs %.2f CPU-h\n' % (name, len(v), kmax, cs))
    print('| seeds to the cut | cut gain per pass | passes with a hit | cut gain per CPU-h |'); print('|---|---:|---:|---:|')
    k = 1
    while k <= kmax:
        for nm, i in (('older start', 0), ('record start', 1)):
            e = [eg(x[i], k, x[2]) for x in v]; g = sum(a for a, _ in e) / len(v); h = sum(b for _, b in e) / len(v)
            print('| %d from the %s | %.3f | %.1f%% | %.3f |' % (k, nm, g, 100 * h, g / (k * cs)))
        if k >= 2:
            e = [eg2(x[0], x[1], k // 2, k // 2, x[2]) for x in v]; g = sum(a for a, _ in e) / len(v); h = sum(b for _, b in e) / len(v)
            print('| %d + %d (as run now) | %.3f | %.1f%% | %.3f |' % (k // 2, k // 2, g, 100 * h, g / (k * cs)))
        k *= 2
    e = [eg2(x[0], x[1], kmax, kmax, x[2]) for x in v]; g = sum(a for a, _ in e) / len(v); h = sum(b for _, b in e) / len(v)
    print('| %d + %d | %.3f | %.1f%% | %.3f |' % (kmax, kmax, g, 100 * h, g / (2 * kmax * cs)))
    # discordance
    a = sum(min(x[1]) < x[2] and not min(x[0]) < x[2] for x in v); b = sum(min(x[0]) < x[2] and not min(x[1]) < x[2] for x in v); c = sum(min(x[0]) < x[2] and min(x[1]) < x[2] for x in v)
    print('\npasses where only the record start had a seed below the record: %d, only the older start: %d, both: %d' % (a, b, c))
two = lambda r: r['layout'] == '2nd=record' and r['T'] == 3600
grp('P (public record), ipt 3.9-5, 8 seeds per start (the 16-seed passes)', lambda r: two(r) and not r['own'] and 3.9 <= r['ipt'] < 5, 8)
grp('P (public record), ipt 3.9-5, all passes', lambda r: two(r) and not r['own'] and 3.9 <= r['ipt'] < 5, 4)
grp('P, ipt 3.9-5, record under 24 h old', lambda r: two(r) and not r['own'] and 3.9 <= r['ipt'] < 5 and r['rec_age_h'] < 24, 4)
grp('P, ipt 3.9-5, record 24 h or older', lambda r: two(r) and not r['own'] and 3.9 <= r['ipt'] < 5 and r['rec_age_h'] >= 24, 4)
grp('P, ipt 5+', lambda r: two(r) and not r['own'] and r['ipt'] >= 5, 4)
grp('own record (repeat after our gain), ipt 3.9-5', lambda r: two(r) and r['own'] and 3.9 <= r['ipt'] < 5, 4)
grp('all two-start-record passes, ipt 3.9-5', lambda r: two(r) and 3.9 <= r['ipt'] < 5, 4)
grp('all two-start-record passes, ipt 3.9+', lambda r: two(r) and 3.9 <= r['ipt'], 4)
