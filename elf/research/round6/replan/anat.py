import sys, collections
from rp import *
pid=sys.argv[1]; prog,L=frontier(pid); p=P[pid]; nodes,order=dag(p,prog); R=reach(p,nodes); T=set(p.targets)
pos={v:i for i,v in enumerate(order)}
print(pid,'len',L,'targets',len(T),'bits',min(T).bit_length(),max(T).bit_length())
rc=collections.Counter(min(len(R[v]),9) for v in order if v not in T)
print('reach hist (non-target values)',sorted(rc.items()))
print('targets that are used by other targets',sum(1 for v in order if v in T and len(R[v])>1))
priv=collections.Counter(); 
for v in order:
    if len(R[v])==1: priv[next(iter(R[v]))]+=1
print('private cone sizes (incl target)',sorted(collections.Counter(priv.values()).items()))
print('shared values',sum(1 for v in order if len(R[v])>=2),'private',sum(1 for v in order if len(R[v])==1))
# print program in value form with reach and bits
for i,v in enumerate(order):
    op,a,b=nodes[v]
    tag='T' if v in T else ' '
    print('%3d %s %2d bits reach %2d  = %s %s %s  (a@%s b@%s)'%(i,tag,v.bit_length(),len(R[v]),a.bit_length(),op,b.bit_length(),pos.get(a,'s'),pos.get(b,'s')))
