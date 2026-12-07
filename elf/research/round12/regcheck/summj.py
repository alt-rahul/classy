#!/usr/bin/env python3
"""Excess-0 / +1 states kept by the walk (check points that passed a check, any scheduler) and the J of the end V/R program.
usage: summj.py ARM [ARM ...]"""
import sys, glob, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); import common
P = {p.id: p for p in common.load_puzzles()}
def vals(p, prog):
    reg = list(p.sv) + [0] * 48; s = set()
    for o, i, j, d in prog:
        a, b = reg[i], reg[j]; r = {'+': a + b, '-': a - b, '*': a * b, '/': a // b if b else 0}[o]; reg[d] = r; s.add(r)
    return s - set(p.sv)
def blocks(fn):
    L = open(fn).read().split('\n'); k = 0; out = []
    while k < len(L):
        f = L[k].split()
        if f and f[0] in ('R', 'V') and len(f) >= 4:
            n = int(f[3]); out.append((f[0], f[1], [[o, int(i), int(j), int(d)] for o, i, j, d in (L[k + 1 + t].split() for t in range(n))])); k += n + 1
        else: k += 1
    return out
for arm in (sys.argv[1:] if __name__ == '__main__' else []):
    print('==', arm); tot = [0, 0, 0, 0]
    for fn in sorted(glob.glob(os.path.join(HERE, 'dumps', arm + '_scored_*_s1.txt'))):
        k = re.search(r'(scored_\d+)', fn).group(1); e0 = []; e1 = []
        for l in open(fn):
            if l.startswith('C '):
                f = l.split(); c, b, res, rr, j = int(f[2]), int(f[3]), int(f[4]), int(f[5]), float(f[6])
                if res == 1 or rr == 1: (e0 if c <= b else e1).append(j)
        inp = [l.split() for l in open(os.path.join(HERE, 'in', 'in_%s.txt' % k))]
        prog0 = [[o, int(i), int(j), int(d)] for o, i, j, d in inp[1:]]
        jend = '-'
        out = os.path.join(HERE, 'out', arm, 'out_%s_s1.txt' % k)
        if os.path.exists(out):
            for t, pid, prog in blocks(out):
                a, b = vals(P[k], prog0), vals(P[k], prog); jend = '%s%d J %.3f' % (t, len(prog), len(a & b) / len(a | b))
        tot[0] += len(e0); tot[1] += sum(j < 0.8 for j in e0); tot[2] += len(e1); tot[3] += sum(j < 0.8 for j in e1)
        print('%s kept excess0 %3d (J<0.8: %3d, min %.3f) kept +1 %3d (J<0.8: %3d) end %s' % (k, len(e0), sum(j < 0.8 for j in e0), min(e0) if e0 else 1, len(e1), sum(j < 0.8 for j in e1), jend))
    print('TOTAL kept excess0 %d (J<0.8 %d), kept +1 %d (J<0.8 %d)' % tuple(tot))
