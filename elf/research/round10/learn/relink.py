# Essential rewrite between old (28 Nov) and new programs of improved pure puzzles.
# 1) relink: from the new set N walk back toward the old set O (1-1 swaps, then 2-2) at length <= |N| -> N* (closest shorter set found)
# 2) path: from O to N* by steps "add k values of N*\cur, drop >= k values" (cost never rises); k = step width
import itertools, time, random
from lib import *
old = store('1d32806'); new = store('work')
class G:
    def __init__(s, p, U):
        s.vals = sorted(U); s.ix = {v: i for i, v in enumerate(s.vals)}; n = len(s.vals); s.n = n
        s.start = [s.ix[v] for v in set(p.sv)]; s.fixed = set(s.start) | {s.ix[t] for t in p.targets}
        s.tri = []; s.inc = [[] for _ in range(n)]
        for i in range(n):
            a = s.vals[i]
            for j in range(i, n):
                b = s.vals[j]
                for c in (a + b, a * b):
                    k = s.ix.get(c)
                    if k is None or c > p.limit: continue
                    if a * b == c and (a == 1 or b == 1) : 
                        # x*1=x : gives 1 from x (x/x); encode as (x,x)->1 only
                        if a == 1 and b == 1: continue
                        if c == a * b and (a == 1): s.add1(j, i)
                        continue
                    t = len(s.tri); s.tri.append((i, j, k))
                    for m in {i, j, k}: s.inc[m].append(t)
        s.one = s.ix.get(1)
    def add1(s, x, one): pass
    def closure(s, alive):
        known = bytearray(s.n); q = []
        for v in s.start:
            if not known[v]: known[v] = 1; q.append(v)
        if s.one is not None and alive[s.one] and not known[s.one]: known[s.one] = 1; q.append(s.one)
        tri = s.tri; inc = s.inc
        while q:
            v = q.pop()
            for t in inc[v]:
                a, b, c = tri[t]
                if not (alive[a] and alive[b] and alive[c]): continue
                if known[a] and known[b] and not known[c]: known[c] = 1; q.append(c)
                elif known[c]:
                    if known[a] and not known[b]: known[b] = 1; q.append(b)
                    elif known[b] and not known[a]: known[a] = 1; q.append(a)
        return known
    def valid(s, alive):
        k = s.closure(alive)
        for i in range(s.n):
            if alive[i] and not k[i]: return False
        return True
def mask(g, S): 
    m = bytearray(g.n)
    for v in S: m[g.ix[v]] = 1
    return m
def prune(g, al, cand):
    """greedily drop members of cand (indices) while valid; returns list dropped"""
    out = []; ch = True
    while ch:
        ch = False
        for x in cand:
            if al[x] and x not in g.fixed:
                al[x] = 0
                if g.valid(al): out.append(x); ch = True
                else: al[x] = 1
    return out
def relink(g, O, N, budget=60):
    cur = mask(g, N); o = mask(g, O); t0 = time.time()
    while True:
        prog = False
        notO = [i for i in range(g.n) if cur[i] and not o[i] and i not in g.fixed]
        d = prune(g, cur, notO)
        if d: prog = True; continue
        back = [i for i in range(g.n) if o[i] and not cur[i]]
        for y in back:
            cur[y] = 1
            if not g.valid(cur): cur[y] = 0; continue
            ok = False
            for x in notO:
                if not cur[x]: continue
                cur[x] = 0
                if g.valid(cur): ok = True; break
                cur[x] = 1
            if ok: prog = True; prune(g, cur, notO)
            else: cur[y] = 0
        if prog: continue
        # 2-2 swaps
        back = [i for i in range(g.n) if o[i] and not cur[i]]; notO = [i for i in range(g.n) if cur[i] and not o[i] and i not in g.fixed]
        for y1, y2 in itertools.combinations(back, 2):
            if time.time() - t0 > budget: break
            if cur[y1] or cur[y2]: continue
            cur[y1] = cur[y2] = 1
            if not g.valid(cur): cur[y1] = cur[y2] = 0; continue
            d = prune(g, cur, notO)
            if len(d) >= 2: prog = True
            else:
                for x in d: cur[x] = 1
                cur[y1] = cur[y2] = 0
        if not prog or time.time() - t0 > budget: break
    return cur
def path(g, O, tgt, kmax=4, budget=120):
    """steps from O to tgt (mask). returns list of (k, dropped)"""
    cur = mask(g, O); steps = []; t0 = time.time()
    while True:
        need = [i for i in range(g.n) if tgt[i] and not cur[i]]
        extra = [i for i in range(g.n) if cur[i] and not tgt[i] and i not in g.fixed]
        d = prune(g, cur, extra)
        if d: steps.append((0, len(d))); continue
        if not need: break
        done = False
        for k in range(1, kmax + 1):
            best = None
            for A in itertools.combinations(need, k):
                if time.time() - t0 > budget: break
                for a in A: cur[a] = 1
                if g.valid(cur):
                    d = prune(g, cur, extra)
                    if len(d) >= k and (best is None or len(d) > len(best[1])): best = (A, d)
                    for x in d: cur[x] = 1
                for a in A: cur[a] = 0
                if best and len(best[1]) > k: break
            if best:
                for a in best[0]: cur[a] = 1
                for x in best[1]: cur[x] = 0
                steps.append((k, len(best[1]), [g.vals[a] for a in best[0]], [g.vals[x] for x in best[1]])); done = True; break
            if time.time() - t0 > budget: break
        if not done: steps.append(('stuck', len(need), len(extra))); break
    return steps
if __name__ == '__main__':
    import sys
    ids = [pid for pid in sorted(P) if cls(pid) == 'pure' and old[pid]['len'] > new[pid]['len']]
    if len(sys.argv) > 1: ids = ids[int(sys.argv[1])::int(sys.argv[2])]
    out = open(sys.argv[3] if len(sys.argv) > 3 else 'relink.jsonl', 'a')
    for pid in ids:
        p = P[pid]; O = vals(p, old[pid]['prog']); N = vals(p, new[pid]['prog']); t0 = time.time()
        g = G(p, O | N); m = relink(g, O, N); Ns = {g.vals[i] for i in range(g.n) if m[i]}
        st = path(g, O, m)
        rec = dict(id=pid, fam=FAM[pid], old=old[pid]['len'], new=new[pid]['len'], rawAdd=len(N - O), rawRem=len(O - N), essAdd=sorted(Ns - O), essRem=sorted(O - Ns), lenStar=len(Ns - set(p.sv)), steps=st, sec=round(time.time() - t0, 1))
        out.write(json.dumps(rec) + '\n'); out.flush()
        print(pid, FAM[pid], rec['old'], rec['new'], rec['lenStar'], 'raw', rec['rawRem'], rec['rawAdd'], 'ess', len(rec['essRem']), len(rec['essAdd']), [s[:2] for s in st], rec['sec'], flush=True)
