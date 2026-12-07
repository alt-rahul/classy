"""max-based exchange level of every universe value w.r.t. the current program: level 0 = current values and starts,
level k = has a recipe (one op) from values of level < k. Reports universe size by level, and where the stored
program's values sit when the universe is built around a weak program."""
import sys, collections, math
import numpy as np
from common_lat import *

def levels(p, U, cur, K=4):
    Ua = np.array(U, dtype=np.int64)
    lev = {v: 0 for v in set(cur) | set(p.sv) if v in set(U)}
    for k in range(1, K + 1):
        W = np.array(sorted(lev), dtype=np.int64); m = len(W)
        def mem(b):
            pos = np.searchsorted(W, b); pos[pos >= m] = 0; return W[pos] == b
        new = []
        for v in U:
            if v in lev: continue
            # v = a + b, v = a - b (a = v + b), v = a * b, v = a / b (a = v * b)
            if mem(v - W[W < v]).any() or mem(v + W).any(): new.append(v); continue
            d = W[(W > 1) & (W <= v)]; d = d[v % d == 0]
            if len(d) and mem(v // d).any(): new.append(v); continue
            q = W[(W > 1) & (W <= p.limit // v)]
            if len(q) and mem(v * q).any(): new.append(v); continue
        for v in new: lev[v] = k
    return lev

if __name__ == '__main__':
    st = load_store(); wdir = sys.argv[1]
    for pid in sys.argv[2:]:
        p = P[pid]; weak = json.load(open('%s/%s.json' % (wdir, pid)))
        hw, _ = lat.hint_of(p, weak); hs, _ = lat.hint_of(p, st[pid]['prog'])
        U, info, score = lat.build_universe(p, set(hw))
        lev = levels(p, U, hw, K=3)
        byk = collections.Counter(lev.values()); byk['inf'] = len(U) - len(lev)
        sk = collections.Counter(lev.get(v, 'inf') if v in set(U) else 'notU' for v in hs)
        print(pid, 'U by level', dict(sorted(byk.items(), key=str)), '| stored values by level', dict(sorted(sk.items(), key=str)), flush=True)
