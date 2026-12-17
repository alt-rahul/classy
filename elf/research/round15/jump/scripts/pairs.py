import sys, json, csv, collections
sys.path.insert(0, 'src'); sys.path.insert(0, 'kaggle')
import common, queues
old = json.load(open('research/round15/jump/data/store_before.json')); new = json.load(open('research/round15/jump/data/store_after.json'))
P = {p.id: p for p in common.load_puzzles()}
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}
def vals(p, prog):
    R = list(p.sv) + [0] * (p.nreg - len(p.sv)); out = []
    for op, i, j, d in prog:
        v = OPS[op](R[i], R[j]); R[d] = v; out.append((v, op, R[i] if d != i else None, None))
    return out
def recipes(p, prog):
    R = list(p.sv) + [0] * (p.nreg - len(p.sv)); rec = {}
    for op, i, j, d in prog:
        a, b = R[i], R[j]; v = OPS[op](a, b); R[d] = v; rec.setdefault(v, (op, a, b))
    return rec
def peak(p, prog):
    # max live registers (values still read later or targets pending is not tracked; simple last-use liveness)
    n = len(prog); last = {}
    for t, (op, i, j, d) in enumerate(prog): pass
    return None
imp = json.load(open('research/round15/jump/data/improved.json'))
rows = []; opc_old = collections.Counter(); opc_new = collections.Counter()
for k, a, b in imp:
    p = P[k]; ro = recipes(p, old[k]['prog']); rn = recipes(p, new[k]['prog'])
    so, sn = set(ro), set(rn); rem = so - sn; add = sn - so
    T = set(p.targets)
    jac = len(so & sn) / len(so | sn)
    # recipe changes among kept values
    rech = sum(1 for v in so & sn if set(ro[v][1:]) != set(rn[v][1:]) or ro[v][0] != rn[v][0])
    for v in ro: opc_old[ro[v][0]] += 1
    for v in rn: opc_new[rn[v][0]] += 1
    rows.append((k, a, b, len(rem), len(add), jac, rech))
json.dump(rows, open('research/round15/jump/data/pairs.json', 'w'))
import statistics as st
print('n', len(rows), 'median jaccard', st.median(r[5] for r in rows), 'median removed', st.median(r[3] for r in rows), 'median added', st.median(r[4] for r in rows))
for d in (1, 2, 3, 4):
    rr = [r for r in rows if (r[1] - r[2] == d if d < 4 else r[1] - r[2] >= 4)]
    print('delta', d, 'n', len(rr), 'med removed', st.median(r[3] for r in rr), 'med added', st.median(r[4] for r in rr), 'med jac %.3f' % st.median(r[5] for r in rr))
c = collections.Counter()
for r in rows:
    a = r[4]; c['added<=3' if a <= 3 else 'added 4' if a == 4 else 'added 5-8' if a <= 8 else 'added 9-20' if a <= 20 else 'added >20'] += 1
print(sorted(c.items()))
print('op mix old', dict(opc_old), 'new', dict(opc_new))
print('smallest diffs:')
for r in sorted(rows, key=lambda r: r[4])[:12]: print(' ', r)
if len(sys.argv) > 1:
    k = sys.argv[1]; p = P[k]; ro = recipes(p, old[k]['prog']); rn = recipes(p, new[k]['prog']); T = set(p.targets)
    print(k, 'limit', p.limit, 'sv', p.sv, 'ntargets', len(T))
    print('REMOVED:');
    for v in ro:
        if v not in rn: print('  %d = %d %s %d' % (v, ro[v][1], ro[v][0], ro[v][2]))
    print('ADDED:')
    for v in rn:
        if v not in ro: print('  %d = %d %s %d %s' % (v, rn[v][1], rn[v][0], rn[v][2], ''))
    print('RECIPE CHANGED (kept values):')
    for v in ro:
        if v in rn and (ro[v][0] != rn[v][0] or set(ro[v][1:]) != set(rn[v][1:])):
            print('  %d%s: old %d %s %d   new %d %s %d' % (v, ' [T]' if v in T else '', ro[v][1], ro[v][0], ro[v][2], rn[v][1], rn[v][0], rn[v][2]))
