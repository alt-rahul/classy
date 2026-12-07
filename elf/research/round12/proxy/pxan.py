# Shared-layer turnover proxy: analyse one tw_px / tw_rexpx dump (D/W/P/E lines) against the start program.
# usage (lib): rows, info = analyse(dump_path, in_path)
#   reference ("incumbent") = the start program until the first new best, then the newest best (W set + its P program).
#   shared(ref) = computed non-target values with fan-out >= 2 in the reference program (= winshared.py's definition).
#   per D snapshot: t, cost, best, excess = cost - best, rep_inc = |shared(incumbent) - S|, J_inc (non-start values),
#   rep0 / J0 / ex0 = the same against the START program and start length L0, wins so far, replica tag (tw_rex).
import sys, collections, hashlib
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxlib import prog_der
class Pz:  # minimal puzzle record from the P header of an engine input file
    pass
def read_in(path):
    L = open(path).read().split('\n'); h = L[0].split(); p = Pz(); p.id = h[1]; k = 2
    ns = int(h[k]); p.sv = [int(x) for x in h[k + 1:k + 1 + ns]]; k += 1 + ns
    nt = int(h[k]); p.targets = [int(x) for x in h[k + 1:k + 1 + nt]]; k += 1 + nt
    p.limit = int(h[k]); p.nreg = int(h[k + 1]); n = int(h[k + 2])
    prog = [(o, int(i), int(j), int(d)) for o, i, j, d in (L[1 + t].split() for t in range(n))]
    return p, prog
def shared_of(p, prog):
    D = prog_der(p, prog); T = set(p.targets); st = set(p.sv); uses = collections.Counter()
    for v, (op, x, y) in D.items(): uses[x] += 1; uses[y] += 1
    return {v for v in D if v not in T and v not in st and uses[v] >= 2}, {v for v in D if v not in st}
COLS = ['t', 'cost', 'best', 'ex', 'rep_inc', 'J_inc', 'rep0', 'J0', 'ex0', 'wins', 'rep', 'h']
def analyse(dump, inp):
    p, prog = read_in(inp); st = set(p.sv); L0 = len(prog)
    sh0, V0 = shared_of(p, prog); shI, VI = sh0, V0; shL = [sorted(sh0)]
    rows = []; wins = []; lastW = None; tend = 0.0; U = {}; idx = []; off = [0]
    for line in open(dump):
        a = line.split()
        if not a: continue
        tag = a[0]
        if tag == 'P':
            if lastW is None: continue
            pr = [(a[1 + 4 * i], int(a[2 + 4 * i]), int(a[3 + 4 * i]), int(a[4 + 4 * i])) for i in range((len(a) - 1) // 4)]
            shI, VI = shared_of(p, pr); lastW = None; shL.append(sorted(shI)); continue
        if tag in ('W', 'E'):
            t = float(a[1]); tend = max(tend, t)
            if tag == 'W': wins.append((t, int(a[2]))); lastW = True
            continue
        if tag[0] != 'D': continue
        rep = int(tag[1:]) if len(tag) > 1 else -1      # tw_rexpx writes D<k> with k = ladder position (0 = coldest)
        t = float(a[1]); c = int(a[2]); b = int(a[3]); S = set(int(x) for x in a[4:]) - st; tend = max(tend, t)
        h = int.from_bytes(hashlib.blake2b(np.array(sorted(S), dtype=np.uint64).tobytes(), digest_size=8).digest(), 'little') >> 1
        rows.append((t, c, b, c - b, len(shI - S), len(S & VI) / len(S | VI), len(sh0 - S), len(S & V0) / len(S | V0), c - L0, len(wins), rep, h))
        for v in S: idx.append(U.setdefault(v, len(U)))
        off.append(len(idx))
    R = np.array(rows, dtype=np.float64) if rows else np.zeros((0, len(COLS)))
    H = np.array([r[-1] for r in rows], dtype=np.int64)
    sets = (np.array(list(U.keys()), dtype=np.uint64), np.array(idx, dtype=np.uint32), np.array(off, dtype=np.int64))
    return R, H, sets, dict(pid=p.id, L0=L0, nsh0=len(sh0), nV0=len(V0), wins=wins, shared=shL, tend=tend, final=min([L0] + [w[1] for w in wins]))
def metrics(R, H, info, t_lo=0.0, t_hi=1e18, excl_prewin=0.0):
    """proxy counts on snapshots with t_lo <= t < t_hi; excl_prewin > 0 drops snapshots within that many CPU-s before a win"""
    m = (R[:, 0] >= t_lo) & (R[:, 0] < t_hi)
    if excl_prewin > 0:
        for tw, _ in info['wins']: m &= ~((R[:, 0] < tw) & (R[:, 0] >= tw - excl_prewin))
    out = {'n': int(m.sum())}
    for e in (0, 1):
        for k in (5, 10):
            q = m & (R[:, 3] <= e) & (R[:, 4] >= k); out['inc_e%d_k%d' % (e, k)] = len(set(H[q].tolist()))
            q = m & (R[:, 8] <= e) & (R[:, 6] >= k); out['st_e%d_k%d' % (e, k)] = len(set(H[q].tolist()))
        out['occ_e%d' % e] = int((m & (R[:, 3] <= e)).sum())
    for jt in (0.65, 0.55):
        q = m & (R[:, 3] <= 1) & (R[:, 5] < jt); out['inc_e1_J%02d' % int(jt * 100)] = len(set(H[q].tolist()))
    q = m & (R[:, 3] <= 1)
    out['Jq_e1'] = np.quantile(R[q, 5], [0.05, 0.5]).round(3).tolist() if q.sum() else None
    out['maxrep_e1'] = int(R[q, 4].max()) if q.sum() else -1
    return out
if __name__ == '__main__':
    R, H, sets, info = analyse(sys.argv[1], sys.argv[2])
    print(info['pid'], 'L0', info['L0'], 'shared0', info['nsh0'], 'wins', len(info['wins']), 'final', info['final'], 'snapshots', len(R), 'tend %.1f' % info['tend'])
    print(metrics(R, H, info))
