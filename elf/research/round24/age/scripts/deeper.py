#!/usr/bin/env python3
"""Seed-level and follow-up analyses (run after analyse.py)."""
import json, collections, datetime, math, random
OUT = '/home/user/classy/elf/research/round24/age'
R = json.load(open(OUT + '/passes_feat.json'))
G = [r for r in R if r['gap']]; G2 = [r for r in G if r['gapstart']]
def rate(L, name):
    n = len(L); w = sum(r['win'] for r in L); kg = sum(r['kgain'] for r in L); m = sum(r['merged'] for r in L); c = sum(r['cpu_h'] for r in L)
    print('%-58s n=%3d wins=%2d (%4.1f%%) kgain=%2d merged=%2d cpu=%5.0f kgain/h=%.3f merged/h=%.3f' % (name, n, w, 100.0 * w / max(n, 1), kg, m, c, kg / max(c, 1e-9), m / max(c, 1e-9)))
print('== B phase contribution')
L = [r for r in G if r['kept'] and r['dcut'] < 0]
print('cut<rec: n', len(L), 'gain at cut', sum(-r['dcut'] for r in L), 'final gain', sum(r['kgain'] for r in L), 'B added on', sum(1 for r in L if r['kgain'] > -r['dcut']))
L = [r for r in G if r['kept'] and r['dcut'] == 0]
print('cut==rec: n', len(L), 'wins', sum(r['win'] for r in L), 'gain', sum(r['kgain'] for r in L), 'cpu', sum(r['cpu_h'] for r in L), 'B-only cpu ~', sum(r['cpu_h'] - 3.2 for r in L))
print('B cpu on cut<rec ~', sum(r['cpu_h'] - 3.2 for r in G if r['kept'] and r['dcut'] < 0))
print('== seed level, gapstart, by age/source: share of seeds below / at record at the cut, by start (0 = previous record / record+1 start, 1 = record start)')
for nm, f in [('<12h pub-other', lambda r: r['age'] < 12 and r['srcc'] == 'pub-other'), ('<12h goodpjw', lambda r: r['age'] < 12 and r['srcc'] == 'goodpjw'), ('<12h own', lambda r: r['age'] < 12 and r['srcc'] == 'own'),
              ('12-48h', lambda r: 12 <= r['age'] < 48), ('>48h', lambda r: r['age'] >= 48)]:
    c = collections.Counter()
    for r in G2:
        if not f(r): continue
        for s, l, st in r['a_seed']:
            c[(st, 'n')] += 1; c[(st, 'below')] += l < r['record']; c[(st, 'at')] += l == r['record']
    print(nm, {st: '%d seeds, %.1f%% below, %.1f%% at' % (c[(st, 'n')], 100.0 * c[(st, 'below')] / max(1, c[(st, 'n')]), 100.0 * c[(st, 'at')] / max(1, c[(st, 'n')])) for st in (0, 1, None) if c[(st, 'n')]})
print('== number of seeds below the record at the cut (gapstart, age<12h, not own):', sorted(collections.Counter(sum(1 for s, l, st in r['a_seed'] if l < r['record']) for r in G2 if r['age'] < 12 and r['srcc'] != 'own').items()))
print('== same, all gapstart:', sorted(collections.Counter(sum(1 for s, l, st in r['a_seed'] if l < r['record']) for r in G2).items()))
print('== split-half proxy for a second pass: half A = 2 seeds per start, half B = the other 4; P(B has a seed below record | min of A - record)')
random.seed(1)
for nm, f in [('gapstart age<12h', lambda r: r['age'] < 12), ('gapstart age<48h', lambda r: r['age'] < 48), ('gapstart >48h', lambda r: r['age'] >= 48)]:
    c = collections.defaultdict(lambda: [0, 0])
    for r in G2:
        if not f(r) or len(r['a_seed']) != 8: continue
        for rep in range(200):
            by = collections.defaultdict(list)
            for s, l, st in r['a_seed']: by[st].append(l)
            A, B = [], []
            for st, v in by.items():
                random.shuffle(v); h = len(v) // 2; A += v[:h]; B += v[h:]
            d = min(A) - r['record']; k = 'A below' if d < 0 else 'A +0' if d == 0 else 'A +1' if d == 1 else 'A +2' if d == 2 else 'A +3..'
            c[k][0] += 1; c[k][1] += min(B) < r['record']
    print(nm, {k: '%.1f%% (n~%d)' % (100.0 * v[1] / v[0], v[0] / 200) for k, v in sorted(c.items())})
print('== direct: a later gap pass on the same record after a gapstart pass that did not win')
byk = collections.defaultdict(list)
for r in G: byk[(r['k'], r['record'])].append(r)
rep = collections.defaultdict(list)
for key, L in byk.items():
    for i, r in enumerate(L[1:], 1):
        p = L[i - 1]
        if p['win']: continue
        kind = ('prev gapstart' if p['gapstart'] else 'prev farstart') + ' -> ' + ('gapstart' if r['gapstart'] else 'farstart')
        rep[kind].append(r)
        rep[kind + ', prev cut %s' % ('<=+1' if p['dcut'] <= 1 else '>=+2')].append(r)
        if r['age'] < 48: rep[kind + ', age<48h'].append(r)
for k in sorted(rep): rate(rep[k], k)
print('== follow-up pass on our own new record (any 3600 s recipe incl. 16 seeds), by era and by size of the win that set it')
T = [r for r in R if r['T'] == 3600 and r['srcc'] == 'own' and r['gapstart'] and 'slowcool' in (r['rec_tag'] or '') and r['n_same'] == 0]
rate(T, 'all first follow-ups on own slowcool records')
for era, f in [('launch <= 19 Dec', lambda r: r['t_launch'] < 1797724800), ('20-21 Dec', lambda r: 1797724800 <= r['t_launch'] < 1797897600), ('22 Dec on', lambda r: r['t_launch'] >= 1797897600)]:
    rate([r for r in T if f(r)], '  ' + era)
rate([r for r in T if r['seeds'] == 8], '  8 seeds'); rate([r for r in T if r['seeds'] == 16], '  16 seeds')
rate([r for r in T if r['age'] < 12], '  age < 12 h'); rate([r for r in T if r['age'] >= 12], '  age >= 12 h')
# the win that set the record: find the pass (any) on same puzzle with best == this record and win
for r in T:
    w = [p for p in R if p['k'] == r['k'] and p['win'] and p['best'] == r['record'] and p['t_launch'] < r['t_launch']]
    r['setgain'] = w[-1]['kgain'] if w else None; r['setnbelow'] = sum(1 for s, l, st in w[-1]['a_seed'] if l < w[-1]['record']) if w else None
    r['setold'] = (w[-1]['age'] if w else None)
rate([r for r in T if r['setgain'] == 1], '  record set by a win of 1'); rate([r for r in T if (r['setgain'] or 0) >= 2], '  record set by a win of 2+'); rate([r for r in T if r['setgain'] is None], '  setter not in data')
rate([r for r in T if r['setnbelow'] == 1], '  setter had 1 seed below at cut'); rate([r for r in T if (r['setnbelow'] or 0) >= 2], '  setter had 2+ seeds below at cut')
rate([r for r in T if r['setold'] is not None and r['setold'] < 48], '  setter itself ran on a record < 48 h old'); rate([r for r in T if r['setold'] is not None and r['setold'] >= 48], '  setter ran on a record >= 48 h old')
print('== fresh (<12 h) gapstart by length and source')
for lb in ('<100', '100-149', '150-199', '200+'):
    rate([r for r in G2 if r['age'] < 12 and r['lenb'] == lb and r['srcc'] == 'pub-other'], 'pub-other ' + lb)
    rate([r for r in G2 if r['age'] < 12 and r['lenb'] == lb and r['srcc'] == 'goodpjw'], 'goodpjw ' + lb)
print('== fresh pub-other gapstart by owner')
c = collections.defaultdict(list)
for r in G2:
    if r['age'] < 12 and r['srcc'] != 'own': c[(r['rec_tag'] or '').split('/')[0]].append(r)
for k in sorted(c): rate(c[k], k)
print('== pub-other gapstart <12h: by earlier long passes on the puzzle (any record)')
for n in (0, 1, 2, 3):
    rate([r for r in G2 if r['age'] < 12 and r['srcc'] == 'pub-other' and min(r['n_long_ever'], 3) == n], 'ever=%d' % n)
print('== Fisher-ish: gapstart pub (not own) <12h vs 12-48h vs >48h'); 
for nm, f in [('<12h', lambda r: r['age'] < 12), ('12-48h', lambda r: 12 <= r['age'] < 48), ('>48h', lambda r: r['age'] >= 48)]: rate([r for r in G2 if f(r) and r['srcc'] != 'own'], nm)
print('== gapstart since 22 Dec only (the gap recipe proper: starts = previous record + record)')
L = [r for r in G2 if r['t_launch'] >= 1797897600]
for nm, f in [('<3h', lambda r: r['age'] < 3), ('3-12h', lambda r: 3 <= r['age'] < 12), ('12-48h', lambda r: 12 <= r['age'] < 48), ('>48h', lambda r: r['age'] >= 48)]:
    for s in ('pub-other', 'goodpjw', 'own'): rate([r for r in L if f(r) and r['srcc'] == s], nm + ' ' + s)
