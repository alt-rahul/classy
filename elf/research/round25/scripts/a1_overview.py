#!/usr/bin/env python3
"""Round 25 A1: what round 24 produced, by class, and the over-48 h rate re-examined."""
import sys, os, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
G = [r for r in rows if r['gap']]
print('all passes', len(rows), 'gap recipe', len(G), 'new since r24 data', sum(r['new'] for r in rows), 'new gap', sum(r['new'] for r in G))
print('profiles of new passes', collections.Counter(r['prof'] for r in rows if r['new']))
N = [r for r in G if r['new']]
def cls(r):
    if r['prev_same']:
        n = len(r['prev_same'])
        return 'repeat #%d on the same record' % (n + 1) if n < 3 else 'repeat #4+'
    if r['src'] == 'own': return 'own record, first follow-up'
    if r['age_h'] is None: return 'age?'
    a = r['age_h']
    b = '<12h' if a < 12 else '12-48h' if a < 48 else '>48h'
    return '%s first pass, %s' % (r['src'], b)
print('\n== passes launched after 27 Dec 12:17 (round 24 era), gap recipe')
by = collections.defaultdict(list)
for r in N: by[cls(r)].append(r)
for c in sorted(by): print(line(c, by[c]))
print(line('ALL new', N))
print('\n-- new passes: one line each')
for r in N:
    print('  %s %s v%d %s rec %d age %5.1f h %-8s prev_same %d starts %s a %s b %s best %s merged %d cpu %.1f [%s]' % (
        datetime.datetime.utcfromtimestamp(r['t_launch']).strftime('%d %H:%M'), r['kern'], r['v'], r['k'][-4:], r['record'], r['age_h'] or -1, r['src'],
        len(r['prev_same']), r['starts'], [x - r['record'] for x in r['a']], [x - r['record'] for x in r['b']], r['endgap'], r['merged'], r['cpu_h'], r['acct']))

print('\n== over-48 h records, gapstart gap passes (all data)')
O = [r for r in G if r['gapstart'] and r['age_h'] is not None and r['age_h'] >= 48]
print(line('>48h all', O))
for nm, f in (('  0 earlier long pass on the record', lambda r: not r['prev_same']), ('  1+ earlier long pass on the record', lambda r: r['prev_same']),
              ('  0 earlier long pass on the PUZZLE', lambda r: not r['prev_puz']), ('  1+ earlier long pass on the puzzle', lambda r: r['prev_puz']),
              ('  48-96 h', lambda r: r['age_h'] < 96), ('  96-240 h', lambda r: 96 <= r['age_h'] < 240), ('  240 h+', lambda r: r['age_h'] >= 240),
              ('  len < 100', lambda r: r['record'] < 100), ('  len 100-149', lambda r: 100 <= r['record'] < 150), ('  len 150-199', lambda r: 150 <= r['record'] < 200),
              ('  cut reached the record (gap 0)', lambda r: r['cutgap'] == 0), ('  cut +1', lambda r: r['cutgap'] == 1), ('  cut +2 or more', lambda r: r['cutgap'] is not None and r['cutgap'] >= 2),
              ('  launched 18-21 Dec', lambda r: r['t_launch'] < 1797897600), ('  launched 22-24 Dec', lambda r: 1797897600 <= r['t_launch'] < 1798156800), ('  launched 25 Dec on', lambda r: r['t_launch'] >= 1798156800)):
    print(line(nm, [r for r in O if f(r)]))
print('  wins:')
for r in O:
    if r['win']: print('   ', datetime.datetime.utcfromtimestamp(r['t_launch']).strftime('%d %b %H:%M'), r['k'], 'rec', r['record'], 'age %.0f h' % r['age_h'], 'prev_same', len(r['prev_same']), 'prev_puz', len(r['prev_puz']), 'cut', r['cutgap'], 'end', r['endgap'], 'merged', r['merged'], r['prof'], r['rec_tag'][:40])
print('  launch dates of >48h passes:', sorted(collections.Counter(datetime.datetime.utcfromtimestamp(r['t_launch']).strftime('%d') for r in O).items()))
print('  cut-gap distribution >48h:', sorted(collections.Counter(min(r['cutgap'], 6) for r in O if r['cutgap'] is not None).items()))
print('\n== reference: gapstart gap passes by age (all data, incl. round 24 era)')
GS = [r for r in G if r['gapstart'] and r['age_h'] is not None]
for nm, lo, hi in (('< 3 h', -9, 3), ('3-12 h', 3, 12), ('12-24 h', 12, 24), ('24-48 h', 24, 48), ('48-96 h', 48, 96), ('> 96 h', 96, 1e9)):
    s = [r for r in GS if lo <= r['age_h'] < hi]
    print(line(nm, s)); print(line('   first pass on the record only', [r for r in s if not r['prev_same']]))
