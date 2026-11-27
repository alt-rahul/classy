import sys
from rp import *
# usage: t3.py pid frac binary 'idx=val,idx=val' seed
pid=sys.argv[1]; f=float(sys.argv[2]); binary=sys.argv[3]
A=list(ARGS)+['0','0.5','1','1','4000','20000','0','1','-1','4']
for kv in sys.argv[4].split(','):
    if kv: i,v=kv.split('='); A[int(i)-1]=v
seed=int(sys.argv[5]) if len(sys.argv)>5 else 1
prog,L=frontier(pid); p=P[pid]
init=init_prefix(p,prog,f) if f>0 else []
pr,log,dt=cons(p,init,args=A,binary=binary,seed=seed)
costs=[int(l.split()[2]) for l in log.split('\n') if l.startswith('step cost')]
print(pid,'front',L,'frac',f,binary,sys.argv[4],'seed',seed,'init',len(init),'->',len(pr) if pr else None,'%.0fs'%dt,'costs',costs,flush=True)
if not pr: print(log[-500:])
if pr: lineage(pid,pr,'t3:%s:%s'%(binary,sys.argv[4]))
