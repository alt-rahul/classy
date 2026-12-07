from lib import *
import numpy as np
store=json.load(open(R+'/store/best.json'))
old=json.load(open('snaps.json'))
ps=load('scored')
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
agg=collections.defaultdict(collections.Counter)
tags=collections.defaultdict(collections.Counter)
rows=[]
for p in ps:
    if len(p.t)<20: continue
    k=len(str(max(p.t)))
    c=p.fam+str(k) if p.fam=='independent' else p.fam
    regs=list(p.sv)+[None]*(48-len(p.sv));mx=0;T=set(p.t);nd=0;over=0;closing=collections.Counter()
    for op,i,j,d in store[p.id]['prog']:
        a,b=regs[i],regs[j];v=OPF[op](a,b);regs[d]=v
        agg[c][op]+=1
        if op=='/': nd+=1
        if v>max(p.t): over+=1
        if v in T: closing[op]+=1
    agg[c]['n']+=store[p.id]['len'];agg[c]['over_max_target']+=over
    for o,v in closing.items(): agg[c]['close'+o]+=v
    if old['27Nov'][p.id]>store[p.id]['len']: tags[c][store[p.id]['tag'][:40]]+=old['27Nov'][p.id]-store[p.id]['len']
    rows.append((c,p,store[p.id]['len'],nd,over))
for c,a in sorted(agg.items()):
    n=a['n'];print('%-16s ops %6d  + %.3f - %.3f * %.3f / %.4f | values above max target %.4f | closing op of targets: + %d - %d * %d / %d'%(c,n,a['+']/n,a['-']/n,a['*']/n,a['/']/n,a['over_max_target']/n,a['close+'],a['close-'],a['close*'],a['close/']))
print()
for c in sorted(tags): print(c,tags[c].most_common(5))
# does limit slack matter for independent length?
for c in ('independent12','independent15','independent18'):
    L=[r for r in rows if r[0]==c]
    X=np.array([[1,len(r[1].t),sum(math.log2(x) for x in r[1].t),len(r[1].sv)] for r in L],float);y=np.array([r[2] for r in L],float)
    res=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    lr=np.array([math.log2(r[1].limit/max(r[1].t)) for r in L])
    lm=np.array([math.log2(r[1].limit/min(r[1].t)) for r in L])
    print(c,'corr(resid, log lim/maxT) %.2f  corr(resid, log lim/minT) %.2f  corr(resid, #div ops) %.2f  mean #div %.1f mean over-max %.1f'%(np.corrcoef(res,lr)[0,1],np.corrcoef(res,lm)[0,1],np.corrcoef(res,[r[3] for r in L])[0,1],np.mean([r[3] for r in L]),np.mean([r[4] for r in L])))
