# per step: are the removed/added values private to one target (cone replacement) or shared between targets?
import sys, statistics as st, collections, pickle
from alib import *
from shw import comps
def tsets(D,T):
    U=users(D); memo={}
    order=list(D)[::-1]   # D is in program order: users come later
    for v in order:
        s=set([v]) if v in T else set()
        for u in U.get(v,[]): s|=memo[u]
        memo[v]=frozenset(s)
    return memo
if __name__=='__main__':
    ev=events(); rows=[]
    for i,e in enumerate(ev):
        p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets)
        tA=tsets(A,T); tB=tsets(B,T); cs=comps(p,A,B)
        win=[c for c in cs if len(c[0])>len(c[1])]
        Rw=set().union(*[c[0] for c in win]) if win else set(); Nw=set().union(*[c[1] for c in win]) if win else set()
        R=set(A)-set(B); N=set(B)-set(A)
        def prof(Vs,t):
            c=collections.Counter()
            for v in Vs: k=len(t[v]); c['t' if v in T else '1' if k==1 else '2-3' if k<=3 else '4+']+=1
            return c
        tg=set()
        for v in Rw: tg|=tA[v]
        rows.append(dict(i=i,pid=e['pid'],gain=len(A)-len(B),LA=len(A),nT=len(T),Rw=len(Rw),Nw=len(Nw),pR=prof(Rw,tA),pN=prof(Nw,tB),pRall=prof(R,tA),pNall=prof(N,tB),tg=len(tg),src=e['src'].split(' (')[0][:14]))
    pickle.dump(rows,open('data/a2.pkl','wb'))
    def sh(r,k): return r[k]['2-3']+r[k]['4+']
    cat=collections.Counter(); gain=collections.Counter()
    for r in rows:
        s=sh(r,'pR'); 
        c='A single-target cone (no shared removed, 1 target)' if s==0 and r['tg']<=1 else 'B private cones of 2+ targets (no shared removed)' if s==0 else 'C 1-2 shared removed' if s<=2 else 'D 3-9 shared removed' if s<=9 else 'E >=10 shared removed'
        r['cat']=c; cat[c]+=1; gain[c]+=r['gain']
    for c in sorted(cat):
        rr=[r for r in rows if r['cat']==c]
        print('%-52s steps %3d (%.0f%%) gain %3d | median win-comp rem %d add %d, targets touched %d, removed shared(2+ targets) %d, of which 4+ targets %d; new shared %d'%(c,cat[c],100*cat[c]/len(rows),gain[c],st.median(r['Rw'] for r in rr),st.median(r['Nw'] for r in rr),st.median(r['tg'] for r in rr),st.median(sh(r,'pR') for r in rr),st.median(r['pR']['4+'] for r in rr),st.median(sh(r,'pN') for r in rr)))
    tot=collections.Counter(); totN=collections.Counter()
    for r in rows: tot.update(r['pR']); totN.update(r['pN'])
    print('removed values in winning comps by #targets served:',dict(tot)); print('added:',dict(totN))
    print('by gain: ',[(g,collections.Counter(r['cat'][0] for r in rows if r['gain']==g).most_common()) for g in (1,2,3)])
    print('by source:',[(s,collections.Counter(r['cat'][0] for r in rows if r['src']==s).most_common()) for s in set(r['src'] for r in rows)])
