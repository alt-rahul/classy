# Su-YongAn's random-target price on the program's own pool: L0 = T (b / log2(N/2) - 1), N = L. Remainder by class; and residual vs register peak (40-bit).
import sys, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
import numpy as np
st=store('work')
def peak(prog):
    live=set(); pk=0
    for op,i,j,d in reversed(prog): live.discard(d); live.add(i); live.add(j); pk=max(pk,len(live))
    return pk
rows=collections.defaultdict(list)
for pid,p in P.items():
    if FAM[pid]!='independent' or len(p.targets)<12: continue
    T=[t for t in set(p.targets) if t not in p.sv]; tb=(sorted(T)[len(T)//2].bit_length()+5)//10*10; L=st[pid]['len']
    price=sum(math.log2(t)/math.log2(L/2)-1 for t in T)
    rows[tb].append((L,len(T),price,L-price,peak(st[pid]['prog'])))
for tb in sorted(rows):
    a=np.array(rows[tb]); 
    for lo,hi in ((12,20),(20,40)):
        g=a[(a[:,1]>=lo)&(a[:,1]<hi)]
        if len(g)<3: continue
        print('bits %d targets %d-%d n %2d  L %.1f  price %.1f  remainder %.1f (sd %.1f)  peak %.1f | corr(remainder, peak) %.2f'%(tb,lo,hi-1,len(g),g[:,0].mean(),g[:,2].mean(),g[:,3].mean(),g[:,3].std(),g[:,4].mean(),np.corrcoef(g[:,3],g[:,4])[0,1]))
        if tb==40 and lo==20:
            for pk in ((0,42),(43,45),(46,47),(48,48)):
                h=g[(g[:,4]>=pk[0])&(g[:,4]<=pk[1])]
                if len(h): print('      40-bit peak %d-%d: n %d remainder %.1f  L %.1f T %.1f'%(pk[0],pk[1],len(h),h[:,3].mean(),h[:,0].mean(),h[:,1].mean()))
