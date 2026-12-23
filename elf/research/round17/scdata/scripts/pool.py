"""python3 -I scripts/pool.py X/elf : question 4 - remaining puzzles per cell from the current store, the pass history and the held sets."""
import json, os, sys, csv, collections, time
H = os.path.dirname(os.path.abspath(__file__)); X = sys.argv[1]
R = json.load(open(os.path.join(H, '../data/passes_x.json'))); ch = json.load(open(os.path.join(H, '../data/changes.json')))
st = json.load(open(os.path.join(X, 'store/best.json'))); state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(X, 'kaggle/families.csv')))}
NT = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(X, 'data/puzzles.csv')))}
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
exs = set()
for k, v in ex.items():
    if isinstance(v, list): exs.update(x if isinstance(x, str) else x.get('k', '') for x in v)
    elif isinstance(v, dict): exs.update(v.keys())
held = set()
for sl in state['slots'].values():
    if sl.get('state') in ('pushed', 'queued', 'running'): held.update(sl.get('ids', []))
now = max(e[0] for c in ch.values() for e in c)
last = {}; npass = collections.Counter()
for r in R: last[r['k']] = r; npass[r['k']] += 1
def ipb(i): return '<3.9' if i < 3.9 else '3.9-4.35' if i < 4.35 else '4.35-5' if i < 5 else '5-6' if i < 6 else '6+'
cells = collections.defaultdict(collections.Counter)
for k, v in st.items():
    if k not in NT or not isinstance(v, dict): continue
    ipt = v['len'] / NT[k]; c = ch[k]; age = (now - c[-1][0]) / 3600
    if k in held: stt = 'held by a running/queued kernel'
    elif npass[k] == 0: stt = 'never passed'
    elif v['len'] < min(last[k]['rec'], last[k]['best'] or 9999) and not c[-1][3].startswith('kg:slowcool'): stt = 'record lowered by public since last pass' + (' (<24 h)' if age < 24 else ' (24-72 h)' if age < 72 else ' (72 h+)')
    elif v['len'] < last[k]['rec']: stt = 'our own gain since last pass launch'
    else: stt = 'passed, record unchanged'
    cells[(fam[k], ipb(ipt))][stt] += 1; cells[('ALL', ipb(ipt))][stt] += 1
    cells[(fam[k], ipb(ipt))]['total'] += 1; cells[('ALL', ipb(ipt))]['total'] += 1
    if k in exs: cells[(fam[k], ipb(ipt))]['(on exclude list)'] += 1; cells[('ALL', ipb(ipt))]['(on exclude list)'] += 1
print('held ids', len(held), 'exclude ids', len(exs), 'store version time', time.strftime('%d %b %H:%M', time.gmtime(now)))
cols = ['total', 'never passed', 'held by a running/queued kernel', 'record lowered by public since last pass (<24 h)', 'record lowered by public since last pass (24-72 h)', 'record lowered by public since last pass (72 h+)', 'our own gain since last pass launch', 'passed, record unchanged', '(on exclude list)']
print('| family | ipt | ' + ' | '.join(cols) + ' |'); print('|---|---|' + '---:|' * len(cols))
for f in ('mixed', 'shared', 'multiplicative', 'independent', 'ALL'):
    for b in ('<3.9', '3.9-4.35', '4.35-5', '5-6', '6+'):
        c = cells.get((f, b))
        if c: print('| %s | %s | ' % (f, b) + ' | '.join(str(c.get(x, 0)) for x in cols) + ' |')
# supply: public record changes per day by ipt band
print('\n### public record lowerings per UTC day (puzzles, by ipt band of the new record)\n')
days = collections.defaultdict(collections.Counter)
for k, c in ch.items():
    if k not in NT: continue
    for e in c[1:]:
        if e[0] > now - 8 * 86400 and not e[3].startswith('kg:'):
            days[time.strftime('%d %b', time.gmtime(e[0]))][ipb(e[2] / NT[k])] += 1
print('| day | <3.9 | 3.9-4.35 | 4.35-5 | 5-6 | 6+ |'); print('|---|---:|---:|---:|---:|---:|')
for d in sorted(days): print('| %s | ' % d + ' | '.join(str(days[d].get(b, 0)) for b in ('<3.9', '3.9-4.35', '4.35-5', '5-6', '6+')) + ' |')
