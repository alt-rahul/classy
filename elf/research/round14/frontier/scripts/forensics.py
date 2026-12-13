import sys, json, csv, collections
sys.path.insert(0, 'src'); sys.path.insert(0, 'kaggle')
import common, queues
old = json.load(open('research/round14/frontier/data/store_43c95b1.json'))
new = common.load_store()
P = {p.id: p for p in common.load_puzzles()}
fam = {r['id']: r['fam'] for r in csv.DictReader(open('kaggle/families.csv'))}
print('old', sum(r['len'] for r in old.values()), 'new', sum(r['len'] for r in new.values()))
imp = [(k, old[k]['len'], new[k]['len']) for k in new if new[k]['len'] < old[k]['len']]
print('improved puzzles', len(imp), 'gain', sum(a-b for _, a, b in imp))
def tab(name, keyf):
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for k in new:
        a = agg[keyf(k)]; a[0] += 1; a[1] += new[k]['len']; a[4] += len(P[k].targets)
        d = old[k]['len'] - new[k]['len']
        if d > 0: a[2] += 1; a[3] += d
    print('\n' + name); print('%-28s %5s %7s %5s %5s %7s %7s' % ('key', 'n', 'ops', 'nimp', 'gain', 'gain%', 'ops/tgt'))
    for key in sorted(agg, key=str):
        a = agg[key]; print('%-28s %5d %7d %5d %5d %7.3f %7.2f' % (key, a[0], a[1], a[2], a[3], 100*a[3]/(a[1]+a[3]), a[1]/max(a[4],1)))
tab('family', lambda k: fam.get(k))
tab('pclass(queues)', lambda k: queues.pclass(P[k], fam.get(k)))
tab('pclass(common)', lambda k: common.pclass(P[k]))
def lb(k):
    L = old[k]['len']
    for b in (20, 50, 100, 150, 200, 300, 500, 10**9):
        if L <= b: return '%6d' % b
tab('old length bucket (<=)', lb)
tab('ntargets bucket', lambda k: '%4d' % (min(len(P[k].targets)//10*10, 100)))
tab('value_limit digits', lambda k: '%3d' % len(str(P[k].limit)))
c = collections.Counter(); g = collections.Counter()
for k, a, b in imp:
    t = new[k]['tag']; t2 = t.split(':')[0] if ':' in t else t
    c[t] += 1; g[t] += a-b
print('\nsource tags of improved puzzles')
for t, n in g.most_common(40): print('%5d gain %4d puzzles  %s' % (n, c[t], t))
print('\ndelta distribution', sorted(collections.Counter(a-b for _, a, b in imp).items()))
print('\ntop 25 improvements')
for k, a, b in sorted(imp, key=lambda x: x[1]-x[2], reverse=True)[:25]:
    print(k, fam.get(k), queues.pclass(P[k], fam.get(k)), 'nt', len(P[k].targets), a, '->', b, new[k]['tag'], '| old tag', old[k]['tag'])
json.dump(imp, open('research/round14/frontier/data/improved.json', 'w'))
