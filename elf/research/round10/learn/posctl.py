# Positive control for hubscan and for stock triwalk's one-move reach: a planted shared-hub gain of the targeted class.
# starts 2,5,11,12,21,67,B; T1 = (B+5)*12-67 = 12B-7, T2 = (B+2)*12-21 = 12B+3. Old program: 6 instructions (two private cones of 2).
# Better: U = 12*B, 7 = 5+2, T1 = U-7, 3 = 5-2, T2 = U+3 = 5 instructions. U has ONE relation with pairs of V (12*B), so it is not a
# pair-table candidate; each target alone only has neutral 2-for-2 rebuilds.
from hubscan import *
class PP: pass
p = PP(); B = 1000003; p.id = 'synthetic'; p.sv = [2, 5, 11, 12, 21, 67, B]; p.targets = [12 * B - 7, 12 * B + 3]; p.limit = 10**9; p.nreg = 48
prog = [['+', 6, 1, 7], ['*', 7, 3, 7], ['-', 7, 5, 8], ['+', 6, 0, 7], ['*', 7, 3, 7], ['-', 7, 4, 9]]
assert check(p, prog) is None
V = vals(p, prog); res, stats, n1, nx = scan(p, V)
print('old cost', len(V - set(p.sv)), 'scan stats', dict(stats))
for d, u, used, newV in res: print('  found delta', d, 'hub', u, 'via', used, 'new set', sorted(newV - set(p.sv)))
s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + [str(p.limit), str(p.nreg), str(len(prog))]
open('in_synth.txt', 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
