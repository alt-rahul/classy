"""Turn a value DAG into a register program (<= nreg registers), keeping a given base order where possible."""
import random
def emit(D, order, sv, nreg=48):
    """order: list of values (topological). Returns program or None if more than nreg registers are needed."""
    S = list(sv)
    last = {}
    for i, v in enumerate(order):
        for x in D[v][1:]: last[x] = i
    reg = {}; free = []
    used = set()
    for i, v in enumerate(S):
        if v in reg: free.append(i)      # duplicate starting value
        else: reg[v] = i
    for v in list(reg):
        if v not in last: free.append(reg.pop(v))
    free += [r for r in range(len(S), nreg)]
    free.sort(reverse=True)
    prog = []
    for i, v in enumerate(order):
        op, a, b = D[v]
        if op == '-' and a < b: a, b = b, a
        if op == '/' and a < b: a, b = b, a
        ra, rb = reg[a], reg[b]
        for x in {a, b}:
            if last.get(x) == i: free.append(reg.pop(x))
        if not free: return None
        d = free.pop()
        if v in last: reg[v] = d
        else: free.append(d)
        prog.append([op, ra, rb, d])
    return prog
def peak(D, order, sv):
    last = {}
    for i, v in enumerate(order):
        for x in D[v][1:]: last[x] = i
    live = len({v for v in sv if v in last}); pk = live
    for i, v in enumerate(order):
        op, a, b = D[v]
        for x in {a, b}:
            if last.get(x) == i: live -= 1
        pk = max(pk, live + 1)
        if v in last: live += 1
    return pk
def alap(D, base, S):
    """order = base order restricted to D, with values of D missing from base inserted just before their first user."""
    inb = [v for v in base if v in D]
    have = set(inb); out = []; done = set(S)
    def put(v):
        if v in done: return
        for x in D[v][1:]:
            if x not in done:
                put(x)
        done.add(v); out.append(v)
    for v in inb: put(v)
    for v in D: put(v)
    return out
def schedule(D, base, sv, nreg=48, iters=20000, seed=0):
    S = set(sv)
    order = alap(D, base, S)
    p = emit(D, order, sv, nreg)
    if p is not None: return p
    # local search: move one value to a random legal position, minimise peak
    rnd = random.Random(seed)
    pos = {v: i for i, v in enumerate(order)}
    U = {}
    for v, d in D.items():
        for x in d[1:]: U.setdefault(x, []).append(v)
    cur = peak(D, order, sv)
    for it in range(iters):
        i = rnd.randrange(len(order)); L = rnd.randint(1, 8)
        seg = order[i:i + L]; segs = set(seg)
        rest = order[:i] + order[i + L:]
        rp = {v: k for k, v in enumerate(rest)}
        lo = max([rp[x] + 1 for v in seg for x in D[v][1:] if x in rp] + [0])
        hi = min([rp[u] for v in seg for u in U.get(v, ()) if u in rp] + [len(rest)])
        if lo > hi: continue
        j = rnd.randint(lo, hi)
        cand = rest[:j] + seg + rest[j:]
        pk = peak(D, cand, sv)
        if pk <= cur:
            order, cur = cand, pk
            if cur <= nreg:
                p = emit(D, order, sv, nreg)
                if p is not None: return p
    return None
