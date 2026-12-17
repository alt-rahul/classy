import sys; sys.path.insert(0,'src')
from lib import *
import json, statistics as S
P=load_puzzles(); st=load_store()
def anat(p, prog):
    vals = values(p, prog)
    der = {}; order=[]
    for r,op,a,b in vals:
        if r in der or r in p.sv: continue
        der[r]=(op,a,b); order.append(r)
    T=[t for t in p.targets if t in der]
    tset=set(T)
    # target reach sets: which targets depend on v (v in cone of t)
    reach={v:set() for v in order}
    for t in T:
        stack=[t]; seen=set()
        while stack:
            v=stack.pop()
            if v in seen or v not in der: continue
            seen.add(v); reach[v].add(t)
            stack+= [der[v][1],der[v][2]]
    users=collections.Counter()
    for v in order:
        for x in set(der[v][1:]): users[x]+=1
    L=len(order)
    priv=[v for v in order if len(reach[v])==1]
    shared=[v for v in order if len(reach[v])>=2]
    dead=[v for v in order if len(reach[v])==0]
    # private cone size per target (values reached only by t, incl t)
    pc=collections.Counter()
    for v in priv: pc[next(iter(reach[v]))]+=1
    # peak live registers (program as given)
    nreg=p.nreg
    lastuse={}
    for k,(op,i,j,d) in enumerate(prog):
        pass
    # live count: simulate, register is live from def until last read before next overwrite
    live=[0]*(len(prog)+1)
    cur={i:(-1) for i in range(len(p.sv))}  # reg -> def index
    last={}
    intervals=[]
    lastread={i:-1 for i in range(len(p.sv))}
    for k,(op,i,j,d) in enumerate(prog):
        lastread[i]=k; lastread[j]=k
        if d in cur: intervals.append((cur[d],lastread.get(d,-1)))
        cur[d]=k; lastread[d]=k
    for d in cur: intervals.append((cur[d],lastread[d]))
    for a,b in intervals:
        for x in range(max(a,0),b+1): live[x]+=1
    peak=max(live); atwall=sum(1 for x in live if x>=nreg-1)/len(live)
    bl=lambda v: v.bit_length()
    tb=S.mean(bl(t) for t in p.targets)
    lay=collections.Counter()
    for v in order:
        f=bl(v)/tb
        size='S' if f<0.3 else 'M' if f<0.7 else 'B'
        kind='T' if v in tset else ('sh' if len(reach[v])>=2 else 'pr')
        lay[size+kind]+=1
    ops=collections.Counter(der[v][0] for v in order)
    return dict(id=p.id,n=len(p.targets),L=L,tb=tb,npriv=len(priv),nshared=len(shared),dead=len(dead),
        pc=sorted(pc.values()),fan_sh=S.mean(len(reach[v]) for v in shared) if shared else 0,
        users=S.mean(users[v] for v in order), tgt_as_operand=sum(1 for t in T if users[t]>0),
        peak=peak,atwall=atwall,lay=dict(lay),ops=dict(ops),sharedT=sum(1 for t in T if len(reach[t])>=2))
if __name__=='__main__':
    out=[]
    for p in P:
        if cls(p)!='rand': continue
        a=anat(p, st[p.id]['prog']); a['fam']=FAM[p.id]; out.append(a)
    json.dump(out,open('anat.json','w'))
    def band(a): return 'ind<150' if a['fam']=='independent' and a['L']<150 else 'ind150-199' if a['fam']=='independent' and a['L']<200 else 'ind200+' if a['fam']=='independent' else 'struct-rand'
    g=collections.defaultdict(list)
    for a in out: g[band(a)].append(a)
    for k,v in sorted(g.items()):
        m=lambda f: S.mean(f(a) for a in v)
        print(k,len(v),'n=%.1f L=%.1f tb=%.1f L/n=%.2f'%(m(lambda a:a['n']),m(lambda a:a['L']),m(lambda a:a['tb']),m(lambda a:a['L']/a['n'])))
        print('   private/target=%.2f (incl target) shared/target=%.2f fan-out of shared=%.2f targets; users/value=%.2f; targets used as operand=%.0f%%; targets feeding other targets=%.0f%%'%(
            m(lambda a:a['npriv']/a['n']),m(lambda a:a['nshared']/a['n']),m(lambda a:a['fan_sh']),m(lambda a:a['users']),100*m(lambda a:a['tgt_as_operand']/a['n']),100*m(lambda a:a['sharedT']/a['n'])))
        allpc=[x for a in v for x in a['pc']]
        print('   private cone size dist:',sorted(collections.Counter(allpc).items()))
        print('   peak live regs mean %.1f; share of programs with peak>=47: %.0f%%; mean fraction of steps at >=47: %.2f'%(m(lambda a:a['peak']),100*m(lambda a:a['peak']>=47),m(lambda a:a['atwall'])))
        lay=collections.Counter(); ops=collections.Counter()
        for a in v:
            for kk,c in a['lay'].items(): lay[kk]+=c/a['n']/len(v)
            for kk,c in a['ops'].items(): ops[kk]+=c/a['L']/len(v)
        print('   layers per target:',{kk:round(c,2) for kk,c in sorted(lay.items())}); print('   ops:',{kk:round(c,3) for kk,c in ops.items()})
