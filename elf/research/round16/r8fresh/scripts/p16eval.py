"""After the harvest: python3 -I research/round16/r8fresh/scripts/p16eval.py X/elf research/round16/r8fresh/queue_r8_p16.json
Reads the passes of the queue's puzzles that ran after the file was built (16 seeds, two starts): per group passes,
hits, gain, CPU-h, per CPU-h; seeds at the cut by start (below / at / within 1 of the record)."""
import sys, os, glob, json, calendar, time, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import sc
X, QF = sys.argv[1], sys.argv[2]
q = json.load(open(QF)); items = {it['k']: it for it in q['items']}
t0 = calendar.timegm(time.strptime(q['built_at'], '%Y-%m-%d %H:%M UTC'))
rows = []
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    if int(tag.rsplit('_', 1)[1]) < t0: continue
    cpu = collections.Counter()
    for r in s.get('runs', []): cpu[r[0]] += r[3]
    for k in s.get('done', []) + s.get('partial', []):
        v = s['puzzles'].get(k)
        if k not in items or not v or v.get('starts') != items[k]['starts_len']: continue
        bys = {0: [], 1: []}
        for sd, L in (v.get('a') or {}).items():
            if L is not None: bys[(v.get('a_start') or {}).get(sd, 0)].append(L - v['record'])
        fin = dict(v.get('a') or {}); fin.update(v.get('b') or {})
        bs = sorted(set((v.get('a_start') or {}).get(sd, 0) for sd, L in fin.items() if L is not None and L == v.get('best')))
        g = items[k]['group'].replace('spare ', '')
        rows.append(dict(k=k, tag=tag, grp='C control' if g.startswith('C') else 'P', sub=('fleongg' if 'fleongg' in g else 'not fleongg'), age=items[k]['rec_age_h'] + (int(tag.rsplit('_', 1)[1]) - t0) / 3600,
                         done=k in s.get('done', []), rec_moved=v['record'] != items[k]['rec'], gain=max(0, v['record'] - (v.get('best') or v['record'])), cpu=cpu[k] / 3600, bys=bys, bs=bs, best=v.get('best'), record=v['record']))
for x in sorted(rows, key=lambda x: (x['grp'], x['age'])):
    print('%s %-9s %s%s age at push about %5.1f h rec %d best %s %s| start 0: %s | record start: %s | best from start %s%s' % (x['k'], x['grp'], x['tag'][4:7], '' if x['done'] else ' partial', x['age'], x['record'], '-' if x['best'] is None else '%+d' % (x['best'] - x['record']),
          'GAIN ' if x['gain'] else '', ' '.join('%+d' % v for v in sorted(x['bys'][0])), ' '.join('%+d' % v for v in sorted(x['bys'][1])), x['bs'], ' (record at the kernel is not the queue record: not a record start)' if x['rec_moved'] else ''))


def tab(name, sel):
    r = [x for x in rows if sel(x)]
    if not r: print('%-40s 0 passes' % name); return
    h = sum(x['cpu'] for x in r); g = sum(x['gain'] for x in r); s0 = [v for x in r for v in x['bys'][0]]; s1 = [v for x in r for v in x['bys'][1]]
    f = lambda s: '%d/%d/%d of %d' % (sum(v < 0 for v in s), sum(v == 0 for v in s), sum(v == 1 for v in s), len(s))
    print('%-40s passes %2d hits %2d gain %2d CPU-h %6.1f per CPU-h %.3f | seeds below/at/+1 at the cut: start 0 %s, record start %s' % (name, len(r), sum(x['gain'] > 0 for x in r), g, h, g / h if h else 0, f(s0), f(s1)))


print()
tab('P all', lambda x: x['grp'] == 'P'); tab('P, record under 24 h old at the push', lambda x: x['grp'] == 'P' and x['age'] < 24); tab('P, record 24 h or more', lambda x: x['grp'] == 'P' and x['age'] >= 24)
tab('P, fleongg list', lambda x: x['grp'] == 'P' and x['sub'] == 'fleongg'); tab('P, not fleongg', lambda x: x['grp'] == 'P' and x['sub'] != 'fleongg')
tab('P, record unchanged at the push', lambda x: x['grp'] == 'P' and not x['rec_moved']); tab('C control', lambda x: x['grp'] != 'P')
print('Gains here are at the kernel against the record of the launch. Check the merged gain in the fleet log before applying NOTES.md section 6.')
