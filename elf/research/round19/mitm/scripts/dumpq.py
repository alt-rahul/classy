"""Dump single-target rebuild queries for a program: one line per X: id X |C| n pool..."""
import sys, json
from progdag import Dag, common
P = {p.id: p for p in common.load_puzzles()}
st = common.load_store()
k = sys.argv[1]; mincut = int(sys.argv[2]) if len(sys.argv) > 2 else 6
D = Dag(P[k], st[k]['prog'])
for x in D.order:
    if x not in D.needed: continue
    c = D.cut(x)
    if len(c) < mincut: continue
    pool = D.pool(x, c)
    print(k, P[k].limit, x, len(c), len(pool), *pool)
