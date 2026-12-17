import sys, csv, math, collections
sys.path.insert(0, '/home/user/classy/elf/src'); sys.path.insert(0, '/home/user/classy/elf/kaggle')
from common import load_puzzles, load_store, check
import queues
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('/home/user/classy/elf/kaggle/families.csv'))} 
def cls(p): return queues.pclass(p, FAM.get(p.id))
def values(p, prog):
    """Return list of (value, op, a_val, b_val) in program order (set-level, first definition of each value)."""
    reg = [None]*p.nreg
    for i, v in enumerate(p.sv): reg[i] = v
    out = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        r = a+b if op == '+' else a-b if op == '-' else a*b if op == '*' else a//b
        reg[d] = r
        out.append((r, op, a, b))
    return out
