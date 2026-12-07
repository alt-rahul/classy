# Where did the instructions go? len = targets + private cones of targets (values used only for one target) + shared intermediates
from lib import *
from hubscan import cones
old = store('1d32806'); new = store('work')
def der(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); D = {}
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v; D.setdefault(v, (a, op, b))
    return D
def parts(p, prog):
    D = der(p, prog); C = cones(p, set(D) | set(p.sv), D); T = [t for t in p.targets if t in D]
    priv = {t: C[t] for t in T}; allp = set().union(*priv.values()) if priv else set()
    return D, priv, len(D) - len(T) - len(allp)
res = collections.defaultdict(collections.Counter)
for pid in sorted(P):
    if cls(pid) != 'pure' or old[pid]['len'] <= new[pid]['len']: continue
    p = P[pid]; c = res[FAM[pid]]
    Do, po, so = parts(p, old[pid]['prog']); Dn, pn, sn = parts(p, new[pid]['prog'])
    c['puzzles'] += 1; c['gain'] += len(Do) - len(Dn); c['shared_old'] += so; c['shared_new'] += sn
    c['priv_old'] += sum(len(v) for v in po.values()); c['priv_new'] += sum(len(v) for v in pn.values())
    gain_p = 0
    for t in po:
        if t not in pn: continue
        d = len(po[t]) - len(pn[t])
        if d > 0: c['targets_cone_shrank'] += 1; c['instr_cone_shrank'] += d
        elif d < 0: c['targets_cone_grew'] += 1; c['instr_cone_grew'] += -d
        c['cone_old_%d' % min(len(po[t]), 3)] += 1; c['cone_new_%d' % min(len(pn[t]), 3)] += 1
    dp = sum(len(v) for v in po.values()) - sum(len(v) for v in pn.values()); ds = so - sn
    kind = 'A private->shared (cones shrink, shared layer not smaller)' if dp > 0 and ds <= 0 else 'B shared layer shrinks (cones not smaller)' if ds > 0 and dp <= 0 else 'C both shrink' if dp > 0 and ds > 0 else 'D other'
    c['type ' + kind] += 1; c['instr ' + kind] += len(Do) - len(Dn)
for f, c in res.items():
    print(f)
    for k in sorted(c): print('   %-70s %d' % (k, c[k]))
