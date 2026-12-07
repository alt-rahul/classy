# Task 1 numbers: value-set diff old (28 Nov) -> new, improved pure puzzles, per family
from lib import *
old = store('1d32806'); new = store('work')
def ways(w, S, L):
    k = collections.Counter()
    for a in S:
        if a < w and (w - a) in S and a <= w - a: k['+'] += 1
        if (w + a) in S: k['-'] += 1
        if a > 1 and w % a == 0 and (w // a) in S and a <= w // a: k['*'] += 1
        if a > 1 and w * a <= L and (w * a) in S: k['/'] += 1
    return k
def der(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); D = {}
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v; D.setdefault(v, (op, a, b))
    return D
R = collections.defaultdict(collections.Counter)
for pid in sorted(P):
    if cls(pid) != 'pure' or old[pid]['len'] <= new[pid]['len']: continue
    p = P[pid]; f = FAM[pid]; O = vals(p, old[pid]['prog']); N = vals(p, new[pid]['prog']); c = R[f]; T = set(p.targets)
    Do = der(p, old[pid]['prog']); Dn = der(p, new[pid]['prog'])
    c['puzzles'] += 1; c['gain'] += old[pid]['len'] - new[pid]['len']; c['oldlen'] += old[pid]['len']
    c['removed'] += len(O - N); c['added'] += len(N - O); c['removed_targets'] += len((O - N) & T)
    c['targets'] += len(T); c['targets_rederived'] += sum(1 for t in T if t in Do and t in Dn and set(Do[t][1:]) != set(Dn[t][1:]))
    c['kept_values_rederived'] += sum(1 for v in (O & N) - T if v in Do and v in Dn and set(Do[v][1:]) != set(Dn[v][1:])); c['kept_nontarget'] += len(((O & N) - T) & set(Do))
    # layers: how many steps from the old set
    known = set(O); layer = 0; rest = set(N - O)
    while rest:
        layer += 1; got = {w for w in rest if any(ways(w, known, p.limit).values())}
        if not got: c['unreach'] += len(rest); break
        for w in got:
            k = ways(w, known, p.limit); n = sum(k.values())
            c['layer%d' % min(layer, 4)] += 1
            if layer == 1:
                c['L1_ways1' if n == 1 else 'L1_ways2+'] += 1
                for op in k: c['L1_op' + op] += 1.0 * k[op] / n
                # uses inside old set: relations where w would help derive an old value = pair-table count beyond its derivation
        known |= got; rest -= got
    c['maxlayer_sum'] += layer
    for v in N - O: c['new_op' + Dn[v][0]] += 1
    for v in O - N: c['old_op' + Do[v][0]] += 1
for f, c in R.items():
    print(f); print('   ' + '  '.join('%s %s' % (k, round(v, 1)) for k, v in sorted(c.items())))
