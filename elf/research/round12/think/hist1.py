# public frontier fall by class and bit size, over the history (first version -> last), and across the Su-YongAn release
import sys, pickle, collections, time, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb'))
print(len(H),[ (v,time.strftime('%d%b %H:%M',time.gmtime(t)),sum(len(x) for x in pr.values())) for v,t,pr,src in H[::12]])
def key(pid):
    p=P[pid]; T=sorted(p.targets); tb=T[len(T)//2].bit_length()
    return (cls(pid),FAM[pid] if cls(pid)=='rand' else 'all',(tb+5)//10*10 if cls(pid)=='rand' else 0)
# find SY release: biggest single-version drop
tot=[sum(len(x) for x in pr.values()) for v,t,pr,src in H]
d=[(tot[i]-tot[i+1],i) for i in range(len(H)-1) if len(H[i][2])==1000 and len(H[i+1][2])==1000]
d.sort(reverse=True); print('largest drops',[(x,H[i+1][0],time.strftime('%d%b %H:%M',time.gmtime(H[i+1][1]))) for x,i in d[:4]])
isy=d[0][1]
st=store('work')
A=collections.defaultdict(lambda:[0,0,0,0,0,0])
first=H[0][2]; pre=H[isy][2]; post=H[isy+1][2]; last=H[-1][2]
for pid in P:
    a=A[key(pid)]; a[0]+=1
    a[1]+=len(first.get(pid,[])); a[2]+=len(pre[pid]); a[3]+=len(post[pid]); a[4]+=len(last.get(pid,st[pid]['prog'])); a[5]+=st[pid]['len']
print('first version',H[0][0],time.strftime('%d%b %H:%M',time.gmtime(H[0][1])))
print('%-34s %4s %7s %7s | first->now %% | SY release %% | post-SY->now %%'%('class','n','first','now'))
for k in sorted(A):
    a=A[k]; print('%-34s %4d %7d %7d | %6.2f | %6.2f | %6.2f'%(str(k),a[0],a[1],a[5],100*(a[1]-a[5])/a[1],100*(a[2]-a[3])/a[2],100*(a[3]-a[5])/a[3]))
