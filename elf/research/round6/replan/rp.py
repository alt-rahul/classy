"""Re-plan harness: keep a subset K of a frontier program's values, re-plan the missing targets with the
rolling-pool constructor (exact liveness) seeded with K, register-allocate, validate, optional triwalk polish."""
import sys, os, json, time, subprocess, random, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from common import load_puzzles, load_store, save_store, offer, check
import solver
OPF = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}
P = {p.id: p for p in load_puzzles('scored')}
ARGS = '42,0,0,1,1,0,6,34,1,47,200,0.02,8,40,8000000,0,2,3000,40'.split(',')
BENCH = {
    'i50': ['scored_0001', 'scored_0004', 'scored_0015', 'scored_0033', 'scored_0036', 'scored_0043'],
    'i60': ['scored_0002', 'scored_0020', 'scored_0031', 'scored_0051', 'scored_0058', 'scored_0060'],
    'i40': ['scored_0010', 'scored_0013', 'scored_0023', 'scored_0026'],
    'm60': ['scored_0003', 'scored_0016', 'scored_0088', 'scored_0089', 'scored_0106', 'scored_0111'],
}
BENCH_ALL = [x for k in ('i40', 'i50', 'i60', 'm60') for x in BENCH[k]]


def values(p, prog):
    regs = list(p.sv) + [None] * (p.nreg - len(p.sv)); out = []
    for op, i, j, d in prog:
        a, b = regs[i], regs[j]; v = OPF[op](a, b); regs[d] = v; out.append((op, a, b, v))
    return out


def dag(p, prog):
    """first definition of each value: v -> (op,a,b), plus program order of non-start values"""
    sv = set(p.sv); nodes = {}; order = []
    for op, a, b, v in values(p, prog):
        if v in sv or v in nodes: continue
        nodes[v] = (op, a, b); order.append(v)
    return nodes, order


def reach(p, nodes):
    sv = set(p.sv); T = set(p.targets) - sv; R = collections.defaultdict(set)
    for t in T:
        stk = [t]; seen = set()
        while stk:
            x = stk.pop()
            if x in seen or x in sv: continue
            seen.add(x); R[x].add(t); op, a, b = nodes[x]; stk += [a, b]
    return R


def live_needed(p, nodes, order):
    """drop values no target needs (dead code)"""
    R = reach(p, nodes); return [v for v in order if R[v]]


def init_prefix(p, prog, frac=None, n=None):
    nodes, order = dag(p, prog); order = live_needed(p, nodes, order)
    if n is None: n = int(round(frac * len(order)))
    return [(nodes[v][0], nodes[v][1], nodes[v][2], v) for v in order[:n]]


def init_minus_group(p, prog, G):
    nodes, order = dag(p, prog); R = reach(p, nodes); G = set(G)
    keep = [v for v in order if R[v] and not R[v] <= G]
    return [(nodes[v][0], nodes[v][1], nodes[v][2], v) for v in keep]


def init_reach(p, prog, r):
    nodes, order = dag(p, prog); R = reach(p, nodes); T = set(p.targets)
    keep = [v for v in order if len(R[v]) >= r and v not in T]
    return [(nodes[v][0], nodes[v][1], nodes[v][2], v) for v in keep]


def cons(p, init, args=ARGS, binary='cons6', tl=1800, seed=None):
    args = list(args)
    if seed is not None: args[3] = str(seed)
    if not init and len(set(p.sv)) < 4:
        sv = sorted(set(p.sv)); s0 = sv[0]; init = []; have = set(sv)
        def add(op, a, b):
            v = OPF[op](a, b)
            if v not in have and 1 <= v <= p.limit: init.append((op, a, b, v)); have.add(v)
        add('/', s0, s0)
        if len(sv) < 3: add('+', 1, 1)
        if len(sv) < 2: add('+', 2, 1); add('*', s0, s0)
    inp = '%d %d %s\n%d %s\n%d\n' % (p.limit, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)), len(init))
    inp += ''.join('%s %d %d %d\n' % tuple(s) for s in init)
    t0 = time.time()
    r = subprocess.run(['nice', '-n', '19', os.path.join(HERE, binary)] + [str(a) for a in args], input=inp, capture_output=True, text=True, timeout=tl)
    steps = []
    for ln in r.stdout.split('\n'):
        f = ln.split()
        if f and f[0] == 'S': steps.append((f[1], int(f[2]), int(f[3]), int(f[4])))
    dt = time.time() - t0
    if r.returncode != 0 or not steps: return None, r.stderr, dt
    prog = solver.regalloc(p.sv, steps, p.targets, p.nreg)
    if prog is None: return None, r.stderr + '\nREGALLOC FAIL', dt
    err = check(p, prog)
    if err: return None, r.stderr + '\nINVALID ' + err, dt
    return prog, r.stderr, dt


TW = os.path.join(ROOT, 'research/round6/triwalk')


def enc(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'


def parse_tw(text):
    res = []; L = text.split('\n'); k = 0
    while k < len(L):
        f = L[k].split()
        if f and f[0] in 'RV' and len(f) == 4:
            n = int(f[3]); prog = [[a, int(b), int(c), int(d)] for a, b, c, d in (L[k + 1 + t].split() for t in range(n))]
            res.append((f[0], prog)); k += n + 1
        else: k += 1
    return res


def polish(p, prog, secs=40, seed=1, cfg='--cap 2 --T 0.2 --rb 0.85 --deep 0.4'):
    r = subprocess.run(['nice', '-n', '19', TW, '--time', str(secs), '--seed', str(seed)] + cfg.split(), input=enc(p, prog),
                       capture_output=True, text=True, timeout=secs * 4 + 60)
    best = prog
    for kind, pr in parse_tw(r.stdout):
        if len(pr) < len(best) and check(p, pr) is None: best = pr
    return best


def frontier(pid):
    st = load_store(); return st[pid]['prog'], st[pid]['len']


def lineage(pid, prog, tag):
    with open(os.path.join(HERE, '..', 'lineages.jsonl'), 'a') as f:
        f.write(json.dumps({'k': pid, 'p': prog, 'len': len(prog), 'tag': tag}, separators=(',', ':')) + '\n')


def maybe_store(pid, prog, tag='r6-replan'):
    st = load_store()
    if len(prog) < st[pid]['len'] and offer(st, P[pid], prog, tag):
        save_store(st); return True
    return False
