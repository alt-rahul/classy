# What changes structurally as programs get shorter? first(25 Nov) -> pre-SY -> post-SY -> now, independent puzzles by bits
import sys, pickle, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from anat import der
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb'))
tot=[sum(len(x) for x in pr.values()) for v,t,pr,src in H]
isy=max((tot[i]-tot[i+1],i) for i in range(len(H)-1))[1]
st=store('work'); now={k:v['prog'] for k,v in st.items()}
snaps=[('25Nov',H[0][2]),('preSY',H[isy][2]),('postSY',H[isy+1][2]),('now',now)]
def feats(p,prog):
    D=der(p,prog); T=set(p.targets); tb=max(t.bit_length() for t in T)
    uses=collections.Counter(); 
    for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1
    f=collections.Counter(); f['L']=len(D)
    for v,(op,x,y) in D.items():
        f['op'+op]+=1
        big=v.bit_length()>tb-8
        if v in T: f['T_fan0' if uses[v]==0 else 'T_used']+=1; f['Tby'+('M' if op in '*/' else 'A')]+=1; continue
        f['big' if big else 'mid' if v.bit_length()>tb//3 else 'small']+=1
        if uses[v]==1: f['fan1']+=1
        if uses[v]>=4: f['fan4']+=1
        if big:
            f['big_'+('mul' if op in '*/' else 'add')]+=1
            if uses[v]>=2: f['big_shared']+=1
    return f
for bits in (40,50,60):
    ids=[pid for pid in P if FAM[pid]=='independent' and len(P[pid].targets)>=28 and (sorted(P[pid].targets)[len(P[pid].targets)//2].bit_length()+5)//10*10==bits and all(pid in s for _,s in snaps)]
    print('independent',bits,'n',len(ids))
    keys=['L','op+','op-','op*','op/','small','mid','big','big_mul','big_add','big_shared','fan1','fan4','T_used','TbyM']
    print('   %-7s'%''+' '.join('%7s'%k for k in keys))
    for name,s in snaps:
        F=collections.Counter()
        for pid in ids: F.update(feats(P[pid],s[pid]))
        print('   %-7s'%name+' '.join('%7.2f'%(F[k]/len(ids)) for k in keys))
