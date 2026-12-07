# baseline: shared-layer replacement at low excess in the think agent's E6/E7 dumps (frontier programs, stock moves)
import sys, glob, collections
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn'); sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from lib import P, store
from pxan import shared_of
st = store('work')
for f in sorted(glob.glob('../think/e6/tr*.scored_*') + glob.glob('../think/e7/tr_c*.scored_0010')):
    pid = f.split('.')[-1]; p = P[pid]; prog = st[pid]['prog']; L0 = len(prog)
    sh0, V0 = shared_of(p, prog); s0 = set(p.sv)
    c = collections.Counter(); n = 0; mx = collections.defaultdict(int)
    for l in open(f):
        a = l.split()
        if not a or a[0] != 'D': continue
        cost = int(a[2]); S = set(map(int, a[4:])) - s0; e = cost - L0; r = len(sh0 - S); n += 1
        for E in (0, 1, 2):
            if e <= E: mx[E] = max(mx[E], r)
            for k in (5, 10):
                if e <= E and r >= k: c[(E, k)] += 1
    print('%-36s %s snaps %5d shared0 %3d | max shared replaced at ex<=0/1/2: %d %d %d | n(ex<=1, >=5) %d  n(ex<=2,>=5) %d n(ex<=2,>=10) %d' % (f[9:], pid, n, len(sh0), mx[0], mx[1], mx[2], c[(1, 5)], c[(2, 5)], c[(2, 10)]))
