import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
st=store('work')
rows=[]
for pid,p in P.items():
    if FAM[pid]!='independent': continue
    T=set(p.targets); tb=sorted(t.bit_length() for t in T)[len(T)//2]
    L=st[pid]['len']; bits=sum(math.log2(t) for t in T)
    rows.append(((tb+5)//10*10,len(T),L,bits/L,len(p.sv),pid))
for b in (40,50,60):
    R=[r for r in rows if r[0]==b]
    print('bits',b,'n',len(R))
    by=collections.defaultdict(list)
    for r in R: by[r[1]//4*4].append(r)
    for k in sorted(by):
        g=by[k]; print('   targets %2d-%2d n %2d  meanL %6.1f  ops/T %.2f  bits/op %.3f  nstart %.1f'%(k,k+3,len(g),sum(r[2] for r in g)/len(g),sum(r[2] for r in g)/sum(r[1] for r in g),sum(r[3] for r in g)/len(g),sum(r[4] for r in g)/len(g)))
import numpy as np
for b in (40,50,60):
    R=[r for r in rows if r[0]==b and r[1]>=20]
    x=np.array([r[1] for r in R],float); y=np.array([r[2] for r in R],float)
    A=np.vstack([x,np.ones(len(x))]).T; (s,i),res,_,_=np.linalg.lstsq(A,y,rcond=None)
    print(b,'L = %.2f*T + %.1f'%(s,i),'resid sd %.2f'%np.std(y-A@np.array([s,i])),'T range',x.min(),x.max(), 'mean bits/target', np.mean([r[3]*r[2]/r[1] for r in R]))
