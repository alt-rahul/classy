#!/usr/bin/env python3
"""Control summary: gain per seed (sum of len_old - len_new over puzzles) and strong-scheduler calls. usage: summctl.py ARM"""
import sys, glob, re, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
for arm in sys.argv[1:]:
    g = collections.Counter(); n = collections.Counter(); st = collections.Counter()
    for fn in sorted(glob.glob(os.path.join(HERE, 'ctl', arm, 'log_*.txt'))):
        t = open(fn).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+)', t); s = re.search(r'_s(\d+)\.txt', fn).group(1)
        if not m: continue
        g[s] += int(m.group(2)) - int(m.group(3)); n[s] += 1
        q = re.search(r'strong (\d+)/(\d+)', t)
        if q: st['calls'] += int(q.group(1)); st['ok'] += int(q.group(2))
        b = re.search(r' back (\d+)', t); st['back'] += int(b.group(1)) if b else 0
    print(arm, {s: (n[s], g[s]) for s in sorted(g)}, 'total', sum(g.values()), dict(st))
