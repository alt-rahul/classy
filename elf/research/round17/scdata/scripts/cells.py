"""python3 -I scripts/cells.py : scan of cells (family x ipt x record age x who made the record x layout x pass number) for merged yield,
with a bootstrap interval over passes, and bootstrap intervals for the two recipe replays."""
import json, os, random, collections, itertools
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes_x.json')))
random.seed(3)
def ipb(i): return '<3.9' if i < 3.9 else '3.9-4.35' if i < 4.35 else '4.35-5' if i < 5 else '5+'
def ageb(a): return '<24h' if a < 24 else '24-72h' if a < 72 else '72-168h' if a < 168 else '168h+'
def boot(rows, f, n=2000):
    v = []
    for _ in range(n):
        s = [random.choice(rows) for _ in rows]; v.append(f(s))
    v.sort(); return v[int(0.05 * n)], v[int(0.95 * n)]
y = lambda s: sum(r['merged'] for r in s) / max(1e-9, sum(r['cpu'] for r in s))
dims = {'fam': lambda r: r['fam'], 'ipt': lambda r: ipb(r['ipt']), 'age': lambda r: ageb(r['rec_age_h']), 'rec by': lambda r: 'own' if r['own'] else 'public',
        'layout': lambda r: r['layout'], 'pass': lambda r: 'first' if r['npass'] == 0 else 'repeat', 'T': lambda r: str(r['T'])}
out = []
for n in (1, 2, 3):
    for ds in itertools.combinations(dims, n):
        g = collections.defaultdict(list)
        for r in R: g[tuple(dims[d](r) for d in ds)].append(r)
        for k, rows in g.items():
            c = sum(r['cpu'] for r in rows)
            if c >= 40 and y(rows) >= 0.07: out.append((y(rows), ', '.join('%s=%s' % (d, v) for d, v in zip(ds, k)), rows))
out.sort(key=lambda x: -x[0]); seen = set()
print('### cells with 40+ CPU-h and merged yield 0.07+ per CPU-h (1 to 3 dimensions; 90% bootstrap interval over passes)\n')
print('| cell | passes | hits | merged | CPU-h | merged per CPU-h | 90% interval |'); print('|---|---:|---:|---:|---:|---:|---|')
for yy, nm, rows in out[:45]:
    key = tuple(sorted(id(r) for r in rows))
    if key in seen: continue
    seen.add(key); lo, hi = boot(rows, y, 600)
    print('| %s | %d | %d | %d | %.1f | %.3f | %.3f-%.3f |' % (nm, len(rows), sum(r['merged'] > 0 for r in rows), sum(r['merged'] for r in rows), sum(r['cpu'] for r in rows), yy, lo, hi))
