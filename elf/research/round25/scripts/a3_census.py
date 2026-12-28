#!/usr/bin/env python3
"""Round 25 A3: census of the current store (records under 200) by age, source and passes already run on the record.
Writes census.json (lists used for the proposed queues). Kernels still running are NOT known here: check before queuing."""
import sys, os, json, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
ELF = os.path.dirname(os.path.dirname(HERE))
best = json.load(open(ELF + '/store/best.json'))
hist = json.load(open(HERE + '/hist_cache.json'))
now = max(e[0] for v in hist.values() for e in v)
now = max(now, max(r['t_launch'] for r in rows))
print('census time (last store commit / launch in the data):', time.strftime('%d %b %H:%M UTC', time.gmtime(now)))
onrec = collections.defaultdict(list); onpuz = collections.defaultdict(list)
for r in rows:
    if r['T'] >= 1200:
        onrec[(r['k'], r['record'])].append(r); onpuz[r['k']].append(r)
C = collections.defaultdict(list)
tot = collections.Counter()
for k, v in sorted(best.items()):
    L = v['len']; hh = hist.get(k, [])
    t = next((e[0] for e in hh if e[1] == L), None)
    age = None if t is None else (now - t) / 3600.0
    prev = next((e[1] for e in reversed(hh) if e[1] is not None and e[1] > L), None)
    ps = onrec[(k, L)]; s = src_of(v.get('tag'))
    tot['len<200' if L < 200 else 'len>=200'] += 1
    if L >= 200 or age is None: continue
    d = dict(k=k, len=L, age_h=round(age, 1), src=s, tag=(v.get('tag') or '')[:60], passes=len(ps), prev_len=prev, drop=None if prev is None else prev - L,
             last_end=None if not ps else ps[-1]['endgap'], best_end=None if not ps else min(p['endgap'] for p in ps if p['endgap'] is not None),
             puz_passes=len(onpuz[k]), tie_seeds=sum(sum(1 for x in p['a'] if x == L) for p in ps))
    ab = '<12h' if age < 12 else '12-48h' if age < 48 else '48-96h' if age < 96 else '96h-10d' if age < 240 else '>10d'
    C[(ab, 'no pass' if not ps else '1 pass' if len(ps) == 1 else '2+ passes', s)].append(d)
print(dict(tot))
print('\nclass (age, passes on this record, source) -> count; under 200 only')
for kk in sorted(C): print('  %-10s %-10s %-8s %4d   len 0-99 %d, 100-149 %d, 150-199 %d' % (kk + (len(C[kk]), sum(d['len'] < 100 for d in C[kk]),
        sum(100 <= d['len'] < 150 for d in C[kk]), sum(d['len'] >= 150 for d in C[kk]))))
print('\n-- records under 96 h, one line each')
for kk in sorted(C):
    if kk[0] in ('<12h', '12-48h', '48-96h'):
        for d in sorted(C[kk], key=lambda d: d['age_h']):
            print('  %-7s %-9s %-7s %s len %3d age %5.1f h drop %s passes %d best_end %s tie_seeds %d %s' % (kk + (d['k'][-4:], d['len'], d['age_h'], d['drop'], d['passes'], d['best_end'], d['tie_seeds'], d['tag'][:45])))
json.dump({'now': now, 'classes': {'|'.join(kk): v for kk, v in C.items()}}, open(HERE + '/census.json', 'w'), indent=0)
