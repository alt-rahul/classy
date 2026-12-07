# Public wins on random-like puzzles after the Su-YongAn release: how much of the SHARED layer (fan-out >= 2, non-target) of the old program is replaced?
import sys, pickle, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from anat import der
import numpy as np
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb'))
tot=[sum(len(x) for x in pr.values()) for v,t,pr,src in H]
isy=max((tot[i]-tot[i+1],i) for i in range(len(H)-1))[1]
rows=[]; rowsSY=[]
def cmp(p,a,b):
    Da=der(p,a); Db=der(p,b); T=set(p.targets); uses=collections.Counter()
    for v,(op,x,y) in Da.items(): uses[x]+=1; uses[y]+=1
    sh=[v for v in Da if v not in T and uses[v]>=2]; pr=[v for v in Da if v not in T and uses[v]<2]
    return (len(Da)-len(Db),len(sh),sum(1 for v in sh if v not in Db),len(pr),sum(1 for v in pr if v not in Db),len(Da))
for i in range(len(H)-1):
    a=H[i][2]; b=H[i+1][2]
    for pid in P:
        if cls(pid)!='rand' or pid not in a or pid not in b or len(b[pid])>=len(a[pid]): continue
        (rowsSY if i==isy else rows if i>isy else []).append(cmp(P[pid],a[pid],b[pid]))
for name,R in (('public steps after the release',rows),('Su-YongAn release',rowsSY)):
    a=np.array(R,float)
    print('%s: events %d, median gain %.0f | shared values (fan>=2): median %d, replaced median %d (%.0f%%), quartiles %s | private: median %d, replaced median %d (%.0f%%)'%(name,len(a),np.median(a[:,0]),np.median(a[:,1]),np.median(a[:,2]),100*a[:,2].sum()/a[:,1].sum(),np.quantile(a[:,2],[.1,.25,.75,.9]).round(0),np.median(a[:,3]),np.median(a[:,4]),100*a[:,4].sum()/a[:,3].sum()))
    print('   share of events replacing <=2 shared values: %.1f%%, <=5: %.1f%%, >=10: %.1f%%'%(100*(a[:,2]<=2).mean(),100*(a[:,2]<=5).mean(),100*(a[:,2]>=10).mean()))
