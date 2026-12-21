"""Candidates: python3 -I research/round16/r8fresh/scripts/cands.py X/elf [HOURS]   (needs data/changes.json, data/passes.json)
Puzzles whose record (X/elf/store/best.json) was last lowered by a public source in the last HOURS (default 72)."""
import sys, os, json, csv, time, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..')); D = os.path.join(H, '../data')
X = sys.argv[1]; HRS = float(sys.argv[2]) if len(sys.argv) > 2 else 72
st = json.load(open(os.path.join(X, 'store/best.json'))); ch = json.load(open(os.path.join(D, 'changes.json')))
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
csv.field_size_limit(10 ** 9)
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
held = {k: n for n, sl in state['slots'].items() if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []) for k in sl.get('ids') or []}
q64 = set(it['k'] for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r7_rep64.json')))['items'])
passes = collections.defaultdict(list)
for x in json.load(open(os.path.join(D, 'passes.json'))): passes[x['k']].append(x)
now = max(e[0] for v in ch.values() for e in v)   # the last store version
print('last store version %s UTC; window %g h' % (time.strftime('%d %b %H:%M', time.gmtime(now)), HRS))
out = []
for k, v in sorted(st.items()):
    c = ch[k]; e = c[-1]
    if e[2] != v['len']: print('  %s: history %d, store %d' % (k, e[2], v['len'])); continue
    age = (now - e[0]) / 3600
    if age > HRS or len(c) < 2: continue
    pub = e[3].startswith('pub')
    ipt = v['len'] / nt[k]; top = fam[k] != 'multiplicative' and (ipt >= 3.9 or fam[k] == 'independent')
    nch = sum(1 for x in c[1:] if now - x[0] <= 168 * 3600)
    out.append(dict(k=k, fam=fam[k], nt=nt[k], rec=v['len'], ipt=round(ipt, 2), top=top, age_h=round(age, 1), tag=e[3], prev=c[-2][2], prev_tag=c[-2][3], pub=pub,
                    changes_7d=nch, npass=len(passes[k]), ngain=sum(p['gained'] for p in passes[k]), held=held.get(k), manual=k in ex.get('manual', []),
                    fleo=k in set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', [])), q64=k in q64,
                    lastpass=None if not passes[k] else '%s %s %+d' % (passes[k][-1]['tag'][4:7], passes[k][-1]['state'], (passes[k][-1]['best'] or 999) - v['len'])))
json.dump(out, open(os.path.join(D, 'cands_%g.json' % HRS), 'w'), indent=0)
print('changed in the window: %d (public %d, own %d)' % (len(out), sum(x['pub'] for x in out), sum(not x['pub'] for x in out)))
for x in sorted(out, key=lambda x: (not x['pub'], not x['top'], x['age_h'])):
    print('  %s %-5s nt %2d rec %3d ipt %.2f %s age %5.1f h %-30s prev %3d (%+d) %-22s ch7d %d passes %d gains %d %s%s%s%s%s' % (
        x['k'], x['fam'][:5], x['nt'], x['rec'], x['ipt'], 'top' if x['top'] else '   ', x['age_h'], x['tag'][:30], x['prev'], x['prev'] - x['rec'], x['prev_tag'][:22], x['changes_7d'], x['npass'], x['ngain'],
        ' last: ' + x['lastpass'] if x['lastpass'] else '', ' HELD:' + x['held'] if x['held'] else '', ' MANUAL' if x['manual'] else '', ' fleongg' if x['fleo'] else '', ' in rep64' if x['q64'] else ''))
