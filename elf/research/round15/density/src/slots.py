import sys; sys.path.insert(0,'src')
from lib import *
import json, math, statistics as S
def slots(p, prog):
    """entropy accounting for one program. returns dict."""
    n=len(prog); nreg=p.nreg
    # true liveness: value in reg is live at instr k if it will be read before being overwritten
    nextread=[None]*n  # for each instr k, per-register info computed backward
    need=[False]*nreg; live_before=[0]*n
    # backward pass: need[r] = reg r will be read before overwritten (after instr k)
    for k in range(n-1,-1,-1):
        op,i,j,d=prog[k]
        need[d]=False
        need[i]=True; need[j]=True
        live_before[k]=sum(need)   # number of live registers just before instr k (includes its operands)
    vals=values(p,prog)
    # value-level: consumers
    seen=set(p.sv); der={}; order=[]
    used=collections.Counter()
    for r,op,a,b in vals:
        if r in seen: continue
        seen.add(r); der[r]=(op,a,b); order.append(r)
    for v in order:
        for x in set(der[v][1:]): used[x]+=1
    L=len(order); u=sum(1 for v in order if used[v]==0)
    tb=sum(math.log2(t) for t in p.targets if t not in p.sv)
    ops=collections.Counter(der[v][0] for v in order)
    Hop=-sum(c/L*math.log2(c/L) for c in ops.values())
    mll=S.mean(math.log2(max(x,2)) for x in live_before)
    ml=S.mean(live_before); pk=max(live_before)
    # extra free slots: fan-out beyond first use = L+u - (#values with both operands start?) keep simple
    Hptr=(tb-L*Hop)/(L+u)
    ceil=L*Hop+(L+u)*mll
    ceil48=L*Hop+(L+u)*math.log2(48)
    return dict(id=p.id,L=L,n=len(p.targets),u=u,tb=tb,Hop=Hop,Hptr=Hptr,mll=mll,ml=ml,pk=pk,eta=tb/ceil,eta48=tb/ceil48,
                Lmin48=(tb-u*math.log2(48))/(Hop+math.log2(48)))
if __name__=='__main__':
    P=load_puzzles(); st=load_store()
    if len(sys.argv)>1: st=json.load(open(sys.argv[1]))
    rows=[]
    for p in P:
        if cls(p)!='rand' or p.id not in st: continue
        a=slots(p,st[p.id]['prog']); a['fam']=FAM[p.id]; rows.append(a)
    def band(a): return ('ind' if a['fam']=='independent' else 'str')+('<100' if a['L']<100 else '100-149' if a['L']<150 else '150-199' if a['L']<200 else '200+')
    g=collections.defaultdict(list)
    for a in rows: g[band(a)].append(a)
    print('band n_puz L u/L bits/ins Hop Hptr meanlog2live meanlive peak eta(live) eta(48) Lmin48/L  max_eta')
    for k,v in sorted(g.items()):
        m=lambda f: S.mean(f(a) for a in v)
        print('%-11s %3d %6.1f %.3f %.2f %.2f %.2f %.2f %.1f %.1f %.3f %.3f %.3f  %.3f'%(k,len(v),m(lambda a:a['L']),m(lambda a:a['u']/a['L']),m(lambda a:a['tb']/a['L']),m(lambda a:a['Hop']),m(lambda a:a['Hptr']),m(lambda a:a['mll']),m(lambda a:a['ml']),m(lambda a:a['pk']),m(lambda a:a['eta']),m(lambda a:a['eta48']),m(lambda a:a['Lmin48']/a['L']),max(a['eta'] for a in v)))
    ind=[a for a in rows if a['fam']=='independent']
    print('independent: sum L',sum(a['L'] for a in ind),'sum Lmin48 %.0f'%sum(a['Lmin48'] for a in ind),'max Hptr %.2f'%max(a['Hptr'] for a in ind), 'max eta %.3f'%max(a['eta'] for a in ind))
    print('all rand: sum L',sum(a['L'] for a in rows))
    json.dump(rows,open('slots.json' if len(sys.argv)<2 else 'slots_old.json','w'))
