from hubscan import *
import hubscan
st = store('1d32806'); pid = 'scored_0071'; p = P[pid]; V = vals(p, st[pid]['prog'])
D = derivation(p, V); C = cones(p, V, D)
res, stats, n1, nx = scan(p, V, want_neutral=True, maxver=3)
for d, u, used, newV in res:
    print('delta', d, 'U', u, 'removed', sorted(V - newV), 'added', sorted(newV - V))
    for x, w, c in used: print('   x', x, 'T' if x in p.targets else '', 'D', D[x], 'cone', sorted(C[x]), 'w', w, c)
