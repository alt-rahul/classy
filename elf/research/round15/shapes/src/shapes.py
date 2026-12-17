# Empirical bits per instruction by derivation shape, from real live pools of frontier random-like programs.
import sys, math, random, collections, json
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
def pools(p,prog,frac):
    reg=[None]*p.nreg
    for i,v in enumerate(p.sv): reg[i]=v
    last={}
    defn=[None]*p.nreg
    # live values at instruction index cut
    cut=int(len(prog)*frac)
    tr=trace(p,prog)
    for i,(op,a,b,d) in enumerate(prog[:cut]): reg[d]=tr[i][0]
    # live = registers read before being overwritten after cut
    live=set(); dead=set()
    for op,a,b,d in prog[cut:]:
        for x in (a,b):
            if x not in dead and reg[x] is not None: live.add(reg[x])
        dead.add(d)
    return sorted(live)
def one(pool,lim):
    out={}
    s=set();d=set();m=set();q=set()
    for i,a in enumerate(pool):
        for b in pool[i:]:
            if a+b<=lim: s.add(a+b)
            if b>a: d.add(b-a)
            if a*b<=lim and a>1: m.add(a*b)
            if a>1 and b%a==0 and b>a: q.add(b//a)
    return {'+':s,'-':d,'*':m,'/':q}
def step(X,pool,lim):
    """chain step from value set X with pool operand: returns dict op->set"""
    o={k:set() for k in ('+','-','r-','*','/','r/')}
    for x in X:
        for c in pool:
            if x+c<=lim:o['+'].add(x+c)
            if x>c:o['-'].add(x-c)
            if c>x:o['r-'].add(c-x)
            if x*c<=lim and c>1 and x>1:o['*'].add(x*c)
            if c>1 and x%c==0 and x>c:o['/'].add(x//c)
            if x>1 and c%x==0 and c>x:o['r/'].add(c//x)
    return o
if __name__=='__main__':
    P=load_puzzles(); st=load_store()
    random.seed(15)
    R=[p for p in P if cls(p)=='rand' and st[p.id]['len']>=150]
    samp=random.sample(R,24)
    agg=collections.defaultdict(list)
    for p in samp:
        prog=st[p.id]['prog']; lim=p.limit
        pool=pools(p,prog,0.6); k=len(pool)
        lo=min(p.targets); hi=max(p.targets)
        zone=lambda X: sum(1 for v in X if lo<=v<=hi)
        width=hi-lo
        D1=one(pool,lim)
        allD1=set().union(*D1.values())-set(pool)
        for op,X in D1.items(): agg['d1 a%sb'%op].append((zone(X),len(X)))
        agg['d1 all'].append((zone(allD1),len(allD1)))
        tot2=set()
        for op,X in D1.items():
            o=step(X-set(pool),pool,lim)
            for op2,Y in o.items():
                agg['d2 (a%sb)%sc'%(op,op2)].append((zone(Y),len(Y))); tot2|=Y
        agg['d2 all chain'].append((zone(tot2),len(tot2)))
        agg['_k'].append((k,0)); agg['_zonebits'].append((math.log2(width),0))
        agg['_capfull'].append((math.log2(2*k*k),0)); agg['_capchain'].append((math.log2(4*k),0))
    print('24 random-like frontier programs (>=150), pool = values live at 60%% of the program')
    print('mean k %.1f, zone bits %.1f, log2(2k^2) %.2f, log2(4k) %.2f'%tuple(sum(x[0] for x in agg[n])/len(agg[n]) for n in ('_k','_zonebits','_capfull','_capchain')))
    tz1=sum(x[0] for x in agg['d1 all']); tz2=sum(x[0] for x in agg['d2 all chain'])
    print('%-22s %10s %10s %8s %8s'%('shape','in zone','distinct','zone%','bits/op(distinct)'))
    for n in sorted(agg):
        if n[0]=='_': continue
        z=sum(x[0] for x in agg[n])/len(agg[n]); d=sum(x[1] for x in agg[n])/len(agg[n])
        depth=int(n[1])
        print('%-22s %10.1f %10.1f %7.2f%% %8.2f'%(n,z,d,100*z*len(agg[n])/(tz1 if depth==1 else tz2), math.log2(max(d,1))/depth))
