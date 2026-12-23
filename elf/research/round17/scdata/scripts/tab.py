"""python3 -I scripts/tab.py : question 1 tables from data/passes.json"""
import json, os, collections, sys
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(os.path.join(H, '../data/passes.json')))
for r in R:
    st = r['starts']; rec = r['rec']
    r['layout'] = '1 start' if len(st) == 1 else ('2nd=record' if st[1] == rec else '2nd=other')
    r['off0'] = st[0] / rec - 1
    r['minA'] = min(s[1] for s in r['seeds']) - rec
    r['d'] = (r['best'] - rec) if r['best'] else None
    r['own'] = r['rec_tag'].startswith('kg:')
def tab(name, sel, rows=R):
    r = [x for x in rows if sel(x)]
    if not r: return
    h = sum(x['cpu'] for x in r); g = sum(x['gain'] for x in r); m = sum(x['merged'] for x in r); n = sum(x['gain'] > 0 for x in r)
    d = sorted(x['d'] for x in r if x['d'] is not None)
    dist = collections.Counter(min(max(v, -3), 4) for v in d)
    ds = ' '.join('%d' % dist.get(i, 0) for i in range(-3, 5))
    print('| %-46s | %3d | %2d | %2d | %2d | %2d | %6.1f | %.3f | %.3f | %.2f | %s |' % (name, len(r), sum(x['state'] == 'gated' for x in r), n, g, m, h, g / h if h else 0, m / h if h else 0, m / len(r), ds))
HDR = '| %-46s | n | gated | hits | gain | merged | CPU-h | kern/h | merged/h | merged/pass | best-rec: <=-3 -2 -1 0 1 2 3 >=4 |' % 'split'
def sec(t): print('\n### ' + t + '\n'); print(HDR); print('|---|' + '---:|' * 10 + '---|')
def ipb(x):
    i = x['ipt']
    return '<3.9' if i < 3.9 else '3.9-4.35' if i < 4.35 else '4.35-5' if i < 5 else '5-6' if i < 6 else '6+'
sec('all'); tab('all', lambda x: 1)
sec('by slot type and T')
for sl in 'cgt':
    for T in (1200, 2400, 3600): tab('%s T %d' % (sl, T), lambda x: x['slot'] == sl and x['T'] == T)
sec('by seeds')
for n in (8, 16, 64): tab('%d seeds' % n, lambda x: x['nseeds'] == n)
sec('by family')
for f in ('mixed', 'shared', 'multiplicative', 'independent'): tab(f, lambda x: x['fam'] == f)
sec('by ipt at launch')
for b in ('<3.9', '3.9-4.35', '4.35-5', '5-6', '6+'): tab(b, lambda x: ipb(x) == b)
sec('family x ipt')
for f in ('mixed', 'shared', 'multiplicative', 'independent'):
    for b in ('<3.9', '3.9-4.35', '4.35-5', '5-6', '6+'): tab(f + ' ' + b, lambda x: x['fam'] == f and ipb(x) == b)
sec('by layout')
for l in ('1 start', '2nd=other', '2nd=record'): tab(l, lambda x: x['layout'] == l)
sec('layout x earlier passes')
for l in ('1 start', '2nd=other', '2nd=record'):
    for n, nm in ((0, 'first pass'), (1, '2nd pass'), (2, '3rd pass'), (3, '4th+')): tab('%s | %s' % (l, nm), lambda x: x['layout'] == l and min(x['npass'], 3) == n)
sec('by number of earlier passes')
for n in range(0, 5): tab('%d earlier passes%s' % (n, '+' if n == 4 else ''), lambda x: min(x['npass'], 4) == n)
sec('earlier passes x earlier gain')
tab('first pass', lambda x: x['npass'] == 0)
tab('repeat, previous pass gained', lambda x: x['prev_gained'] is True)
tab('repeat, previous no gain, earlier gain', lambda x: x['prev_gained'] is False and x['ngain'] > 0)
tab('repeat, never gained', lambda x: x['npass'] > 0 and x['ngain'] == 0)
sec('first start offset above the record')
for lo, hi in ((-1, 0.0001), (0.0001, 0.03), (0.03, 0.07), (0.07, 0.10), (0.10, 0.16), (0.16, 0.3), (0.3, 9)):
    tab('start +%.0f%% to +%.0f%%' % (lo * 100, hi * 100), lambda x: lo <= x['off0'] < hi)
sec('record age at launch and who made it')
for own in (False, True):
    for lo, hi in ((0, 24), (24, 72), (72, 168), (168, 1e9)):
        tab('%s record, age %g-%g h' % ('own slowcool' if own else 'public/other', lo, hi), lambda x: x['own'] == own and lo <= x['rec_age_h'] < hi)
sec('P layout (2nd=record, record not ours = changed by public since last pass) vs repeats (record ours)')
P = lambda x: x['layout'] == '2nd=record' and not x['own']
tab('P: public record, all', P)
for b in ('<3.9', '3.9-4.35', '4.35-5', '5-6', '6+'): tab('P ' + b, lambda x: P(x) and ipb(x) == b)
for lo, hi in ((0, 24), (24, 72), (72, 1e9)): tab('P ipt<5 age %g-%g h' % (lo, hi), lambda x: P(x) and x['ipt'] < 5 and lo <= x['rec_age_h'] < hi)
tab('P ipt<5, npass 0', lambda x: P(x) and x['ipt'] < 5 and x['npass'] == 0)
tab('P ipt<5, npass>0', lambda x: P(x) and x['ipt'] < 5 and x['npass'] > 0)
tab('P ipt<5, 8 seeds', lambda x: P(x) and x['ipt'] < 5 and x['nseeds'] == 8)
tab('P ipt<5, 16 seeds', lambda x: P(x) and x['ipt'] < 5 and x['nseeds'] == 16)
tab('P ipt<5, T 3600', lambda x: P(x) and x['ipt'] < 5 and x['T'] == 3600)
tab('P ipt<5, T 1200 (TPU)', lambda x: P(x) and x['ipt'] < 5 and x['T'] == 1200)
tab('P ipt<5 T3600 mixed', lambda x: P(x) and x['ipt'] < 5 and x['T'] == 3600 and x['fam'] == 'mixed')
tab('P ipt<5 T3600 shared', lambda x: P(x) and x['ipt'] < 5 and x['T'] == 3600 and x['fam'] == 'shared')
tab('P ipt 3.9-5 T3600', lambda x: P(x) and 3.9 <= x['ipt'] < 5 and x['T'] == 3600)
tab('own record 2nd=record (repeat)', lambda x: x['layout'] == '2nd=record' and x['own'])
sec('by launch day (UTC day index from 18 Dec)')
import time
for d in range(17, 24):
    tab('%d Dec' % d, lambda x: time.gmtime(x['t0']).tm_mday == d)
sec('by best seed at the cut minus record')
for lo, hi in ((-99, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 99)): tab('min cut %+d..%+d' % (lo, hi - 1), lambda x: lo <= x['minA'] < hi)
json.dump(R, open(os.path.join(H, '../data/passes_x.json'), 'w'))
