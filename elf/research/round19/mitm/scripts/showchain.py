"""Print the new chain of each control as an expression tree over pool leaves (P = pool value, with bit size)."""
import sys, json
from progdag import Dag, common
P = {p.id: p for p in common.load_puzzles()}
C = json.load(open(sys.argv[1]))
def expr(D, v, chain):
    if v not in chain:
        return 'p%d' % v.bit_length()
    op, a, b = D.der[v]
    return '(%s %s %s)' % (expr(D, a, chain), op, expr(D, b, chain))
def cost(D, v, chain):
    if v not in chain: return 0
    op, a, b = D.der[v]; return 1 + cost(D, a, chain) + cost(D, b, chain)
for c in C:
    p = P[c['puzzle']]; Dn = Dag(p, c['newprog']); x = c['X']; cn = Dn.cut(x)
    print(c['puzzle'], c['oldlen'], '->', c['newlen'], 'depth', c['depth'], 'freed', c['freed'], 'treecost', cost(Dn, x, cn), 'X bits', x.bit_length(), 'limit bits', p.limit.bit_length())
    print('   ', expr(Dn, x, cn))
