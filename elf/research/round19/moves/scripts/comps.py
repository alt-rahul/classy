"""Decompose every improvement event into independent value-level components.
Node = value whose definition differs between old (O) and new (N) program (added, removed, or kept with a new recipe).
Edge = node v - operand x (in the O-def or N-def of v) when x is added or removed (existence changed).
Each component is applicable to O on its own at the value level. roots = kept values with a new recipe.
Writes runs/comps.jsonl (one line per event)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
P = load_puzzles()
B = ROOT + '/research/round19/moves/runs/'
A = json.load(open(B + 'attrib.json'))
def analyse(p, oprog, nprog):
    S = set(p['sv']); tset = set(p['targets']) - S
    Do, oo = defs_of(oprog, p['sv']); Dn, on = defs_of(nprog, p['sv'])
    Do = gc(Do, tset, S); Dn = gc(Dn, tset, S)
    nodes = {v for v in Do if Dn.get(v) != Do[v]} | {v for v in Dn if Do.get(v) != Dn[v]}
    exist = {v for v in nodes if (v in Do) != (v in Dn)}
    par = {v: v for v in nodes}
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for v in nodes:
        for D in (Do, Dn):
            if v in D:
                for x in D[v][1:]:
                    if x in exist: par[find(v)] = find(x)
    groups = {}
    for v in nodes: groups.setdefault(find(v), []).append(v)
    Un = users_of(Dn); Uo = users_of(Do)
    comps = []
    for g in groups.values():
        gs = set(g)
        nN = [v for v in g if v in Dn]; nO = [v for v in g if v in Do]
        roots = [v for v in g if v in Do and v in Dn]
        added = [v for v in g if v not in Do]
        leaves = {x for v in nN for x in Dn[v][1:] if x not in gs}
        # depth of the new sub-DAG (longest path) and max new operands
        memo = {}
        def h(v):
            if v not in memo: memo[v] = 1 + max([h(x) for x in Dn[v][1:] if x in gs and x in Dn] + [0])
            return memo[v]
        height = max([h(v) for v in nN] + [0])
        chain = all(sum(1 for x in set(Dn[v][1:]) if x in gs) <= 1 for v in nN)
        # liveness: are all leaves live at one point of the OLD program? (interval = def .. last use in O order)
        comps.append(dict(nN=len(nN), nO=len(nO), delta=len(nN) - len(nO), roots=roots, nroots=len(roots),
                          root_targets=[p['targets'].index(v) for v in roots if v in tset],
                          ntarg=sum(1 for v in g if v in tset), nleaf=len(leaves), height=height, chain=chain,
                          leaves_non_start=len([x for x in leaves if x not in S]),
                          new=[[v, Dn[v][0], Dn[v][1], Dn[v][2]] for v in nN], old=[[v, Do[v][0], Do[v][1], Do[v][2]] for v in nO],
                          root_bits=max([v.bit_length() for v in roots] + [0]),
                          root_users_o=[len(Uo.get(v, ())) for v in roots]))
    return dict(vo=len(Do), vn=len(Dn), comps=comps)
if __name__ == '__main__':
    out = open(B + 'comps.jsonl', 'w')
    for line in open(B + 'events.jsonl'):
        e = json.loads(line); p = P[e['pid']]
        r = analyse(p, e['old']['prog'], e['new']['prog'])
        r.update(pid=e['pid'], date=e['date'], commit=e['commit'], old_len=e['old']['len'], new_len=e['new']['len'], tag=e['new']['tag'],
                 old_tag=e['old']['tag'], src=A.get('%s|%d' % (e['pid'], e['new']['len'])), limit_digits=len(str(p['limit'])))
        out.write(json.dumps(r) + '\n')
