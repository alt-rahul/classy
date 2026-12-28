#!/usr/bin/env python3
"""Round 25 A5: tie-diversity evidence. (1) passes whose start was NOT the record program, by start length minus record and
by source text; (2) distinct record-length programs already in store/lineage_pool.jsonl (overlap with the record's values)."""
import sys, os, json, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
rows = load()
ELF = os.path.dirname(os.path.dirname(HERE))
def kind(s):
    s = s or ''
    s = re.sub(r'scored_\d+', 'K', s); s = re.sub(r'\d+', 'N', s)
    return s[:70]
print('== by record source (own / goodpjw / other public), all passes with T >= 3600 and 8 seeds')
c = collections.defaultdict(list)
for r in rows:
    if r['T'] >= 3600 and r['seeds'] == 8: c[kind(r['src'])].append(r)
for k in sorted(c, key=lambda k: -len(c[k]))[:25]: print(line(k[:52], c[k]))
print('\n== passes with a single start (no starts list), T 3600, 8 seeds: by start length minus record')
S = [r for r in rows if r['T'] >= 3600 and r['seeds'] == 8 and len(r['starts']) == 1 and r['starts'][0]]
by = collections.defaultdict(list)
for r in S: by[min(r['starts'][0] - r['record'], 5)].append(r)
for g in sorted(by): print(line('  start - record = %s' % ('%d' % g if g < 5 else '5+'), by[g]))
print('\n== passes with a starts list whose minimum is ABOVE the record (far starts only)')
S = [r for r in rows if r['T'] >= 3600 and r['seeds'] == 8 and len(r['starts']) > 1 and min(r['starts']) > r['record']]
print(line('  all', S))
print('\n== lineage pool: distinct programs at the current record length (ties we already hold)')
best = json.load(open(ELF + '/store/best.json'))
def vals(prog):   # multiset-free signature: the set of (op, a, b) triples is register-dependent, so compare op counts + length only
    return collections.Counter(s[0] for s in prog)
hist = json.load(open(HERE + '/hist_cache.json'))
now = max(e[0] for v in hist.values() for e in v)
ties = collections.defaultdict(list)
for ln in open(ELF + '/store/lineage_pool.jsonl'):
    e = json.loads(ln); k = e['k']; b = best[k]
    if len(e['p']) == b['len'] and e['p'] != b['prog']: ties[k].append(e)
ageb = collections.Counter(); ovs = []; srcs = collections.Counter(); out = []
for k, L in ties.items():
    hh = hist.get(k, []); t = next((x[0] for x in hh if x[1] == best[k]['len']), None)
    age = (now - t) / 3600 if t else None
    ageb['<48h' if age is not None and age < 48 else '48h-10d' if age is not None and age < 240 else '>10d'] += 1
    for e in L:
        srcs[e.get('src')] += 1
        try: ovs.append(float(e.get('ov')))
        except Exception: pass
    out.append((k, best[k]['len'], round(age or -1), len(L), sorted(set(e.get('src') for e in L)), [e.get('ov') for e in L][:3], (best[k].get('tag') or '')[:30]))
print('  puzzles with a tie in the pool:', len(ties), 'entries', sum(len(v) for v in ties.values()), 'record age', dict(ageb))
print('  pool entry sources:', dict(srcs))
if ovs:
    ovs.sort(); print('  ov field (value overlap with ... see kaggle/queues.py) quartiles: %.2f %.2f %.2f, min %.2f max %.2f' % (ovs[len(ovs) // 4], ovs[len(ovs) // 2], ovs[3 * len(ovs) // 4], ovs[0], ovs[-1]))
print('  by record length: <100 %d, 100-149 %d, 150-199 %d, 200+ %d' % (sum(o[1] < 100 for o in out), sum(100 <= o[1] < 150 for o in out), sum(150 <= o[1] < 200 for o in out), sum(o[1] >= 200 for o in out)))
for o in sorted(out, key=lambda o: o[2])[:25]: print('   ', o)
json.dump(sorted(out, key=lambda o: o[2]), open(HERE + '/pool_ties.json', 'w'))
