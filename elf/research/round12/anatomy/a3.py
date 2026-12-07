# how does each new value relate to removed and kept values? (winning components only, and all changed values)
import sys, statistics as st, collections, pickle, random
from alib import *
from shw import comps
random.seed(1)
ev=events(); tot=collections.Counter(); per=[]
def rel(n,Rs,pool):
    """relations of n to a set Rs through one pool value"""
    sh=sc=False
    for r in Rs:
        d=abs(n-r)
        if d and d in pool: sh=True
        a,b=max(n,r),min(n,r)
        if a%b==0 and a//b>1 and a//b in pool: sc=True
    return sh,sc
for i,e in enumerate(ev):
    p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); sv=set(p.sv)
    R=set(A)-set(B); N=set(B)-set(A); K=set(A)&set(B); pool=K|sv; poolA=set(A)|sv
    UA=users(A); UB=users(B)
    win=[c for c in comps(p,A,B) if len(c[0])>len(c[1])]
    Rw=set().union(*[c[0] for c in win]) if win else set(); Nw=set().union(*[c[1] for c in win]) if win else set()
    if not Nw: tot['steps_noadd']+=1; continue
    Kl=sorted(K); c=collections.Counter()
    # control set: random kept non-target values, same size and similar magnitude as Rw (nearest in rank)
    Ks=sorted(K-T); ctrl=set()
    for r in Rw:
        if not Ks: break
        import bisect
        j=min(len(Ks)-1,max(0,bisect.bisect(Ks,r)+random.choice((-2,-1,0,1))))
        ctrl.add(Ks[j])
    dcount=collections.Counter()
    for n in Nw:
        op,x,y=B[n]; kx=x in pool; ky=y in pool
        c['opsKK' if kx and ky else 'opsNN' if not kx and not ky else 'opsKN']+=1
        c['op'+op]+=1
        if allders(n,poolA,p.limit): c['proposable_from_A']+=1
        sh,sc=rel(n,Rw,pool); c['shift_of_removed']+=sh; c['scale_of_removed']+=sc
        sh2,sc2=rel(n,ctrl-{x,y},pool); c['shift_of_ctrl']+=sh2; c['scale_of_ctrl']+=sc2
        # takes over a user of a removed value
        inh=any(u in K and any(z in Rw for z in A[u][1:]) for u in UB[n]); c['inherits_kept_user']+=inh
        so=any((x in A[r][1:] or y in A[r][1:]) for r in Rw); c['shares_operand_with_removed']+=so
        c['any_local']+= (sh or sc or inh or so)
        for r in Rw:
            d=abs(n-r)
            if d in pool: dcount[d]+=1
    c['n']=len(Nw)
    top=dcount.most_common(1)[0][1] if dcount else 0
    # values covered by the 2 most common shifts
    c['top_d_pairs']=top; c['steps']=1; c['steps_top_d>=2']=top>=2; c['steps_top_d>=3']=top>=3
    per.append((len(Nw),top,c['shift_of_removed'],c['shift_of_ctrl'])); tot.update(c)
n=tot['n']; print('steps with additions',tot['steps'],'pure removals',tot['steps_noadd'],'new values in winning comps',n)
for k in ['opsKK','opsKN','opsNN','op+','op-','op*','op/','proposable_from_A','shift_of_removed','shift_of_ctrl','scale_of_removed','scale_of_ctrl','inherits_kept_user','shares_operand_with_removed','any_local']:
    print('  %-28s %5d  %.1f%%'%(k,tot[k],100*tot[k]/n))
print('steps whose most common shift d (in pool) links >=2 (removed,new) pairs: %d, >=3: %d of %d'%(tot['steps_top_d>=2'],tot['steps_top_d>=3'],tot['steps']))
print('median share of new values that are shifts of a removed value per step: %.2f (control %.2f)'%(st.median(a[2]/a[0] for a in per),st.median(a[3]/a[0] for a in per)))
