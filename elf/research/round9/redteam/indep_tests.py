# statistical tests on the independent family vs a uniform-in-decade baseline (same starts, same n, same decade)
from lib import *
import random
random.seed(1)
ps=load('scored')+load('practice')
ind=[p for p in ps if p.fam=='independent' and len(p.t)>=20]
print('hard independent puzzles',len(ind),'targets',sum(len(p.t) for p in ind))
def synth(p):
    k=len(str(p.t[0])); return sorted(random.randrange(10**(k-1),10**k) for _ in p.t)
def cf_surprise(a,b):
    # max over convergents p/q of a/b of bits(b)-bits(p)-bits(q)-bits(|a*q-b*p|+1)
    best=-99;x,y=a,b;p0,q0,p1,q1=0,1,1,0
    while y:
        z=x//y;x,y=y,x-z*y;p0,q0,p1,q1=p1,q1,z*p1+p0,z*q1+q0
        if q1>5000 or p1>5000:break
        r=abs(a*q1-b*p1)
        s=math.log2(b)-math.log2(p1 or 1)-math.log2(q1)-math.log2(r+1)
        best=max(best,s)
    return best
def stats(T,p):
    out=collections.Counter()
    sv=[s for s in p.sv if s>1];n=len(T)
    ss=set(p.sv)
    for t in T:
        for s in sv:
            m=t%s
            out['mod_trials']+=1
            if m==0: out['mod0']+=1
            if m in ss or (s-m) in ss: out['mod_in_starts']+=1
            if m<=2 or s-m<=2: out['mod_pm2']+=1
        # near multiple of product of two starts
    d={}
    for i in range(n):
        for j in range(i):
            a,b=T[i],T[j];out['pairs']+=1
            g=math.gcd(a,b)
            if g>=1000: out['gcd>=1e3']+=1
            df=a-b
            if df<max(a,b)>>20: out['close_2^-20']+=1
            for s in sv:
                if df%s==0: out['diff_div_start']+=1
                out['diff_trials']+=1
            sp=cf_surprise(a,b)
            if sp>=8: out['cf>=8bits']+=1
            if sp>=14: out['cf>=14bits']+=1
            d[df]=d.get(df,0)+1
            for k in range(n):
                pass
    out['equal_diffs']=sum(v-1 for v in d.values() if v>1)
    S=set(T)
    # one-op closure among targets and starts: a+b, a-b in S ; a*s, a+s
    for a in T:
        for s in p.sv:
            for v in (a+s,a-s,a*s):
                if v in S: out['t_op_start_in_T']+=1
    return out
A=collections.Counter();B=collections.Counter();NS=20
for p in ind:
    A+=stats(p.t,p)
    for _ in range(NS): B+=stats(synth(p),p)
print('%-18s %10s %12s'%('stat','actual','baseline(mean of %d)'%NS))
for k in sorted(set(A)|set(B)):
    print('%-18s %10d %12.1f'%(k,A[k],B[k]/NS))
# cross-puzzle: duplicate targets, shared starts sets, big gcds across puzzles
allp=[p for p in ps]
cnt=collections.Counter(t for p in allp for t in set(p.t) if t>10**6)
dup=[(t,c) for t,c in cnt.items() if c>1]
print('targets >1e6 appearing in 2+ puzzles (all families):',len(dup),dup[:10])
cnti=collections.Counter(t for p in ind for t in p.t)
print('dup among indep:',sum(1 for c in cnti.values() if c>1))
ss=collections.Counter(tuple(p.sv) for p in allp)
print('identical start tuples across puzzles:',[(k,v) for k,v in ss.items() if v>1][:20])
# low bits / mod 2^k uniformity and mod-1000 uniformity (chi2)
allt=[t for p in ind for t in p.t]
for m in (2,3,4,5,7,8,9,16,10,100,1000,1024):
    c=collections.Counter(t%m for t in allt);e=len(allt)/m
    chi=sum((c.get(r,0)-e)**2/e for r in range(m))
    print('mod %5d chi2 %.1f (df %d)'%(m,chi,m-1))
# position within decade
import statistics
u=[t/10**len(str(t)) for t in allt]
dec=collections.Counter(int((x-0.1)/0.09) for x in u)
print('decile of decade:',sorted(dec.items()))
# limit: ratio distribution and relation to targets/starts
rat=[p.limit/max(p.t) for p in ind]
print('lim/max deciles:',[round(sorted(rat)[int(len(rat)*q/10)],3) for q in range(10)],'max',max(rat))
c=collections.Counter()
for p in ind:
    L=p.limit;S=set(p.t)
    c['lim_div_by_start']+=any(L%s==0 for s in p.sv if s>1)
    c['lim-t in T']+=any((L-t) in S for t in p.t)
    c['lim is target*small']+=any(L%t==0 for t in p.t)
    c['lim 18dig-capped']+= (len(str(p.t[0]))==18)
    c['n']+=1
print(c, 'expected lim_div_by_start ~',sum(1-math.prod(1-1/s for s in p.sv if s>1) for p in ind))
