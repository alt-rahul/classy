import sys, collections
from rp import *
pid=sys.argv[1]; prog,L=frontier(pid); p=P[pid]; nodes,order=dag(p,prog); R=reach(p,nodes); T=set(p.targets)
pos={v:i for i,v in enumerate(order)}
users=collections.defaultdict(list)
for v in order:
    op,a,b=nodes[v]; users[a].append(v); 
    if b!=a: users[b].append(v)
# role of each direct use: as factor of a product, as addend, etc
role=collections.Counter()
for v in order:
    if 2<=len(R[v])<=8 and v not in T:
        for u in users[v]:
            op,a,b=nodes[u]; role[(op, 'big' if u.bit_length()>=45 else 'mid' if u.bit_length()>=25 else 'small', 'T' if u in T else ('priv' if len(R[u])==1 else 'hub'))]+=1
print('uses of hubs (reach 2..8): (op, user magnitude, user kind) ->count')
for k,c in role.most_common(30): print(' ',k,c)
# target final ops
fin=collections.Counter()
for t in T:
    if t in nodes:
        op,a,b=nodes[t]; fin[(op, a.bit_length()>=45, b.bit_length())] +=1
print('final op of targets',fin.most_common(12))
# bits of hubs
print('hub bits',sorted(collections.Counter(v.bit_length() for v in order if 2<=len(R[v])<=8 and v not in T).items()))
print('private nontarget bits',sorted(collections.Counter(v.bit_length() for v in order if len(R[v])==1 and v not in T).items()))
