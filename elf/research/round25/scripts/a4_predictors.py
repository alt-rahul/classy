#!/usr/bin/env python3
"""Round 25 A4: predictors of a win for passes on records under 48 h (gapstart, gap recipe): size of the drop that set
the record, earlier slowcool win on the same puzzle, previous pass end gap, record source, length; repeats pooled."""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
hist = json.load(open(HERE + '/hist_cache.json'))
G = [r for r in rows if r['gap'] and r['gapstart'] and r['age_h'] is not None]
won_before = collections.defaultdict(int)
allr = sorted(rows, key=lambda r: r['t_launch'])
for r in allr:
    r['puz_won_before'] = won_before[r['k']]
    hh = hist.get(r['k'], [])
    prev = next((e[1] for e in reversed(hh) if e[1] is not None and e[1] > r['record']), None)
    r['drop'] = None if prev is None else prev - r['record']
for r in allr:   # second loop so that a pass does not see its own win
    pass
seen = collections.defaultdict(int)
for r in allr:
    r['puz_won_before'] = seen[r['k']]
    if r['win']: seen[r['k']] += 1
F = [r for r in G if r['age_h'] < 48]
F1 = [r for r in F if not r['prev_same']]
print('== first pass on a record under 48 h (gapstart, gap recipe)')
print(line('all', F1))
for nm, f in (('drop 1 (record set by -1)', lambda r: r['drop'] == 1), ('drop 2', lambda r: r['drop'] == 2), ('drop 3+', lambda r: r['drop'] is not None and r['drop'] >= 3),
              ('puzzle had an earlier slowcool win', lambda r: r['puz_won_before'] > 0), ('puzzle had no earlier slowcool win', lambda r: r['puz_won_before'] == 0),
              ('public record', lambda r: r['src'] == 'pub'), ('goodpjw record', lambda r: r['src'] == 'goodpjw'), ('own record', lambda r: r['src'] == 'own'),
              ('own record, since 22 Dec', lambda r: r['src'] == 'own' and r['t_launch'] >= 1797897600),
              ('len < 100', lambda r: r['record'] < 100), ('len 100-149', lambda r: 100 <= r['record'] < 150), ('len 150-199', lambda r: 150 <= r['record'] < 200),
              ('age < 12 h', lambda r: r['age_h'] < 12), ('age 12-24 h', lambda r: 12 <= r['age_h'] < 24), ('age 24-48 h', lambda r: r['age_h'] >= 24),
              ('launched before 22 Dec', lambda r: r['t_launch'] < 1797897600), ('launched 22-26 Dec', lambda r: 1797897600 <= r['t_launch'] < 1798329600), ('launched 27 Dec on', lambda r: r['t_launch'] >= 1798329600)):
    print(line('  ' + nm, [r for r in F1 if f(r)]))
print('  public records only, by drop:')
for nm, f in (('drop 1', lambda r: r['drop'] == 1), ('drop 2+', lambda r: r['drop'] is not None and r['drop'] >= 2)):
    print(line('    ' + nm, [r for r in F1 if r['src'] != 'own' and f(r)]))
print('\n== repeat passes (an earlier long pass on the same record did not win), record under 48 h')
R = [r for r in F if r['prev_same']]
print(line('all repeats', R))
for nm, f in (('second pass', lambda r: len(r['prev_same']) == 1), ('third pass or later', lambda r: len(r['prev_same']) >= 2),
              ('age < 12 h', lambda r: r['age_h'] < 12), ('age 12-48 h', lambda r: r['age_h'] >= 12),
              ('best earlier end at the record', lambda r: min(p['endgap'] for p in r['prev_same'] if p['endgap'] is not None) == 0),
              ('best earlier end +1', lambda r: min(p['endgap'] for p in r['prev_same'] if p['endgap'] is not None) == 1),
              ('best earlier end +2', lambda r: min(p['endgap'] for p in r['prev_same'] if p['endgap'] is not None) == 2),
              ('best earlier end +3 or more', lambda r: min(p['endgap'] for p in r['prev_same'] if p['endgap'] is not None) >= 3),
              ('drop 1', lambda r: r['drop'] == 1), ('drop 2+', lambda r: r['drop'] is not None and r['drop'] >= 2),
              ('puzzle had an earlier slowcool win', lambda r: r['puz_won_before'] > 0)):
    print(line('  ' + nm, [r for r in R if f(r)]))
print('\n== daily supply: first passes on records under 12 h by launch day')
import time
by = collections.defaultdict(list)
for r in F1:
    if r['age_h'] < 12: by[time.strftime('%d %b', time.gmtime(r['t_launch']))].append(r)
for d in sorted(by, key=lambda d: by[d][0]['t_launch']): print(line('  ' + d, by[d]))
