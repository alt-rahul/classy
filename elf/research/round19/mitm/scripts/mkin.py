"""Write the triwalk P block (puzzle + current record program) for one puzzle id.
Same format as research/round11/xcone/src/mkin.py (ours), but with repo-relative paths.
usage: python3 mkin.py OUT id"""
import sys, json
from progdag import common

out, pid = sys.argv[1], sys.argv[2]
p = {q.id: q for q in common.load_puzzles()}[pid]
prog = common.load_store()[pid]['prog']
s = ['P', pid, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + [str(p.limit), str(p.nreg), str(len(prog))]
with open(out, 'w') as f:
    f.write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
