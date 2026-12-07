# Cohort residuals: how much would the score fall if every puzzle reached its cohort's 10th percentile / min?
import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
import numpy as np
st=store('work')
rows=collections.defaultdict(list)
for pid,p in P.items():
    c=cls(pid); f=FAM[pid]
    if c=='small': continue
    T=sorted(set(p.targets)); bits=sum(math.log2(t) for t in T)
    tb=T[len(T)//2].bit_length()
    nbig=sum(1 for t in T if t.bit_length()>=tb-3)
    rows[(c,f)].append((pid,st[pid]['len'],len(T),bits,len(p.sv),math.log2(max(p.sv)),nbig,sum(math.log2(t) for t in T if t.bit_length()<tb-3)))
tot=0;tot10=0
for k,R in sorted(rows.items()):
    y=np.array([r[1] for r in R],float)
    X=np.array([[r[2],r[3],r[4],r[5],r[6],r[7],1] for r in R],float)
    if len(R)<12: continue
    co,_,_,_=np.linalg.lstsq(X,y,rcond=None); res=y-X@co
    sd=res.std(); q10=np.quantile(res,0.10); q25=np.quantile(res,0.25)
    s10=np.maximum(res-q10,0).sum(); s25=np.maximum(res-q25,0).sum()
    print('%-28s n %3d ops %6d resid sd %5.2f (%.2f%%)  q10 %6.2f  slack to q10 %6.0f (%.2f%%)  to q25 %5.0f'%(k,len(R),y.sum(),sd,100*sd/y.mean(),q10,s10,100*s10/y.sum(),s25))
    tot+=s10; tot10+=s25
print('total slack to q10',tot,'to q25',tot10)
