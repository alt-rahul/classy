"""Per-puzzle table for the round-6 plan: python3 -I research/round16/r6plan/scripts/table.py X/elf OUT.json
Family, targets, record and ipt of today (X/elf/store/best.json), every harvested slowcool pass (kernel, T, start,
best, record of the pass, cut values, gated), who holds the puzzle now, its group in the round-3..5 queue files and
its exclusion status. Read-only on everything but OUT.json."""
import collections, csv, glob, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'))
X, OUT = sys.argv[1], sys.argv[2]
csv.field_size_limit(10 ** 9)
st = json.load(open(os.path.join(X, 'store/best.json')))
S = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
grp = {}
for pre in ('queue_r3', 'queue_r4', 'queue_r5', 'queue_r6'):
    for f in ('L12', 'L3', 'L3ctl', 'tpu'):
        for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/%s_%s.json' % (pre, f))))['items']:
            grp.setdefault(it['k'], it['group'].replace('carried ', '').replace('L3 control', 'L3').replace('L3 rest', 'L3'))
held = {}
for n, sl in S['slots'].items():
    if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []):
        for k in sl['ids']: held[k] = n
passes = collections.defaultdict(list); seen = set()
for fn in sorted(glob.glob(os.path.join(X, 'store/kaggle_out*/*/stats.json'))):
    try:
        txt = open(fn).read()
        if '"slowcool"' not in txt: continue
        js = json.loads(txt)
    except (OSError, ValueError): continue
    sc = js.get('slowcool') or {}; tag = js.get('tag') or fn
    if tag in seen or not sc.get('puzzles'): continue
    seen.add(tag); name = os.path.basename(os.path.dirname(fn))
    for k, v in sc['puzzles'].items():
        stt = 'done' if k in sc.get('done', []) else 'partial' if k in sc.get('partial', []) else None
        if stt is None: continue
        a = sorted(x for x in (v.get('a') or {}).values() if x is not None)
        passes[k].append(dict(kern=name, at=int(tag.rsplit('_', 1)[1]), T=sc.get('T'), state=stt, gated=v.get('state') == 'gated', record=v.get('record'),
                              start=v.get('start'), src=v.get('src'), best=v.get('best'), a=a, cpu_h=round((js.get('spent_s') or {}).get(k, 0) / 3600, 2)))
rows = {}
for k, v in st.items():
    if not (isinstance(v, dict) and 'len' in v and k in nt): continue
    ps = sorted(passes.get(k, []), key=lambda p: p['at'])
    rows[k] = dict(fam=fam.get(k), nt=nt[k], rec=v['len'], ipt=round(v['len'] / nt[k], 3), passes=ps, held=held.get(k), group=grp.get(k),
                   fleo='credited' if k in ex['fleongg_credited'] else 'tried' if k in ex['fleongg_tried'] else 'manual' if k in ex.get('manual', []) else None)
json.dump(rows, open(OUT, 'w'))
print('%d puzzles, %d with a pass, %d held, total %d' % (len(rows), sum(1 for r in rows.values() if r['passes']), len(held), sum(r['rec'] for r in rows.values())))
