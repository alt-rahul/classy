r"""Positive controls from history pairs: improvements that ONE target's rebuild on the OLD program explains.

For a pair (old, new) and each target X (not a start):
  E      = {X} + ancestors of X in the old DAG that no other target needs (X's private chain in the old program)
  K      = closure of the starts over V_old \ E (value-set semantics: v = a op b with a, b already derived)
  chain  = ({X} + ancestors of X in the new DAG) \ K   (the new program's way to build X on top of K)
  The control is valid when every other target is in K and chain can be derived from K + chain (it can: the new
  program derives it from values in V_new, and V_new \ chain ... is checked explicitly below).
  depth = |chain| (new instructions incl. X), gain = |E| - |chain| (>= 1 for a control).
Writes data/controls_own.jsonl and prints the depth histogram.
"""
import json, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
import dag

HERE = os.path.dirname(os.path.abspath(__file__))


def closure(starts, pool):
    have = set(starts)
    rest = set(pool) - have
    hl = list(have)
    changed = True
    while changed and rest:
        changed = False
        for v in list(rest):
            ok = False
            for a in hl:
                if v > a and (v - a) in have: ok = True; break
                if a > v and (a - v) in have: ok = True; break
                if (v + a) in have: ok = True; break
                if a > 1 and v % a == 0 and (v // a) in have: ok = True; break
                if (v * a) in have: ok = True; break
                if a % v == 0 and (a // v) in have: ok = True; break
            if ok:
                have.add(v); hl.append(v); rest.discard(v); changed = True
    return have


def derivable(K, chain, deriv):
    """chain values derivable in some order from K + chain using the new program's derivations?"""
    have = set(K); left = set(chain)
    while left:
        prog = False
        for v in list(left):
            op, a, b = deriv[v]
            if a in have and b in have:
                have.add(v); left.discard(v); prog = True
        if not prog:
            return False
    return True


def analyse(p, old, new, maxdepth=9):
    starts = set(p.sv)
    vo, do_ = dag.run(p, old); vn, dn = dag.run(p, new)
    Vo, Vn = set(vo), set(vn)
    tg = [t for t in p.targets if t not in starts]
    res = []
    for X in tg:
        if X not in do_ or X not in dn:
            continue
        ancn = dag.ancestors(X, dn, starts) | {X}
        lb = len((ancn - Vo)) + 1
        excl = dag.exclusive_cone(X, do_, starts, tg)
        E = excl | {X}
        if lb > len(E) or lb > maxdepth:
            continue
        K = set(starts)   # closure with the old program's own derivations (in program order)
        for v in vo:
            if v not in E:
                op, a, b = do_[v]
                if a in K and b in K:
                    K.add(v)
        chain = ancn
        if any(t not in K for t in tg if t != X):
            continue
        chain = chain - K
        if len(chain) > len(E) or len(chain) > maxdepth:
            continue
        if not derivable(K, chain, dn):
            continue
        if len(chain) < len(E):
            res.append((len(E) - len(chain), X, len(chain), len(E), K, chain, 'strict'))
        elif Vn <= (K | chain):   # equal-cost rebuild of X, then pruning reaches the new program
            res.append((len(Vo) - len(Vn), X, len(chain), len(E), K, chain, 'lateral'))
    return res


def main():
    P = dag.puzzles(); C = dag.classes(P)
    src = os.path.join(HERE, '..', 'data', 'history.jsonl')
    out = open(os.path.join(HERE, '..', 'data', 'controls_own.jsonl'), 'w')
    stats = collections.Counter(); depth = collections.Counter()
    for line in open(src):
        d = json.loads(line)
        p = P[d['k']]
        stats['pairs'] += 1
        res = analyse(p, d['old'], d['new'])
        if not res:
            continue
        stats['explained'] += 1
        res.sort(key=lambda r: (-r[0], r[2]))
        g, X, dep, oc, K, chain, kind = res[0]
        depth[(C[d['k']], dep)] += 1; stats[kind] += 1
        out.write(json.dumps({'k': d['k'], 'cls': C[d['k']], 't_new': d['t_new'], 'rev_old': d['rev_old'],
                              'rev_new': d['rev_new'], 'lo': d['lo'], 'ln': d['ln'], 'X': X, 'depth': dep,
                              'oldchain': oc, 'gain': g, 'kind': kind, 'pool': len(K), 'nX': len(res), 'chain': sorted(chain),
                              'tag': d['tag'], 'old': d['old'], 'new': d['new']}, separators=(',', ':')) + '\n')
    out.close()
    print(dict(stats))
    for cl in ('rand', 'pure', 'small'):
        print(cl, sorted((k[1], v) for k, v in depth.items() if k[0] == cl))


if __name__ == '__main__':
    main()
