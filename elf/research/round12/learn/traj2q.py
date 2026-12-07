# trajectory dumps -> Q records: every snapshot S (and every best B) is labelled with the NEXT best set of the same run
import sys, json, collections
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, cls
runs = collections.defaultdict(list)
for fn in sys.argv[2:]:
    for l in open(fn):
        t = l.split(); runs[(t[1], t[2])].append((t[0], int(t[3]), int(t[4]), int(t[5]), t[6:]))
meta = []; f = open('data/%s.q' % sys.argv[1], 'w'); MAXS = 6
for (pid, seed), L in sorted(runs.items()):
    p = P[pid]; bi = [i for i, r in enumerate(L) if r[0] == 'B']
    for a, b in zip([-1] + bi[:-1], bi):
        seg = [i for i in range(a, b) if i >= 0]   # previous best (if any) and the snapshots up to the next best
        if not seg: continue
        if len(seg) > MAXS: seg = [seg[round(j * (len(seg) - 1) / (MAXS - 1))] for j in range(MAXS)]
        N = L[b][4]; span = L[b][1] - (L[a][1] if a >= 0 else 0)
        for i in seg:
            tag, nacc, cost, best, V = L[i]
            f.write('Q %s %d %s %d %s %d %d %d %s %d %s\n' % (pid, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)), p.limit, p.nreg, len(V), ' '.join(V), len(N), ' '.join(N)))
            meta.append(dict(pid=pid, cls=cls(pid), src='syn' + tag, lo=len(V), ln=len(N), add=len(set(N) - set(V)), togo=L[b][1] - nacc, span=span, up=cost - L[b][2], seed=seed))
json.dump(meta, open('data/%s.meta.json' % sys.argv[1], 'w')); print('records', len(meta), 'runs', len(runs), 'bests', sum(1 for L in runs.values() for r in L if r[0] == 'B'))
