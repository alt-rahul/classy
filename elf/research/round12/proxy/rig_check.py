# compare definitions of "rigid" against the empirical rigid set (values present in >= 98% of fixed-pUp walk states, think/core.py)
import sys, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn'); sys.path.insert(0,'/home/user/classy/elf/research/round12/proxy')
from lib import P, store
from pxlib import crit_uses, prog_der
st=store('work')
for pid,f in [('scored_0010','../think/e6/tr_0.002.scored_0010'),('scored_0002','../think/e6/trn_0.002.scored_0002'),('scored_0895','../think/e6/tr_0.002.scored_0895')]:
    p=P[pid]; T=set(p.targets); S0set=set(p.sv)
    D=prog_der(p,st[pid]['prog']); uses=collections.Counter()
    for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1
    cnt=collections.Counter(); n=0
    for l in open(f):
        l=l.split()
        if l[0]!='D': continue
        n+=1
        for v in l[4:]: cnt[int(v)]+=1
    nonT=[v for v in D if v not in T and v not in S0set]
    emp={v for v in nonT if cnt[v]/n>=0.98}
    S=set(D)|S0set
    cu,au=crit_uses(S,S0set)
    defs={'prog fan>=2':{v for v in nonT if uses[v]>=2},'crit>=1':{v for v in nonT if cu[v]>=1},'crit>=2':{v for v in nonT if cu[v]>=2},
          'crit>=1|fan>=2':{v for v in nonT if cu[v]>=1 or uses[v]>=2},'anyuse>=2':{v for v in nonT if au[v]>=2},'anyuse>=3':{v for v in nonT if au[v]>=3}}
    print(pid,'nonT',len(nonT),'empirical rigid',len(emp))
    for k,s in defs.items(): print('   %-16s n %3d  in emp %3d (prec %.2f, recall %.2f)'%(k,len(s),len(s&emp),len(s&emp)/max(1,len(s)),len(s&emp)/len(emp)))
