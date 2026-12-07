# Write P-block inputs (current store programs) for the benchmark puzzles into in/.
# usage: python3 gen_inputs.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
from common import load_puzzles, load_store
IDS = ['scored_0496', 'scored_0691', 'scored_0006', 'scored_0012', 'scored_0592', 'scored_0331']
P = {p.id: p for p in load_puzzles()}; st = load_store()
for k in IDS:
    p, prog = P[k], st[k]['prog']
    s = 'P %s %d %s %d %s %d %d %d\n' % (p.id, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)), p.limit, p.nreg, len(prog))
    s += ''.join('%s %d %d %d\n' % tuple(x) for x in prog)
    open(os.path.join(HERE, 'in', 'in_%s.txt' % k[7:]), 'w').write(s)
    print(k, len(prog))
