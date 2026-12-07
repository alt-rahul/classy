import sys
from lib import *
sys.path.insert(0,'/home/user/classy/elf/research/round6')
P = {p.id: p for p in load_puzzles('scored')}; st = load_store()
def enc(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
for pid in sys.argv[1:]:
    open('in_%s.txt' % pid, 'w').write(enc(P[pid], st[pid]['prog']))
