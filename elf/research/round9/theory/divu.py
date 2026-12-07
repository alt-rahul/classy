from lib import *
import subprocess, itertools, random
P = {p.id: p for p in load_puzzles('scored')}; st = load_store()
rows = [r for r in json.load(open('rows.json')) if r['fam'] == 'multiplicative' and r['hard']]
random.seed(1); sample = random.sample(rows, 12)
def factor(nums):
    out = subprocess.run(['factor'] + [str(n) for n in nums], capture_output=True, text=True).stdout
    res = {}
    for line in out.strip().split('\n'):
        a, b = line.split(':'); res[int(a)] = collections.Counter(int(x) for x in b.split())
    return res
tot = collections.Counter()
for r in sample:
    p = P[r['id']]; s = ssa(p, st[p.id]['prog']); vals = [v[0] for v in s]
    F = factor(p.targets)
    ndiv = 0; divs = set()
    for t, f in F.items():
        d = 1
        for e in f.values(): d *= e + 1
        ndiv += d
        if d <= 200000:
            ds = [1]
            for q, e in f.items(): ds = [x * q**k for x in ds for k in range(e + 1)]
            divs.update(ds)
    tset = set(p.targets)
    isdiv = sum(1 for v in vals if v in divs); small = sum(1 for v in vals if v not in divs and v < 100000)
    other = len(vals) - isdiv - small
    ops = collections.Counter(v[1] for v in s)
    # how are targets closed?
    closing = collections.Counter(v[1] for v in s if v[0] in tset)
    print(p.id, 'ops', len(vals), 'targets', len(p.targets), 'sum #divisors %d (distinct %d)' % (ndiv, len(divs)), '| values: divisor-of-target %d, other small<1e5 %d, other big %d' % (isdiv, small, other), '| closing ops', dict(closing))
    tot['div'] += isdiv; tot['small'] += small; tot['other'] += other; tot['n'] += len(vals)
print(tot)
