"""Recombination of lineages: union of the value sets of the frontier program and our programs for the same puzzle,
greedy shrink in many random orders (worklist closure), schedule into 48 registers, optional CP-SAT check and triwalk.
usage: python3 recomb.py <pid> <orders> [cpsat_secs] [polish_secs] [lineage tag substring]"""
import sys, json, random, time, collections
from rp import *
sys.path.insert(0, os.path.join(ROOT, 'research/round6/es'))
import es, wlib


def lineage_progs(pid, sub=''):
    out = []
    for ln in open(os.path.join(HERE, '..', 'lineages.jsonl')):
        r = json.loads(ln)
        if r['k'] == pid and sub in r.get('tag', '') and check(P[pid], r['p']) is None: out.append(r['p'])
    return out


class Closure:
    def __init__(self, p, V):
        self.S = set(p.sv); self.rec = es.recipes(p, V); self.vals = list(self.rec)
        self.idx = {v: i for i, v in enumerate(self.vals)}
        self.R = []   # (value index, operand indices (non-start, distinct))
        self.users = collections.defaultdict(list)
        for v, rs in self.rec.items():
            for op, a, b in rs:
                ops = tuple(sorted(set(self.idx[u] for u in (a, b) if u not in self.S)))
                k = len(self.R); self.R.append((self.idx[v], ops, (op, a, b)))
                for u in ops: self.users[u].append(k)
        self.T = [self.idx[t] for t in set(p.targets) - self.S]

    def derivable(self, keep):
        """keep: bool list over vals. returns availability list (closure from the starts)"""
        n = len(self.vals); have = [False] * n; need = [len(ops) for _, ops, _ in self.R]; q = []
        for k, (v, ops, _) in enumerate(self.R):
            if need[k] == 0 and keep[v] and not have[v]: have[v] = True; q.append(v)
        while q:
            u = q.pop()
            for k in self.users[u]:
                need[k] -= 1
                if need[k] == 0:
                    v = self.R[k][0]
                    if keep[v] and not have[v]: have[v] = True; q.append(v)
        return have

    def shrink(self, rng, keep=None, pri=None, bias=0.0):
        n = len(self.vals); keep = [True] * n if keep is None else list(keep); Ts = set(self.T)
        order = [i for i in range(n) if i not in Ts]; rng.shuffle(order)
        if pri is not None: order.sort(key=lambda i: rng.random() + bias * pri.get(self.vals[i], 0))
        for x in order:
            if not keep[x]: continue
            keep[x] = False; have = self.derivable(keep)
            if not all(have[t] for t in self.T): keep[x] = True
        return keep

    def nn_of(self, keep):
        """derivation (value -> (op,a,b)) in closure order, acyclic"""
        n = len(self.vals); have = [False] * n; need = [len(ops) for _, ops, _ in self.R]; q = []; nn = {}
        for k, (v, ops, r) in enumerate(self.R):
            if need[k] == 0 and keep[v] and not have[v]: have[v] = True; q.append(v); nn[self.vals[v]] = r
        while q:
            u = q.pop(0)
            for k in self.users[u]:
                need[k] -= 1
                if need[k] == 0:
                    v = self.R[k][0]
                    if keep[v] and not have[v]: have[v] = True; q.append(v); nn[self.vals[v]] = self.R[k][2]
        return nn


def emit_keep(p, C, keep, base_orders):
    nn = C.nn_of(keep)
    # candidate orders: each base program's order of these values, completed by closure order
    cands = []
    for bo in base_orders:
        pos = {v: i for i, v in enumerate(bo)}
        lev = {}
        def L(v):
            if v in p.sv: return 0
            if v in lev: return lev[v]
            op, a, b = nn[v]; lev[v] = 1 + max(L(a), L(b)); return lev[v]
        od = sorted(nn, key=lambda v: (pos.get(v, 1e9), L(v)))
        # repair topological violations by a stable topological sort with this priority
        pri = {v: i for i, v in enumerate(od)}; placed = set(p.sv); out = []; rem = set(nn)
        import heapq
        indeg = {v: sum(1 for u in set(nn[v][1:]) if u in nn) for v in nn}; us = collections.defaultdict(list)
        for v in nn:
            for u in set(nn[v][1:]):
                if u in nn: us[u].append(v)
        h = [(pri[v], v) for v in nn if indeg[v] == 0]; heapq.heapify(h)
        while h:
            _, v = heapq.heappop(h); out.append(v)
            for w in us[v]:
                indeg[w] -= 1
                if indeg[w] == 0: heapq.heappush(h, (pri[w], w))
        cands.append(out)
    nn2 = {v: (r[0], r[1], r[2]) for v, r in nn.items()}
    pr = wlib.try_emit(p, nn2, cands)
    if pr is None: pr = wlib.try_emit5(p, nn2, cands, tl=30.0)
    return pr


if __name__ == '__main__':
    pid = sys.argv[1]; norders = int(sys.argv[2]); cps = float(sys.argv[3]) if len(sys.argv) > 3 else 0
    pol = float(sys.argv[4]) if len(sys.argv) > 4 else 0; sub = sys.argv[5] if len(sys.argv) > 5 else ''
    p = P[pid]; fprog, F = frontier(pid); progs = [fprog] + lineage_progs(pid, sub)
    progs = sorted(progs, key=len)[:int(os.environ.get('MAXP', '6'))]
    V = set()
    for pr in progs: V |= set(v for _, _, _, v in values(p, pr))
    V -= set(p.sv)
    t0 = time.time(); C = Closure(p, V)
    print(pid, 'frontier', F, 'programs', [len(x) for x in progs], 'union', len(V), 'recipes', len(C.R), '%.1fs' % (time.time() - t0), flush=True)
    rng = random.Random(1); sizes = collections.Counter(); best = None
    base_orders = [[v for _, _, _, v in values(p, pr)] for pr in progs]
    cnt = collections.Counter()
    for pr in progs: cnt.update(set(v for _, _, _, v in values(p, pr)))
    fset = set(v for _, _, _, v in values(p, fprog))
    pri = {v: cnt[v] + (1.0 if v in fset else 0) for v in V}
    for k in range(norders):
        bias = [0.0, 0.3, 1.0, 3.0][k % 4]
        keep = C.shrink(rng, pri=pri, bias=bias); s = sum(keep); sizes[(bias, s)] += 1
        if best is None or s < sum(best): best = keep
    print('shrink sizes', sorted(sizes.items()), '%.0fs' % (time.time() - t0), flush=True)
    pr = emit_keep(p, C, best, base_orders)
    print('best keep', sum(best), 'emitted', len(pr) if pr else None, flush=True)
    if cps > 0:
        hint = [(v, (op, a, b)) for op, a, b, v in values(p, fprog)]
        r = es.solve(p, V, hint, cps, ub=F)
        if r: print('cpsat', int(r[2]), r[1], 'bound', int(r[3]), flush=True)
        if r and r[2] < F:
            pr2 = es.emit(p, r[0])
            if pr2 and (pr is None or len(pr2) < len(pr)): pr = pr2
    if pr and pol > 0:
        pp = polish(p, pr, secs=pol, seed=5); print('polish', len(pr), '->', len(pp), flush=True)
        if len(pp) < len(pr): pr = pp
    if pr:
        if len(pr) <= F: lineage(pid, pr, 'recomb')
        if maybe_store(pid, pr, 'r6-recomb'): print('STORED', len(pr), flush=True)
    print('result', len(pr) if pr else None, 'frontier', F)
