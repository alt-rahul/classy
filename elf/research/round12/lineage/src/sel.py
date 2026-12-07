# Select N lineages of one puzzle from a tw_lin --lin file for arm L: valid programs only, excess <= 1 against the frontier
# snapshot, best length first, then lowest Jaccard to the frontier, greedily skipping any within Jaccard > JSEL of one
# already chosen. If fewer than N qualify, the chosen ones are reused in order (each run has its own seed).
# Writes in/L_<pid>_<k>.txt (k = 1..N) and appends a JSON line to sel.jsonl.
# usage: python3 -I sel.py PID LINFILE N [JSEL]
import json, sys
sys.path.insert(0, '/home/user/classy/elf/research/round12/lineage/src')
import lin2in, snap
D = '/home/user/classy/elf/research/round12/lineage'
pid, fn, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); JSEL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.85
p = lin2in.PZ[pid]; F = lin2in.vals(p, [tuple(x) for x in lin2in.front[pid]]); n0 = len(lin2in.front[pid])
cand = []
try: res = lin2in.parse(fn)
except OSError: res = []
for r in res:
    if r['pid'] != pid or lin2in.common.check(p, r['prog']): continue
    v = lin2in.vals(p, [tuple(x) for x in r['prog']]); ex = len(r['prog']) - n0
    if ex <= 1: cand.append((ex, lin2in.jac(v, F), v, r))
cand.sort(key=lambda c: (c[0], c[1]))
chosen = []
for c in cand:
    if len(chosen) >= N: break
    if all(lin2in.jac(c[2], o[2]) <= JSEL for o in chosen): chosen.append(c)
info = {'pid': pid, 'n_valid': len(cand), 'n_ex0': sum(1 for c in cand if c[0] == 0), 'chosen': [(c[0], round(c[1], 3), c[3]['t']) for c in chosen]}
if chosen:
    for k in range(N):
        c = chosen[k % len(chosen)]
        open(D + '/in/L_%s_%d.txt' % (pid, k + 1), 'w').write(snap.pblock(pid, c[3]['prog']))
open(D + '/sel.jsonl', 'a').write(json.dumps(info) + '\n')
print(json.dumps(info))
