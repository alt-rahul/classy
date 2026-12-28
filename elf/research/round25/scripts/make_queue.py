#!/usr/bin/env python3
"""Round 25: proposed queues (keys + one-line reasons only; the main session builds the real queue files with programs).
Reads census.json, pool_ties.json and passes.json. Does not know which kernels are running: check before queuing."""
import sys, os, json, collections, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
cen = json.load(open(HERE + '/census.json'))['classes']
ties = json.load(open(HERE + '/pool_ties.json'))
ELF = os.path.dirname(os.path.dirname(HERE))
best = json.load(open(ELF + '/store/best.json'))
last = {}; npass = collections.Counter()
for r in rows:
    if r['T'] >= 1200 and r['record'] == best[r['k']]['len']:
        npass[r['k']] += 1
        if r['endgap'] is not None: last[r['k']] = min(last.get(r['k'], 99), r['endgap'])
# lineage entries per puzzle at record length, lowest overlap first
pool = collections.defaultdict(list)
for ln in open(ELF + '/store/lineage_pool.jsonl'):
    e = json.loads(ln); k = e['k']
    if len(e['p']) == best[k]['len'] and e['p'] != best[k]['prog']: pool[k].append((float(e.get('ov') or 0), e['lid'], e.get('src')))
Q = {}
# A. tie-start test on old records of 100-149
A = []
for k, L, age, n, srcs, ovs, tag in ties:
    if not (100 <= L < 150): continue
    es = sorted(pool[k])
    A.append((last.get(k, 9), es[0][0], k, L, n, es))
A.sort()
Q['A_tie_start_old_100_149'] = [dict(k=k, starts='seeds 1-6 from the lineage-pool tie(s) %s, seeds 7-8 from the record' % ', '.join(e[1] for e in es[:3]),
    reason='record %d (> 10 d old), %d distinct record-length program(s) in the lineage pool, value overlap %.2f; best earlier slowcool end %s' % (
        L, n, es[0][0], ('+%d' % le if le < 9 else 'none')) ) for le, ov, k, L, n, es in A]
# B. repeats on records under 48 h, length 100-149, all 8 seeds on the record
B = []
for cl, items in cen.items():
    ab, ps, s = cl.split('|')
    if ab in ('<12h', '12-48h') and ps != 'no pass':
        for d in items:
            if 100 <= d['len'] < 150: B.append((d['passes'], d['age_h'], d))
B = [x for x in B if x[2]['k'] != 'scored_0666']   # its second follow-up is in a running kernel (c03 v14)
B.sort(key=lambda x: (x[2]['src'] == 'goodpjw', x[0], x[1]))   # goodpjw last: its under-150 arm was stopped at 0 in 7
Q['B_repeat_fresh_100_149'] = [dict(k=d['k'], starts='all 8 seeds from the record',
    reason='record %d, %.0f h old at the census, %s, %d pass(es) so far, best end +%s; length 100-149 wins 20%% of first passes against 6.5%% at 150-199' % (
        d['len'], d['age_h'], d['src'], d['passes'], d['best_end'])) for n, a, d in B if n <= 2]
# C. old records never passed on the current record, 100-199, youngest first, public before goodpjw
C = []
for cl, items in cen.items():
    ab, ps, s = cl.split('|')
    if ps == 'no pass' and ab in ('12-48h', '48-96h', '96h-10d', '>10d'):
        for d in items:
            if 100 <= d['len'] < 200: C.append((s == 'goodpjw' and d['len'] >= 150, d['age_h'], d, ab))
C.sort(key=lambda x: (x[0], x[1]))
Q['C_old_never_passed_100_199'] = [dict(k=d['k'], starts='all 8 seeds from the record',
    reason='record %d, %s (%.0f h), %s, no long pass on this record%s' % (d['len'], ab, d['age_h'], d['src'], ' (goodpjw 150-199: 0/19 history, last)' if g else ''))
    for g, a, d, ab in C]
json.dump(Q, open(HERE + '/proposed_queue.json', 'w'), indent=1)
for k, v in Q.items(): print(k, len(v), [x['k'][-4:] for x in v[:30]])

def fisher(a, b, c, d):   # two-sided p for [[a, b], [c, d]]
    from math import comb
    n = a + b + c + d; r1 = a + b; c1 = a + c
    p0 = comb(r1, a) * comb(n - r1, c1 - a) / comb(n, c1); p = 0
    for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1):
        px = comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
        if px <= p0 * (1 + 1e-9): p += px
    return p
print('Fisher two-sided: len 100-149 vs 150-199 first passes since 22 Dec (12/60 vs 8/123): p = %.3f' % fisher(12, 48, 8, 115))
print('  changed start vs same start on old records (7/131 vs 0/48): p = %.3f' % fisher(7, 124, 0, 48))
print('  record-start vs other-start seeds below the record, record < 48 h, all eras (58/1399 vs 11/1206): p = %.1e' % fisher(58, 1341, 11, 1195))
print('  same, round 24 era only (6/358 vs 0/122): p = %.2f' % fisher(6, 352, 0, 122))
print('  B on a seed at the record: record < 48 h 6/46 vs > 48 h 0/132: p = %.1e' % fisher(6, 40, 0, 132))
print('  B on a seed at +1 or +2 going below the record, record < 48 h: 0/58')
print('  repeats on records < 12 h (0/17) vs first passes < 12 h (28/163): p = %.3f' % fisher(0, 17, 28, 135))
