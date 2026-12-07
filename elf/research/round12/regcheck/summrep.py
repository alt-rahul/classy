#!/usr/bin/env python3
"""Replication table: real binaries (rep/stock vs rep/prod): swap/s, cheap checks, rollbacks, strong calls, end V/R block and its
Jaccard to the input program, W lines. usage: summrep.py SEED"""
import sys, glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from summj import vals, blocks, P   # noqa: E402
seed = sys.argv[1] if len(sys.argv) > 1 else '2'
for arm in ('stock', 'prod'):
    tot = {'swaps': 0.0, 'back': 0, 'chk': 0, 'fail': 0, 'sc': 0, 'so': 0, 'st': 0.0, 'v': 0}
    print('==', arm)
    for fn in sorted(glob.glob(os.path.join(HERE, 'rep', arm, 'log_*_s%s.txt' % seed))):
        t = open(fn).read(); k = re.search(r'(scored_\d+)', fn).group(1)
        g = lambda r, d=0: (lambda m: m.group(1) if m else d)(re.search(r, t))
        sw, ch, fl, bk = int(g(r'swap/s (\d+)')), int(g(r' sched (\d+)')), int(g(r' fail (\d+)')), int(g(r'back (\d+)'))
        sc, so, stt = int(g(r'strong (\d+)/')), int(g(r'strong \d+/(\d+)')), float(g(r'strongT ([0-9.]+)', 0))
        new = g(r'%s \d+ -> (\d+)' % k)
        inp = [l.split() for l in open(os.path.join(HERE, 'in', 'in_%s.txt' % k))]
        prog0 = [[o, int(i), int(j), int(d)] for o, i, j, d in inp[1:]]
        out = os.path.join(HERE, 'rep', arm, 'out_%s_s%s.txt' % (k, seed)); end = '-'; nw = 0
        for typ, pid, prog in blocks(out):
            a, b = vals(P[k], prog0), vals(P[k], prog); end = '%s%d J %.3f' % (typ, len(prog), len(a & b) / len(a | b)); tot['v'] += a != b
        nw = sum(1 for l in open(out) if l.startswith('W '))
        print('%s swap/s %5d sched %4d fail %4d back %4d strong %4d/%4d %5.1fs new %s end %s walls %d' % (k, sw, ch, fl, bk, sc, so, stt, new, end, nw))
        tot['swaps'] += sw; tot['back'] += bk; tot['chk'] += ch; tot['fail'] += fl; tot['sc'] += sc; tot['so'] += so; tot['st'] += stt
    print('TOTAL mean swap/s %.0f sched %d fail %d back %d strong %d/%d %.1fs, distinct end programs %d' % (tot['swaps'] / 6, tot['chk'], tot['fail'], tot['back'], tot['sc'], tot['so'], tot['st'], tot['v']))
