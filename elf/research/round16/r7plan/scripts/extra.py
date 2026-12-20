"""What the round-6 rules need beyond r3eval.py: python3 -I research/round16/r6plan/scripts/extra.py data/table.json
(table.json from table.py). Prints the L6 probes, the independent family by size, and the pool by cell."""
import collections, json, sys
R = json.load(open(sys.argv[1]))
done = lambda r: [p for p in r['passes'] if p['state'] == 'done' and p['best'] is not None]
print('L6 probes (independent, 5-5.3 per target at the probe):')
for k, r in sorted(R.items(), key=lambda x: x[1]['nt']):
    if (r['group'] or '').startswith('L6 '):
        for p in r['passes']:
            print('  %s targets %d record %d: %s start %d, cut seeds %s, best %+d%s' % (k, r['nt'], p['record'], p['kern'], p['start'], ' '.join('%+d' % (x - p['record']) for x in p['a']),
                  p['best'] - p['record'], ' GATED' if p['gated'] else ''))
        if r['held']: print('  %s targets %d record %d: running on %s' % (k, r['nt'], r['rec'], r['held']))
print('independent family, passes at T 3,600 s by size and ipt at the pass:')
C = collections.defaultdict(collections.Counter)
for k, r in R.items():
    if r['fam'] != 'independent': continue
    for p in done(r):
        if p['T'] != 3600: continue
        i = p['record'] / r['nt']; c = ('10-18 targets' if r['nt'] <= 20 else '28+ targets', '3.9-5' if 3.9 <= i < 5 else '5-5.3' if i < 5.3 else 'other')
        C[c]['passes'] += 1; C[c]['hits'] += p['best'] < p['record']; C[c]['gain'] += max(0, p['record'] - p['best']); C[c]['cpu'] += p['cpu_h']; C[c]['gated'] += p['gated']
for c in sorted(C): print('  %s, %s: %d passes, %d gated, %d hits, gain %d, %.1f CPU-h, %.3f per CPU-h' % (c + (C[c]['passes'], C[c]['gated'], C[c]['hits'], C[c]['gain'], C[c]['cpu'], C[c]['gain'] / C[c]['cpu'])))
print('pool by cell (puzzles with 10+ targets): n / with a pass / held now / in exclude.json / free | passes, hits, gain, CPU-h, per CPU-h')
def cell(i):
    for lo, hi in ((0, 3.5), (3.5, 3.9), (3.9, 4.35), (4.35, 5), (5, 5.3), (5.3, 5.6), (5.6, 99)):
        if lo <= i < hi: return '%.2f-%.2f' % (lo, hi)
C = collections.defaultdict(collections.Counter)
for k, r in R.items():
    if r['nt'] < 10: continue
    c = (r['fam'], '10-18' if r['nt'] <= 20 else '28+', cell(r['ipt']))
    C[c]['n'] += 1; C[c]['passed'] += bool(r['passes']); C[c]['held'] += bool(r['held']); C[c]['fleo'] += bool(r['fleo'])
    C[c]['free'] += not r['passes'] and not r['held'] and not r['fleo']
    for p in done(r): C[c]['p'] += 1; C[c]['h'] += p['best'] < p['record']; C[c]['g'] += max(0, p['record'] - p['best']); C[c]['cpu'] += p['cpu_h']
for c in sorted(C):
    v = C[c]; print('  %-14s %-5s %-9s %3d / %3d / %2d / %2d / %3d | %3d %2d %2d %6.1f %s' % (c + (v['n'], v['passed'], v['held'], v['fleo'], v['free'], v['p'], v['h'], v['g'], v['cpu'],
                    '%.3f' % (v['g'] / v['cpu']) if v['cpu'] else '-')))
print('repeat passes at T 3,600 s by the previous pass of the puzzle (gained / did not gain):')
C = collections.defaultdict(collections.Counter)
for k, r in R.items():
    ps = done(r)
    for a, b in zip(ps, ps[1:]):
        if b['T'] != 3600 or r['fam'] == 'multiplicative': continue
        c = 'after a pass that gained' if a['best'] < a['record'] else 'after a pass that did not gain'
        C[c]['passes'] += 1; C[c]['hits'] += b['best'] < b['record']; C[c]['gain'] += max(0, b['record'] - b['best']); C[c]['cpu'] += b['cpu_h']; C[c]['gated'] += b['gated']
for c in sorted(C): print('  %s: %d passes, %d gated, %d hits, gain %d, %.1f CPU-h, %.3f per CPU-h' % (c, C[c]['passes'], C[c]['gated'], C[c]['hits'], C[c]['gain'], C[c]['cpu'], C[c]['gain'] / C[c]['cpu']))
