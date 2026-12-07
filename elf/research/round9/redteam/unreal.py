# strong pairwise relations between targets (CF: q*Tj ~ p*Ti, or big gcd) that the stored program does NOT realise
# (the two targets share no big common ancestor). Baseline: same count on synthetic uniform targets (false relations).
from lib import *
import random
random.seed(2)
store=json.load(open(R+'/store/best.json'))
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
def anc(p):
    regs=list(p.sv)+[None]*(48-len(p.sv));d={}
    for op,i,j,dd in store[p.id]['prog']:
        a,b=regs[i],regs[j];v=OPF[op](a,b);regs[dd]=v
        if v not in d: d[v]=(a,b)
    A={}
    def cl(t):
        seen=set();st=[t]
        while st:
            v=st.pop()
            if v in seen or v not in d: continue
            seen.add(v);st+=d[v]
        return seen
    return {t:cl(t) for t in p.t},d
def rel(a,b,maxm=5000):
    # best CF relation: returns (surprise_bits,p,q,r) with q*a - p*b = r
    best=(-99,0,0,0);x,y=a,b;p0,q0,p1,q1=0,1,1,0
    while y:
        z=x//y;x,y=y,x-z*y;p0,q0,p1,q1=p1,q1,z*p1+p0,z*q1+q0
        if q1>maxm or p1>maxm:break
        r=a*q1-b*p1
        s=math.log2(b)-math.log2(p1 or 1)-math.log2(q1)-math.log2(abs(r)+1)
        if s>best[0]: best=(s,p1,q1,r)
    return best
ps=load('scored')
def cls(p):
    t=p.t
    if len(t)<20: return 'small'
    if p.fam=='independent': return 'indep'
    c=collections.Counter(len(str(x)) for x in t)
    ml=any(c.get(k,0)>=12 for k in (12,15,18))
    return p.fam+('-mixedlike' if ml else '-pure')
TH=16
agg=collections.defaultdict(collections.Counter);rows=[]
for p in ps:
    c=cls(p)
    if c=='small': continue
    A,d=anc(p);T=[t for t in p.t if t>=10**7]
    nun=0;nrel=0;linked=set();unl=set()
    for i in range(len(T)):
        for j in range(i):
            a,b=T[i],T[j]
            s,pp,q,r=rel(a,b)
            if s<TH: continue
            nrel+=1
            # big common ancestor: at least b/(p*q*2^8)
            thr=b//(max(pp,1)*q*4096)
            com=(A[a]&A[b]) | ({b} if b in A[a] else set())
            big=[v for v in com if v>=thr]
            linked|={a,b}
            if not big: nun+=1;unl|={(a,b)}
    agg[c]['puz']+=1;agg[c]['rel']+=nrel;agg[c]['unreal']+=nun;agg[c]['T']+=len(T);agg[c]['linkedT']+=len(linked)
    agg[c]['puz_with_unreal']+= nun>0
    # baseline false relations
    k=0
    for _ in range(3):
        Ts=[random.randrange(t//2+1,2*t) for t in T]
        k+=sum(1 for i in range(len(Ts)) for j in range(i) if rel(max(Ts[i],Ts[j]),min(Ts[i],Ts[j]))[0]>=TH)
    agg[c]['rel_random_baseline_x3']+=k
    rows.append((p.id,c,len(p.t),store[p.id]['len'],nrel,nun,len(linked)))
for c,a in sorted(agg.items()): print(c,dict(a))
json.dump(rows,open('unreal_rows.json','w'))
# does unrealised count / unlinked share correlate with ops per target inside a class?
import numpy as np
for c in sorted(agg):
    L=[r for r in rows if r[1]==c]
    if len(L)<30: continue
    opt=np.array([r[3]/r[2] for r in L]);un=np.array([r[5] for r in L]);lk=np.array([r[6]/r[2] for r in L])
    print(c,'corr(ops/t, unreal pairs) %.2f  corr(ops/t, linked frac) %.2f  mean linked frac %.2f'%(np.corrcoef(opt,un)[0,1] if un.std()>0 else 0,np.corrcoef(opt,lk)[0,1] if lk.std()>0 else 0,lk.mean()))
print('most unrealised:',sorted(rows,key=lambda r:-r[5])[:15])
