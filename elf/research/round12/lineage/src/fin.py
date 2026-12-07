# Final analysis of the head-to-head: rates with exact Poisson 95% intervals, per-puzzle table, L runs by lineage excess
# (self-improvements = BEST lines below the lineage's own length), and arm L's CPU with a lean generator (generation charged
# only up to the time the last selected lineage was emitted). usage: python3 -I fin.py DIR
import collections, glob, json, math, re, sys
D = '/home/user/classy/elf/research/round12/lineage'; O = sys.argv[1] if len(sys.argv) > 1 else D + '/h2h'
n0 = {k: len(v) for k, v in json.load(open(D + '/front.json')).items()}
def pois_ci(k, a=0.05):   # exact (Garwood) interval for a Poisson count
    def gammainc_q(s, x):   # regularized upper incomplete gamma for integer s: P(Poisson(x) < s)
        return sum(math.exp(-x) * x ** i / math.factorial(i) for i in range(s))
    def solve(f, lo, hi):
        for _ in range(200):
            m = (lo + hi) / 2
            if f(m): hi = m
            else: lo = m
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(lambda m: 1 - gammainc_q(k, m) >= a / 2, 0, 100)
    hi = solve(lambda m: gammainc_q(k + 1, m) <= a / 2, 0, 100)
    return lo, hi
cpu = collections.defaultdict(float); stepcpu = {}
for l in open(O + '/cpu.tsv'):
    name, t, _ = l.rstrip('\n').split('\t'); c = sum(map(float, t.split())); stepcpu[name] = c; cpu[name[0]] += c
rounds = collections.Counter(n.rsplit('_', 1)[1] for n in stepcpu if n[0] in 'FL')
def runs(pat):
    out = []
    for fn in sorted(glob.glob(O + pat)):
        t = open(fn).read(); m = re.search(r' (scored_\d+) (\d+) -> (\d+)', t)
        if not m: continue
        pid, s0, b = m.group(1), int(m.group(2)), int(m.group(3))
        out.append(dict(pid=pid, start=s0, best=b, ref=n0[pid], sub=[int(c) for c in re.findall(r'^BEST (\d+)', t, re.M) if int(c) < n0[pid]],
                        self=len(re.findall(r'^BEST', t, re.M)), fn=fn.split('/')[-1]))
    return out
F, G, L = runs('/F/log_*'), runs('/L/glog_*'), runs('/L/log_*')
sel = {}
for l in open(D + '/sel.jsonl'):
    r = json.loads(l); sel[r['pid']] = r
def line(name, R, c):
    w = sum(1 for r in R if r['best'] < r['ref']); lo, hi = pois_ci(w)
    return '%-28s runs %3d  CPU %.2f h  wins %d  (%.2f per CPU-h, 95%% CI %.2f-%.2f)' % (name, len(R), c / 3600, w, w / (c / 3600), lo / (c / 3600), hi / (c / 3600))
print(line('arm F (frontier)', F, cpu['F']))
print(line('arm L: generation', G, cpu['G']))
print(line('arm L: lineage runs', L, cpu['L']))
print(line('arm L total', G + L, cpu['G'] + cpu['L']))
lean = sum(max([c[2] for c in sel[p]['chosen']] or [0]) for p in sel)   # generation CPU actually needed for the chosen lineages
print('lean generation (time of the last selected lineage per puzzle): %.0f CPU-s = %.2f h instead of %.2f h -> arm L %.2f h' % (lean, lean / 3600, cpu['G'] / 3600, (lean + cpu['L']) / 3600))
best = collections.defaultdict(dict)
for arm, R in (('F', F), ('L', G + L)):
    for r in R: best[arm][r['pid']] = min(best[arm].get(r['pid'], r['ref']), r['best'])
for arm in ('F', 'L'):
    g = {k: n0[k] - v for k, v in best[arm].items() if v < n0[k]}; print('arm %s per-puzzle gains: %s (sum %d)' % (arm, g, sum(g.values())))
ex = collections.defaultdict(lambda: [0, 0, 0])
for r in L:
    e = r['start'] - r['ref']; ex[e][0] += 1; ex[e][1] += r['self'] > 0; ex[e][2] += r['best'] < r['ref']
for e, (n, s, w) in sorted(ex.items()): print('L runs from excess %+d lineages: %d runs, %d improved their own start, %d below the store' % (e, n, s, w))
print('F runs improving their start: %d of %d' % (sum(1 for r in F if r['self'] > 0), len(F)))
print('rounds done:', dict(rounds))
