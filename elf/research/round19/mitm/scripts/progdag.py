"""Program -> value DAG, cuts (MFFC) and pools for the single-target rebuild (round 19 mitm).

A program is replayed on registers. Each instruction defines one value instance. Values are identified by their
integer value; the first instruction that computes a value is its derivation (later recomputations of the same value
are treated as the same node: a pruned program never needs them twice, but we keep them safe below).
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa: E402


def replay(p, prog):
    """Returns list of (value, op, a_value, b_value) per instruction."""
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
    def __init__(self, p, prog):
        self.p = p
        self.rows = replay(p, prog)
        self.starts = list(dict.fromkeys(p.sv))
        self.sset = set(self.starts)
        self.der = {}      # value -> (op, a, b)  (first derivation)
        self.order = []    # computed values in program order (first computation)
        for r, op, a, b in self.rows:
            if r in self.sset or r in self.der:
                continue
            self.der[r] = (op, a, b)
            self.order.append(r)
        self.targets = set(p.targets)
        self.users = {}
        for v, (op, a, b) in self.der.items():
            for o in {a, b}:
                self.users.setdefault(o, []).append(v)
        self.needed = self._needed(None)

    def _needed(self, cut_at):
        """Values needed for all targets; if cut_at is given, its derivation is ignored (it is supplied for free)."""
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
        """C(x): x plus every value that becomes dead when x's derivation is dropped (x itself stays needed)."""
        n2 = self._needed(x)
        return (self.needed - n2) | {x}

    def desc(self, x):
        """values that depend on x (transitively)."""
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
        return [v for v in self.starts] + [v for v in self.order if v in self.needed and v not in c and v not in d]


if __name__ == '__main__':
    import collections
    P = {p.id: p for p in common.load_puzzles()}
    st = common.load_store()
    hist = collections.Counter()
    per = []
    ids = sys.argv[1:] or sorted(st)
    for k in ids:
        rec = st[k]
        if not 150 <= rec['len'] <= 300:
            continue
        D = Dag(P[k], rec['prog'])
        cs = [len(D.cut(x)) for x in D.order if x in D.needed]
        for c in cs:
            hist[c] += 1
        per.append((k, rec['len'], sum(1 for c in cs if c >= 7), sum(1 for c in cs if c >= 8), max(cs)))
    print('programs', len(per))
    print('cut size histogram', sorted(hist.items()))
    print('per program: mean #cuts>=7 %.2f  >=8 %.2f' % (sum(r[2] for r in per) / len(per), sum(r[3] for r in per) / len(per)))
