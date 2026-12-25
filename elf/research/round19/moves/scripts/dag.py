"""Value-DAG utilities for move anatomy (round 19, agent moves)."""
import csv, json, os
ROOT = '/home/user/classy/elf'
csv.field_size_limit(10**9)

def load_puzzles():
    P = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'puzzles.csv'))):
        P[r['id']] = dict(id=r['id'], sv=json.loads(r['starting_values']), targets=json.loads(r['targets']),
                          limit=int(r['value_limit']), nreg=int(r['registers']), family=r.get('family'))
    return P

def defs_of(prog, sv, nreg=48):
    """value -> (op, a_val, b_val), first definition only; + and * operands sorted. Also order list."""
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    S = set(sv); D = {}; order = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        r = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        reg[d] = r
        if r in S or r in D: continue
        if op in '+*' and a > b: a, b = b, a
        D[r] = (op, a, b); order.append(r)
    return D, order

def gc(D, targets, S):
    live = set(); st = [t for t in targets if t not in S]
    while st:
        v = st.pop()
        if v in live: continue
        live.add(v)
        for x in D[v][1:]:
            if x not in S and x not in live: st.append(x)
    return {v: D[v] for v in live}

def users_of(D):
    U = {}
    for v, (op, a, b) in D.items():
        U.setdefault(a, set()).add(v); U.setdefault(b, set()).add(v)
    return U

def desc(U, t):
    out = set(); st = [t]
    while st:
        v = st.pop()
        for u in U.get(v, ()):
            if u not in out: out.add(u); st.append(u)
    return out

def excl_cone(D, U, t, tset, S):
    """values needed only by t (t included)."""
    C = {t}; ch = True
    # candidates: ancestors of t
    anc = set(); st = [t]
    while st:
        v = st.pop()
        for x in D[v][1:]:
            if x in D and x not in anc: anc.add(x); st.append(x)
    while ch:
        ch = False
        for x in anc:
            if x in C or x in tset: continue
            if U.get(x, set()) <= C: C.add(x); ch = True
    return C

def rebuild_step(D, Dn, t, tset, S):
    """Rebuild target t in DAG D using the derivation of t in Dn.
    Returns (newD, new_vals, removed_vals, pool_size) or None if nothing changes."""
    U = users_of(D)
    de = desc(U, t)
    C = excl_cone(D, U, t, tset, S)
    new = {}   # values that get a new/changed def
    seen = set(); st = [t]
    while st:
        v = st.pop()
        if v in seen or v in S: continue
        seen.add(v)
        if v in D and v != t and v not in de and v not in C:
            continue                      # pool value: stop
        nd = Dn[v]
        if D.get(v) != nd: new[v] = nd
        st.extend(nd[1:])
    if not new: return None
    D2 = dict(D); D2.update(new)
    D2 = gc(D2, tset, S)
    removed = [v for v in D if v not in D2 or (v in new)]   # defs dropped or replaced
    removed_n = len(D) - len(D2) + len(new)   # instructions removed
    pool = len(S) + len(D) - len(C) - len(de - C)
    return D2, new, removed_n, pool, len(C)

def shape(new, t):
    """shape signature of the new sub-DAG rooted at t: 'chain' if every new value has <=1 new operand."""
    def sz(v, memo={}):
        return 1 + sum(sz(x) for x in set(new[v][1:]) if x in new)
    def sig(v):
        ch = sorted((sig(x) for x in set(new[v][1:]) if x in new), reverse=True)
        return '(' + ''.join(ch) + ')'
    maxnew = max(sum(1 for x in set(d[1:]) if x in new) for d in new.values())
    if t not in new: return 'noroot'
    s = sig(t)
    return ('chain' if maxnew <= 1 else 'tree') + ':' + s
