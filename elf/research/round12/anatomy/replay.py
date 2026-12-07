# Replay test of group knock-out macro-moves on public steps (value-set level, registers ignored).
# move: remove group G from the before set A, repair (re-derive every target with <= 2 helper values per repair step, shared-aware greedy), prune.
# success: final length <= |A| - 1.  Arms: oracle group (the values the public step really removed), target-cone, blob, mid-unit, random, null.
import sys, random, time, collections, pickle
from alib import *
from shw import comps
from a2 import tsets
OPS=4
def closure(S,sv,lim):
    """grounding order of S from the starts; returns (order list, rest)"""
    have=set(sv); order=[]; rest=set(S); ch=True
    while ch and rest:
        ch=False
        for v in sorted(rest):
            if _derivable(v,have,lim): have.add(v); order.append(v); rest.discard(v); ch=True
    return order,rest
def _derivable(v,pool,lim):
    for x in pool:
        if x<v:
            if (v-x) in pool: return True
            if x>1 and v%x==0 and (v//x) in pool: return True
        elif x>v:
            if (x-v) in pool: return True
        if x>1 and v*x<=lim and (v*x) in pool: return True
    return False
def inv(v,x,lim):
    """values z with v = z op x or x op z"""
    out=[]
    if v>x: out.append(v-x)
    if x>v: out.append(x-v)
    if v+x<=lim: out.append(v+x)
    if x>1:
        if v%x==0: out.append(v//x)
        if v*x<=lim: out.append(v*x)
    if x%v==0 and x//v>1: out.append(x//v)
    return out
def pairtab(pool,lim):
    PT=set(); pl=sorted(pool)
    for i,a in enumerate(pl):
        for b in pl[i:]:
            if a+b<=lim: PT.add(a+b)
            if b>a: PT.add(b-a)
            if a>1 and a*b<=lim: PT.add(a*b)
            if a>1 and b%a==0: PT.add(b//a)
    return PT-pool
def prune(S,T,sv,lim,rng,tries=3):
    best=None
    for _ in range(tries):
        order,rest=closure(S,sv,lim)
        if rest & T: return None
        pos={v:i for i,v in enumerate(order)}; 
        for s in sv: pos[s]=-1
        need=set(T)
        for v in reversed(order):
            if v not in need: continue
            pool={x for x in pos if pos[x]<pos[v]}
            ds=allders(v,pool,lim)
            # prefer derivations with operands already needed (or starts)
            def cost(d): return sum(1 for z in set(d[1:]) if z not in need and z not in sv)+rng.random()*0.5
            d=min(ds,key=cost); need|={z for z in d[1:] if z not in sv}
        if best is None or len(need)<len(best): best=need
    return best
def repair(S,T,sv,lim,rng,maxadd,orig=()):
    """S: grounded pool (set, without starts). add helper values until all targets derivable; returns set or None"""
    pool=set(S)|set(sv); added=0
    while True:
        ch=True
        while ch:
            ch=False
            for t in orig:
                if t not in pool and _derivable(t,pool,lim): pool.add(t); ch=True
        broken=[t for t in T if t not in pool]
        if not broken: return pool-set(sv)
        if added>=maxadd: return None
        PT=pairtab(pool,lim)
        # cost 1: helper z in PT with t = z op p ; count how many broken targets each z fixes
        fix=collections.Counter()
        for t in broken:
            zs=set()
            for x in pool:
                for z in inv(t,x,lim):
                    if z in PT: zs.add(z)
            for z in zs: fix[z]+=1
        if fix:
            m=max(fix.values()); z=rng.choice([z for z,c in fix.items() if c==m]); pool.add(z); added+=1; continue
        # cost 2: t = z op p with z = y op q, y in PT ; or t = y1 op y2, both in PT
        t=rng.choice(broken); opts=[]
        pl=list(pool)
        for x in pl:
            for z in inv(t,x,lim):
                if z in pool: continue
                for q in pl:
                    for y in inv(z,q,lim):
                        if y in PT: opts.append((y,z))
                if len(opts)>50: break
            if len(opts)>50: break
        if not opts:
            for y in PT:
                for z in inv(t,y,lim):
                    if z in PT and z!=y: opts.append((y,z)); break
                if len(opts)>20: break
        if not opts: return None
        y,z=rng.choice(opts); pool.add(y); pool.add(z); added+=2
def move(p,A,G,rng,slack=4):
    T=set(p.targets); sv=set(p.sv); S=set(A)-set(G)
    order,rest=closure(S,sv,p.limit)
    S2=repair(set(order),T,sv,p.limit,rng,maxadd=len(G)+slack,orig=S|T)
    if S2 is None: return None
    pr=prune(S2,T,sv,p.limit,rng)
    return len(pr) if pr is not None else None
def groups(p,A,rng,g,kind,tA=None,UA=None):
    T=set(p.targets); nt=[v for v in A if v not in T]
    if kind=='random': return set(rng.sample(nt,min(g,len(nt))))
    if kind=='blob':
        seed=rng.choice(nt); G={seed}; fr=[seed]
        while len(G)<g and fr:
            v=fr.pop(rng.randrange(len(fr)))
            nb=[z for z in list(A[v][1:])+UA.get(v,[]) if z in A and z not in T and z not in G]
            rng.shuffle(nb)
            for z in nb:
                if len(G)<g: G.add(z); fr.append(z)
        return G
    if kind=='cone':   # exclusive cones of related targets: start from a random target, add targets until size g
        ts=list(T); rng.shuffle(ts); chosen=set(); G=set()
        for t in ts:
            chosen.add(t); G={v for v in nt if tA[v] and tA[v]<=chosen}
            if len(G)>=g: break
        return G
    if kind=='mid':    # mid-size product operands with their private product users
        tb=max(T).bit_length(); G=set()
        mids=[v for v in nt if v>=4096 and v.bit_length()<0.6*tb and any(A[u][0]=='*' for u in UA.get(v,[]))]
        rng.shuffle(mids)
        for m in mids:
            if len(G)>=g: break
            G.add(m)
            for u in UA.get(m,[]):
                if u not in T and A[u][0]=='*' and len(UA.get(u,[]))<=1: G.add(u)
        return G
if __name__=='__main__':
    ev=events(); rng=random.Random(7); idx=[int(x) for x in sys.argv[2:]]; ntr=int(sys.argv[1]); res=[]
    t00=time.process_time()
    for i in idx:
        e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); UA=users(A); tA=tsets(A,T)
        win=[c for c in comps(p,A,B) if len(c[0])>len(c[1])]
        Rw=set().union(*[c[0] for c in win]) if win else set(); Rw-=T
        g=max(1,len(Rw)); LA=len(A); row=dict(i=i,pid=e['pid'],LA=LA,LB=len(B),g=g)
        pa=prune(set(A),T,set(p.sv),p.limit,rng); row['null']=len(pa)
        r=[move(p,A,Rw,rng) for _ in range(2)]; row['oracle']=min([x for x in r if x is not None],default=None)
        r=[move(p,A,set(A)-set(B)-T,rng) for _ in range(1)]; row['oracle_all']=r[0]
        for kind in ('cone','blob','mid','random'):
            out=[]
            for _ in range(ntr):
                G=groups(p,A,rng,g,kind,tA,UA); out.append(move(p,A,G,rng))
            row[kind]=out
        # small groups (size 4) as a second size
        for kind in ('blob','random'):
            row[kind+'4']=[move(p,A,groups(p,A,rng,4,kind,tA,UA),rng) for _ in range(ntr)]
        res.append(row); print(row,'cpu %.0f'%(time.process_time()-t00),flush=True)
        pickle.dump(res,open('data/replay_%d.pkl'%idx[0],'wb'))
