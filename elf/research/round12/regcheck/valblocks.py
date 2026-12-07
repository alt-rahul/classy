#!/usr/bin/env python3
"""Validate every R/V block of a tw_rc output file with src/validate.py (48 registers). usage: valblocks.py FILE"""
import sys, os
ROOT = '/home/user/classy/elf'; sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
import common, validate
P = {p.id: p for p in common.load_puzzles()}
lines = [l for l in open(sys.argv[1]).read().split('\n') if not l.startswith('RC')]; k = 0; ok = bad = 0
while k < len(lines):
    f = lines[k].split()
    if f and f[0] in ('R', 'V') and len(f) >= 4:
        n = int(f[3]); prog = [[o, int(i), int(j), int(d)] for o, i, j, d in (lines[k + 1 + t].split() for t in range(n))]
        p = P[f[1]]; e = validate.run(p.sv, p.targets, p.limit, prog, 48)
        if e: bad += 1; print('BAD', f[:4], e)
        else: ok += 1
        k += n + 1
    else: k += 1
print('valid %d invalid %d' % (ok, bad))
