import sys, csv, math, collections
ROOT='/home/user/classy/elf'
sys.path.insert(0,ROOT+'/src'); sys.path.insert(0,ROOT+'/kaggle')
from common import load_puzzles, load_store, check
import queues
fam={r['id']:r['fam'] for r in csv.DictReader(open(ROOT+'/kaggle/families.csv'))}
def cls(p): return queues.pclass(p,fam.get(p.id))
def trace(p,prog):
    """returns list of (val, op, a_val, b_val) per instruction, plus register sim"""
    reg=[0]*p.nreg
    for i,v in enumerate(p.sv): reg[i]=v
    out=[]
    for op,a,b,d in prog:
        x,y=reg[a],reg[b]
        if op=='+': v=x+y
        elif op=='-': v=x-y
        elif op=='*': v=x*y
        else: v=x//y
        out.append((v,op,x,y)); reg[d]=v
    return out
