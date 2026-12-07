# Is 'independent' really uniform random? cheap tests of planted structure
import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
import numpy as np
ind=[p for pid,p in P.items() if FAM[pid]=='independent' and len(p.targets)>=20]
allT=[(p,t) for p in ind for t in p.targets]
print('targets',len(allT))
for q in (2,3,4,5,7,8,9,11,13,16,27,32):
    print('  div by %2d: %.4f  expected %.4f'%(q,sum(1 for p,t in allT if t%q==0)/len(allT),1/q))
# residue mod starts
res=[(t%s)/s for p,t in allT for s in p.sv if s>40]
h=np.histogram(res,bins=10,range=(0,1))[0]; print('T mod start /start deciles',h, 'zero residues',sum(1 for p,t in allT for s in p.sv if s>40 and t%s==0),'expected',sum(1/s for p,t in allT for s in p.sv if s>40))
# T/limit
r=[t/p.limit for p,t in allT]; print('T/limit deciles',np.histogram(r,bins=10,range=(0,1))[0])
print('limit/maxT quantiles',np.quantile([p.limit/max(p.targets) for p in ind],[0,.1,.25,.5,.75,.9,1]).round(3))
print('minT/limit quantiles',np.quantile([min(p.targets)/p.limit for p in ind],[0,.1,.5,.9,1]).round(4))
# leading-digit / log-uniform vs uniform
# pairwise gcds
import itertools
g=collections.Counter()
for p in ind[:80]:
    for a,b in itertools.combinations(p.targets,2):
        x=math.gcd(a,b); g[min(x.bit_length(),12)]+=1
print('gcd bitlen hist',sorted(g.items()))
# limit structure: divisibility of limit by starts, small factors
print('limit div by 2: %.3f, by a start: %d of %d'%(sum(1 for p in ind if p.limit%2==0)/len(ind),sum(1 for p in ind if any(p.limit%s==0 for s in p.sv if s>1)),len(ind)))
print('starts sample',[p.sv for p in ind[:12]])
print('limit bits', collections.Counter(p.limit.bit_length() for p in ind))
# trailing zero bits distribution
tz=collections.Counter(min((t&-t).bit_length()-1,8) for p,t in allT); print('trailing zeros',sorted(tz.items()))
# differences between consecutive sorted targets small?
d=[ (b-a)/p.limit for p in ind for a,b in zip(sorted(p.targets),sorted(p.targets)[1:])]
print('min gap/limit',min(d),'expected min ~',1/(len(d)*31))
