# more patterns: where the saved instruction sits (size class), re-association of sum trees, re-paired kept values, new-chain shapes
import sys, statistics as st, collections, pickle
from alib import *
from shw import comps
ev=events(); tot=collections.Counter(); net=collections.Counter(); chains=[]; rep=[]
def addleaves(D,v,inner):
    """signed-sum leaves of v expanding only through values in `inner` (one level)"""
    op,x,y=D[v]
    if op not in '+-': return None
    L=[]
    for z in (x,y):
        if z in inner and z in D and D[z][0] in '+-': L+=[D[z][1],D[z][2]]
        else: L.append(z)
    return frozenset(L)
for i,e in enumerate(ev):
    p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); sv=set(p.sv); tb=max(T).bit_length()
    R=set(A)-set(B); N=set(B)-set(A); K=set(A)&set(B)
    def sz(v): return 'small(<4096)' if v<4096 else 'mid' if v.bit_length()<0.6*tb else 'big'
    c=collections.Counter()
    for r in R: c[sz(r)]+=1
    for n in N: c[sz(n)]-=1
    for k,v in c.items(): net[k]+=v
    tot['steps']+=1; g=len(A)-len(B)
    tot['steps_net_small>=1']+= c['small(<4096)']>=1; tot['steps_net_mid>=1']+=c['mid']>=1; tot['steps_net_big>=1']+=c['big']>=1
    win=[cc for cc in comps(p,A,B) if len(cc[0])>len(cc[1])]
    Rw=set().union(*[cc[0] for cc in win]) if win else set(); Nw=set().union(*[cc[1] for cc in win]) if win else set()
    # kept values re-paired at the boundary of the winning comps
    bd=[u for u in K if any(z in Rw for z in A[u][1:]) or any(z in Nw for z in B[u][1:])]
    rep.append((len(bd),sum(1 for u in bd if u in T),len(Rw)))
    # re-association: kept additive u, old leaves (through removed additive operand) == new leaves (through new additive operand)
    ra=0
    for u in bd:
        la=addleaves(A,u,Rw); lb=addleaves(B,u,Nw)
        if la and lb and len(la)==3 and la==lb: ra+=1
    tot['reassoc_kept_users']+=ra; tot['boundary_kept_users']+=len(bd); tot['steps_with_reassoc']+=ra>0
    # new chains: connected groups of new values (operand links only), size and depth
    dep={}
    for n in B:
        if n in Nw: dep[n]=1+max([dep.get(z,0) for z in B[n][1:]])
    if dep: chains.append((max(dep.values()),len(Nw)))
    for n,d in dep.items(): tot['newdepth%d'%min(d,6)]+=1
    tot['new']+=len(Nw)
print('net removed by size class over all steps (sum = total gain):',dict(net))
print('steps with net saving in small / mid / big: %d / %d / %d of %d'%(tot['steps_net_small>=1'],tot['steps_net_mid>=1'],tot['steps_net_big>=1'],tot['steps']))
print('boundary kept users re-paired per step: median %d (targets %d) for median %d removed'%(st.median(r[0] for r in rep),st.median(r[1] for r in rep),st.median(r[2] for r in rep)))
print('sum-tree re-associations (3 leaves, same leaf set): %d of %d boundary users (%.1f%%); steps with at least one: %d'%(tot['reassoc_kept_users'],tot['boundary_kept_users'],100*tot['reassoc_kept_users']/tot['boundary_kept_users'],tot['steps_with_reassoc']))
print('new values by depth inside the new group (1 = both operands kept):',[(d,'%.1f%%'%(100*tot['newdepth%d'%d]/tot['new'])) for d in range(1,7)])
print('max new-chain depth per step: median %d, quartiles %s'%(st.median(c[0] for c in chains),st.quantiles([c[0] for c in chains],n=4)))
