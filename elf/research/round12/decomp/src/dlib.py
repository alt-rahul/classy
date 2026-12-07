"""Window decomposition library (round 12 decomp). Run everything with python3 -I.

A program is handled as value steps (op, a, b, r) over values. For a window W of targets:
  F  = computed values that are ancestors (in the program's own derivation DAG) of some target outside W, plus those targets;
  X  = the other computed values (needed only by W's targets);
  sub-problem: starts B + F, targets W \\ F, same value_limit, initial program = the steps that derive X (in program order),
  registers = |B + F| + |X| (registers ignored inside the window; the splice re-schedules the full set into 48).
"""
import os, sys, json, random, subprocess, time, hashlib
ROOT = '/home/user/classy/elf'
D = ROOT + '/research/round12/decomp'
sys.path.insert(0, ROOT + '/src')
from validate import run as vrun  # noqa: E402

TW = D + '/bin/tw'
SCHED = D + '/bin/sched'
PROD_ARGS = ['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005']


class Puz:
    __slots__ = ('id', 'sv', 'targets', 'limit', 'nreg')

    def __init__(self, pid, sv, targets, limit, nreg=48):
        self.id, self.sv, self.targets, self.limit, self.nreg = pid, list(sv), list(targets), int(limit), int(nreg)


def read_pblock(path):
    """P-block file (bigctl/in format) -> (Puz, program)."""
    tok = open(path).read().split('\n')
    h = tok[0].split()
    assert h[0] == 'P'
    pid = h[1]; k = int(h[2]); sv = [int(x) for x in h[3:3 + k]]; i = 3 + k
    m = int(h[i]); tg = [int(x) for x in h[i + 1:i + 1 + m]]; i += 1 + m
    L, R, n = int(h[i]), int(h[i + 1]), int(h[i + 2])
    prog = []
    for t in range(n):
        o, a, b, d = tok[1 + t].split()
        prog.append([o, int(a), int(b), int(d)])
    return Puz(pid, sv, tg, L, R), prog


def load_puzzles():
    import csv
    csv.field_size_limit(10 ** 9)
    out = {}
    for r in csv.DictReader(open(ROOT + '/data/puzzles.csv')):
        out[r['id']] = Puz(r['id'], json.loads(r['starting_values']), json.loads(r['targets']), int(r['value_limit']), int(r['registers']))
    return out


def opv(o, a, b):
    if o == '+': return a + b
    if o == '-': return a - b
    if o == '*': return a * b
    if o == '/': return a // b if b and a % b == 0 else 0
    raise ValueError(o)


def steps_of(sv, prog, nreg):
    """register program -> value steps (op, a, b, r), first definition of each computed value only."""
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    seen = set(sv); st = []
    for o, i, j, d in prog:
        a, b = reg[i], reg[j]; r = opv(o, a, b); reg[d] = r
        if r not in seen:
            seen.add(r); st.append((o, a, b, r))
    return st


class Prog:
    """Value-level view of a full program."""

    def __init__(self, p, prog, nreg=None):
        self.p = p
        self.steps = steps_of(p.sv, prog, nreg or p.nreg)
        B = set(p.sv)
        der = {r: (o, a, b) for o, a, b, r in self.steps}
        # keep only values needed for the targets (dead values would be dropped by any re-schedule)
        need = set(); stack = [t for t in set(p.targets) if t not in B]
        while stack:
            v = stack.pop()
            if v in need: continue
            need.add(v); o, a, b = der[v]
            for x in (a, b):
                if x not in B and x not in need: stack.append(x)
        self.steps = [s for s in self.steps if s[3] in need]
        self.der = {r: (o, a, b) for o, a, b, r in self.steps}
        self.order = [s[3] for s in self.steps]
        self.pos = {v: i for i, v in enumerate(self.order)}
        self.B = B
        self.T = [t for t in dict.fromkeys(p.targets)]
        self.Tc = [t for t in self.T if t not in B]
        # ancestor sets of each target (computed values, target included)
        self.anc = {}
        for t in self.Tc:
            s = set(); stack = [t]
            while stack:
                v = stack.pop()
                if v in s: continue
                s.add(v); o, a, b = self.der[v]
                for x in (a, b):
                    if x not in B and x not in s: stack.append(x)
            self.anc[t] = s
        self.n = len(self.steps)

    def split(self, W):
        Wset = set(W)
        F = set()
        for t in self.Tc:
            if t not in Wset: F |= self.anc[t]
        X = [v for v in self.order if v not in F]
        return F, X

    def sub_pblock(self, W, pid=None):
        """P-block text of the window sub-problem and bookkeeping."""
        p = self.p
        F, X = self.split(W)
        starts = list(dict.fromkeys(list(p.sv) + [v for v in self.order if v in F]))
        k = len(starts)
        reg = {v: i for i, v in enumerate(starts)}
        for i, v in enumerate(X): reg[v] = k + i
        tg = [t for t in self.Tc if t in set(X)]
        nregs = k + len(X)
        lines = []
        for v in X:
            o, a, b = self.der[v]
            lines.append('%s %d %d %d' % (o, reg[a], reg[b], reg[v]))
        hdr = ['P', pid or self.p.id, str(k)] + [str(x) for x in starts] + [str(len(tg))] + [str(x) for x in tg]
        hdr += [str(p.limit), str(nregs), str(len(X))]
        return '\n'.join([' '.join(hdr)] + lines) + '\n', dict(F=F, X=X, starts=starts, targets=tg, k=k, nregs=nregs)


def parse_blocks(text):
    """R / V blocks of the engine's stdout -> list of (kind, prog)."""
    res, lines, k = [], text.split('\n'), 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] in ('R', 'V') and len(ln) >= 4:
            n = int(ln[3])
            try:
                prog = [[o, int(i), int(j), int(d)] for o, i, j, d in (lines[k + 1 + t].split() for t in range(n))]
                res.append((ln[0], prog))
            except (ValueError, IndexError):
                pass
            k += n + 1
        else:
            k += 1
    return res


def run_proc(cmd, inp, timeout=None):
    """Run at nice 15, return (stdout, stderr, cpu seconds of the child)."""
    p = subprocess.Popen(['nice', '-n', '15'] + cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = p.communicate(inp, timeout=timeout)
    # rusage of the reaped child: communicate() waits via waitpid; use resource deltas instead
    return out, err


class CpuMeter:
    """CPU of children (engine, scheduler) + this process."""

    def __init__(self):
        t = os.times(); self.c0 = t.children_user + t.children_system; self.s0 = t.user + t.system

    def used(self):
        t = os.times()
        return (t.children_user + t.children_system - self.c0) + (t.user + t.system - self.s0)

    def children(self):
        t = os.times()
        return t.children_user + t.children_system - self.c0


def run_engine(pblock, secs, seed, extra=None):
    cmd = [TW, '--cpu', '--time', '%.2f' % secs, '--seed', str(seed), '--verbose'] + PROD_ARGS + (extra or [])
    return run_proc(cmd, pblock, timeout=secs * 4 + 120)


def full_pblock(p, n=0, prog=None):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog) if prog else n)]
    body = ['%s %d %d %d' % tuple(x) for x in prog] if prog else []
    return '\n'.join([' '.join(s)] + body) + '\n'


def schedule_set(p, values_ordered, seed=1, reps=3, strong=1000000, prune=1):
    """values_ordered: computed values (no starts) in preferred order. -> register program (48 regs) or None."""
    inp = full_pblock(p, 0) + 'S %d %s\n' % (len(values_ordered), ' '.join(str(v) for v in values_ordered))
    out, err = run_proc([SCHED, '--seed', str(seed), '--reps', str(reps), '--strong', str(strong), '--prune', str(prune)], inp, timeout=600)
    ln = out.split('\n')
    if ln and ln[0].startswith('OK'):
        n = int(ln[0].split()[2])
        return [[o, int(i), int(j), int(d)] for o, i, j, d in (ln[1 + t].split() for t in range(n))]
    return None


def check(p, prog):
    return vrun(p.sv, p.targets, p.limit, prog, p.nreg)


def splice_order(P, Xnew_steps, F):
    """Order for the splice scheduler: F values at their old positions, new window values as late as possible
    (targets at their old position, other values just before their earliest consumer)."""
    pos = {}
    for v in P.order:
        if v in F: pos[v] = float(P.pos[v])
    xs = [s[3] for s in Xnew_steps]
    cons = {}
    for o, a, b, r in Xnew_steps:
        for x in (a, b): cons.setdefault(x, []).append(r)
    tset = set(P.T)
    n = float(P.n)
    for v in reversed(xs):
        c = [pos[u] for u in cons.get(v, []) if u in pos]
        if v in tset and v in P.pos: q = float(P.pos[v])
        elif v in tset: q = n
        else: q = n
        if c: q = min(q, min(c) - 1e-3)
        pos[v] = q
    allv = [v for v in pos]
    allv.sort(key=lambda v: pos[v])
    return allv
