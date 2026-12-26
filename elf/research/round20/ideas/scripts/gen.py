from lib import *
import collections, itertools
rows=[]
allT=collections.Counter(); svs=collections.Counter()
for pid,p in P.items():
    for t in p.targets: allT[t]+=1
    svs[tuple(p.sv)]+=1
print('targets total',sum(allT.values()),'distinct',len(allT),'dup across',sum(1 for v in allT.values() if v>1))
print('sv sets repeated',sum(1 for v in svs.values() if v>1), svs.most_common(3))
# random-like: digits
rl=[p for p in P.values() if S[p.id]['len']>=151 and S[p.id]['len']/len(p.targets)>=5]
dd=collections.Counter(); spread=[]
lead=collections.Counter(); limd=collections.Counter(); limlead=collections.Counter()
for p in rl:
    ds={len(str(t)) for t in p.targets}
    dd[len(ds)]+=1
    for t in p.targets: lead[str(t)[0]]+=1
    limd[len(str(p.limit))-len(str(max(p.targets)))]+=1
    limlead[str(p.limit)[0]]+=1
print('distinct digit-lengths per puzzle',dd)
print('leading digit of targets',sorted(lead.items()))
print('limit digits - maxT digits',limd,'limit lead',sorted(limlead.items()))
# position of targets within [10^(d-1),10^d): uniform?
import statistics
u=[]
for p in rl:
    ds={len(str(t)) for t in p.targets}
    if len(ds)==1:
        d=ds.pop(); lo=10**(d-1)
        u+=[(t-lo)/(9*lo) for t in p.targets]
print('n',len(u),'mean u',statistics.mean(u),'var',statistics.pvariance(u),'(uniform .5, .0833)')
# limit relative: (limit-maxT)/(10^d... )
r=[]
for p in rl:
    d=len(str(max(p.targets)))
    r.append((p.limit)/10**d)
print('limit/10^d quantiles',[round(x,3) for x in statistics.quantiles(r,n=10)])
# which records max value vs limit
mx=[]
for p in rl[:60]:
    v=max(x[3] for x in vals(p,S[p.id]['prog']))
    mx.append((v/max(p.targets), p.limit/max(p.targets)))
print('max value/maxT vs limit/maxT sample',[(round(a,2),round(b,2)) for a,b in mx[:25]])
