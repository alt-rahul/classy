#!/usr/bin/env python3
"""Summarise tw_rc runs: RCSTAT lines of out/ARM/log_*.txt and C lines of dumps/ARM_*.txt.
usage: summ.py ARM [ARM ...]"""
import sys, glob, re, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
def stat(line):
    f = line.split(); d = {}
    for i in range(2, len(f) - 1):
        if re.match(r'^[a-zA-Z/]+$', f[i]) and re.match(r'^[-0-9.]+(/[0-9]+)?$', f[i + 1]): d[f[i]] = f[i + 1]
    return d
for arm in sys.argv[1:]:
    tot = collections.Counter(); print('==', arm)
    print('%-12s %5s %6s %5s %5s %5s %6s %6s %5s %7s %6s %6s %6s %5s %4s %6s' % ('puzzle', 'len', 'swap/s', 'cp', 'chk', 'fail', 'rOK', 'back', 'wastd', 'strongT', 'osFail', 'J<=1', 'Jfeas', 'down', 'wall', 'new'))
    for fn in sorted(glob.glob(os.path.join(HERE, 'out', arm, 'log_*.txt'))):
        t = open(fn).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+)', t); r = [l for l in t.split('\n') if l.startswith('RCSTAT')]
        if not m or not r: continue
        d = stat(r[0]); k = m.group(1); seed = re.search(r'_s(\d+)\.txt', fn).group(1)
        dump = os.path.join(HERE, 'dumps', '%s_%s_s%s.txt' % (arm, k, seed)); jl = []; jf = []
        if os.path.exists(dump):
            for l in open(dump):
                if l.startswith('C '):
                    f = l.split(); c, b, res, rr, j = int(f[2]), int(f[3]), int(f[4]), int(f[5]), float(f[6])
                    if c <= b + 1: jl.append(j)
                    if res == 1 or rr == 1: jf.append(j)
        minj = min(jl) if jl else 1; minf = min(jf) if jf else 1
        print('%-12s %5s %6s %5s %5s %5s %6s %6s %5s %7s %6s %6.3f %6.3f %5s %4s %6s' % (k + '/' + seed, m.group(2), d.get('swap/s'), d.get('cp'), d.get('chk'), d.get('fail'), d.get('retryOk'), d.get('back'),
              d.get('wasted', '?'), d.get('strongT', '-'), d.get('osFail'), minj, minf, d.get('down'), d.get('walls'), m.group(3)))
        for key in ('cp', 'chk', 'fail', 'retryOk', 'back', 'osFail', 'down', 'swaps'):
            tot[key] += int(d.get(key, 0))
        tot['dt'] += float(d.get('dt', 0)); tot['wasted'] += float(d.get('wasted', 0)); tot['gain'] += int(m.group(2)) - int(m.group(3))
    print('TOTAL', dict(tot), 'fail rate %.3f' % (tot['fail'] / max(1, tot['chk'])), 'wasted %.3f' % (tot['wasted'] / max(1e-9, tot['dt'])), 'swap/s %.0f' % (tot['swaps'] / max(1e-9, tot['dt'])))
