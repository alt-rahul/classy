# sc_round.py - utilisation and result summary of the slowcool kernels (stats.json 'slowcool' + kernel_log.json).
import json, os, sys, collections
D = sys.argv[1]
tot = collections.Counter()
for fn in sorted(os.listdir(D)):
    if not fn.endswith('stats.json'): continue
    s = json.load(open(os.path.join(D, fn)))
    sc = s.get('slowcool')
    if not sc: continue
    name = fn.split('__')[0]
    ph = collections.defaultdict(float); n = collections.Counter(); adds = collections.defaultdict(list)
    for k, p, seed, secs, a, miss, why in sc['runs']:
        ph[p] += secs; n[p] += 1
        if a: adds[p].append(a / secs)
    el = s['elapsed_s']
    log = json.load(open(os.path.join(D, name + '__kernel_log.json')))
    lines = [(x['time'], x['data'].rstrip()) for x in log if x.get('stream_name') == 'stdout']
    tb = [t for t, d in lines if 'built engines' in d][0]
    tp = [t for t, d in lines if '[SC] 9 puzzles' in d or 'cooling T' in d][0]
    lastwork = max(t for t, d in lines if '[SC] scored' in d or 'GAIN' in d)
    tend = lines[-1][0]
    busy = sum(ph.values())
    print('%s el %.0f s; build done %.0f s, plan %.0f s, last engine line %.0f s, log end %.0f s; T %d' % (name, el, tb, tp, lastwork, tend, sc['T']))
    print('   phase s:', {p: round(v) for p, v in ph.items()}, dict(n), 'busy %.1f h = %.1f%% of 4 x elapsed, %.1f%% of 4 x 43200' % (
        busy / 3600, 100 * busy / (4 * el), 100 * busy / (4 * 43200)))
    print('   adds/s (runs that reached the end):', {p: '%.0f (n %d)' % (sum(v) / len(v), len(v)) for p, v in adds.items()})
    for k, v in sc['puzzles'].items():
        a = sorted(x for x in v['a'].values() if x)
        b = sorted(x for x in v['b'].values() if x)
        tot['puz'] += 1; tot['gain'] += max(0, v['record'] - (v['best'] or 999))
        tot['a_best_is_final'] += (v['best'] == a[0]); tot['a_below'] += a[0] < v['record']
        print('   %s rec %d start %d | A %s | B %s | reheat %s | best %s | t0 %s t1 %s' % (k, v['record'], v['start'], a, b, v['reheat'], v['best'], v.get('t0'), v.get('t1')))
    for t, d in lines[-6:]: print('   LOG %.0f %s' % (t, d[:260]))
print(dict(tot))
