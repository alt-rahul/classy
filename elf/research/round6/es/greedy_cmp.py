import sys, random, time, es
P = {p.id: p for p in es.load_puzzles('scored')}
def closure(p, keep, rec):
    S = set(p.sv); have = set(S)
    if 1 in keep and 1 not in S: pass
    ch = True
    while ch:
        ch = False
        for v in keep:
            if v in have: continue
            for op, a, b in rec[v]:
                if a in have and b in have: have.add(v); ch = True; break
    return have
def greedy(p, V, rec, seed):
    rng = random.Random(seed); T = set(p.targets) - set(p.sv); keep = set(V)
    order = [v for v in V if v not in T]; rng.shuffle(order)
    for x in order:
        k2 = keep - {x}
        if T <= closure(p, k2, rec): keep = k2
    # drop values not needed by targets: reverse reach through one chosen derivation each
    have = closure(p, keep, rec)
    return len(keep)
for ln in list(open(sys.argv[1]))[:int(sys.argv[2])]:
    f = ln.split(); V = [int(x) for x in f[4:]]; p = P[f[1]]; rec = es.recipes(p, V)
    t0 = time.time(); g = min(greedy(p, V, rec, s) for s in range(3)); tg = time.time() - t0
    t0 = time.time(); r = es.solve(p, V, None, 60, ub=None); te = time.time() - t0
    print('superset', f[3], 'greedy(best of 3)', g, '%.1fs' % tg, 'exact', int(r[2]), r[1], '%.1fs' % te, flush=True)
