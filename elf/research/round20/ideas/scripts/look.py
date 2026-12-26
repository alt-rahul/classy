from lib import *
import collections
tot = sum(r['len'] for r in S.values()); print('total', tot)
# class stats
rows = []
for pid, p in P.items():
    L = S[pid]['len']; T = len(p.targets)
    rows.append((pid, L, T, L/T, math.log2(max(p.targets)), p.limit/max(p.targets), len(p.sv), max(p.sv)))
rl = [r for r in rows if r[1] >= 151 and r[3] >= 5]
print('randlike151+', len(rl), sum(r[1] for r in rl))
import statistics as st
print('limit/maxT quantiles', [round(x, 3) for x in st.quantiles([r[5] for r in rl], n=10)])
print('nstart', collections.Counter(r[6] for r in rl))
print('maxsv q', st.quantiles([r[7] for r in rl], n=4))
pid = sys.argv[1] if len(sys.argv) > 1 else rl[0][0]
p = P[pid]; print(pid, p.sv, len(p.targets), p.limit, S[pid]['len'])
tg = set(p.targets)
for k, (op, a, b, r) in enumerate(vals(p, S[pid]['prog'])):
    print(k, op, a, b, r, '%.1f' % math.log2(r), 'T' if r in tg else '')
