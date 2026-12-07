import sys, pickle, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb'))
tot=[sum(len(x) for x in pr.values()) for v,t,pr,src in H]
isy=max((tot[i]-tot[i+1],i) for i in range(len(H)-1))[1]
st=store('work'); post=H[isy+1][2]; pre=H[isy][2]
runs={'<60':736,'60-99':2556,'100-149':24559,'150-199':4930,'200+':777}; wins={'<60':0,'60-99':2,'100-149':21,'150-199':7,'200+':1}
A=collections.defaultdict(lambda:[0,0,0,0,0,0])
for pid in P:
    L=len(post[pid]); b='<60' if L<60 else '60-99' if L<100 else '100-149' if L<150 else '150-199' if L<200 else '200+'
    for k in (b,):
        a=A[(k,cls(pid))]; a[0]+=1; a[1]+=L; a[2]+=L-st[pid]['len']; a[3]+=len(pre[pid])-L; a[4]+=len(pre[pid])
        a=A[(k,'ALL')]; a[0]+=1; a[1]+=L; a[2]+=L-st[pid]['len']; a[3]+=len(pre[pid])-L; a[4]+=len(pre[pid])
T=sum(a[1] for (k,c),a in A.items() if c=='ALL'); R=sum(runs.values())
print('bucket class    n    ops  share%%  goodpjw runs%% wins/1000runs | public gain 30Nov-7Dec: instr  %%/week | SY release %%')
for k in ('<60','60-99','100-149','150-199','200+'):
    for c in ('ALL','pure','rand','small'):
        a=A.get((k,c))
        if not a or a[0]==0: continue
        print('%-8s %-5s %4d %6d %6.1f  %s | %5d  %5.2f | %5.2f'%(k,c,a[0],a[1],100*a[1]/T,('%6.1f %6.2f'%(100*runs[k]/R,1000*wins[k]/runs[k])) if c=='ALL' else ' '*13,a[2],100*a[2]/a[1],100*a[3]/a[4]))
