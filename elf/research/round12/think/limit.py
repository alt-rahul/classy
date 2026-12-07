# Does value headroom (limit / max target) or register pressure explain the lag of 50/60-bit programs in big shared additive values?
import sys, pickle, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from trend import feats
st=store('work')
def peak(p,prog):
    # live registers in given order: count of registers holding a value that is used later
    n=len(prog); last={}
    for k,(op,i,j,d) in enumerate(prog): last[('r',i,k)]=1
    # simple: liveness by backward scan over registers
    live=set(); pk=0
    for k in range(n-1,-1,-1):
        op,i,j,d=prog[k]; live.discard(d); live.add(i); live.add(j); pk=max(pk,len(live))
    return pk
rows=[]
for pid,p in P.items():
    if FAM[pid]!='independent' or len(p.targets)<28: continue
    T=p.targets; tb=(sorted(T)[len(T)//2].bit_length()+5)//10*10
    f=feats(p,st[pid]['prog']); bits=sum(math.log2(t) for t in T)
    rows.append((tb,p.limit/max(T),f['L'],bits/f['L'],f['big_add'],f['big_shared'],f['mid'],f['fan1'],peak(p,st[pid]['prog']),len(T)))
import numpy as np
for tb in (40,50,60):
    R=[r for r in rows if r[0]==tb]
    for lo,hi in ((1,1.1),(1.1,2),(2,3),(3,5)):
        g=[r for r in R if lo<=r[1]<hi]
        if not g: continue
        a=np.array(g)
        print('bits %d limit/maxT %.1f-%.1f n %2d  T %.1f L %.1f bits/op %.3f big_add %.1f big_shared %.1f mid %.1f fan1 %.1f peak %.1f'%(tb,lo,hi,len(g),a[:,9].mean(),a[:,2].mean(),a[:,3].mean(),a[:,4].mean(),a[:,5].mean(),a[:,6].mean(),a[:,7].mean(),a[:,8].mean()))
