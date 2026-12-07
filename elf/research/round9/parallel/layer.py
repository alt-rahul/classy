# Q2 counting: how the frontier uses its mid layer on independent puzzles.
import sys, json, collections, math
sys.path.insert(0, '/home/user/classy/elf/src')
from common import load_puzzles, load_store
P = {p.id: p for p in load_puzzles('scored')}; st = load_store()
fam = json.load(open('/home/user/classy/elf/research/round4/beyond/fam.json'))
def anat(pid):
    p = P[pid]; prog = st[pid]['prog']
    regs = list(p.sv) + [0] * (p.nreg - len(p.sv)); node = {v: None for v in p.sv}; order = []
    live = []
    for op, a, b, d in prog:
        x, y = regs[a], regs[b]
        r = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y
        regs[d] = r
        if r not in node: node[r] = (op, x, y); order.append(r)
    T = set(p.targets); tb = max(T).bit_length()
    uses = collections.Counter(); 
    for v in order:
        op, x, y = node[v]; uses[x] += 1; uses[y] += 1
    # reach: set of targets depending on v
    reach = {v: set() for v in node}
    for v in reversed(order):
        if v in T: reach[v].add(v)
        op, x, y = node[v]
        reach[x] |= reach[v]; reach[y] |= reach[v]
    lo, hi = tb * 0.3, tb * 0.7
    small = [v for v in order if v.bit_length() < lo]; mid = [v for v in order if lo <= v.bit_length() <= hi]
    big = [v for v in order if v.bit_length() > hi and v not in T]
    nt = len(T - set(p.sv))
    # exclusive cone size per target
    exc = collections.Counter()
    for v in order:
        if len(reach[v]) == 1: exc[next(iter(reach[v]))] += 1
    shared = sum(1 for v in order if len(reach[v]) >= 2)
    return dict(pid=pid, tb=tb, L=len(prog), nt=nt, small=len(small), mid=len(mid), big=len(big),
                mid_reach=sum(len(reach[v]) for v in mid) / max(1, len(mid)), mid_uses=sum(uses[v] for v in mid) / max(1, len(mid)),
                excl=sum(exc.values()) / nt, shared=shared, shared_reach=sum(len(reach[v]) for v in order if len(reach[v]) >= 2) / max(1, shared))
rows = [anat(k) for k in sorted(P) if fam[k] == 'independent' and len(P[k].targets) >= 20]
for b in (40, 50, 60):
    R = [r for r in rows if r['tb'] // 10 * 10 == b]
    if not R: continue
    m = lambda k: sum(r[k] for r in R) / len(R)
    print('indep %d-bit: %d puzzles; ops/target %.2f; per puzzle: small %.1f mid %.1f big-nontarget %.1f targets %.1f; exclusive cone/target %.2f (incl. the target); shared values %.1f with mean reach %.1f targets; mid reach %.1f targets, mid uses %.2f' % (
        b, len(R), m('L') / m('nt'), m('small'), m('mid'), m('big'), m('nt'), m('excl'), m('shared'), m('shared_reach'), m('mid_reach'), m('mid_uses')))
    # counting cap
    bits = m('nt') * b - math.lgamma(m('nt') + 1) / math.log(2)
    print('   information: %.0f bits needed; frontier %.2f bits/op; at 7.6 bits/op (tree rate, 48-pool) -> %.0f ops; at 12.17 -> %.0f ops; frontier %.0f' % (bits, bits / m('L'), bits / 7.6, bits / 12.17, m('L')))
