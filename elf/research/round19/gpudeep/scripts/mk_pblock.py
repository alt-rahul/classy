"""P blocks (the fleet "elf" protocol, as kaggle/runner.py enc_elf) for store records.
usage: python3 mk_pblock.py OUT id1 [id2 ...]   or   python3 mk_pblock.py OUT --band LO HI N  (random-like, records LO <= len < HI,
N puzzles with the most targets of f >= 5 first)"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dag
HERE = os.path.dirname(os.path.abspath(__file__))
P = dag.puzzles()
best = json.load(open(os.path.join(HERE, '..', '..', '..', '..', 'store', 'best.json')))


def enc(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'


out = sys.argv[1]
if sys.argv[2] == '--band':
    lo, hi, n = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    C = dag.classes(P); sc = []
    for k, v in best.items():
        if C.get(k) != 'rand' or not (lo <= v['len'] < hi): continue
        p = P[k]; vals, der = dag.run(p, v['prog']); st = set(p.sv); tg = [t for t in p.targets if t not in st]
        f5 = sum(1 for X in tg if len(dag.exclusive_cone(X, der, st, tg)) >= 5)
        sc.append((-f5, k))
    ids = [k for _, k in sorted(sc)[:n]]
else:
    ids = sys.argv[2:]
with open(out, 'w') as f:
    for k in ids:
        f.write(enc(P[k], best[k]['prog']))
print(ids)
