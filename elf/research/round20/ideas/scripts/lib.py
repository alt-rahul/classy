import sys, json, math
sys.path.insert(0, '/home/user/classy/elf/src')
import common
P = {p.id: p for p in common.load_puzzles()}
S = common.load_store()
def vals(p, prog):
    reg = [None]*p.nreg
    for i, v in enumerate(p.sv): reg[i] = v
    out = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        r = a+b if op == '+' else a-b if op == '-' else a*b if op == '*' else a//b
        reg[d] = r; out.append((op, a, b, r))
    return out
