from lib import *
import random
old = store('1d32806'); new = store('work')
random.seed(10)
imp = [pid for pid in sorted(P) if cls(pid) == 'pure' and old[pid]['len'] > new[pid]['len']]
pick = []
for fam, n in (('shared', 7), ('multiplicative', 3), ('mixed', 2)):
    pick += random.sample([x for x in imp if FAM[x] == fam], n)
import os
os.makedirs('in', exist_ok=True)
for pid in pick:
    p = P[pid]; prog = old[pid]['prog']
    s = ['P', pid, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + [str(p.limit), str(p.nreg), str(len(prog))]
    open('in/in_%s.txt' % pid, 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
    print(pid, FAM[pid], old[pid]['len'], new[pid]['len'])
json.dump(pick, open('pick.json', 'w'))
