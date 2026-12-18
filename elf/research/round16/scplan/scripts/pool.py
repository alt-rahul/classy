"""Pool of puzzles by cell (family x instr-per-target bin) and status. python3 -I pool.py"""
import json, csv, os, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
csv.field_size_limit(10 ** 9)
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
st = json.load(open(os.path.join(ROOT, 'store/best.json')))
q = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']
ex = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/exclude.json')))
tried = set(ex['fleongg_tried']); cred = set(ex['fleongg_credited'])
pos = {it['k']: i for i, it in enumerate(q)}
hist = json.load(open(os.path.join(H, '../data/hist_summary.json')))
def fb(x): return '<2.8' if x < 2.8 else '2.8-3.2' if x < 3.2 else '3.2-3.9' if x < 3.9 else '3.9-4.35' if x < 4.35 else '4.35-4.6' if x < 4.6 else '4.6-4.8' if x < 4.8 else '4.8-5' if x < 5 else '5-5.3' if x < 5.3 else '5.3+'
def status(k):
    if k in pos: return 'r1' if pos[k] < 45 else 'r2' if pos[k] < 90 else 'queue'
    if k in tried or k in cred: return 'fleongg'
    return 'out'
T = collections.defaultdict(lambda: collections.Counter()); ops = collections.Counter()
rows = []
for k, v in st.items():
    if nt[k] < 10: continue
    ipt = v['len'] / nt[k]; c = (fam[k][:5], fb(ipt)); s = status(k); T[c][s] += 1; ops[c] += v['len']
    own = sorted(x[0] for x in hist[k] if not x[3].startswith(('pub', 'peer', 'sample')) and x[0] > v['len'])
    pub = sorted(x[0] for x in hist[k] if x[3].startswith('pub') and x[0] > v['len'])
    rows.append({'k': k, 'fam': fam[k], 'rec': v['len'], 'nt': nt[k], 'ipt': round(ipt, 3), 'bin': fb(ipt), 'status': s, 'qpos': pos.get(k),
                 'own': own, 'pub': pub, 'tag': v.get('tag', '')[:40]})
json.dump(rows, open(os.path.join(H, '../data/pool.json'), 'w'), separators=(',', ':'))
order = ['<2.8', '2.8-3.2', '3.2-3.9', '3.9-4.35', '4.35-4.6', '4.6-4.8', '4.8-5', '5-5.3', '5.3+']
print('family bin: r1 r2 queue fleongg out | ops')
for f in ['mixed', 'share', 'indep', 'multi', 'tiny']:
    for b in order:
        c = T.get((f, b))
        if c: print('  %-6s %-9s %3d %3d %3d %3d %3d | %6d' % (f, b, c['r1'], c['r2'], c['queue'], c['fleongg'], c['out'], ops[(f, b)]))
print('fleongg-tried or credited, ipt 4.35-5 (any family) or multiplicative:')
for r in sorted(rows, key=lambda r: (r['fam'], -r['ipt'])):
    if r['status'] == 'fleongg' and (4.35 <= r['ipt'] < 5 or r['fam'] == 'multiplicative'):
        print('   ', r['k'], r['fam'][:5], r['rec'], r['nt'], r['ipt'], 'credited' if r['k'] in cred else 'tried', 'own', [round(100 * (x / r['rec'] - 1)) for x in r['own']][:5], 'pub', [round(100 * (x / r['rec'] - 1)) for x in r['pub']][:6], r['tag'][:28])
