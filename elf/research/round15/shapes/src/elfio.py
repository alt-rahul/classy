# Mini instances: the starts of a tiny random-like puzzle and j of its targets. Exact optimum (exact.cpp) against the
# public walk engine (triwalk) started from the frontier program cut down to those targets.
import sys, json, random, subprocess, time, copy
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
from winx import steps_of, dce, alloc, HERE
TW='/home/user/classy/elf/research/round14/frontier/bench/bin/triwalk'
def enc_elf(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
def parse_elf(text):
    lines = text.split('\n'); best = None; k = 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] == 'R' and len(ln) >= 4:
            n = int(ln[3]); prog = [[t[0], int(t[1]), int(t[2]), int(t[3])] for t in (l.split() for l in lines[k + 1:k + 1 + n])]
            if best is None or len(prog) < len(best): best = prog
            k += n
        k += 1
    return best
