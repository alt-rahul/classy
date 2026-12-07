# How did the public frontier move? value-set overlap between the 27 Nov and current program of each improved puzzle.
from lib import *
import subprocess, numpy as np
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
old=json.loads(subprocess.check_output(['git','-C',R,'show','667991c:./store/best.json']))
old20=json.loads(subprocess.check_output(['git','-C',R,'show','bd31540:./store/best.json']))
new=json.load(open(R+'/store/best.json'))
def vals(p,prog):
    regs=list(p.sv)+[None]*(48-len(p.sv));s=set()
    for op,i,j,d in prog:
        v=OPF[op](regs[i],regs[j]);regs[d]=v;s.add(v)
    return s-set(p.t)-set(p.sv)
def cls(p):
    t=p.t
    if len(t)<20: return 'small'
    if p.fam=='independent': return 'indep%d'%len(str(max(t)))
    c=collections.Counter(len(str(x)) for x in t)
    ml=any(c.get(k,0)>=12 for k in (12,15,18))
    return ('randhalf ' if ml else 'pure ')+p.fam
for A,B,name in ((old,new,'27Nov->now'),(old20,old,'20Nov->27Nov')):
    print(name)
    agg=collections.defaultdict(list)
    for p in load('scored'):
        a,b=A[p.id],B[p.id]
        if b['len']>=a['len']: continue
        va,vb=vals(p,a['prog']),vals(p,b['prog'])
        kept=len(va&vb)/max(1,len(va))     # share of old non-target values that survive
        agg[cls(p)].append((kept,a['len']-b['len'],len(vb-va)))
    for c,L in sorted(agg.items()):
        k=np.array([x[0] for x in L]);d=np.array([x[1] for x in L]);nv=np.array([x[2] for x in L])
        print('  %-22s improved %3d  mean drop %.1f  old values kept: median %.2f  q10 %.2f q90 %.2f | rebased(<30%% kept) %3d  same-lineage(>70%% kept) %3d | new values per saved instruction (median) %.1f | gain from rebased %d of %d'%(
            c,len(L),d.mean(),np.median(k),np.quantile(k,.1),np.quantile(k,.9),(k<.3).sum(),(k>.7).sum(),np.median(nv/d),d[k<.3].sum(),d.sum()))
