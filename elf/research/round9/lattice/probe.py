"""universe / recipe sizes for a program (no solve). usage: probe.py [store|weakdir] id..."""
import sys, time
from common_lat import *
st = load_store(); src = sys.argv[1]
for pid in sys.argv[2:]:
    p = P[pid]; prog = st[pid]['prog'] if src == 'store' else json.load(open('%s/%s.json' % (src, pid)))
    t0 = time.time()
    hrec, hdep = lat.hint_of(p, prog)
    U, info, score = lat.build_universe(p, set(hrec))
    t1 = time.time()
    rc = lat.build_recipes(p, U, set(p.sv) | set(hrec) | set(p.targets))
    t2 = time.time()
    B, rec, miss = lat.prune(p, U, rc)
    t3 = time.time()
    print(pid, len(prog), info, 'recipes', len(rc), 'pruned vals', len(B), 'recipes', len(rec), 'miss', len(miss),
          'times %.1f %.1f %.1f' % (t1 - t0, t2 - t1, t3 - t2), flush=True)
