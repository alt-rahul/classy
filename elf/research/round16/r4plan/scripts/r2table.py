"""Per-puzzle table of slowcool rounds 1 and 2 from harvested kernel outputs. python3 -I r2table.py OUTDIR
OUTDIR holds <slot>_v<N>/stats.json. Writes ../data/rounds_rows.json."""
import json, sys, os, statistics as S
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
q = {it['k']: it for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']}
pos = {it['k']: i for i, it in enumerate(json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items'])}
R = {1: ['elf-c01_v14', 'elf-c02_v13', 'elf-c03_v13', 'elf-c04_v13', 'elf-c05_v13'],
     2: ['elf-c01_v15', 'elf-c02_v14', 'elf-c03_v14', 'elf-c04_v14', 'elf-c05_v14']}
rows = []
for rd, ks in R.items():
    for kv in ks:
        s = json.load(open('%s/%s/stats.json' % (D, kv))); sc = s['slowcool']
        for k, v in sc['puzzles'].items():
            it = q[k]; a = sorted(x for x in v['a'].values() if x); rec = v['record']
            rows.append(dict(rd=rd, kern=kv[4:], k=k, pos=pos[k], fam=it['fam'], nt=it['targets'], ipt=round(rec / it['targets'], 2),
                             rec=rec, start=v['start'], exc=round(100 * (v['start'] / rec - 1), 1), rule=it['rule'],
                             a=[x - rec for x in a], spread=a[-1] - a[0] if a else None, best=v['best'] - rec,
                             gain=max(0, rec - v['best']), state=v['state'], cpu=round(s['spent_s'].get(k, 0) / 3600, 2)))
json.dump(rows, open(os.path.join(HERE, '..', 'data', 'rounds_rows.json'), 'w'), indent=0)
def cell(r):
    f, x = r['fam'], r['ipt']
    if f == 'mixed' and x >= 4.6: return 'mixed 4.6-5'
    if f == 'mixed' and x >= 4.35: return 'mixed 4.35-4.6'
    if f == 'shared' and x >= 4.35: return 'shared 4.35-5'
    if f == 'independent': return 'independent 3.9-5'
    if f == 'mixed': return 'mixed 3.9-4.35'
    if f == 'shared': return 'shared 3.9-4.35'
    return f
for r in rows:
    r['cell'] = cell(r)
    r['l1'] = r['best'] <= 1 and r['spread'] is not None and r['spread'] >= 2
    if r['rd'] == 2:
        print(r['kern'], r['pos'], r['k'][7:], r['cell'].ljust(18), r['ipt'], r['nt'], r['rec'], r['start'], '%5.1f' % r['exc'], r['rule'], '|',
              ' '.join('%+d' % x for x in r['a']), '| best %+d' % r['best'], 'gain', r['gain'], 'cpu', r['cpu'], 'L1' if r['l1'] else '', r['state'])
for rd in (1, 2, 0):
    print('round', rd or '1+2')
    agg = {}
    for r in rows:
        if rd and r['rd'] != rd: continue
        c = agg.setdefault(r['cell'], [0, 0, 0, 0.0, 0]); c[0] += 1; c[1] += r['gain'] > 0; c[2] += r['gain']; c[3] += r['cpu']; c[4] += r['l1']
    for c, v in sorted(agg.items()):
        print('  %-18s n %2d hits %2d gain %2d cpu %5.1f per h %.3f  L1 %d' % (c, v[0], v[1], v[2], v[3], v[2] / v[3], v[4]))
    print('  total gain', sum(v[2] for v in agg.values()), 'cpu %.1f' % sum(v[3] for v in agg.values()))
json.dump(rows, open(os.path.join(HERE, '..', 'data', 'rounds_rows.json'), 'w'), indent=0)
