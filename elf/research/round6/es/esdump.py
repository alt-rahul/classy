"""Exact shrink of annealer supersets dumped by twspare (TW_DUMP lines 'D id best cost v1 v2 ...')."""
import sys, json, time
import es
P = {p.id: p for p in es.load_puzzles('scored')}
tl = float(sys.argv[2]); out = []
for ln in open(sys.argv[1]):
    f = ln.split()
    if not f or f[0] != 'D': continue
    pid, best, cost = f[1], int(f[2]), int(f[3]); V = [int(x) for x in f[4:]]; p = P[pid]
    t0 = time.time(); r = es.solve(p, V, None, tl, ub=best - 1)
    if r is None: print(pid, 'superset', cost, 'best', best, '-> no shorter (infeasible or timeout) %.0fs' % (time.time() - t0), flush=True); continue
    nn, status, obj, bound = r
    prog = es.emit(p, nn)
    ok = prog is not None and es.check(p, prog) is None
    print(pid, 'superset', cost, 'best', best, '-> cpsat', int(obj), status, 'emitted', len(prog) if prog else None, 'valid', ok, '%.0fs' % (time.time() - t0), flush=True)
    if ok and len(prog) < best: json.dump(prog, open(f'esd_{pid}_{len(prog)}.json', 'w'))
