#!/usr/bin/env python3
"""Round 25 A6: checks behind the recipe options: length x era on fresh records, earlier-win puzzles without own records,
seeds at or below the record that keep 2 left unresumed, far-start -> record-start evidence for a changed start."""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
seen = collections.defaultdict(int)
for r in rows:
    r['pwb'] = seen[r['k']]
    if r['win']: seen[r['k']] += 1
G = [r for r in rows if r['gap'] and r['gapstart'] and r['age_h'] is not None]
F1 = [r for r in G if r['age_h'] < 48 and not r['prev_same']]
E = 1797897600   # 22 Dec 00:00 UTC
print('== first pass, record < 48 h: length x era')
for era, f in (('before 22 Dec', lambda r: r['t_launch'] < E), ('22 Dec on', lambda r: r['t_launch'] >= E)):
    for nm, g in (('len < 100', lambda r: r['record'] < 100), ('len 100-149', lambda r: 100 <= r['record'] < 150), ('len 150-199', lambda r: 150 <= r['record'] < 200)):
        print(line('  %s, %s' % (era, nm), [r for r in F1 if f(r) and g(r)]))
print('== first pass, record < 48 h, public and goodpjw records only, 22 Dec on: puzzle won by slowcool before?')
P = [r for r in F1 if r['src'] != 'own' and r['t_launch'] >= E]
print(line('  earlier slowcool win on the puzzle', [r for r in P if r['pwb']])); print(line('  none', [r for r in P if not r['pwb']]))
print('== seeds at or below the record at the cut that keep 2 did not resume (gapstart gap passes, record < 48 h)')
n_at = n_below = 0; ps = 0
for r in G:
    if r['age_h'] >= 48: continue
    le = sorted(x - r['record'] for x in r['a'] if x <= r['record'])
    if len(le) > 2:
        ps += 1; rest = le[2:]; n_at += sum(1 for x in rest if x == 0); n_below += sum(1 for x in rest if x < 0)
tot = sum(1 for r in G if r['age_h'] < 48)
print('  %d of %d passes had 3+ such seeds; unresumed: %d at the record, %d below it; B cost %.1f CPU-h' % (ps, tot, n_at, n_below, 0.6 * (n_at + n_below)))
print('  measured B outcome on resumed seeds, record < 48 h: at the record 6 of 46 went below (13%), below the record 1 of 44 went further')
print('== old records (> 48 h): did a changed start program matter? next pass on the same record after a failed pass')
by = collections.defaultdict(list)
for r in rows:
    if r['T'] < 3600 or r['age_h'] is None or r['age_h'] < 48 or not r['prev_same']: continue
    p = r['prev_same'][-1]
    by[('prev ' + ('record start' if p['gapstart'] else 'far start'), 'this ' + ('record start' if r['gapstart'] else 'far start'))].append(r)
for kk in sorted(by): print(line('  %s -> %s' % kk, by[kk]))
