# shared helpers for the shared-layer turnover proxy
import collections
def prog_der(p, prog):
    """value -> (op, a, b) of the program (first computation of each value)"""
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); D = {}
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v; D.setdefault(v, (op, a, b))
    return D
def derivs(S, starts):
    """all one-op derivations (a, b) of each non-start y in S from S (unordered pairs, y itself excluded)"""
    Sl = sorted(S); out = {}
    for y in Sl:
        if y in starts: continue
        ders = []
        for a in Sl:
            if a == y: continue
            if a < y:
                b = y - a
                if b >= a and b != y and b in S: ders.append((a, b))
                if a > 1 and y % a == 0:
                    b = y // a
                    if b >= a and b != y and b in S: ders.append((a, b))
            else:
                b = a - y
                if b != y and b in S: ders.append((a, b))
                if y > 1 and a % y == 0:
                    b = a // y
                    if b > 1 and b != y and b in S: ders.append((a, b))
        out[y] = ders
    return out
def crit_uses(S, starts):
    """cu[x] = number of y whose every derivation inside S uses x; au[x] = number of y with some derivation using x"""
    cu = collections.Counter(); au = collections.Counter()
    for y, ders in derivs(S, starts).items():
        if not ders: continue
        common = set(ders[0])
        for d in ders[1:]: common &= set(d)
        for x in common: cu[x] += 1
        for x in set(v for d in ders for v in d): au[x] += 1
    return cu, au
