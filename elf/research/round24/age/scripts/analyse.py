#!/usr/bin/env python3
"""Tables for REPORT.md from passes.json (see build_table.py)."""
import json, collections, math, sys
OUT = '/home/user/classy/elf/research/round24/age'
R = json.load(open(OUT + '/passes.json'))
R.sort(key=lambda r: (r['t_launch'], r['t0'] or 0))
def src(t):
    t = t or ''
    if 'goodpjw2008' in t: return 'goodpjw'
    if t.startswith('pub'): return 'pub-other'
    return 'own'
def ageb(h): return '<3h' if h < 3 else '3-12h' if h < 12 else '12-48h' if h < 48 else '>48h'
# earlier passes: per puzzle
prev = collections.defaultdict(list)
for r in R:
    r['gap'] = r['T'] == 3600 and r['seeds'] == 8 and r['keep'] == 2 and r['cut'] == 0.4
    r['age'] = (r['t_launch'] - r['rec_t']) / 3600.0; r['ageb'] = ageb(r['age']); r['srcc'] = src(r['rec_tag'])
    r['win'] = int(r['best'] is not None and r['best'] < r['record']); r['kgain'] = max(0, r['record'] - (r['best'] or r['record']))
    r['dcut'] = (min(r['a']) - r['record']) if r['a'] else None
    r['dend'] = (r['best'] - r['record']) if r['best'] is not None else None
    r['gapstart'] = r['record'] in (r['starts'] or [])
    P = [p for p in prev[r['k']] if p['t_launch'] < r['t_launch']]
    r['n_long_ever'] = sum(1 for p in P if p['T'] >= 1200)             # earlier long passes on the puzzle, any record
    r['n_same'] = sum(1 for p in P if p['record'] == r['record'] and p['T'] >= 1200)   # earlier long passes on this record
    r['n_same_any'] = sum(1 for p in P if p['record'] == r['record'])
    r['prev_same'] = [p for p in P if p['record'] == r['record'] and p['gap']]
    r['lenb'] = '<100' if r['record'] < 100 else '100-149' if r['record'] < 150 else '150-199' if r['record'] < 200 else '200+'
    prev[r['k']].append(r)
G = [r for r in R if r['gap']]
def row(name, L):
    n = len(L); 
    if not n: return '| %s | 0 | | | | | | |' % name
    w = sum(r['win'] for r in L); kg = sum(r['kgain'] for r in L); m = sum(r['merged'] for r in L); c = sum(r['cpu_h'] for r in L)
    p = w / n; z = 1.64; lo = (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n); hi = (p + z*z/(2*n) + z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
    return '| %s | %d | %d | %.0f%% (%.0f-%.0f) | %d | %d | %.0f | %.3f | %.3f |' % (name, n, w, 100*p, 100*lo, 100*hi, kg, m, c, kg / c, m / c)
HDR = '| %s | passes | wins | win rate (90%% CI) | kernel gain | merged | CPU-h | kgain/CPU-h | merged/CPU-h |\n|---|---|---|---|---|---|---|---|---|'
def table(title, key, L=G, order=None):
    print('\n### ' + title); print(HDR % 'bucket')
    ks = collections.defaultdict(list)
    for r in L: ks[key(r)].append(r)
    for k in (order or sorted(ks, key=str)):
        if k in ks: print(row(str(k), ks[k]))
AO = ['<3h', '3-12h', '12-48h', '>48h']
print('gap passes', len(G), 'all slowcool passes', len(R))
table('All gap-recipe passes by record age at kernel launch', lambda r: r['ageb'], order=AO)
table('By record source', lambda r: r['srcc'])
table('Age x source', lambda r: (r['ageb'], r['srcc']), order=[(a, s) for a in AO for s in ('goodpjw', 'pub-other', 'own')])
table('By earlier long (T>=1200) passes on the same record', lambda r: min(r['n_same'], 3))
table('By earlier long passes on the puzzle, any record', lambda r: min(r['n_long_ever'], 4))
table('Start type (record among the starts = gapstart)', lambda r: 'gapstart' if r['gapstart'] else 'farstart')
table('Age x earlier-long-passes-on-record (0 / 1+)', lambda r: (r['ageb'], min(r['n_same'], 1)), order=[(a, s) for a in AO for s in (0, 1)])
table('Age x first-ever long pass on the puzzle (ever0) or not', lambda r: (r['ageb'], 'ever0' if r['n_long_ever'] == 0 else 'ever1+'), order=[(a, s) for a in AO for s in ('ever0', 'ever1+')])
table('Length bucket', lambda r: r['lenb'])
table('Era (launch date)', lambda r: __import__('datetime').datetime.utcfromtimestamp(r['t_launch']).strftime('%m-%d'))
late = [r for r in G if r['t_launch'] >= 1798000000 - 0 and r['gapstart'] and r['n_long_ever'] >= 1]
G2 = [r for r in G if r['gapstart']]
table('GAPSTART only: age', lambda r: r['ageb'], L=G2, order=AO)
table('GAPSTART only: age x source', lambda r: (r['ageb'], r['srcc']), L=G2, order=[(a, s) for a in AO for s in ('goodpjw', 'pub-other', 'own')])
table('GAPSTART only: age x earlier long passes on this record', lambda r: (r['ageb'], min(r['n_same'], 2)), L=G2, order=[(a, s) for a in AO for s in (0, 1, 2)])
table('GAPSTART, finer age', lambda r: ('a<1.5h' if r['age'] < 1.5 else 'b1.5-3h' if r['age'] < 3 else 'c3-6h' if r['age'] < 6 else 'd6-12h' if r['age'] < 12 else 'e12-24h' if r['age'] < 24 else 'f24-48h' if r['age'] < 48 else 'g48-168h' if r['age'] < 168 else 'h>168h'), L=G2)
# Q2
table('Q2: min seed at the 40% cut minus record (all gap passes)', lambda r: max(-2, min(r['dcut'], 4)))
table('Q2: same, gapstart only', lambda r: max(-2, min(r['dcut'], 4)), L=G2)
table('Q2: B phase ran (kept>0) with min cut == record', lambda r: 'B, cut==rec' if r['kept'] and r['dcut'] == 0 else 'B, cut<rec' if r['kept'] else 'no B')
# second pass
print('\n### Q2: second gap pass on the same record, by result of the pass before (dend = best - record)')
print(HDR % 'previous pass ended at')
ks = collections.defaultdict(list)
for r in G:
    if r['prev_same']:
        p = r['prev_same'][-1]; ks[('prev end +%d' % min(p['dend'], 3)) if p['dend'] >= 0 else 'prev won (dup run)'].append(r)
for k in sorted(ks): print(row(k, ks[k]))
ks = collections.defaultdict(list)
print('\n### Q2: same, by previous pass min cut - record'); print(HDR % 'previous cut')
for r in G:
    if r['prev_same']:
        p = r['prev_same'][-1]
        if p['dend'] >= 0: ks['prev cut +%d' % min(p['dcut'], 3)].append(r)
for k in sorted(ks): print(row(k, ks[k]))
ks = collections.defaultdict(list)
print('\n### second-pass x age of record at the second pass'); print(HDR % 'age')
for r in G:
    if r['prev_same'] and r['prev_same'][-1]['dend'] >= 0: ks[r['ageb']].append(r)
for k in AO:
    if k in ks: print(row(k, ks[k]))
# first pass end distribution
table('First gap pass on a record (n_same==0, gapstart): where it ended', lambda r: 'end %+d' % max(-1, min(r['dend'], 4)), L=[r for r in G2 if not r['prev_same']])
# other recipes
table('All slowcool recipes (T, seeds, keep)', lambda r: (r['T'], r['seeds'], r['keep'], 'cpu' if r['workers'] == 4 else 'tpu'), L=R)
table('T3600 x16/x64 seeds by age', lambda r: (r['seeds'], r['ageb']), L=[r for r in R if r['T'] == 3600 and r['seeds'] > 8])
table('Follow-up on own fresh records (own, gapstart): by age', lambda r: r['ageb'], L=[r for r in G2 if r['srcc'] == 'own'], order=AO)
table('goodpjw records by era', lambda r: __import__('datetime').datetime.utcfromtimestamp(r['t_launch']).strftime('%m-%d') + ' ' + r['ageb'], L=[r for r in G if r['srcc'] == 'goodpjw'])
json.dump([{k: v for k, v in r.items() if k != 'prev_same'} for r in R], open(OUT + '/passes_feat.json', 'w'))
