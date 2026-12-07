# Per-target derivation form, old vs new, improved pure puzzles
from lib import *
old = store('1d32806'); new = store('work')
def forms(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); T = set(p.targets); D = {}; uses = collections.Counter()
    for op, i, j, d in prog:
        a, b = r[i], r[j]
        v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v
        if v not in D: D[v] = (op, a, b); uses[a] += 1; uses[b] += 1
    def pc(x, t):
        if x in T: return 'T'
        if x * 1000 < t: return 's'
        if x not in D: return 's'
        o = D[x][0]
        return ('P' if o in '*/' else 'A') + ('1' if uses[x] == 1 else '+')
    F = {}
    for t in T:
        if t not in D: F[t] = 'start'; continue
        op, a, b = D[t]
        F[t] = ('M' if op in '*/' else 'A') + ':' + ''.join(sorted([pc(a, t), pc(b, t)]))
    # exclusive cone: values (non-target) all of whose uses lead only to t
    return F
for fam in ('shared', 'multiplicative', 'mixed'):
    M = collections.Counter(); A = collections.Counter(); B = collections.Counter()
    for pid in sorted(P):
        if cls(pid) == 'pure' and FAM[pid] == fam and old[pid]['len'] > new[pid]['len']:
            fo = forms(P[pid], old[pid]['prog']); fn = forms(P[pid], new[pid]['prog'])
            for t in fo: A[fo[t]] += 1; B[fn[t]] += 1; M[(fo[t], fn[t])] += 1
    print(fam)
    for k in sorted(set(A) | set(B), key=lambda k: -A[k]): print('   %-8s old %5d new %5d diff %+4d  stayed %d' % (k, A[k], B[k], B[k] - A[k], M[(k, k)]))
