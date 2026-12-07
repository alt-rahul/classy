from lib import *
import random
random.seed(3)
ps=[p for p in load('scored')+load('practice') if p.fam in('shared','multiplicative','mixed') and len(p.t)>=20]
print(len(ps))
# limit ratio per family
for f in ('shared','multiplicative','mixed'):
    r=sorted(p.limit/max(p.t) for p in ps if p.fam==f)
    print(f,'lim/max deciles',[round(r[int(len(r)*q/10)],2) for q in range(10)],round(r[-1],2), 'frac lim>=9e17: %.2f'%(sum(p.limit>=9*10**17 for p in ps if p.fam==f)/len(r)))
# is the limit hit by structure? limit - target, limit mod small, limit smoothness vs random
def smooth_part(n,B=1000):
    s=1
    for q in range(2,B):
        while n%q==0: n//=q;s*=q
    return s
a=[math.log2(smooth_part(p.limit)) for p in ps]; b=[math.log2(smooth_part(p.limit+random.randrange(1,10**6))) for p in ps]
print('mean log2 smooth part of limit %.2f vs limit+rand %.2f'%(sum(a)/len(a),sum(b)/len(b)))
tt=[math.log2(smooth_part(max(p.t))) for p in ps]
print('(for contrast) max target smooth part %.2f'%(sum(tt)/len(tt)))
# cross-puzzle: same start tuple -> shared big gcd between targets?
by=collections.defaultdict(list)
for p in ps: by[tuple(p.sv)].append(p)
def xg(p,q,th=10**5):
    n=0;k=0
    for a in p.t:
        if a<10**8: continue
        for b in q.t:
            if b<10**8: continue
            k+=1
            g=math.gcd(a,b)
            # strip smooth part
            g//=smooth_part(g,200)
            if g>=th: n+=1
    return n,k
same=[0,0];npair=0
for k,L in by.items():
    for i in range(len(L)):
        for j in range(i):
            n,kk=xg(L[i],L[j]);same[0]+=n;same[1]+=kk;npair+=1
            if n: print('  same-start pair',L[i].id,L[j].id,k,n)
diff=[0,0]
for _ in range(npair*3):
    p,q=random.sample(ps,2)
    n,kk=xg(p,q);diff[0]+=n;diff[1]+=kk
print('same-start puzzle pairs',npair,'target pairs with rough gcd>=1e5:',same,' random puzzle pairs:',diff)
# cross-puzzle duplicate values among mid-size targets and hub-ish values
cnt=collections.Counter(t for p in ps for t in set(p.t) if t>=10**5)
print('dups >=1e5 across puzzles',[(t,c) for t,c in cnt.items() if c>1][:10])
# starts structure: starts for structured family
c=collections.Counter(len(p.sv) for p in ps);print('n starts',sorted(c.items()))
mx=collections.Counter(min(40,max(p.sv)//5*5) for p in ps);print('max start hist',sorted(mx.items()))
