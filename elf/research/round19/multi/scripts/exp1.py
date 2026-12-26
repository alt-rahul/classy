import sys, json, time, pickle, os
sys.path.insert(0, '/home/user/classy/elf/research/round19/multi/scripts')
import jln
from dag import load_puzzles, defs_of, gc
P = load_puzzles(); pid = 'scored_0857'
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] == pid and e['date'] >= '2026-12-22' and e['old']['len'] - e['new']['len'] >= 3: break
p = P[pid]; S = set(p['sv'])
D, order = defs_of(e['old']['prog'], p['sv'], p['nreg']); D = gc(D, p['targets'], S)
f = 'runs/uni_0857.pkl'
if os.path.exists(f): rec = pickle.load(open(f, 'rb'))
else:
    rec = jln.build_universe(p['sv'], D, p['targets'], p['limit'], 150, 150); pickle.dump(dict(rec), open(f, 'wb'))
cs = sorted(D)[::40]
for K in (12, 20, 30):
    for c in cs:
        nb = jln.neighbourhood(D, S, c, K)
        t0 = time.time()
        newD, status, bound = jln.solve(p['sv'], D, p['targets'], rec, 20, 1, None, fix=set(D) - nb)
        print(K, c.bit_length(), status, bound, len(newD), '%.1fs' % (time.time() - t0), flush=True)
