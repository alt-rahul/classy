import sys; sys.path.insert(0,'src')
from lib import *
import math, statistics as S
P=load_puzzles(); st=load_store()
g=collections.defaultdict(list)
for p in P:
    if cls(p)!='rand' or FAM[p.id]!='independent': continue
    vals=values(p,st[p.id]['prog']); seen=set(p.sv); order=[]; der={}
    for r,op,a,b in vals:
        if r in seen: continue
        seen.add(r); der[r]=(op,a,b); order.append(r)
    first=set(); sh=collections.Counter(); idx={v:i for i,v in enumerate(order)}; gaps=[]
    for i,v in enumerate(order):
        f=0
        for x in set(der[v][1:]):
            if x in der and x not in first: first.add(x); f+=1; gaps.append(i-idx[x])
        sh[f]+=1
    L=len(order); u=L-len(first)
    Hs=-sum(c/L*math.log2(c/L) for c in sh.values())
    ops=collections.Counter(der[v][0] for v in order); Hop=-sum(c/L*math.log2(c/L) for c in ops.values())
    tb=sum(math.log2(t) for t in p.targets)
    band='<100' if L<100 else '100-149' if L<150 else '150-199' if L<200 else '200+'
    g[band].append(dict(L=L,u=u,Hs=Hs,Hop=Hop,tb=tb,sh={k:c/L for k,c in sh.items()},gap1=sum(1 for x in gaps if x==1)/len(gaps),gapmed=S.median(gaps),
        Hptr2=(tb-L*(Hop+Hs))/(L+u), cap=(L*(Hop+Hs)+(L+u)*math.log2(48))/tb, cap_max=(L*(2+1.5)+(L+u)*math.log2(48))/tb, rig=L*math.log2(2*48*48)/tb))
print('band n  shape(0/1/2 first-use operands)  Hshape  first-use gap==1  median gap  Hptr(after op+shape)  cap48/realised  cap(maxent)/realised  rigorous12.17/realised')
for k,v in sorted(g.items()):
    m=lambda f:S.mean(f(a) for a in v)
    print(k,len(v),'%.2f/%.2f/%.2f'%(m(lambda a:a['sh'].get(0,0)),m(lambda a:a['sh'].get(1,0)),m(lambda a:a['sh'].get(2,0))),'%.2f %.2f %.1f %.2f %.3f %.3f %.3f'%(m(lambda a:a['Hs']),m(lambda a:a['gap1']),m(lambda a:a['gapmed']),m(lambda a:a['Hptr2']),m(lambda a:a['cap']),m(lambda a:a['cap_max']),m(lambda a:a['rig'])))
