#!/usr/bin/env python3
"""Which start wins, and the census of candidates in the current store (run after analyse.py)."""
import json, collections, datetime, time, sys
OUT = '/home/user/classy/elf/research/round24/age'
R = json.load(open(OUT + '/passes_feat.json')); hist = json.load(open(OUT + '/hist_cache.json'))
G = [r for r in R if r['gap']]; G2 = [r for r in G if r['gapstart']]
print('== start programs: starts[0] vs starts[1] (the record) in gapstart passes; src text of a few')
for r in G2[-3:]: print('  ', r['k'], r['starts'], r['src'])
def bystart(L, nm):
    c = collections.Counter(); n4 = collections.Counter()
    for r in L:
        idx_rec = [i for i, s in enumerate(r['starts']) if s == r['record']]
        if len(r['starts']) != 2 or not idx_rec: continue
        ir = idx_rec[-1]
        br = sum(1 for s, l, st in r['a_seed'] if st == ir and l < r['record']); bo = sum(1 for s, l, st in r['a_seed'] if st == 1 - ir and l < r['record'])
        c['passes'] += 1; c['rec-start below'] += br > 0; c['other-start below'] += bo > 0; c['both'] += br > 0 and bo > 0; c['any'] += (br + bo) > 0
        c['seeds rec'] += sum(1 for s, l, st in r['a_seed'] if st == ir); c['seeds other'] += sum(1 for s, l, st in r['a_seed'] if st == 1 - ir)
        c['below rec'] += br; c['below other'] += bo; n4[br] += 1
        c['gap>1'] += abs(r['starts'][0] - r['starts'][1]) > 1
    print(nm, dict(c), 'rec-start seeds below per pass:', sorted(n4.items()))
bystart([r for r in G2 if r['age'] < 12 and r['srcc'] == 'pub-other'], '<12h pub-other')
bystart([r for r in G2 if r['age'] < 12 and r['srcc'] == 'goodpjw'], '<12h goodpjw')
bystart([r for r in G2 if r['age'] < 12 and r['srcc'] == 'own'], '<12h own')
bystart([r for r in G2 if r['age'] < 12 and r['srcc'] != 'own' and r['t_launch'] >= 1797897600], '<12h pub all, since 22 Dec')
bystart([r for r in G2 if 12 <= r['age'] < 48], '12-48h')
bystart([r for r in G2 if r['age'] >= 48], '>48h')
# ---- census ------------------------------------------------------------------------------------------------------
now = max(r['t_harv'] or 0 for r in R); print('\n== census of the current store at', datetime.datetime.utcfromtimestamp(now).strftime('%d %b %H:%M'), 'UTC (last harvest in the data)')
best = json.load(open('/home/user/classy/elf/store/best.json'))
def src(t):
    t = t or ''
    return 'goodpjw' if 'goodpjw2008' in t else 'pub-other' if t.startswith('pub') else 'own'
byk = collections.defaultdict(list)
for r in R: byk[r['k']].append(r)
cand = []
for k, v in best.items():
    L = v['len']; hh = hist[k]; e = [x for x in hh if x[1] == L]
    if not e: continue
    age = (now - e[0][0]) / 3600.0
    P = [r for r in byk[k] if r['record'] == L and r['T'] >= 1200]
    last = P[-1] if P else None
    cand.append(dict(k=k, len=L, age=age, src=src(v.get('tag')), tag=(v.get('tag') or '')[:50], n=len(P), ngap=sum(1 for r in P if r['gapstart'] and r['T'] == 3600),
                     lastcut=min((r['dcut'] for r in P if r['dcut'] is not None), default=None), ever=sum(1 for r in byk[k] if r['T'] >= 1200)))
json.dump(cand, open(OUT + '/census.json', 'w'))
def show(nm, f, lst=True):
    L = sorted([c for c in cand if f(c)], key=lambda c: c['age'])
    print('%-70s %d' % (nm, len(L)))
    if lst:
        for c in L[:40]: print('     %s len %d age %.1f h %s passes-on-record %d best-cut %s  %s' % (c['k'], c['len'], c['age'], c['src'], c['n'], c['lastcut'], c['tag']))
inc = lambda c: c['len'] < 200
show('A own records < 72 h, no long pass on them, len < 200', lambda c: inc(c) and c['src'] == 'own' and c['age'] < 72 and c['n'] == 0)
show('A2 own records < 72 h, no long pass, len >= 200', lambda c: not inc(c) and c['src'] == 'own' and c['age'] < 72 and c['n'] == 0)
show('B goodpjw records < 12 h, no pass, len < 150', lambda c: c['len'] < 150 and c['src'] == 'goodpjw' and c['age'] < 12 and c['n'] == 0)
show('B2 goodpjw records < 12 h, no pass, len 150-199', lambda c: 150 <= c['len'] < 200 and c['src'] == 'goodpjw' and c['age'] < 12 and c['n'] == 0)
show('B3 goodpjw records 12-48 h, no pass, len < 150', lambda c: c['len'] < 150 and c['src'] == 'goodpjw' and 12 <= c['age'] < 48 and c['n'] == 0)
show('B4 goodpjw records 12-48 h, no pass, len 150-199', lambda c: 150 <= c['len'] < 200 and c['src'] == 'goodpjw' and 12 <= c['age'] < 48 and c['n'] == 0, lst=False)
show('C pub-other < 12 h, no pass in the data, len < 200', lambda c: inc(c) and c['src'] == 'pub-other' and c['age'] < 12 and c['n'] == 0)
show('C2 pub-other < 12 h, no pass, len >= 200', lambda c: not inc(c) and c['src'] == 'pub-other' and c['age'] < 12 and c['n'] == 0)
show('D pub < 24 h, exactly one pass, best cut <= +1 (second-pass candidates)', lambda c: c['src'] != 'own' and c['age'] < 24 and c['n'] == 1 and c['lastcut'] is not None and c['lastcut'] <= 1)
show('D2 pub < 24 h, one pass, best cut >= +2', lambda c: c['src'] != 'own' and c['age'] < 24 and c['n'] == 1 and c['lastcut'] is not None and c['lastcut'] >= 2)
show('E pub-other 12-48 h, no pass, len < 200', lambda c: inc(c) and c['src'] == 'pub-other' and 12 <= c['age'] < 48 and c['n'] == 0)
show('F any record 48 h+, len < 200, no long pass ever on the puzzle', lambda c: inc(c) and c['age'] >= 48 and c['ever'] == 0, lst=False)
show('G any record 48 h+, len < 200, no long pass on this record', lambda c: inc(c) and c['age'] >= 48 and c['n'] == 0, lst=False)
show('H len >= 200, record < 48 h, no pass', lambda c: not inc(c) and c['age'] < 48 and c['n'] == 0, lst=False)
