import sys, json, collections, statistics as st
sys.path.insert(0, 'src'); sys.path.insert(0, 'kaggle')
import common
try:
    import queues; qc = queues.pclass
except Exception as e:
    qc = None
D = 'research/round15/jump/'
old = json.load(open(D + 'data/store_before.json')); new = json.load(open(D + 'data/store_after.json'))
P = {p.id: p for p in common.load_puzzles()}
import csv
fam = {r['id']: r['fam'] for r in csv.DictReader(open('kaggle/families.csv'))}
for p in P.values(): p.family = fam.get(p.id)
print('totals', sum(v['len'] for v in old.values()), sum(v['len'] for v in new.values()))
imp = [(k, old[k]['len'], new[k]['len']) for k in old if new[k]['len'] < old[k]['len']]
print('improved', len(imp), 'gain', sum(a - b for k, a, b in imp))
print('tags new', collections.Counter(new[k]['tag'] for k, a, b in imp))
print('tags old', collections.Counter(old[k]['tag'].split(':')[0] + ':' + old[k]['tag'].split(':')[-1][:40] for k, a, b in imp).most_common(12))
print('steps', sorted(collections.Counter(a - b for k, a, b in imp).items()))
def tab(name, f):
    c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for k in old:
        x = c[f(P[k], old[k])]; x[0] += 1; x[1] += new[k]['len']
    for k, a, b in imp:
        x = c[f(P[k], old[k])]; x[2] += 1; x[3] += a - b
    print('--', name)
    for key in sorted(c, key=str): print('  %-14s puzzles %4d ops %7d improved %3d gain %3d  %.3f%%' % ((key,) + tuple(c[key]) + (100 * c[key][3] / c[key][1],)))
if qc: tab('queues.pclass', lambda p, r: qc(p, p.family))
tab('common.pclass', lambda p, r: common.pclass(p))
tab('family', lambda p, r: p.family)
tab('length', lambda p, r: '<=100' if r['len'] <= 100 else '101-150' if r['len'] <= 150 else '151-200' if r['len'] <= 200 else '201+')
tab('limit digits', lambda p, r: len(str(p.limit)))
tab('ntargets', lambda p, r: '<20' if len(p.targets) < 20 else '20-39' if len(p.targets) < 40 else '40+')
json.dump(imp, open(D + 'data/improved.json', 'w'))
for k, a, b in sorted(imp, key=lambda r: r[2] - r[1])[:15]: print(k, a, b, P[k].family, len(str(P[k].limit)), len(P[k].targets), old[k]['tag'][:50])
