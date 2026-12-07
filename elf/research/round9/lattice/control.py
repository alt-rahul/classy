"""Positive control: from a weak program (public constructor + 0.3 s of its LNS, 21-35% above the store), run
(A) the global model (one CP-SAT solve over the whole universe, hinted with the weak program) and
(B) the exact LNS over the same universe; record how close each gets to the stored length.
usage: control.py TA TB weakdir id...   (appends to control_runs.jsonl)"""
import time
from common_lat import *
st = load_store(); TA, TB, wdir = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
for pid in sys.argv[4:]:
    p = P[pid]; weak = json.load(open('%s/%s.json' % (wdir, pid))); stored = st[pid]['len']
    row = {'id': pid, 'stored': stored, 'weak': len(weak), 'wdir': wdir}
    if TA > 0:
        t0 = time.time()
        pr, info = lat.exchange(p, weak, TA, verbose=False)
        row['A'] = len(pr) if pr is not None and pcheck(p, pr) is None else len(weak)
        row['A_info'] = {k: info.get(k) for k in ('U', 'recipes', 'status', 'obj', 'bound', 't', 'gen_s')}
        row['A_wall'] = round(time.time() - t0, 1)
    if TB > 0:
        t0 = time.time()
        best, info = lat.lns(p, weak, TB, verbose=False)
        row['B'] = len(best) if pcheck(p, best) is None else None
        row['B_info'] = info; row['B_wall'] = round(time.time() - t0, 1)
    for k in ('A', 'B'):
        if k in row and row[k]: row[k + '_gap'] = round(100.0 * (row[k] / stored - 1), 1)
    with open(os.path.join(R, 'control_runs.jsonl'), 'a') as f: f.write(json.dumps(row) + '\n')
    print(pid, 'stored', stored, 'weak', len(weak), 'A', row.get('A'), 'B', row.get('B'), flush=True)
