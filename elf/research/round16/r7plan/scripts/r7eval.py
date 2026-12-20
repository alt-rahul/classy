"""Round-7 evaluation by the group a pass had in the round it ran (r3eval.py groups a puzzle by the first file that
lists it, which hides the round-6 groups A-H, M, N5, L7h).

  python3 -I research/round16/r7plan/scripts/r7eval.py research/round16/r7plan/data/table.json

table.json from table.py. A kernel's round is read from its version (KR below); round-6 groups come from
research/round16/r6plan/v2 (the files that ran) with kaggle/slowcool/queue_r6 (v3) as a fallback. Only completed
passes count for CPU-h and rates (as r3eval.py); gains on partial passes are listed apart. Prints the numbers
behind rules 1-10 of r6plan NOTES section 8."""
import collections, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'))
R = json.load(open(sys.argv[1]))
KR = {}
for r, vs in {3: 'c01_v16 c02_v15 c03_v15 c04_v15 c05_v15 g11_v6', 4: 'c01_v17 c02_v16 c03_v16 c04_v16 c05_v16 g11_v7',
              5: 'c01_v18 c02_v17 c03_v17 c04_v17 c05_v17 g11_v8', 6: 'c01_v19 c02_v18 c03_v18 c04_v18 c05_v18',
              7: 'c01_v20 c02_v19 c03_v19 c04_v19 c05_v19 g11_v9'}.items():
    for v in vs.split(): KR['elf-' + v] = r
SRC = {3: ['kaggle/slowcool/queue_r3'], 4: ['kaggle/slowcool/queue_r4'], 5: ['kaggle/slowcool/queue_r5'],
       6: ['research/round16/r6plan/v2/queue_r6', 'kaggle/slowcool/queue_r6'], 7: ['kaggle/slowcool/queue_r6']}
grp = {}
for r, pres in SRC.items():
    g = grp.setdefault(r, {})
    for pre in pres:
        for f in ('L12', 'L3', 'L3ctl', 'tpu'):
            try: items = json.load(open(os.path.join(ROOT, '%s_%s.json' % (pre, f))))['items']
            except OSError: continue
            for it in items: g.setdefault(it['k'], it['group'])
rows = []
for k, r in R.items():
    ps = r['passes']; nd = 0; prevgain = None
    for i, p in enumerate(ps):
        rd = KR.get(p['kern']); g = grp.get(rd, {}).get(k, '?') if rd else 'rounds 1-2'
        gain = max(0, p['record'] - p['best']) if p['best'] is not None else 0
        if p['state'] == 'done': nd += 1
        rows.append(dict(k=k, fam=r['fam'], nt=r['nt'], rd=rd, g=g, T=p['T'], done=p['state'] == 'done', gated=p['gated'], gain=gain, cpu=p['cpu_h'], idx=i + 1,
                         prevgain=prevgain, d=None if p['best'] is None else p['best'] - p['record'], a=[x - p['record'] for x in p['a']], kern=p['kern'], ipt=p['record'] / r['nt']))
        if p['best'] is not None: prevgain = p['best'] < p['record']
def line(name, v):
    v = [x for x in v if x['done']]; cpu = sum(x['cpu'] for x in v); gain = sum(x['gain'] for x in v)
    print('  %-52s %3d passes %3d gated %2d hits gain %2d %6.1f CPU-h %s per CPU-h' % (name[:52], len(v), sum(x['gated'] for x in v), sum(x['gain'] > 0 for x in v), gain, cpu,
          '%.3f' % (gain / cpu) if cpu else '  -  '))
for rd in (5, 6, 7):
    print('round %d by its own groups (completed passes):' % rd)
    G = collections.defaultdict(list)
    for x in rows:
        if x['rd'] == rd: G[(x['g'].replace('carried ', ''), x['T'])].append(x)
    for key in sorted(G, key=str): line('%s (%s)' % key, G[key])
    line('ROUND %d TOTAL' % rd, [x for x in rows if x['rd'] == rd])
    for x in rows:
        if x['rd'] == rd and not x['done'] and x['gain']: print('  partial pass with a gain: %s %s gain %d (%s)' % (x['k'], x['kern'], x['gain'], x['g']))
print('rule 1 - repeats after a pass that gained, T 3,600 s, completed passes:')
rep = [x for x in rows if x['prevgain'] and x['T'] == 3600 and x['rd']]
line('all families', rep); line('not multiplicative', [x for x in rep if x['fam'] != 'multiplicative'])
line('second pass (pass 2)', [x for x in rep if x['idx'] == 2]); line('third and later passes', [x for x in rep if x['idx'] >= 3])
line('round 6 only', [x for x in rep if x['rd'] == 6])
for x in rep:
    if x['idx'] >= 3: print('    %s pass %d %s: best %+d%s cut %s' % (x['k'], x['idx'], x['kern'], x['d'] if x['d'] is not None else 99, ' GATED' if x['gated'] else '', ' '.join('%+d' % a for a in x['a'])))
print('rule 1b - repeats after a pass that did not gain, T 3,600 s:')
nrep = [x for x in rows if x['prevgain'] is False and x['T'] == 3600 and x['rd']]
line('all families', nrep); line('not multiplicative', [x for x in nrep if x['fam'] != 'multiplicative']); line('third and later', [x for x in nrep if x['idx'] >= 3])
print('rules 2, 3, 8 - round-6 passes of F, H, S, S2, G, E, C (per puzzle):')
for x in sorted(rows, key=lambda x: (x['g'], x['k'])):
    if x['rd'] in (6, 7) and x['g'].split(' ')[0] in ('F', 'H', 'S', 'S2', 'G', 'E', 'C'):
        print('    %-28s %s nt %d ipt %.2f %s: best %s%s%s cut %s' % (x['g'][:28], x['k'], x['nt'], x['ipt'], x['kern'], '%+d' % x['d'] if x['d'] is not None else '-', ' GATED' if x['gated'] else '',
              '' if x['done'] else ' PARTIAL', ' '.join('%+d' % a for a in x['a'])))
print('rule 5 - shared below 3.9 per target:')
sh = [x for x in rows if x['fam'] == 'shared' and x['ipt'] < 3.9 and x['rd']]
for T in sorted({x['T'] for x in sh}):
    line('3.5-3.9 at T %s' % T, [x for x in sh if x['T'] == T and x['ipt'] >= 3.5]); line('below 3.5 at T %s' % T, [x for x in sh if x['T'] == T and x['ipt'] < 3.5])
line('L7h (round 6)', [x for x in rows if x['rd'] == 6 and x['g'].startswith('L7h')])
print('rule 6 - multiplicative second and later passes:')
mu = [x for x in rows if x['fam'] == 'multiplicative' and x['idx'] >= 2 and x['rd']]
for T in sorted({x['T'] for x in mu}): line('T %s' % T, [x for x in mu if x['T'] == T])
line('pooled', mu); line('pooled, previous pass did not gain', [x for x in mu if not x['prevgain']]); line('pooled, previous pass gained', [x for x in mu if x['prevgain']])
line('multiplicative first passes', [x for x in rows if x['fam'] == 'multiplicative' and x['idx'] == 1 and x['rd']])
print('rule 7 - L5 / N5 (mixed below 3.9) by T: mean best minus the record, share at or below')
for T in (1200, 2400, 3600):
    v = [x for x in rows if x['done'] and x['fam'] == 'mixed' and x['ipt'] < 3.9 and x['T'] == T and x['d'] is not None and x['rd']]
    if v: print('  T %d: %d passes, mean best %+.2f, at or below %.2f, hits %d, %.1f CPU-h' % (T, len(v), sum(x['d'] for x in v) / len(v), sum(x['d'] <= 0 for x in v) / len(v), sum(x['gain'] > 0 for x in v), sum(x['cpu'] for x in v)))
print('all slowcool passes of rounds 3-6 by pass number (completed):')
for i in (1, 2, 3, 4, 5): line('pass %d' % i, [x for x in rows if x['idx'] == i and x['rd']])
print('passes at T 3,600 s, not multiplicative, by the history before the pass (completed passes with a result):')
C = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0])
for k, r in R.items():
    if r['fam'] == 'multiplicative': continue
    ps = [p for p in r['passes'] if p['state'] == 'done' and p['best'] is not None]
    for i in range(1, len(ps)):
        a, b = ps[i - 1], ps[i]
        if b['T'] != 3600: continue
        st_ = 0
        for q in reversed(ps[:i]):
            if q['best'] < q['record']: break
            st_ += 1
        ever = any(q['best'] < q['record'] for q in ps[:i])
        near = 'last result within 1 of the record' if a['best'] - b['record'] <= 1 else 'last result 2+ above'
        c = ('last pass gained' if st_ == 0 else '%d pass%s without a gain since a gain' % (st_, '' if st_ == 1 else 'es') if ever else '%d pass%s, never gained' % (st_, '' if st_ == 1 else 'es'), near)
        C[c][0] += 1; C[c][1] += b['best'] < b['record']; C[c][2] += max(0, b['record'] - b['best']); C[c][3] += b['cpu_h']; C[c][4] += b['gated']
for c in sorted(C): print('  %-40s %-36s %3d passes %2d gated %2d hits gain %2d %6.1f CPU-h %.3f per CPU-h' % (c + (C[c][0], C[c][4], C[c][1], C[c][2], C[c][3], C[c][2] / C[c][3] if C[c][3] else 0)))
