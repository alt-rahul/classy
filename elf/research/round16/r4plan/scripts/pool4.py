"""Pool by cell and status at the round-3 launch. python3 -I pool4.py X  (X = extracted teammate tree .../elf)"""
import json, csv, os, sys, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..')); X = sys.argv[1]
csv.field_size_limit(10 ** 9)
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
st = json.load(open(X + '/store/best.json'))
q = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']; pos = {it['k']: i for i, it in enumerate(q)}
ex = json.load(open(X + '/kaggle/slowcool/exclude.json')); tried = set(ex['fleongg_tried']); cred = set(ex['fleongg_credited'])
print('exclude', {k: (len(v) if isinstance(v, list) else v) for k, v in ex.items()})
r3 = {}
for f in ('L12', 'L3', 'L3ctl', 'tpu'):
    for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r3_%s.json' % f)))['items']: r3[it['k']] = f + ':' + it['group']
s = json.load(open(X + '/store/kaggle_state_teammate.json'))
held = {k: n for n, sl in s['slots'].items() if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []) for k in sl['ids']}
rows = {r['k']: r for r in json.load(open(os.path.join(H, '../data/rounds_rows.json')))}
def fb(x): return '<3.2' if x < 3.2 else '3.2-3.9' if x < 3.9 else '3.9-4.35' if x < 4.35 else '4.35-5' if x < 5 else '5-5.3' if x < 5.3 else '5.3+'
def status(k):
    if k in held: return 'r3 ' + held[k][4:]
    if k in rows: return 'r%d' % rows[k]['rd']
    if k in r3: return 'r3file ' + r3[k]
    if k in tried or k in cred: return 'fleongg'
    if k in pos: return 'queue'
    return 'out'
T = collections.defaultdict(collections.Counter); out = []
for k, v in st.items():
    if nt.get(k, 0) < 10: continue
    ipt = v['len'] / nt[k]; c = (fam[k], fb(ipt)); T[c][status(k)] += 1
    out.append({'k': k, 'fam': fam[k], 'rec': v['len'], 'nt': nt[k], 'ipt': round(ipt, 3), 'bin': fb(ipt), 'status': status(k), 'qpos': pos.get(k),
                'fleo': 'cred' if k in cred else 'tried' if k in tried else ''})
json.dump(out, open(os.path.join(H, '../data/pool4.json'), 'w'), indent=0)
for c in sorted(T):
    print('%-15s %-9s' % c, dict(T[c]))
print('store total', sum(v['len'] for v in st.values()), 'nt<10:', sum(1 for k in st if nt.get(k, 0) < 10))
