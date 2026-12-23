"""python3 -I scripts/seeds.py : per-seed statistics at the cut (questions 2, 3)."""
import json, os, collections
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes_x.json')))
def ipb(i): return '<3.9' if i < 3.9 else '3.9-4.35' if i < 4.35 else '4.35-5' if i < 5 else '5+'
def st(name, seeds):
    # seeds: list of (delta at cut, cpuA per seed, pass id)
    if not seeds: return
    n = len(seeds); b = sum(d < 0 for d, _, _ in seeds); e = sum(d == 0 for d, _, _ in seeds); c = sum(x for _, x, _ in seeds)
    sg = sum(-d for d, _, _ in seeds if d < 0)
    print('| %-52s | %4d | %3d | %3d (%.1f%%) | %4d | %+.2f | %6.1f | %.3f | %.3f |' % (name, n, len(set(p for _, _, p in seeds)), b, 100 * b / n, e, sum(d for d, _, _ in seeds) / n, c, b / c if c else 0, sg / c if c else 0))
HD = '| %-52s | seeds | passes | below record at the cut | on the record | mean cut - record | A CPU-h | seeds below per CPU-h | sum of (record - cut) over seeds below, per CPU-h |' % 'group'
def sec(t): print('\n### ' + t + '\n'); print(HD); print('|---|' + '---:|' * 8)
def S(sel, start=None):
    out = []
    for i, r in enumerate(R):
        if not sel(r): continue
        for s in r['seeds']:
            if start is None or s[2] == start: out.append((s[1] - r['rec'], r['cpuA'] / len(r['seeds']), i))
    return out
sec('Q3. Two-start passes with the record as second start: seeds by start (same passes, both halves run)')
both = lambda r: r['layout'] == '2nd=record' and len(set(s[2] for s in r['seeds'])) == 2
for nm, f in (('all', lambda r: 1), ('public record (P), ipt 3.9-5, T 3600', lambda r: not r['own'] and 3.9 <= r['ipt'] < 5 and r['T'] == 3600),
              ('public record (P), ipt 5+, T 3600', lambda r: not r['own'] and r['ipt'] >= 5),
              ('public record, ipt < 3.9 (TPU T 1200, never slowcooled)', lambda r: not r['own'] and r['ipt'] < 3.9),
              ('own slowcool record (repeat), ipt 3.9-5', lambda r: r['own'] and 3.9 <= r['ipt'] < 5),
              ('own slowcool record (repeat), ipt < 3.9', lambda r: r['own'] and r['ipt'] < 3.9),
              ('public record, age < 24 h, ipt 3.9-5', lambda r: not r['own'] and 3.9 <= r['ipt'] < 5 and r['rec_age_h'] < 24),
              ('public record, age 24 h+, ipt 3.9-5', lambda r: not r['own'] and 3.9 <= r['ipt'] < 5 and r['rec_age_h'] >= 24)):
    st(nm + ' | start 0 (older program)', S(lambda r: both(r) and f(r), 0)); st(nm + ' | start 1 (the record)', S(lambda r: both(r) and f(r), 1))
print('\nWhich start gave the pass its best end value, gaining two-start-record passes:')
for nm, f in (('public record (P)', lambda r: not r['own']), ('own record (repeat)', lambda r: r['own'])):
    c = collections.Counter(); g = collections.Counter()
    for r in R:
        if not (both(r) and f(r) and r['gain'] > 0): continue
        fin = {s[0]: (s[3] if s[3] is not None else s[1]) for s in r['seeds']}; m = min(fin.values())
        src = tuple(sorted(set(s[2] for s in r['seeds'] if fin[s[0]] == m))); c[src] += 1; g[src] += r['gain']
    print('  %s: passes by start of the best seed %s, kernel gain %s' % (nm, dict(c), dict(g)))
sec('2nd start = another lineage (not the record): seeds by start')
oth = lambda r: r['layout'] == '2nd=other' and len(set(s[2] for s in r['seeds'])) == 2
st('start 0', S(oth, 0)); st('start 1', S(oth, 1))
sec('Q2/T. Seeds at the cut by cooling time T, first passes, one start (same cell, different T)')
for fam in ('multiplicative', 'shared', 'mixed'):
    for b in ('<3.9', '3.9-4.35', '4.35-5'):
        for sl, T in (('c', 1200), ('t', 1200), ('c', 2400), ('c', 3600), ('g', 3600)):
            st('%s %s first pass %s T %d' % (fam, b, sl, T), S(lambda r: r['fam'] == fam and ipb(r['ipt']) == b and r['npass'] == 0 and r['T'] == T and r['slot'] == sl and r['layout'] == '1 start'))
sec('all seeds by cell (every pass)')
for fam in ('mixed', 'shared', 'multiplicative', 'independent'):
    for b in ('<3.9', '3.9-4.35', '4.35-5', '5+'): st('%s %s' % (fam, b), S(lambda r: r['fam'] == fam and ipb(r['ipt']) == b))
sec('seeds by launch day, ipt 3.9-5, T 3600')
import time
for d in range(18, 24): st('%d Dec' % d, S(lambda r: 3.9 <= r['ipt'] < 5 and r['T'] == 3600 and time.gmtime(r['t0']).tm_mday == d))
sec('seeds by number of earlier passes on the puzzle, ipt 3.9-5, T 3600')
for n in range(5): st('%d earlier' % n, S(lambda r: 3.9 <= r['ipt'] < 5 and r['T'] == 3600 and min(r['npass'], 4) == n))
# pass-level by T in same cell with merged yield
print('\n### pass-level by T, first passes, ipt < 3.9\n')
print('| group | passes | hits | kernel gain | CPU-h | per CPU-h | ended on the record | ended 1 above |'); print('|---|---:|---:|---:|---:|---:|---:|---:|')
for fam in ('multiplicative', 'shared', 'mixed'):
    for sl, T in (('c', 1200), ('t', 1200), ('c', 2400), ('c', 3600), ('g', 3600)):
        rr = [r for r in R if r['fam'] == fam and r['ipt'] < 3.9 and r['npass'] == 0 and r['T'] == T and r['slot'] == sl]
        if rr:
            c = sum(r['cpu'] for r in rr); g = sum(r['gain'] for r in rr)
            print('| %s %s T %d | %d | %d | %d | %.1f | %.3f | %d | %d |' % (fam, sl, T, len(rr), sum(r['gain'] > 0 for r in rr), g, c, g / c, sum(r['d'] == 0 for r in rr), sum(r['d'] == 1 for r in rr)))
