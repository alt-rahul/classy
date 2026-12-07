# Small-constant layer (computed values < 4096): size, fan-out, relation to length, by class
import sys, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from anat import der
import numpy as np
st=store('work')
rows=collections.defaultdict(list)
for pid,p in P.items():
    if cls(pid)!='rand': continue
    D=der(p,st[pid]['prog']); T=set(p.targets); tb=(sorted(T)[len(T)//2].bit_length()+5)//10*10
    uses=collections.Counter()
    for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1
    sm=[v for v in D if v<4096 and v not in T]
    s16=[v for v in D if 4096<=v<65536 and v not in T]
    f=[uses[v] for v in sm]
    rows[(FAM[pid],tb)].append((len(D),len(T),len(sm),len(s16),sum(1 for x in f if x==1),sum(1 for x in f if x==2),sum(1 for x in f if x>=5),np.mean(f) if f else 0,len(p.sv),sum(1 for s in p.sv if s<4096)))
print('%-22s %3s %6s %7s %5s %5s %5s | %5s %5s %5s %6s | corr(n_small, L | T)'%('class','n','L','n_small','sd','min','max','fan1','fan2','fan5+','meanfan'))
for k in sorted(rows):
    a=np.array(rows[k],float)
    if len(a)<8: continue
    X=np.vstack([a[:,1],np.ones(len(a))]).T; rL=a[:,0]-X@np.linalg.lstsq(X,a[:,0],rcond=None)[0]; rs=a[:,2]-X@np.linalg.lstsq(X,a[:,2],rcond=None)[0]
    print('%-22s %3d %6.1f %7.1f %5.1f %5d %5d | %5.1f %5.1f %5.1f %6.2f | %.2f   4096..65535: %.1f  starts<4096: %.1f'%(str(k),len(a),a[:,0].mean(),a[:,2].mean(),a[:,2].std(),a[:,2].min(),a[:,2].max(),a[:,4].mean(),a[:,5].mean(),a[:,6].mean(),a[:,7].mean(),np.corrcoef(rL,rs)[0,1],a[:,3].mean(),a[:,9].mean()))
