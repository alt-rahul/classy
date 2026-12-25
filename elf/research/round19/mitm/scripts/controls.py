"""Positive controls from the store history: improvements that are exactly one single-target rebuild.

For each consecutive pair of store versions in `git log -- store/best.json` and each improved puzzle (old length >=
MINLEN): S_old, S_new = needed computed values. A value X in both is a clean single-target rebuild if
S_new == (S_old - C_old(X)) | C_new(X) (C = cut, progdag.Dag.cut) and the new chain only reads values of the old pool
P_old(X) (no descendant of X). depth = |C_new(X)| new instructions, freed = |C_old(X)|, gain = freed - depth.
'loose' = S_new is a subset of that union (the new program also dropped other values).
Output: data/controls_git.json (list of dicts with puzzle, commits, old/new programs, X, depth, freed, kind).
"""
import sys, os, json, subprocess
from progdag import Dag, common

MINLEN = int(os.environ.get('MINLEN', '100'))
ROOT = common.ROOT
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'controls_git.json')


def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True, check=True).stdout


def main():
    P = {p.id: p for p in common.load_puzzles()}
    commits = git('log', '--format=%h', '--reverse', '--', 'store/best.json').split()
    prev = None
    res = []
    seen = set()
    for ci, h in enumerate(commits):
        try:
            cur = json.loads(git('show', h + ':elf/store/best.json'))
        except Exception:
            continue
        if prev is not None:
            for k, rec in cur.items():
                o = prev[1].get(k)
                if o is None or rec['len'] >= o['len'] or o['len'] < MINLEN:
                    continue
                p = P[k]
                try:
                    Do = Dag(p, o['prog']); Dn = Dag(p, rec['prog'])
                except Exception:
                    continue
                So = Do.needed; Sn = Dn.needed
                if len(Sn - So) > 9:
                    continue
                best = None
                for x in So & Sn:
                    co = Do.cut(x); cn = Dn.cut(x)
                    u = (So - co) | cn
                    if not Sn <= u:
                        continue
                    kind = 'clean' if Sn == u else 'loose'
                    # new chain leaves must be in the old pool
                    pool = set(Do.pool(x, co))
                    leaves = set()
                    for v in cn:
                        op, a, b = Dn.der[v]
                        for w in (a, b):
                            if w not in cn:
                                leaves.add(w)
                    inpool = leaves <= pool
                    cand = dict(puzzle=k, old=prev[0], new=h, oldlen=o['len'], newlen=rec['len'], X=x, depth=len(cn),
                                freed=len(co), kind=kind, inpool=inpool, target=x in Do.targets)
                    key = (kind != 'clean', not inpool, len(cn))
                    if best is None or key < best[0]:
                        best = (key, cand)
                if best is not None:
                    c = best[1]
                    sig = (k, o['len'], rec['len'])
                    if sig in seen:
                        continue
                    seen.add(sig)
                    c['oldprog'] = o['prog']; c['newprog'] = rec['prog']
                    res.append(c)
                    print(ci, h, k, o['len'], '->', rec['len'], 'X', c['X'], 'depth', c['depth'], 'freed', c['freed'],
                          c['kind'], 'inpool' if c['inpool'] else 'NOTPOOL', flush=True)
        prev = (h, cur)
    json.dump(res, open(OUT, 'w'))
    print('controls', len(res))


if __name__ == '__main__':
    main()
