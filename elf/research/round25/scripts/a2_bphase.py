#!/usr/bin/env python3
"""Round 25 A2: the B phase per kept seed (cut value -> end value), ties at the record, record-start vs other-start seeds,
T and seed-count variants."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
G = [r for r in rows if r['gap']]
def ageb(r):
    a = r['age_h']
    return '?' if a is None else '<12h' if a < 12 else '12-48h' if a < 48 else '>48h'
print('== B phase per kept seed, gap recipe: cut value minus record -> end value minus record; B cost 0.6 h per seed')
for nm, sel in (('gapstart, record < 12 h', lambda r: r['gapstart'] and ageb(r) == '<12h'), ('gapstart, record 12-48 h', lambda r: r['gapstart'] and ageb(r) == '12-48h'),
                ('gapstart, record > 48 h', lambda r: r['gapstart'] and ageb(r) == '>48h'), ('far start (18-21 Dec)', lambda r: not r['gapstart'])):
    tab = collections.defaultdict(lambda: [0, 0, 0, 0, 0])   # cutgap -> seeds, improved vs cut, below record, new instructions below min(record, pass cut min), sum delta
    for r in G:
        if not sel(r): continue
        am = {str(s): L for s, L, _ in r['a_seed']}
        cm = min(r['a']) if r['a'] else None
        for s, L in r['b_seed'].items():
            if s not in am: continue
            g = am[s] - r['record']; t = tab[max(-1, min(g, 4))]
            t[0] += 1; t[1] += L < am[s]; t[2] += L < r['record']; t[4] += am[s] - L
        # instructions the B phase added beyond what the cut already had (pass level)
        if r['b'] and cm is not None:
            add = max(0, min(cm, r['record']) - min(r['b']))
            kept_g = min(am[s] for s in r['b_seed'] if s in am) - r['record'] if any(s in am for s in r['b_seed']) else None
            if kept_g is not None: tab[max(-1, min(kept_g, 4))][3] += add
    print(' ', nm)
    for g in sorted(tab):
        t = tab[g]; h = 0.6 * t[0]
        print('    cut %s: B seeds %3d, shorter than at the cut %3d (%2.0f%%), below the record %3d, instructions B added below min(record, cut) %2d, B CPU-h %5.1f -> %.3f per CPU-h' % (
            {-1: '<= -1', 4: '>= +4'}.get(g, '%+d' % g), t[0], t[1], 100.0 * t[1] / t[0], t[2], t[3], h, t[3] / h))

print('\n== r24 recipe (resume_above 0): passes whose best cut was +1 (no B phase run)')
n1 = [r for r in G if r['new'] and r['cutgap'] == 1]
print('  ', len(n1), 'passes;', sum(sum(1 for x in r['a'] if x - r['record'] == 1) for r in n1), 'seeds at +1;', [r['k'][-4:] for r in n1])
print('== how many seeds at or below the record at the cut vs keep 2 (gapstart, record < 48 h)')
c = collections.Counter()
for r in G:
    if r['gapstart'] and ageb(r) in ('<12h', '12-48h'):
        c[sum(1 for x in r['a'] if x <= r['record'])] += 1
print('  seeds <= record at cut -> passes:', sorted(c.items()))
# does the third-best seed matter? passes with >= 3 seeds at <= record: what did B (2 seeds) do
for r in G:
    if r['gapstart'] and sum(1 for x in r['a'] if x <= r['record']) >= 3 and ageb(r) != '>48h':
        print('   ', r['k'][-4:], 'rec', r['record'], ageb(r), 'a', [x - r['record'] for x in r['a']], 'b', [x - r['record'] for x in r['b']], 'new' if r['new'] else '')

print('\n== ties: passes that ended exactly at the record (gapstart gap passes) and what the next pass on that record did')
T = [r for r in G if r['gapstart'] and r['endgap'] == 0]
print('  passes ending at the record:', len(T), 'by age', collections.Counter(ageb(r) for r in T))
tie_src = collections.Counter()
for r in T:
    for s, L, si in r['a_seed']:
        if L == r['record'] and si is not None:
            tie_src['record start' if r['starts'][si] == r['record'] else 'other start'] += 1
print('  seeds AT the record at the cut, by start (passes with per-seed start data):', dict(tie_src))
nxt = collections.defaultdict(list)
byk = collections.defaultdict(list)
for r in G:
    if r['gapstart']: byk[(r['k'], r['record'])].append(r)
for key, L in byk.items():
    for i in range(1, len(L)):
        p, q = L[i - 1], L[i]
        e = p['endgap']; nxt[(ageb(q), 'prev ended at the record' if e == 0 else 'prev ended +1' if e == 1 else 'prev ended +2 or more')].append(q)
for kk in sorted(nxt): print(line('  next pass, record %s, %s' % kk, nxt[kk]))

print('\n== record-start vs other-start seeds, record < 48 h, passes with per-seed start data (below the record at the cut)')
for nm, sel in (('round 24 era (6 + 2)', lambda r: r['new']), ('before round 24 (4 + 4 and 16-seed)', lambda r: not r['new'])):
    cnt = collections.Counter()
    for r in rows:
        if not (r['gapstart'] and r['T'] == 3600 and ageb(r) in ('<12h', '12-48h') and sel(r)): continue
        for s, L, si in r['a_seed']:
            if si is None or si >= len(r['starts']): continue
            w = 'rec' if r['starts'][si] == r['record'] else 'oth'
            cnt[w + ' seeds'] += 1; cnt[w + ' below'] += L < r['record']; cnt[w + ' at'] += L == r['record']; cnt[w + ' +1'] += L == r['record'] + 1
    print('  ', nm, dict(cnt))

print('\n== T and seed-count variants on gapstart records < 48 h (any recipe)')
by = collections.defaultdict(list)
for r in rows:
    if r['gapstart'] and ageb(r) in ('<12h', '12-48h'): by[(r['T'] // 600 * 600, r['seeds'], r['keep'], r['cut'])].append(r)
for kk in sorted(by): print(line('  T %d-%d seeds %d keep %d cut %.1f' % (kk[0], kk[0] + 599, kk[1], kk[2], kk[3]), by[kk]))
print('\n== same, all gapstart ages')
by = collections.defaultdict(list)
for r in rows:
    if r['gapstart']: by[(r['T'] // 1200 * 1200, r['seeds'])].append(r)
for kk in sorted(by): print(line('  T %d-%d seeds %d' % (kk[0], kk[0] + 1199, kk[1]), by[kk]))
