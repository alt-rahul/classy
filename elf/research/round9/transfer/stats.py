import sys,math,collections
sys.path.insert(0,'src')
from common import *
ps=load_puzzles(); st=load_store()
print(list(st[ps[0].id].keys()))
agg=collections.defaultdict(lambda:[0,0,0,0.0,0])
for p in ps:
    n=st[p.id]['len']; m=len(p.targets); b=sum(math.log2(t) for t in p.targets)
    k=(pclass(p), int(math.log2(p.limit))//10*10)
    a=agg[k]; a[0]+=1;a[1]+=n;a[2]+=m;a[3]+=b; a[4]+=len(p.sv)
tot=0
for k in sorted(agg):
    c,n,m,b,s=agg[k]; tot+=n
    print(k,'puz',c,'ops',n,'targets',m,'ops/t %.2f'%(n/m),'bits/t %.1f'%(b/m),'bits/op %.2f'%(b/n),'starts/p %.1f'%(s/c),'m/p %.1f'%(m/c))
print(tot)
