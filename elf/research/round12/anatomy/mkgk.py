# write engine inputs for the group knock-out replay: before-program of each sampled step + victim groups (oracle / blob / cone / random)
import sys, random, pickle, os
from alib import *
from shw import comps
from a2 import tsets
from replay import groups
ev=events(); rng=random.Random(11); os.makedirs('data/gk',exist_ok=True); meta={}
for i in map(int,sys.argv[1:]):
    e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); UA=users(A); tA=tsets(A,T); prog=e['prog0']
    open('data/gk/in_%d.txt'%i,'w').write('P %s %d %s %d %s %d %d %d\n'%(p.id,len(p.sv),' '.join(map(str,p.sv)),len(p.targets),' '.join(map(str,p.targets)),p.limit,p.nreg,len(prog))+''.join('%s %d %d %d\n'%tuple(x) for x in prog))
    win=[c for c in comps(p,A,B) if len(c[0])>len(c[1])]
    Rw=(set().union(*[c[0] for c in win]) if win else set())-T
    if not Rw: continue
    g=len(Rw); G={'oracle':Rw}
    for k in ('blob','cone','random'): G[k]=groups(p,A,rng,g,k,tA,UA)
    for k,v in G.items(): open('data/gk/g_%d_%s.txt'%(i,k),'w').write(' '.join(map(str,sorted(v)))+'\n')
    meta[i]=dict(pid=e['pid'],LA=len(prog),LB=len(e['prog']),g=g,sizes={k:len(v) for k,v in G.items()},nA=len(A))
    print(i,meta[i])
pickle.dump(meta,open('data/gk/meta_%s.pkl'%sys.argv[1],'wb'))
