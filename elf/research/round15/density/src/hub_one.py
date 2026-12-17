"""validate one HUBSCAN rollout with given hub steps: hub_one.py PID 'v,op,a,b' ..."""
import sys, json, re
sys.argv_keep = sys.argv[:]; pid = sys.argv[1]; hubs = [(int(v), op, int(a), int(b)) for v, op, a, b in (h.split(',') for h in sys.argv[2:])]
sys.argv = sys.argv[:1] + ['scored_0701']
import importlib.util, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hubscan.py')).read().rsplit('\nmain()', 1)[0]
g = {'__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hubscan.py'), '__name__': 'hs'}
exec(compile(src, 'hubscan.py', 'exec'), g)
g['R'] = g['Reach']()
P = {p.id: p for p in g['load_puzzles']()}; p = P[pid]
r = g['prune'](p, g['rollout'](p, hubs, maxd=4)); prog = g['to_prog'](p, r)
print(pid, 'len', len(prog), 'check', g['check'](p, prog), 'frontier', g['load_store']()[pid]['len'])
json.dump({pid: prog}, open('found/%s.json' % pid, 'w'))
