"""fleongg's experiment tables: start excess, repeats, run length, cooling traces. Data only. python3 -I fleo.py"""
import csv, json, os, sys, collections, statistics as S
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
X = os.path.join(ROOT, 'research/round15/jump/dl/ds_fleongg_v2/x/experiments')
puz = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
R = list(csv.DictReader(open(X + '/production_runs.csv')))
for r in R:
    r['s'] = int(r['start_length']); r['e'] = int(r['end_length']); r['rec'] = int(r['record_at_that_time']); r['sec'] = int(r['seconds'])
    r['ipt'] = r['rec'] / puz[r['id']]; r['exc'] = r['s'] / r['rec'] - 1; r['d'] = r['e'] - r['rec']; r['fam'] = fam[r['id']]
def tab(name, key, rows):
    g = collections.defaultdict(list)
    for r in rows: g[key(r)].append(r)
    print('--', name)
    for k in sorted(g):
        v = g[k]; cpu = sum(x['sec'] if x['sec'] > 3000 else 3300 for x in v) / 3600
        gain = sum(max(0, -x['d']) for x in v)
        print('  %-14s runs %3d  below %2d  tie %2d  gain %2d  cpuh %5.1f  gain/h %.3f  mean d %+.1f' % (
            k, len(v), sum(x['d'] < 0 for x in v), sum(x['d'] == 0 for x in v), gain, cpu, gain / cpu, S.mean(x['d'] for x in v)))
Z = [r for r in R if r['ipt'] < 5]
print('runs', len(R), 'zone<5', len(Z), 'distinct puzzles', len({r['id'] for r in R}))
eb = lambda r: 'exc<3' if r['exc'] < .03 else 'exc3-7' if r['exc'] < .07 else 'exc7-16' if r['exc'] < .16 else 'exc16-25' if r['exc'] < .25 else 'exc25+'
tab('start excess over record (ipt<5)', eb, Z)
tab('start excess (3.9-5)', eb, [r for r in Z if r['ipt'] >= 3.9])
tab('start excess (<3.9)', eb, [r for r in Z if r['ipt'] < 3.9])
tab('seconds', lambda r: r['sec'], Z)
tab('seconds x zone', lambda r: (r['sec'], '3.9-5' if r['ipt'] >= 3.9 else '<3.9'), Z)
ib = lambda r: '%.1f' % (int(r['ipt'] * 2.5) / 2.5)
tab('ipt bins of 0.4', ib, R)
tab('family (ipt<5)', lambda r: r['fam'], Z)
tab('family x zone', lambda r: (r['fam'][:5], '3.9-5' if r['ipt'] >= 3.9 else '<3.9'), Z)
tab('len (ipt<5)', lambda r: '<100' if r['rec'] < 100 else '100-129' if r['rec'] < 130 else '130-149' if r['rec'] < 150 else '150+', Z)
tab('targets', lambda r: '%02d' % (puz[r['id']] // 5 * 5), Z)
# repeats
g = collections.defaultdict(list)
for r in R: g[r['id']].append(r)
rep = {k: v for k, v in g.items() if len(v) > 1}
print('-- repeated puzzles', len(rep))
n1 = n2 = 0; first_gain = later_gain = 0; later_runs = 0
for k, v in sorted(rep.items()):
    v.sort(key=lambda r: r['finished'])
    print('  ', k, fam[k][:5], '%.2f' % v[0]['ipt'], ' | '.join('%s %s s%d e%d rec%d' % (r['finished'][11:], r['sec'], r['s'], r['e'], r['rec']) for r in v))
# does the start of a later run equal an earlier end?
# seeds at 40%
print('-- seeds_at_40pct')
rows = list(csv.DictReader(open(X + '/seeds_at_40pct.csv')))
for r in rows:
    a = sorted(int(x) for x in r['best_length_of_8_seeds_at_40pct'].split()); rec = int(r['record']); f = int(r['final_best'])
    r['a'] = a; r['rec'] = rec; r['f'] = f
print('  n', len(rows), 'final below rec', sum(r['f'] < r['rec'] for r in rows), 'tie', sum(r['f'] == r['rec'] for r in rows))
for lo, hi in ((-99, 0), (1, 2), (3, 5), (6, 99)):
    v = [r for r in rows if lo <= r['a'][0] - r['rec'] <= hi]
    if v: print('  best seed at cut - rec in [%d,%d]: n %d, final<rec %d, final==rec %d, mean drop cut->final %.2f, gain %d' % (
        lo, hi, len(v), sum(r['f'] < r['rec'] for r in v), sum(r['f'] == r['rec'] for r in v), S.mean(r['a'][0] - r['f'] for r in v), sum(max(0, r['rec'] - r['f']) for r in v)))
# cooling traces
print('-- cooling traces')
T = collections.defaultdict(list)
for r in csv.DictReader(open(X + '/cooling_traces.csv')):
    T[(r['id'], r['seed'])].append((float(r['progress']), float(r['s']), int(r['size']), int(r['shrunk'])))
print('  traces', len(T), 'puzzles', len({k[0] for k in T}))
fr = collections.Counter(); at = collections.defaultdict(list)
for k, v in T.items():
    v.sort(); fin = min(x[3] for x in v)
    first = min(x[0] for x in v if x[3] == fin); fr[round(first, 1)] += 1
    for p in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        cur = min(x[3] for x in v if x[0] <= p + 1e-9); at[p].append(cur - fin)
print('  progress at which the final best shrunk length first appears:', sorted(fr.items()))
for p in sorted(at): print('  at progress %.1f: mean (best so far - final) %.2f, share already final %.2f, s=%.3f' % (p, S.mean(at[p]), sum(x == 0 for x in at[p]) / len(at[p]), 10 ** (-2 * p)))
print('== fine ipt bins as in r1fit.py (fleongg production rows; one 25-min row = 0.92 CPU-h, a 96-min row = 1.6)')
fb = lambda r: 'a <2.8' if r['ipt'] < 2.8 else 'b 2.8-3.2' if r['ipt'] < 3.2 else 'c 3.2-3.9' if r['ipt'] < 3.9 else 'd 3.9-4.35' if r['ipt'] < 4.35 else 'e 4.35-4.6' if r['ipt'] < 4.6 else 'f 4.6-4.8' if r['ipt'] < 4.8 else 'g 4.8-5' if r['ipt'] < 5 else 'h 5-5.3' if r['ipt'] < 5.3 else 'i 5.3+'
tab('fine ipt', fb, R)
tab('fine ipt x family', lambda r: (fb(r), r['fam'][:5]), R)
# per puzzle (best over all its rows) by fine bin
g = collections.defaultdict(list)
for r in R: g[r['id']].append(r)
pp = collections.defaultdict(lambda: [0, 0, 0])
for k, v in g.items():
    b = (fb(v[0]), v[0]['fam'][:5]); first_rec = max(x['rec'] for x in v); best = min(x['e'] for x in v)
    pp[b][0] += 1; pp[b][1] += best < first_rec; pp[b][2] += max(0, first_rec - best)
print('-- per puzzle (all rows of a puzzle together, gain against the highest record listed)')
for b in sorted(pp): print('  ', b, 'puzzles %d improved %d gain %d' % tuple(pp[b]))
