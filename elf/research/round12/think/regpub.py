# Public gains after the Su-YongAn release (30 Nov -> now) vs register peak of the post-SY program, random-like puzzles
import sys, pickle, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb'))
tot=[sum(len(x) for x in pr.values()) for v,t,pr,src in H]
isy=max((tot[i]-tot[i+1],i) for i in range(len(H)-1))[1]
st=store('work'); pre=H[isy][2]; post=H[isy+1][2]; first=H[0][2]
def peak(prog):
    live=set(); pk=0
    for op,i,j,d in reversed(prog):
        live.discard(d); live.add(i); live.add(j); pk=max(pk,len(live)+0)
    return pk
A=collections.defaultdict(lambda:[0,0,0,0,0,0])
for pid,p in P.items():
    if cls(pid)!='rand': continue
    pk=peak(post[pid]); L=len(post[pid])
    b='peak<=44' if pk<=44 else 'peak 45-46' if pk<=46 else 'peak 47' if pk==47 else 'peak 48'
    sz='L<180' if L<180 else 'L 180-219' if L<220 else 'L>=220'
    for k in ((b,'all'),(b,sz)):
        a=A[k]; a[0]+=1; a[1]+=L; a[2]+=L-st[pid]['len']; a[3]+=len(pre[pid])-L; a[4]+=len(pre[pid]); a[5]+= (L>st[pid]['len'])
print('%-12s %-10s %4s %7s | public gain after SY %% (puzzles improved %%) | SY release gain %%'%('peak','size','n','ops'))
for k in sorted(A):
    a=A[k]; print('%-12s %-10s %4d %7d | %5.2f (%4.1f) | %5.2f'%(k[0],k[1],a[0],a[1],100*a[2]/a[1],100*a[5]/a[0],100*a[3]/a[4]))
