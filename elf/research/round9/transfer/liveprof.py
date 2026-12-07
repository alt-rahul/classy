# live-register profile of frontier programs (independent hard, peak >= 46)
import sys, json, collections
sys.path.insert(0, '/home/user/classy/elf/research/round9/theory')
from lib import *
P = load_puzzles('scored'); st = load_store()
agg = collections.Counter(); n_p = 0; tot = 0; longlived = []
for p in P:
    if FAM[p.id] != 'independent' or len(p.targets) < 20: continue
    prog = st[p.id]['prog']; n = len(prog)
    # value-level liveness: interval from definition to last read
    lastread = {}; R = {}
    regs = {i: ('s', i) for i in range(len(p.sv))}
    defs = {}
    for i, (op, a, b, d) in enumerate(prog):
        lastread[regs[a]] = i; lastread[regs[b]] = i
        regs[d] = ('v', i); defs[('v', i)] = i
    live = [0] * (n + 1)
    for k, lr in lastread.items():
        s = 0 if k[0] == 's' else defs[k] + 1
        for t in range(s, lr + 1): live[t] += 1
    pk = max(live)
    if pk < 46: continue
    n_p += 1; tot += n
    for t in range(n): agg[pk - live[t]] += 1
    # how many values are live across >= half of the program, and how cheap they are
    longlived.append(sum(1 for k, lr in lastread.items() if lr - (0 if k[0] == 's' else defs[k]) >= n // 2))
print('puzzles', n_p, 'ops', tot)
c = 0
for d in range(0, 12):
    c += agg[d]; print('steps within %d of peak: %.1f%%' % (d, 100 * c / tot))
print('values live over >= half the program: mean %.1f' % (sum(longlived) / len(longlived)))
