# weaker pair relations (6..16 bits of surprise): actual count vs random baseline, and fraction realised in the frontier
from lib import *
import random,importlib
random.seed(5)
import unreal_lib as U
ps=load('scored')
def cls(p):
    t=p.t
    if len(t)<20: return 'small'
    if p.fam=='independent': return 'indep'
    c=collections.Counter(len(str(x)) for x in t)
    ml=any(c.get(k,0)>=12 for k in (12,15,18))
    return p.fam+('-mixedlike' if ml else '-pure')
bins=[(6,8),(8,10),(10,12),(12,14),(14,16),(16,99)]
def b(s):
    for i,(lo,hi) in enumerate(bins):
        if lo<=s<hi: return i
    return None
A=collections.defaultdict(lambda:[[0,0,0] for _ in bins])   # actual, realised, baseline
for p in ps:
    c=cls(p)
    if c not in('shared-pure','mixed-pure','multiplicative-pure','indep'): continue
    if c=='indep' and random.random()>0.3: continue
    anc,d=U.anc(p);T=[t for t in p.t if t>=10**7]
    for i in range(len(T)):
        for j in range(i):
            a,bb=T[i],T[j]
            s,pp,q,r=U.rel(a,bb);k=b(s)
            if k is None: continue
            A[c][k][0]+=1
            thr=bb//(max(pp,1)*q*4096)
            com=anc[a]&anc[bb]
            if bb in anc[a] or any(v>=thr for v in com): A[c][k][1]+=1
    # baseline: shuffle-free synthetic, each target replaced by a random value in [t*0.7,t*1.4]
    for _ in range(2):
        Ts=sorted(random.randrange(int(t*0.7),int(t*1.4)) for t in T)
        for i in range(len(Ts)):
            for j in range(i):
                k=b(U.rel(Ts[i],Ts[j])[0])
                if k is not None: A[c][k][2]+=0.5
for c in sorted(A):
    print(c)
    for (lo,hi),(n,r,bl) in zip(bins,A[c]):
        ex=n-bl
        print('   surprise %2d-%2d bits: actual %5d  baseline %7.1f  excess %7.1f  realised %5d (%.0f%%)  -> true-but-unrealised >= %6.1f'%(lo,hi,n,bl,ex,r,100*r/max(n,1),max(0,ex-r)))
