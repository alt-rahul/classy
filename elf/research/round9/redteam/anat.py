# structural anatomy of independent frontier programs: 20 Nov vs 27 Nov vs now (same puzzles)
from lib import *
import subprocess,numpy as np
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
snaps={'20Nov':json.loads(subprocess.check_output(['git','-C',R,'show','bd31540:./store/best.json'])),
       '27Nov':json.loads(subprocess.check_output(['git','-C',R,'show','667991c:./store/best.json'])),
       'now':json.load(open(R+'/store/best.json'))}
def stat(p,prog):
    regs=list(p.sv)+[None]*(48-len(p.sv));d={};use=collections.Counter();c=collections.Counter()
    tb=math.log2(min(p.t));T=set(p.t);live_peak=0
    for op,i,j,dd in prog:
        a,b=regs[i],regs[j];v=OPF[op](a,b);regs[dd]=v
        if v in d: c['dup']+=1;continue
        d[v]=(op,a,b);use[a]+=1;use[b]+=1
        c['op'+op]+=1
        bits=math.log2(v)
        if v in T:
            c['close'+op]+=1
            # closing shape: big*? or big+-small
            sm=min(a,b)
            c['close_small_bits']+=math.log2(sm)
            continue
        if bits<0.25*tb: c['v_small(<.25)']+=1
        elif bits<0.45*tb: c['v_lowmid(.25-.45)']+=1
        elif bits<0.62*tb: c['v_half(.45-.62)']+=1
        elif bits<0.85*tb: c['v_himid(.62-.85)']+=1
        else: c['v_big(>.85)']+=1
        if v>max(p.t): c['over']+=1
    nt=[v for v in d if v not in T]
    c['fan1']=sum(1 for v in nt if use[v]==1);c['fan2_4']=sum(1 for v in nt if 2<=use[v]<=4);c['fan5+']=sum(1 for v in nt if use[v]>=5)
    c['target_used_as_operand']=sum(1 for v in T if use[v]>0)
    c['len']=len(prog)
    return c
ps=[p for p in load('scored') if p.fam=='independent' and len(p.t)>=20]
for k in (12,15,18):
    L=[p for p in ps if len(str(max(p.t)))==k]
    print('independent %d digits, %d puzzles (means per puzzle)'%(k,len(L)))
    tab={}
    for sn in snaps:
        tot=collections.Counter()
        for p in L: tot+=stat(p,snaps[sn][p.id]['prog'])
        tab[sn]={a:b/len(L) for a,b in tot.items()}
    keys=sorted(set().union(*[set(t) for t in tab.values()]))
    for a in keys: print('   %-24s'%a,'  '.join('%s %7.2f'%(sn,tab[sn].get(a,0)) for sn in snaps))
