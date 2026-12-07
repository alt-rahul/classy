# Synthetic-data inputs: stale programs (old store snapshot, total 133,862) for puzzles outside the 12 controls
import sys, json, random, os
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
old = json.load(open(S + sys.argv[1])); new = store('work')
ctl = {'scored_' + x for x in '0895 0101 0749 0785 0071 0385 0778 0831 0686 0467 0833 0940'.split()}
print('old total', sum(r['len'] for r in old.values()), 'new total', sum(r['len'] for r in new.values()))
random.seed(12); os.makedirs('data/syn_in', exist_ok=True); pick = []
for c, n, mins in (('pure', int(sys.argv[2]), 5), ('rand', int(sys.argv[3]), 4)):
    L = [pid for pid in sorted(P) if pid not in ctl and cls(pid) == c and old[pid]['len'] - new[pid]['len'] >= mins and old[pid]['len'] < 400 and check(P[pid], old[pid]['prog']) is None]
    print(c, 'eligible', len(L)); pick += random.sample(L, min(n, len(L)))
for pid in pick:
    p = P[pid]; prog = old[pid]['prog']
    s = ['P', pid, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + [str(p.limit), str(p.nreg), str(len(prog))]
    open('data/syn_in/in_%s.txt' % pid, 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
json.dump({pid: [cls(pid), old[pid]['len'], new[pid]['len']] for pid in pick}, open('data/syn_pick.json', 'w'))
print(len(pick), 'slack', sum(old[p]['len'] - new[p]['len'] for p in pick))
