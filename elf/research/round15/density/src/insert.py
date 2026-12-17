"""Generic insertion cost: min new instructions (<=4) to add a random surrogate target, or the real target (leave-one-out), to a frontier pool."""
import sys, random, subprocess, json, math, collections
sys.path.insert(0,'src')
from lib import *
P={p.id:p for p in load_puzzles()}; st=load_store()
def cones(p, prog):
    der={}; order=[]
    for r,op,a,b in values(p,prog):
        if r in der or r in p.sv: continue
        der[r]=(op,a,b); order.append(r)
    reach=collections.defaultdict(set)
    for t in p.targets:
        stack=[t]; seen=set()
        while stack:
            v=stack.pop()
            if v in seen or v not in der: continue
            seen.add(v); reach[v].add(t); stack+=[der[v][1],der[v][2]]
    return order, reach
def run(queries):
    inp='%d\n'%len(queries)+''.join('%d %d %d %d\n%s\n'%(lim,len(pool),tau,maxd,' '.join(map(str,pool))) for lim,pool,tau,maxd in queries)
    out=subprocess.run(['./reach3'],input=inp,capture_output=True,text=True).stdout.split('\n')
    return [int(l.split()[0]) for l in out if l.strip()]
pid=sys.argv[1]; ns=int(sys.argv[2]); maxd=int(sys.argv[3]) if len(sys.argv)>3 else 4; matched=len(sys.argv)>4
p=P[pid]; order,reach=cones(p,st[pid]['prog'])
random.seed(15)
full=list(dict.fromkeys(p.sv+order)); lo,hi=min(p.targets),max(p.targets)
q=[]
for _ in range(ns):
    while True:
        tau=random.randint(lo,hi)
        if matched:
            bl=random.choice(p.targets).bit_length(); tau=min(random.randint(1<<(bl-1),(1<<bl)-1),p.limit)
        if tau not in full: break
    q.append((p.limit,full,tau,maxd))
loo=[]
for t in p.targets:
    if t in p.sv: continue
    cone=[v for v in order if reach[v]=={t}]
    pool=[v for v in full if v not in cone]
    loo.append(len(cone)); q.append((p.limit,pool,t,min(maxd,len(cone),4)))
res=run(q)
s=collections.Counter(res[:ns]); l=res[ns:]
tb=sum(math.log2(t) for t in p.targets)/len(p.targets)
print(json.dumps(dict(id=pid,L=len(order),n=len(p.targets),tb=round(tb,1),k=len(full),surrogate={str(k):v for k,v in sorted(s.items())},
   loo_cone=loo,loo_min=l,loo_shorter=sum(1 for a,b in zip(loo,l) if b<a))))
