"""annotated value program: value, recipe, tags (T target, D target divisor, U uses)."""
import sys, collections
from common_lat import *
st = load_store()
pid = sys.argv[1]; p = P[pid]
prog = st[pid]['prog'] if len(sys.argv) < 3 else json.load(open(sys.argv[2]))
rec, order = lat.value_dag(p, prog)
T = set(p.targets); fac = lat.factorize(T); td = set()
for t in T: td |= set(lat.divisors(fac[t]))
uses = collections.Counter()
for v in order: op, a, b = rec[v]; uses[a] += 1; uses[b] += 1
print(p.id, 'starts', p.sv, 'len', len(prog))
for v in order:
    op, a, b = rec[v]
    print('%14d = %12d %s %-12d %s%s uses %d' % (v, a, op, b, 'T' if v in T else ' ', 'D' if v in td and v not in T else ' ', uses[v]))
