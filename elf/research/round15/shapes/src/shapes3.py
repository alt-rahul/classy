# Depth-3 shape supply on a 16-value random subset of real live pools (exhaustive at set level).
import sys, math, random, collections
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
from shapes import pools
P=load_puzzles(); st=load_store(); random.seed(153)
R=[p for p in P if cls(p)=='rand' and st[p.id]['len']>=150]
samp=random.sample(R,8); K=16
def comb(X,Y,lim,ops):
    o={op:set() for op in ops}
    for x in X:
        for y in Y:
            a,b=(x,y) if x>=y else (y,x)
            if '+' in o and a+b<=lim:o['+'].add(a+b)
            if '-' in o and a>b:o['-'].add(a-b)
            if '*' in o and b>1 and a*b<=lim:o['*'].add(a*b)
            if '/' in o and b>1 and a>b and a%b==0:o['/'].add(a//b)
    return o
agg=collections.defaultdict(list)
for p in samp:
    lim=p.limit; full=pools(p,st[p.id]['prog'],0.6); pool=random.sample(full,min(K,len(full))); ps=set(pool)
    lo=min(p.targets); hi=max(p.targets); zone=lambda X: sum(1 for v in X if lo<=v<=hi)
    D1=comb(pool,pool,lim,'+-*/'); d1=set().union(*D1.values())-ps
    D2={}
    for o1,X in D1.items():
        for o2,Y in comb(X-ps,pool,lim,'+-*/').items(): D2[o1+o2]=Y
    d2=set().union(*D2.values())
    agg['1 op: all'].append(zone(d1)); agg['2 ops: all chains'].append(zone(d2))
    agg['2 ops: chains with a division'].append(zone(set().union(*[Y for k,Y in D2.items() if '/' in k])-set().union(*[Y for k,Y in D2.items() if '/' not in k])))
    fam=collections.defaultdict(set)
    for k2,X in D2.items():
        for o3,Y in comb(X,pool,lim,'+-*/').items():
            k3=k2+o3
            if '/' in k3:
                fam['3 ops: chain with a division'] |= Y
                if '*/' in k3: fam['3 ops: chain multiply-then-divide'] |= Y
            else:
                fam['3 ops: chain no division'] |= Y
                if k3[0]=='*' and k3[1] in '+-' and k3[2]=='*' or (k3[0] in '+-' and k3[1]=='*' and k3[2] in '+-'): fam['3 ops: Horner (alternating * and +-)'] |= Y
                if '*' not in k3: fam['3 ops: sums and differences only'] |= Y
    # trees (a o b) o (c o d)
    tree=comb(d1,d1,lim,'+-*/')
    fam['3 ops: tree (a.b).(c.d) no division']=tree['+']|tree['-']|tree['*']
    fam['3 ops: tree joined by division']=tree['/']
    P1=D1['*']-ps
    dp=comb(P1,P1,lim,'-')['-']
    fam['3 ops: difference of two products a*b - c*d']=dp
    fam['3 ops: sum of two products a*b + c*d']=comb(P1,P1,lim,'+')['+']
    allc=fam['3 ops: chain with a division']|fam['3 ops: chain no division']
    agg['3 ops: all chains'].append(zone(allc))
    agg['3 ops: all chains + trees'].append(zone(allc|fam['3 ops: tree (a.b).(c.d) no division']|fam['3 ops: tree joined by division']))
    agg['3 ops: division chains not reachable without division'].append(zone(fam['3 ops: chain with a division']-fam['3 ops: chain no division']))
    agg['3 ops: trees not reachable by a chain'].append(zone((fam['3 ops: tree (a.b).(c.d) no division']|fam['3 ops: tree joined by division'])-allc))
    for k,X in fam.items(): agg[k].append(zone(X))
    agg['_zonebits'].append(math.log2(hi-lo))
print('8 random-like frontier programs (>=150), 16 values sampled from the pool live at 60%; counts are distinct values inside the target range')
print('mean target range bits %.1f'%(sum(agg['_zonebits'])/8))
for k in sorted(agg):
    if k[0]=='_': continue
    m=sum(agg[k])/len(agg[k]); d=int(k[0])
    print('%-55s %12.0f  log2 %5.2f  bits/op %5.2f'%(k,m,math.log2(max(m,1)),math.log2(max(m,1))/d))
