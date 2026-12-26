"""mitmwalk library (round 19 mitmpack; ours). Same logic as research/round19/mitm/scripts (progdag.py, rebuild.py,
variants.py, mkin.py), consolidated into one module for the flat fleet dataset:

- Dag: program -> value DAG (first derivation of every value), cuts (MFFC) and pools for a single-target rebuild.
- SetDag: value set (a plateau walk dump) -> derivation DAG in closure order.
- queries / run_engine: every value with a cut of MINCUT+ -> the exact meet-in-the-middle engine (mw_mitm) at depth
  min(|cut| - 1, MAXK).
- try_chain: splice a chain into the DAG, prune, schedule into 48 registers (mw_sched) and run the referee
  (src/validate.py through src/common.py).
- pblock / parse_walk_out: the plateau walker's (mw_twdump) input and output formats.

Binaries are looked up next to this file (or in $MW_BIN); the repo root is the first parent with src/common.py
(or $MW_ROOT). Child processes are tracked in CHILD so that a SIGTERM handler can kill the running one.
"""
import os, sys, json, subprocess, time, heapq

HERE = os.path.dirname(os.path.abspath(__file__))


def _root():
    d = os.environ.get('MW_ROOT')
    if d:
        return os.path.abspath(d)
    d = os.path.dirname(HERE)
    while True:
        if os.path.exists(os.path.join(d, 'src', 'common.py')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            raise SystemExit('mw_lib: no src/common.py above %s' % HERE)
        d = nd


ROOT = _root()
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa: E402

BIN = os.environ.get('MW_BIN') or HERE
CHILD = [None]   # the running child process (engine, scheduler or walker), for signal handlers


class ChildTimeout(Exception):
    pass


def run_child(cmd, inp=None, timeout=None, stdin=None, stdout=subprocess.PIPE, stderr=subprocess.PIPE):
    """subprocess.run with the child recorded in CHILD and killed on timeout. Returns (rc, stdout, stderr)."""
    if stdin is None:
        stdin = subprocess.PIPE if inp is not None else subprocess.DEVNULL
    pr = subprocess.Popen(cmd, stdin=stdin, stdout=stdout, stderr=stderr, text=True)
    CHILD[0] = pr
    try:
        out, err = pr.communicate(inp, timeout=timeout)
    except subprocess.TimeoutExpired:
        pr.kill()
        pr.communicate()
        raise ChildTimeout('%s timed out after %.0f s' % (os.path.basename(cmd[0]), timeout or 0))
    finally:
        CHILD[0] = None
    return pr.returncode, out, err


# ------------------------------------------------------------------ program / value-set DAGs (progdag.py, variants.py)
def ev(op, a, b, L):
    if op == '+':
        r = a + b
    elif op == '-':
        if a <= b:
            return None
        r = a - b
    elif op == '*':
        r = a * b
    else:
        if a % b:
            return None
        r = a // b
    return r if 1 <= r <= L else None


def replay(p, prog):
    """list of (value, op, a_value, b_value) per instruction."""
    R = [None] * p.nreg
    for i, v in enumerate(p.sv):
        R[i] = v
    out = []
    for op, i, j, d in prog:
        a, b = R[i], R[j]
        if op == '+':
            r = a + b
        elif op == '-':
            r = a - b
        elif op == '*':
            r = a * b
        else:
            r = a // b
        R[d] = r
        out.append((r, op, a, b))
    return out


class Dag:
    """Program -> value DAG. Values are identified by their integer value; the first instruction that computes a value
    is its derivation."""

    def __init__(self, p, prog):
        self.p = p
        self.starts = list(dict.fromkeys(p.sv))
        self.sset = set(self.starts)
        self.der = {}
        self.order = []
        for r, op, a, b in replay(p, prog):
            if r in self.sset or r in self.der:
                continue
            self.der[r] = (op, a, b)
            self.order.append(r)
        self._finish()

    def _finish(self):
        self.targets = set(self.p.targets)
        self.users = {}
        for v, (op, a, b) in self.der.items():
            for o in {a, b}:
                self.users.setdefault(o, []).append(v)
        self.needed = self._needed(None)

    def _needed(self, cut_at):
        """values needed for all targets; if cut_at is given, its derivation is ignored (it is supplied for free)."""
        need = set()
        stack = [t for t in self.targets if t not in self.sset]
        while stack:
            v = stack.pop()
            if v in need:
                continue
            need.add(v)
            if v == cut_at:
                continue
            op, a, b = self.der[v]
            for o in (a, b):
                if o not in self.sset and o not in need:
                    stack.append(o)
        return need

    def cut(self, x):
        """C(x): x plus every value that becomes dead when x's derivation is dropped."""
        return (self.needed - self._needed(x)) | {x}

    def desc(self, x):
        out = set()
        stack = [x]
        while stack:
            v = stack.pop()
            for u in self.users.get(v, []):
                if u not in out:
                    out.add(u)
                    stack.append(u)
        return out

    def pool(self, x, c=None):
        if c is None:
            c = self.cut(x)
        d = self.desc(x)
        return list(self.starts) + [v for v in self.order if v in self.needed and v not in c and v not in d]


class SetDag(Dag):
    """Value set -> derivation DAG: derivations chosen in closure order (first available, earlier values preferred)."""

    def __init__(self, p, vals):
        self.p = p
        self.starts = list(dict.fromkeys(p.sv))
        self.sset = set(self.starts)
        V = [v for v in vals if v not in self.sset]
        Vs = set(V)
        allv = self.starts + V
        ders = {}
        for i, a in enumerate(allv):
            for b in allv[i:]:
                hi, lo = max(a, b), min(a, b)
                for op, x, y in (('+', a, b), ('*', a, b), ('-', hi, lo), ('/', hi, lo)):
                    r = ev(op, x, y, p.limit)
                    if r is not None and r in Vs:
                        d = (r, op, x, y)
                        ders.setdefault(x, []).append(d)
                        if y != x:
                            ders.setdefault(y, []).append(d)
        avail = set(self.starts)
        self.der = {}
        self.order = []
        queue = list(self.starts)
        while queue:
            nxt = []
            for o in queue:
                for (r, op, x, y) in ders.get(o, ()):
                    if r in avail or x not in avail or y not in avail:
                        continue
                    avail.add(r)
                    self.der[r] = (op, x, y)
                    self.order.append(r)
                    nxt.append(r)
            queue = nxt
        if len(self.der) != len(Vs):
            raise ValueError('set not closed: %d left' % (len(Vs) - len(self.der)))
        if any(t not in avail for t in p.targets):
            raise ValueError('set misses a target')
        self._finish()


# ------------------------------------------------------------------ engine queries (rebuild.py)
def queries(D, mincut, maxdepth):
    """[(X, K, |cut|, pool, cut)] for every needed value with a cut of at least mincut; K = min(|cut| - 1, maxdepth)."""
    out = []
    for x in D.order:
        if x not in D.needed:
            continue
        c = D.cut(x)
        if len(c) < mincut:
            continue
        out.append((x, min(len(c) - 1, maxdepth), len(c), D.pool(x, c), c))
    return out


def run_engine(D, qs, threads, tpq, errpath, timeout):
    """Run mw_mitm on the queries (at most 64 per call). Returns {query index: result}. Raises ChildTimeout or
    RuntimeError (engine exit code != 0)."""
    res = {}
    t_end = time.time() + timeout
    for c0 in range(0, len(qs), 64):
        r = _run_engine(D, qs[c0:c0 + 64], threads, tpq, errpath, max(1.0, t_end - time.time()))
        for k, v in r.items():
            res[c0 + k] = v
    return res


def _run_engine(D, qs, threads, tpq, errpath, timeout):
    S = list(D.starts) + [v for v in D.order if v in D.needed]
    lines = ['%d %d %d %g' % (D.p.limit, threads, 0, tpq), '%d %s' % (len(S), ' '.join(map(str, S))), str(len(qs))]
    for i, (x, K, nc, pool, c) in enumerate(qs):
        lines.append('%d %d %d %d %s' % (i, x, K, len(pool), ' '.join(map(str, pool))))
    with open(errpath, 'a') as errf:
        rc, out, _ = run_child([os.path.join(BIN, 'mw_mitm')], inp='\n'.join(lines) + '\n', timeout=timeout, stderr=errf)
    if rc != 0:
        raise RuntimeError('mw_mitm exit code %s' % rc)
    res = {}
    cur = None
    for ln in out.splitlines():
        f = ln.split()
        if not f:
            continue
        if f[0] == 'R':
            cur = {'qid': int(f[1]), 'X': int(f[2]), 'status': f[3], 'k': int(f[4]), 'secs': float(f[5]),
                   'look': int(f[6]), 'chain': []}
            res[cur['qid']] = cur
        elif f[0] == 'I' and cur is not None:
            cur['chain'].append((int(f[1]), f[2], int(f[3]), int(f[4])))
    if len(res) != len(qs):
        raise RuntimeError('mw_mitm answered %d of %d queries' % (len(res), len(qs)))
    return res


# ------------------------------------------------------------------ splice, schedule, referee (rebuild.py)
def splice(D, x, cut, chain):
    """New derivation map: old needed values minus the cut plus the chain, then dead-code elimination."""
    der = {v: D.der[v] for v in D.needed if v not in cut}
    for v, op, a, b in chain:
        if v in D.sset or v in der:
            continue
        der[v] = (op, a, b)
    need = set()
    stack = [t for t in D.targets if t not in D.sset]
    while stack:
        v = stack.pop()
        if v in need:
            continue
        need.add(v)
        op, a, b = der[v]
        for o in (a, b):
            if o not in D.sset and o not in need:
                stack.append(o)
    return {v: der[v] for v in need}


def topo(D, der, x=None, chainvals=()):
    """Topological order; priority = old position, chain values just before x's old slot."""
    pos = {v: i for i, v in enumerate(D.order)}
    base = pos.get(x, len(D.order))
    cpos = {v: base - 0.5 + 0.001 * i for i, v in enumerate(chainvals)}
    pri = {v: (pos[v] if v in pos and v not in cpos else cpos.get(v, base)) for v in der}
    indeg, users = {}, {}
    for v, (op, a, b) in der.items():
        deps = {o for o in (a, b) if o in der}
        indeg[v] = len(deps)
        for o in deps:
            users.setdefault(o, []).append(v)
    h = [(pri[v], v) for v in der if indeg[v] == 0]
    heapq.heapify(h)
    out = []
    while h:
        _, v = heapq.heappop(h)
        out.append(v)
        for u in users.get(v, []):
            indeg[u] -= 1
            if indeg[u] == 0:
                heapq.heappush(h, (pri[u], u))
    if len(out) != len(der):
        raise RuntimeError('cycle')
    return out


def schedule(D, der, order, tl=20.0, seed=1, timeout=None):
    p = D.p
    sreg = {}
    for i, v in enumerate(p.sv):
        sreg.setdefault(v, i)
    NS = len(p.sv)
    idx = {v: NS + k for k, v in enumerate(order)}
    lines = ['%d %d %d %g %d' % (p.nreg, NS, len(order), tl, seed)]
    for v in order:
        op, a, b = der[v]
        ia = sreg[a] if a in sreg else idx[a]
        ib = sreg[b] if b in sreg else idx[b]
        lines.append('%s %d %d' % (op, ia, ib))
    rc, out, _ = run_child([os.path.join(BIN, 'mw_sched')], inp='\n'.join(lines) + '\n',
                           timeout=timeout if timeout else tl * 3 + 30)
    f = out.split('\n')
    if rc != 0 or not f[0].startswith('OK'):
        return None, (f[0] if f and f[0] else 'sched rc %s' % rc)
    prog = []
    for ln in f[1:]:
        t = ln.split()
        if len(t) == 4:
            prog.append([t[0], int(t[1]), int(t[2]), int(t[3])])
    return prog, f[0]


def try_chain(D, x, cut, chain, tl=20.0, timeout=None):
    """(program or None, number of values after the splice, info)."""
    der = splice(D, x, cut, chain)
    order = topo(D, der, x, [c[0] for c in chain])
    prog, info = schedule(D, der, order, tl, timeout=timeout)
    if prog is None:
        return None, len(der), info
    err = common.check(D.p, prog)
    if err:
        return None, len(der), 'INVALID ' + err
    return prog, len(der), info


# ------------------------------------------------------------------ plateau walker I/O (mkin.py, tw_dump.cpp)
def pblock(p, prog):
    """The walker's P block: puzzle + program."""
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + \
        [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'


def parse_walk_out(text):
    """The walker's stdout: 'R id n_old n_new' (strictly shorter) or 'V id n_old n_new' (equal-length end state) plus
    n_new lines 'op a b d'. Returns [(kind, id, n_old, program)]."""
    out = []
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        f = lines[i].split()
        i += 1
        if len(f) == 4 and f[0] in ('R', 'V'):
            n = int(f[3])
            prog = []
            for ln in lines[i:i + n]:
                t = ln.split()
                if len(t) == 4:
                    prog.append([t[0], int(t[1]), int(t[2]), int(t[3])])
            i += n
            if len(prog) == n:
                out.append((f[0], f[1], int(f[2]), prog))
    return out


def read_dumps(path):
    """The walker's dump file: lines 'id tag n v1 .. vn'. Returns [(tag, [values])]."""
    out = []
    if not os.path.exists(path):
        return out
    for ln in open(path):
        f = ln.split()
        if len(f) < 3:
            continue
        try:
            n = int(f[2])
            vals = [int(x) for x in f[3:]]
        except ValueError:
            continue
        if len(vals) == n:
            out.append((f[1], vals))
    return out
