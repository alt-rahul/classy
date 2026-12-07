# occupancy of excess levels, and distance (Jaccard to the start set) of the states seen at each level
import sys, glob, collections
import numpy as np
for f in sorted(glob.glob('tr*_0.*.scored_*')):
    D=[l.split() for l in open(f)]
    D=[(l[0],int(l[1]),int(l[2]),int(l[3]),frozenset(l[4:])) for l in D if len(l)>4]
    if not D: continue
    S0=D[0][4]; L0=D[0][3]
    occ=collections.Counter(); J=collections.defaultdict(list)
    for typ,t,c,b,S in D:
        if typ!='D': continue
        ex=c-L0; occ[ex]+=1; J[ex].append(len(S&S0)/len(S|S0))
    n=sum(occ.values()); wins=sum(1 for d in D if d[0]=='W')
    # returns to level 0 after having been at >=2
    seq=[c-L0 for typ,t,c,b,S in D if typ=='D']
    ret=0; away=False
    for e in seq:
        if e>=2: away=True
        if e<=0 and away: ret+=1; away=False
    print(f, 'dumps',n,'acc',D[-1][1],'wins',wins,'returns to <=0 after >=+2:',ret)
    print('   '+'  '.join('%+d: %.1f%% (J %.2f, min %.2f)'%(k,100*occ[k]/n,np.mean(J[k]),np.min(J[k])) for k in sorted(occ)))
    q=len(seq)//4
    print('   mean excess by quarter:',' '.join('%.2f'%np.mean(seq[i*q:(i+1)*q]) for i in range(4)),' final J %.2f'%(J[seq[-1]][-1]))
