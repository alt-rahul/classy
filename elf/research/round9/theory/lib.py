import sys, os, json, math, collections
sys.path.insert(0, '/home/user/classy/elf/src')
from common import load_puzzles, load_store
FAM = json.load(open('/home/user/classy/elf/research/round4/beyond/fam.json'))
def ssa(p, prog):
    """returns list of (val, op, aval, bval) in order (first occurrence of each new value), and set of start vals"""
    regs = [0]*p.nreg
    for i, v in enumerate(p.sv): regs[i] = v
    seen = set(p.sv); out = []
    for op, a, b, d in prog:
        x, y = regs[a], regs[b]
        r = x+y if op == '+' else x-y if op == '-' else x*y if op == '*' else x//y
        regs[d] = r
        if r not in seen:
            seen.add(r); out.append((r, op, x, y))
    return out
def bits(v): return v.bit_length()
def cls(p):
    f = FAM.get(p.id, '?')
    return f
