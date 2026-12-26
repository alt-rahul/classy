"""Summarise otest outputs: rediscovery (best >= 1 and best <= c) by depth, class and source.
usage: python3 summ.py out1 [out2 ...]   (later files override earlier entries with the same name; a trailing r = restricted pool)"""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(HERE, '..', 'data', 'otest_meta.json')))
R = {}
for fn in sys.argv[1:]:
    for l in open(fn):
        if not l.startswith('O '): continue
        t = l.split(); name = t[1]
        kv = dict(x.split('=', 1) for x in t[2:] if '=' in x)
        R[name] = kv
tab = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0])
for name, kv in R.items():
    base = name[:-1] if name.endswith('r') and name[:-1] in meta else name
    m = meta[base]; c = int(kv['c']); best = int(kv['best'])
    ok = 1 <= best <= c
    key = (m['src'] + ('-r' if base != name else ''), c)
    t = tab[key]; t[0] += 1; t[1] += ok; t[2] += float(kv['ms']); t[3] += float(kv['cov']); t[4] += int(kv['nK'])
    if not ok and '-v' in os.environ.get('SUMM', ''): print('miss', name, c, m['shape'], m['bits'], kv.get('cov'), kv.get('lkeep'))
for key in sorted(tab):
    n, ok, ms, cov, nk = tab[key]
    print('%-8s c=%d  n=%3d  found=%3d (%3.0f%%)  mean %.1f s/query  mean cov %.3f  mean nK %.0f' % (key[0], key[1], n, ok, 100.0 * ok / n, ms / n / 1000, cov / n, nk / n))
