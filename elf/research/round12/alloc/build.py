# Per-puzzle change history from the public frontier dataset history (hist.pkl, Apache 2.0 data, parsed only).
# run: python3 build.py  -> $S/alloc_hist.pkl : {pid: [(t, v, len, frozenset(values), src)]} (entries only when the program changed), versions [(v,t)]
import sys, pickle, collections
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
H = pickle.load(open(S + 'rl/hist.pkl', 'rb'))
hist = collections.defaultdict(list); bad = 0
for pid in sorted(P):
    p = P[pid]; prev = None; sv = set(p.sv)
    for v, t, progs, src in H:
        pr = progs.get(pid)
        if pr is None or pr == prev: continue
        if check(p, pr): bad += 1; continue
        prev = pr
        hist[pid].append((t, v, len(pr), frozenset(vals(p, pr) - sv), src.get(pid, '?').split(' (')[0].split(':')[0][:28]))
pickle.dump((dict(hist), [(h[0], h[1]) for h in H]), open(S + 'alloc_hist.pkl', 'wb'))
print('bad', bad, 'changes', sum(len(x) - 1 for x in hist.values()))
