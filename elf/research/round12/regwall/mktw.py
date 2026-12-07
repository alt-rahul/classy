#!/usr/bin/env python3
"""Write a triwalk/tw_dump input block (P line + program) for a value set given as steps JSON, with a
relaxed register count (default 64) so that the walk itself ignores the 48-register wall.
usage: python3 mktw.py PID STEPS_JSON OUT [--nreg 64]"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import land, common
pid, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
nreg = int(sys.argv[sys.argv.index('--nreg') + 1]) if '--nreg' in sys.argv else 64
P = {q.id: q for q in common.load_puzzles()}; p = P[pid]
d = json.load(open(src))
if isinstance(d, dict): d = d.get(pid, d); d = d['steps'] if isinstance(d, dict) else d
steps = [tuple(s) for s in d]
land.check_steps(p, steps)
prog = land.alloc(p.sv, steps, nreg)
assert prog is not None
s = ['P', pid, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + [str(p.limit), str(nreg), str(len(prog))]
open(out, 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
print(pid, len(prog), 'steps ->', out)
