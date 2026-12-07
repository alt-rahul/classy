from lib import *
import sys
old = store('1d32806'); new = store('work')
pid = sys.argv[1]; p = P[pid]
def der(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); D = {}
    for op, i, j, d in prog:
        a, b = r[i], r[j]
        v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v; D.setdefault(v, (a, op, b))
    return D
Do = der(p, old[pid]['prog']); Dn = der(p, new[pid]['prog']); T = set(p.targets)
print('starts', p.sv, 'ntargets', len(T), 'limit', p.limit, len(old[pid]['prog']), len(new[pid]['prog']))
print('targets', sorted(T))
for name, D, E in (('OLD', Do, Dn), ('NEW', Dn, Do)):
    print(name)
    for v, (a, op, b) in D.items():
        print('  %s %d = %d %s %d %s' % ('T' if v in T else ' ', v, a, op, b, '' if v in E or v in p.sv else '   <-- only here'))
