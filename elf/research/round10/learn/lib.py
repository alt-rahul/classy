import sys, json, subprocess, collections
R = '/home/user/classy/elf'
sys.path.insert(0, R + '/src'); sys.path.insert(0, R + '/kaggle')
from common import load_puzzles, check
import queues
P = {p.id: p for p in load_puzzles()}
FAM = queues.families()
def store(rev):
    if rev == 'work': return json.load(open(R + '/store/best.json'))
    return json.loads(subprocess.check_output(['git', '-C', R, 'show', rev + ':./store/best.json']))
def cls(pid): return queues.pclass(P[pid], FAM.get(pid))
def vals(p, prog):
    """ordered list of (value, op, a, b) computed; returns set of values incl starts"""
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); V = set(p.sv)
    for op, i, j, d in prog:
        a, b = r[i], r[j]
        v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v; V.add(v)
    return V
