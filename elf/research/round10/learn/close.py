import pickle
from lib import *
rows = pickle.load(open('pairs.pkl', 'rb'))
def rels(w, S, L):
    """ways to derive w in one op from two members of S"""
    out = []
    for a in S:
        if a < w and (w - a) in S and a <= w - a: out.append('%d+%d' % (a, w - a))
        if (w + a) in S: out.append('%d-%d' % (w + a, a))
        if a > 1 and w % a == 0 and (w // a) in S and a <= w // a: out.append('%d*%d' % (a, w // a))
        if a > 1 and w * a <= L and (w * a) in S: out.append('%d/%d' % (w * a, a))
    return out
for r in sorted(rows, key=lambda r: r[5])[:14]:
    pid, fam, lb, la, rem, add, src, B, A = r
    p = P[pid]; S = set(A) | set(p.sv)
    print(pid, fam, 'old', la, 'new', lb, 'removed', rem, 'added', add, src)
    print('  removed:', sorted(A - B))
    for w in sorted(B - A):
        d = rels(w, S, p.limit); print('  added', w, 'T' if w in p.targets else '', 'from old set:', d[:4])
