# victim groups from the exact essential diff (CP-SAT optimal hybrids in ess2.pkl): the removed set A - S, and a random group of the same size
import sys, random, pickle, re
from alib import *
ev=events(); rng=random.Random(5); out=pickle.load(open('data/ess2.pkl','rb')); ids=[]
for i,(S,lb) in sorted(out.items()):
    e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); T=set(p.targets); add=len(S-set(A))
    if lb<add or add==0: continue
    G=set(A)-S-T; prog=e['prog0']; nt=[v for v in A if v not in T]
    open('data/gk/in_%d.txt'%i,'w').write('P %s %d %s %d %s %d %d %d\n'%(p.id,len(p.sv),' '.join(map(str,p.sv)),len(p.targets),' '.join(map(str,p.targets)),p.limit,p.nreg,len(prog))+''.join('%s %d %d %d\n'%tuple(x) for x in prog))
    open('data/gk/g_%d_ess.txt'%i,'w').write(' '.join(map(str,sorted(G)))+'\n')
    open('data/gk/g_%d_essrand.txt'%i,'w').write(' '.join(map(str,rng.sample(nt,len(G))))+'\n')
    ids.append(i); print(i,e['pid'],'rem',len(G),'add',add)
print(' '.join(map(str,ids)))
