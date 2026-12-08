"""Positive controls for register fitting: the store program of a puzzle (fits 48 by construction) as steps
[value, op, a, b] in a random topological order (seeded). usage: python3 mkctl.py PID SEED OUT.json"""
import json, random, sys
sys.path.insert(0, '/home/user/classy/elf/src'); sys.path.insert(0, '/home/user/classy/elf/research/round12/regwall')
import common
from land import peak_of
pid, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
P = {p.id: p for p in common.load_puzzles()}; p = P[pid]; st = common.load_store(); prog = st[pid]['prog']
reg = [None] * 48
for i, v in enumerate(p.sv): reg[i] = v
steps = []
for op, i, j, d in prog:
    a, b = reg[i], reg[j]; v = {'+': a + b, '-': a - b, '*': a * b, '/': a // b if b else 0}[op]
    steps.append([v, op, a, b]); reg[d] = v
rng = random.Random(seed); have = set(p.sv); left = list(steps); order = []
while left:
    ready = [s for s in left if s[2] in have and s[3] in have]
    s = rng.choice(ready); order.append(s); have.add(s[0]); left.remove(s)
print(pid, len(order), 'store order peak', peak_of(p.sv, [tuple(s) for s in steps]), 'shuffled peak', peak_of(p.sv, [tuple(s) for s in order]))
json.dump({pid: order}, open(out, 'w'))
