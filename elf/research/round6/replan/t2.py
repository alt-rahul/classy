import sys
from rp import *
pid=sys.argv[1]; f=float(sys.argv[2]); binary=sys.argv[3]; extra=sys.argv[4].split(',') if len(sys.argv)>4 and sys.argv[4] else []
seed=int(sys.argv[5]) if len(sys.argv)>5 else 1
prog,L=frontier(pid); p=P[pid]
init=init_prefix(p,prog,f) if f>0 else []
pr,log,dt=cons(p,init,args=ARGS+extra,binary=binary,seed=seed)
costs=[int(l.split()[2]) for l in log.split('\n') if l.startswith('step cost')]
print(pid,'front',L,'frac',f,binary,extra,'init',len(init),'->',len(pr) if pr else None,'%.0fs'%dt,'costs',costs,flush=True)
if not pr: print(log[-500:])
if pr: lineage(pid,pr,'t2:%s:%s'%(binary,','.join(extra)))
