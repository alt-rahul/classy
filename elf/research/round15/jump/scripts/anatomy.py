# compare old vs new programs of the improved puzzles: op mix, helper sizes, fan-out, by Jaccard group
import sys, json, csv, collections, statistics as st
sys.path.insert(0, 'src'); import common
D = 'research/round15/jump/'
old = json.load(open(D + 'data/store_before.json')); new = json.load(open(D + 'data/store_after.json'))
P = {p.id: p for p in common.load_puzzles()}
fam = {r['id']: r['fam'] for r in csv.DictReader(open('kaggle/families.csv'))}
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}
def info(p, prog):
    R = list(p.sv) + [0] * (p.nreg - len(p.sv)); rec = {}; uses = collections.Counter(); ops = collections.Counter()
    for op, i, j, d in prog:
        a, b = R[i], R[j]; v = OPS[op](a, b); uses[a] += 1; uses[b] += 1; R[d] = v; rec.setdefault(v, (op, a, b)); ops[op] += 1
    T = set(p.targets); H = [v for v in rec if v not in T]
    tb = st.median(t.bit_length() for t in T)
    return dict(vals=set(rec), ops=ops, nh=len(H), small=sum(v.bit_length() <= 14 for v in H), mid=sum(14 < v.bit_length() <= tb - 6 for v in H), big=sum(v.bit_length() > tb - 6 for v in H),
                hubs=sum(uses[v] >= 3 for v in H), tfromt=sum(1 for t in T if t in rec and (rec[t][1] in T or rec[t][2] in T)))
rows = []
for k, a, b in json.load(open(D + 'data/improved.json')):
    o, n = info(P[k], old[k]['prog']), info(P[k], new[k]['prog']); j = len(o['vals'] & n['vals']) / len(o['vals'] | n['vals'])
    rows.append((k, a, b, j, o, n))
for name, sel in (('own construction (Jaccard < 0.35)', lambda r: r[3] < 0.35), ('close to old (Jaccard >= 0.35)', lambda r: r[3] >= 0.35)):
    R = [r for r in rows if sel(r)]
    print(name, 'n', len(R), 'gain', sum(r[1] - r[2] for r in R), 'families', dict(collections.Counter(fam[r[0]] for r in R)), 'median len', st.median(r[1] for r in R), 'ipt', '%.2f' % st.median(r[1] / len(P[r[0]].targets) for r in R))
    for key in ('nh', 'small', 'mid', 'big', 'hubs', 'tfromt'):
        print('   %-7s old %5d new %5d' % (key, sum(r[4][key] for r in R), sum(r[5][key] for r in R)))
    for op in '+-*/': print('   op %s    old %5d new %5d' % (op, sum(r[4]['ops'][op] for r in R), sum(r[5]['ops'][op] for r in R)))
