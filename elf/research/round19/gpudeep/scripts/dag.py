"""Value-DAG helpers for elf programs (read-only use of src/common.py for puzzles)."""
import os, sys, json, csv, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'kaggle'))


def puzzles():
    from common import load_puzzles
    return {p.id: p for p in load_puzzles()}


def classes(P):
    import queues
    fam = queues.families()
    return {k: queues.pclass(p, fam.get(k)) for k, p in P.items()}


def run(p, prog):
    """Return (vals in order of first computation, deriv: value -> (op, a, b)) using the first computation of each value."""
    reg = list(p.sv) + [0] * (64 - len(p.sv))
    starts = set(p.sv)
    deriv = {}
    order = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        if op == '+': v = a + b
        elif op == '-': v = a - b
        elif op == '*': v = a * b
        else: v = a // b
        reg[d] = v
        if v not in starts and v not in deriv:
            deriv[v] = (op, a, b)
            order.append(v)
    return order, deriv


def ancestors(v, deriv, starts):
    out = set(); st = [v]
    while st:
        x = st.pop()
        if x in deriv:
            for y in deriv[x][1:]:
                if y not in starts and y not in out:
                    out.add(y); st.append(y)
    return out


def users(deriv):
    u = collections.defaultdict(set)
    for v, (op, a, b) in deriv.items():
        u[a].add(v); u[b].add(v)
    return u


def exclusive_cone(X, deriv, starts, targets):
    """Values (not X) that are needed only for X in this derivation: ancestors of X that are not ancestors of any
    other target (with the program's own derivations)."""
    anc = ancestors(X, deriv, starts)
    other = set()
    for t in targets:
        if t != X and t not in starts:
            other |= ancestors(t, deriv, starts)
            other.add(t)
    return anc - other
