import sys, os, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../round6/replan'))
import rp
pid = sys.argv[1]; p = rp.P[pid]; prog, L = rp.frontier(pid)
nodes, order = rp.dag(p, prog); R = rp.reach(p, nodes)
T = set(p.targets); S = set(p.sv)
use = collections.Counter()
for v in order:
    op, a, b = nodes[v][:3]
    use[a] += 1; use[b] += 1
print(pid, 'len', L, 'targets', len(T - S), 'bits', [x.bit_length() for x in sorted(T)][:3], '...')
rows = collections.Counter(); rows2 = collections.defaultdict(list)
for v in order:
    bits = v.bit_length(); k = 'T' if v in T else ('hub' if len(R[v]) >= 2 else 'priv')
    rows[(bits // 8 * 8, k)] += 1
for (b, k), c in sorted(rows.items()): print('  bits %2d-%2d %4s %3d' % (b, b + 7, k, c))
# closing recipes of targets
ops = collections.Counter()
for v in order:
    if v in T:
        op, a, b = nodes[v][:3]; big, small = (a, b) if a >= b else (b, a)
        ops[(op, 'small<2^20' if small < 2**20 else 'big')] += 1
print(' target closings', dict(ops))
print(' reach of non-target values:', collections.Counter(min(len(R[v]), 9) for v in order if v not in T))
