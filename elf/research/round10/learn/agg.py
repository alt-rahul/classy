# Aggregate anatomy old (28 Nov) vs new for improved pure puzzles: how are values derived, what is reused
from lib import *
old = store('1d32806'); new = store('work')
def anat(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); T = set(p.targets); D = {}; uses = collections.Counter()
    for op, i, j, d in prog:
        a, b = r[i], r[j]
        v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v
        if v not in D: D[v] = (op, a, b); uses[a] += 1; uses[b] += 1
    c = collections.Counter()
    for v, (op, a, b) in D.items():
        k = 'T' if v in T else 'I'
        c[k + op] += 1
        if v in T:
            nt = (a in T) + (b in T); c['T_from_%dT' % nt] += 1
            if uses[v] > 0: c['T_reused'] += 1
        else:
            if uses[v] == 1: c['I_fan1'] += 1
            elif uses[v] == 2: c['I_fan2'] += 1
            else: c['I_fan3+'] += 1
        if op in '+-' and min(a, b) * 1000 < max(a, b): c[k + '_smalladj'] += 1
    c['len'] = len(D)
    return c
tot = {}
for fam in ('shared', 'multiplicative', 'mixed'):
    A = collections.Counter(); B = collections.Counter(); n = 0
    for pid in sorted(P):
        if cls(pid) == 'pure' and FAM[pid] == fam and old[pid]['len'] > new[pid]['len']:
            A += anat(P[pid], old[pid]['prog']); B += anat(P[pid], new[pid]['prog']); n += 1
    print(fam, n)
    for k in sorted(set(A) | set(B)): print('   %-12s old %6d new %6d diff %+5d' % (k, A[k], B[k], B[k] - A[k]))
