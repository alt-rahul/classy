import sys
from rp import *
pid=sys.argv[1]; fr=[float(x) for x in sys.argv[2].split(',')]
prog,L=frontier(pid); p=P[pid]
nodes,order=dag(p,prog); print(pid,'frontier',L,'dag nodes',len(order),'live',len(live_needed(p,nodes,order)))
for f in fr:
    init=init_prefix(p,prog,f) if f>0 else []
    pr,log,dt=cons(p,init)
    costs=[int(l.split()[2]) for l in log.split('\n') if l.startswith('step cost')]
    print('frac',f,'init',len(init),'->',len(pr) if pr else None,'%.0fs'%dt,'costs',costs,flush=True)
    if not pr: print(log[-300:])
