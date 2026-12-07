# Frontier anatomy: per class/family, ops/target, bits/op, value size layers, op mix, fan-out
import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
st=store('work')
def der(p,prog):
    r=list(p.sv)+[0]*(p.nreg-len(p.sv)); D={}
    for op,i,j,d in prog:
        a,b=r[i],r[j]; v=a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b
        r[d]=v; D.setdefault(v,(op,a,b))
    return D
def bucket(p):
    f=FAM[p.id]; c=cls(p.id)
    tb=sorted(t.bit_length() for t in p.targets)[len(p.targets)//2]
    return (c,f,(tb+5)//10*10)
agg=collections.defaultdict(lambda: collections.Counter())
for pid,p in P.items():
    prog=st[pid]['prog']; D=der(p,prog); k=bucket(p); a=agg[k]
    a['n']+=1; a['ops']+=len(prog); a['T']+=len(p.targets)
    a['bits']+=sum(math.log2(t) for t in set(p.targets))
    uses=collections.Counter()
    for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1; a['op'+op]+=1
    T=set(p.targets); tb=max(t.bit_length() for t in T)
    for v in D:
        if v in T: a['tgt']+=1; continue
        fr=v.bit_length()/tb
        a['L%d'%min(int(fr*4),3)]+=1   # quartile of bit size relative to max target
        a['fan%d'%min(uses[v],4)]+=1
    for t in T:
        if t in D:
            op,x,y=D[t]; a['T'+op]+=1; a['Tuse%d'%min(uses[t],2)]+=1
print('%-28s %4s %6s %6s %5s %5s | %-22s | %-24s | %-26s'%('class','n','ops','ops/T','b/op','','op mix + - * /','nontgt size q0 q1 q2 q3','fanout 1 2 3 4+'))
tot=0
for k in sorted(agg):
    a=agg[k]; o=a['ops']; nt=o-a['tgt']
    print('%-28s %4d %6d %6.2f %5.2f %5.1f | %4.0f %4.0f %4.0f %4.0f     | %5.0f %5.0f %5.0f %5.0f     | %4.0f %4.0f %4.0f %4.0f  tgtop + %2.0f - %2.0f * %2.0f / %2.0f  Tused %2.0f'%(str(k),a['n'],o,o/a['T'],a['bits']/o,100*nt/o,*[100*a['op'+c]/o for c in '+-*/'],*[100*a['L%d'%i]/nt for i in range(4)],*[100*a['fan%d'%i]/nt for i in range(1,5)],*[100*a['T'+c]/a['tgt'] for c in '+-*/'],100*(a['Tuse1']+a['Tuse2'])/a['tgt']))
