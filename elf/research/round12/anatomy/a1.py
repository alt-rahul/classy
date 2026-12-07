# raw structure of each public step: sizes, components of the change, gain per component
import sys, statistics as st, collections, pickle
from alib import *
ev=events()
print('steps',len(ev),'gain',sum(e['lo']-e['ln'] for e in ev))
rows=[]
for e in ev:
    p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); sv=set(p.sv)
    R=set(A)-set(B); N=set(B)-set(A); K=set(A)&set(B)
    UA=users(A); UB=users(B)
    # kept values whose derivation changed
    red=[v for v in K if set(A[v][1:])!=set(B[v][1:]) or A[v][0]!=B[v][0]]
    redforced=[v for v in red if (A[v][1] in R or A[v][2] in R)]
    # union-find over changed values
    par={}
    def f(x):
        while par.setdefault(x,x)!=x:
            par[x]=par[par[x]]; x=par[x]
        return x
    def un(a,b): par[f(a)]=f(b)
    for r in R:
        f(('R',r))
        for x in A[r][1:]:
            if x in R: un(('R',r),('R',x))
    for n in N:
        f(('N',n))
        for x in B[n][1:]:
            if x in N: un(('N',n),('N',x))
    for v in K:   # kept user links removed operands (old derivation) with new operands (new derivation)
        ch=[('R',x) for x in A[v][1:] if x in R]+[('N',x) for x in B[v][1:] if x in N]
        for c in ch[1:]: un(ch[0],c)
    comp=collections.defaultdict(lambda:[0,0])
    for k in list(par):
        comp[f(k)][0 if k[0]=='R' else 1]+=1
    cs=sorted(comp.values(),key=lambda c:-(c[0]+c[1]))
    win=[c for c in cs if c[0]>c[1]]; lose=[c for c in cs if c[0]<c[1]]; neu=[c for c in cs if c[0]==c[1]]
    rows.append(dict(pid=e['pid'],gain=len(A)-len(B),LA=len(A),R=len(R),N=len(N),red=len(red),redf=len(redforced),ncomp=len(cs),big=cs[0] if cs else [0,0],
        win=win,lose=lose,nneu=len(neu),neuvals=sum(c[0] for c in neu),tgtR=len(R&T)))
pickle.dump(rows,open('data/a1.pkl','wb'))
def med(k): return st.median(r[k] for r in rows)
print('median LA %d removed %d added %d rederived-kept %d (forced by removed operand %d) components %d'%(med('LA'),med('R'),med('N'),med('red'),med('redf'),med('ncomp')))
print('largest component (rem,add) median: %d,%d ; share of all changed values in largest comp: %.2f'%(st.median(r['big'][0] for r in rows),st.median(r['big'][1] for r in rows),sum(sum(r['big']) for r in rows)/sum(r['R']+r['N'] for r in rows)))
print('neutral comps per step median %d, values in neutral comps share %.2f'%(med('nneu'),sum(r['neuvals'] for r in rows)/sum(r['R'] for r in rows)))
print('winning comps per step:',collections.Counter(len(r['win']) for r in rows).most_common())
print('losing comps per step:',collections.Counter(len(r['lose']) for r in rows).most_common())
ws=[tuple(c) for r in rows for c in r['win']]
print('winning comp sizes (rem,add): n=%d'%len(ws)); 
b=collections.Counter()
for a,c in ws: b['rem<=3' if a<=3 else 'rem4-10' if a<=10 else 'rem11-30' if a<=30 else 'rem>30']+=1
print(dict(b)); print(collections.Counter(ws).most_common(15))
# steps where the whole gain sits in small comps
small=sum(1 for r in rows if all(c[0]<=5 for c in r['win']) and not r['lose'])
print('steps with all winning comps rem<=5 and no losing comps: %d of %d'%(small,len(rows)))
