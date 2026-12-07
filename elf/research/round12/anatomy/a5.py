# direction of the change: operation mix and size classes of removed vs added values; how targets are made before/after
import sys, statistics as st, collections, pickle
from alib import *
ev=events(); c=collections.Counter(); dm=[]; db=[]; 
for e in ev:
    p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); tb=max(T).bit_length()
    big=lambda v: v.bit_length()>=0.6*tb
    def kind(D,v):
        op,x,y=D[v]
        if not big(v): return 'small' if v<4096 else 'mid'
        if op in '*/': return 'big product'
        return 'big add of 2 big' if big(x) and big(y) else 'big add big+-nonbig'
    R=set(A)-set(B); N=set(B)-set(A)
    for r in R: c[('R',kind(A,r))]+=1
    for n in N: c[('N',kind(B,n))]+=1
    for t in T:
        if t in A and t in B:
            c[('TA',kind(A,t))]+=1; c[('TB',kind(B,t))]+=1
    ca=collections.Counter(kind(A,v) for v in A); cb=collections.Counter(kind(B,v) for v in B)
    dm.append(cb['mid']-ca['mid']); db.append(sum(cb[k]-ca[k] for k in cb if k.startswith('big'))+sum(-ca[k] for k in ca if k.startswith('big') and k not in cb))
    c['steps']+=1; c['gain']+=len(A)-len(B)
ks=['small','mid','big product','big add big+-nonbig','big add of 2 big']
print('%-22s %8s %8s %8s   targets before -> after'%('kind','removed','added','net'))
for k in ks: print('%-22s %8d %8d %+8d   %d -> %d'%(k,c[('R',k)],c[('N',k)],c[('N',k)]-c[('R',k)],c[('TA',k)],c[('TB',k)]))
print('per step: delta mid median %d mean %.2f, share of steps with mid falling %.2f ; delta big mean %.2f, share rising %.2f'%(st.median(dm),st.mean(dm),sum(x<0 for x in dm)/len(dm),st.mean(db),sum(x>0 for x in db)/len(db)))
print('steps where mid falls by >=1 and big rises by >=1: %.2f'%(sum(1 for a,b in zip(dm,db) if a<0 and b>0)/len(dm)))
print('steps',c['steps'],'gain',c['gain'])
