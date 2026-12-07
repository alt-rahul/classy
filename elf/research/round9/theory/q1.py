from lib import *
P = load_puzzles('scored'); st = load_store()
rows = []
for p in P:
    prog = st[p.id]['prog']; s = ssa(p, prog)
    T = [t for t in p.targets if t not in p.sv]
    tb = sum(math.log2(t) for t in T)
    dig = len(str(max(p.targets)))
    dec = collections.Counter(len(str(t)) for t in p.targets)
    topdec, ntop = max(dec.items(), key=lambda kv: (kv[1], kv[0]))
    rows.append(dict(id=p.id, fam=FAM[p.id], n=len(T), ns=len(p.sv), ops=len(prog), nv=len(s), tb=tb, dig=dig, ntop=ntop, topdec=topdec, lim=p.limit,
                     hard=len(p.targets) >= 20))
json.dump(rows, open('rows.json', 'w'))
def agg(key, rows=rows):
    A = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0])
    for r in rows:
        a = A[key(r)]; a[0] += 1; a[1] += r['n']; a[2] += r['ops']; a[3] += r['tb']; a[4] += r['ops'] - r['nv']
    tot = sum(a[2] for a in A.values())
    print('%-28s %5s %6s %7s %6s %6s %6s %6s %5s' % ('class', 'puz', 'tgts', 'ops', 'share', 'op/t', 'b/tgt', 'b/op', 'dup'))
    for k in sorted(A):
        n, nt, ops, tb, dup = A[k]
        print('%-28s %5d %6d %7d %5.1f%% %6.2f %6.1f %6.2f %5d' % (str(k), n, nt, ops, 100*ops/tot, ops/max(nt,1), tb/max(nt,1), tb/ops, dup))
    print('total', tot)
agg(lambda r: r['fam'])
agg(lambda r: (r['fam'], 'hard' if r['hard'] else 'med'))
agg(lambda r: (r['fam'], 'hard' if r['hard'] else 'med', r['dig']))
