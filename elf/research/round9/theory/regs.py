from lib import *
P = load_puzzles('scored'); st = load_store()
rows = {r['id']: r for r in json.load(open('rows.json'))}
res = collections.defaultdict(list); opc = collections.defaultdict(collections.Counter)
for p in P:
    prog = st[p.id]['prog']; n = len(prog)
    # liveness: a register is live at step i if it will be read later before being overwritten, or holds a target at the end (targets must be in registers at end)
    # compute values
    regs = [0]*p.nreg
    for i, v in enumerate(p.sv): regs[i] = v
    final = None
    vals = []
    R = list(regs)
    for op, a, b, d in prog:
        x, y = R[a], R[b]
        r = x+y if op == '+' else x-y if op == '-' else x*y if op == '*' else x//y
        R[d] = r; vals.append(r)
    tset = set(p.targets)
    # backward liveness
    live = set()
    peak = len(live); 
    for op, a, b, d in reversed(prog):
        live.discard(d); live.add(a); live.add(b)
        peak = max(peak, len(live)+0)
    r = rows[p.id]
    k = (r['fam'], 'hard' if r['hard'] else 'med')
    res[k].append(peak)
    for op, a, b, d in prog: opc[k][op] += 1
    r['peak'] = peak
for k in sorted(res):
    v = res[k]; c = collections.Counter(v)
    print(k, len(v), 'peak>=47:', sum(x >= 47 for x in v), '==48:', c[48], 'mean %.1f' % (sum(v)/len(v)), 'ops', dict(opc[k]))
json.dump(list(rows.values()), open('rows.json', 'w'))
