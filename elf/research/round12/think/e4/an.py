# E4: what is removed at a win, and is there a slow variable ("need" of small constants) before wins?
import sys, glob, collections, math
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
import numpy as np
SM=4096
def need(S, starts, T):
    """need[x] = number of values y (non-start) all of whose derivations inside S use x; nder[y] = number of derivations"""
    Sset=set(S)|set(starts); nd={}; nee=collections.Counter()
    for y in S:
        if y in starts: continue
        ders=[]
        for a in Sset:
            if a==y: continue
            if a<y:
                b=y-a
                if b in Sset and b>=a and b!=y: ders.append((a,b))       # a+b
                if y%a==0 and a>1:
                    b=y//a
                    if b in Sset and b>=a and b!=y: ders.append((a,b))   # a*b
            else:
                b=a-y
                if b in Sset and b!=y: ders.append((a,b))                 # a-b=y
                if a%y==0:
                    b=a//y
                    if b in Sset and b!=y and b>1: ders.append((a,b))     # a/b=y
        nd[y]=len(ders)
        if ders:
            common=set(ders[0])
            for d in ders[1:]: common&=set(d)
            for x in common: nee[x]+=1
    return nee, nd
rows=[]; wins=[]
for f in sorted(glob.glob('tr.scored_*')):
    pid=f.split('.')[1]; p=P[pid]; starts=set(p.sv); T=set(p.targets)
    L=[l.split() for l in open(f)]
    D=[(l[0],int(l[1]),int(l[2]),int(l[3]),frozenset(map(int,l[4:]))) for l in L if len(l)>4]
    wt=[d[1] for d in D if d[0]=='W']
    prev=None
    for k,(typ,t,c,b,S) in enumerate(D):
        if typ=='W' and prev is not None:
            rem=prev[4]-S; add=S-prev[4]
            def cl(x): return 'small' if x<SM else 'big' if x.bit_length()>max(T).bit_length()-8 else 'mid'
            net=collections.Counter(cl(x) for x in prev[4])-collections.Counter()
            cs0=collections.Counter(cl(x) for x in prev[4]); cs1=collections.Counter(cl(x) for x in S)
            wins.append((pid,t,len(prev[4])-len(S),{k2:cs1[k2]-cs0[k2] for k2 in ('small','mid','big')},len(rem),len(add),prev[2]-prev[3]))
        if typ=='D':
            nxt=[w for w in wt if w>t]; dt=(nxt[0]-t) if nxt else None
            ex=c-b
            if ex<=3:
                nee,nd=need(S,starts,T)
                sm=[x for x in S if x<SM and x not in starts and x not in T]
                nonT=[x for x in S if x not in starts and x not in T]
                ns=sorted(nee[x] for x in sm) or [9]
                na=sorted(nee[x] for x in nonT)
                rows.append((pid,t,ex,dt,len(sm),ns[0],sum(1 for v in ns if v<=1),sum(1 for v in na if v==0),sum(1 for v in na if v<=1),np.mean(na),sum(1 for y in nd if nd[y]>=2)/max(1,len(nd)),len(S)))
        prev=(typ,t,c,b,S)
print('wins',len(wins),'instr',sum(w[2] for w in wins))
tot=collections.Counter()
for w in wins:
    for k,v in w[3].items(): tot[k]+=v
print('net change of class counts over all wins (last dump before the win -> win set):',dict(tot))
print('excess of the last dump before a win:',sorted(collections.Counter(w[6] for w in wins).items()))
print('values removed/added in the last <=200 accepted moves before a win: median',np.median([w[4] for w in wins]),np.median([w[5] for w in wins]))
import pickle; pickle.dump((rows,wins),open('an.pkl','wb'))
R=np.array([[r[2],-1 if r[3] is None else r[3]]+list(r[4:]) for r in rows],float)
names=['n_small','min_need_small','n_small_need<=1','n_need0','n_need<=1','mean_need','frac_multi_der','size']
for ex in (0,1,2,3):
    m=R[:,0]==ex
    pos=m&(R[:,1]>=0)&(R[:,1]<=1000); neg=m&((R[:,1]<0)|(R[:,1]>5000))
    print('excess',ex,'states',m.sum(),'win within 1000 acc:',pos.sum(),' none within 5000:',neg.sum())
    if pos.sum()<5 or neg.sum()<5: continue
    for j,n in enumerate(names):
        a=R[pos,2+j]; b=R[neg,2+j]
        # AUC
        allv=np.concatenate([a,b]); rk=allv.argsort().argsort()+1.0
        # tie-corrected via average ranks
        import scipy.stats as ss
        rk=ss.rankdata(allv); auc=(rk[:len(a)].sum()-len(a)*(len(a)+1)/2)/(len(a)*len(b))
        print('    %-18s pre-win mean %.3f  other mean %.3f  AUC %.3f'%(n,a.mean(),b.mean(),auc))
