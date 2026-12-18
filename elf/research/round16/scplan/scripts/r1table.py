"""Round 1 per-puzzle table from the teammate branch outputs (extracted to DIR by git show). python3 -I r1table.py DIR"""
import json, sys, os, csv, statistics as S
D = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
q = {it['k']: it for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']}
rows = []
for kv in ['c01_v14', 'c02_v13', 'c03_v13', 'c04_v13', 'c05_v13']:
    s = json.load(open('%s/%s/stats.json' % (D, kv))); sc = s['slowcool']
    tl = {}
    for t, k, arm, a, b in s['timeline']: tl.setdefault(k, []).append((t, a, b))
    ph = {}
    for k, phs, seed, secs, adds, miss, why in sc['runs']:
        ph.setdefault(k, {}).setdefault(phs, []).append((seed, secs, adds, why))
    for k, v in sc['puzzles'].items():
        it = q[k]; a = sorted(x for x in v['a'].values() if x); b = v['b']; rec = v['record']
        kept = [str(x) for x in v['kept']]
        arank = sorted(v['a'], key=lambda s_: v['a'][s_])
        bbest = min(b, key=lambda s_: b[s_]) if b else None
        rows.append(dict(kern=kv, k=k, fam=it['fam'], zone=it['zone'], ipt=round(rec / it['targets'], 2), nt=it['targets'],
                         rec=rec, start=v['start'], exc=round(100 * (v['start'] / rec - 1), 1), rule=it['rule'], tier=it['tier'], E=it['E'],
                         src=v['src'].split()[0], a=a, amin=a[0] - rec, amed=S.median(a) - rec, aspread=a[-1] - a[0],
                         b=[b[s_] for s_ in kept], bmin=min(b.values()) - rec if b else None,
                         drop_best=(v['a'][bbest] - b[bbest]) if b else None,
                         drops=[v['a'][s_] - b[s_] for s_ in kept],
                         win_rank=arank.index(bbest) if b else None,
                         reheat=v['reheat'], best=v['best'] - rec, gain=max(0, rec - v['best']),
                         cpu=round(s['spent_s'].get(k, 0) / 3600, 2), tl=tl.get(k), T=sc['T'], t0=v['t0'], t1=v['t1'],
                         adds=[x[2] for x in ph[k].get('B', [])]))
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'round1_rows.json'), 'w'), indent=0)
print('kern k fam zone ipt nt rec start exc%% rule | A(sorted-rec) | B-rec drops | rh best gain cpu')
for r in rows:
    print(r['kern'][:3], r['k'][7:], r['fam'][:5].ljust(5), r['zone'].ljust(5), r['ipt'], r['nt'], r['rec'], r['start'], '%5.1f' % r['exc'], r['rule'], '|',
          ' '.join('%+d' % (x - r['rec']) for x in r['a']), '|', ' '.join('%+d' % (x - r['rec']) for x in r['b']), r['drops'], '|',
          r['reheat'] and r['reheat'] - r['rec'], '%+d' % r['best'], r['gain'], r['cpu'], r['tl'] or '')
print('total gain', sum(r['gain'] for r in rows), 'cpu', sum(r['cpu'] for r in rows))
