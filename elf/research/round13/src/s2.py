import sys, pickle, collections, json
sys.path.insert(0,'/home/user/classy/elf/research/round12/anatomy')
from alib import *
ev=events()
ess=pickle.load(open('/home/user/classy/elf/research/round12/anatomy/data/ess2.pkl','rb'))
for i in [int(x) for x in sys.argv[1:]]:
    S,lb=ess[i]; e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); T=set(p.targets)
    add=S-set(A); rem=set(A)-S; pool=S|set(p.sv)
    print('== step',i,e['pid'],'add',len(add),'rem',len(rem))
    UA=users(A)
    for v in sorted(rem): print('  REM %d bits %d'%(v,v.bit_length()), A[v], 'users', [(u, 'T' if u in T else '', 'rem' if u in rem else 'kept') for u in UA[v]])
    for v in sorted(add):
        ds=allders(v,pool,p.limit)
        print('  ADD %d bits %d'%(v,v.bit_length()), [(op,x if x not in add else 'N%d'%x, y if y not in add else 'N%d'%y) for op,x,y in ds][:3])
    # kept values whose derivation changed (used a removed operand)
    for v in sorted(S&set(A)):
        op,x,y=A[v]
        if x in rem or y in rem:
            ds=allders(v,pool,p.limit)
            print('  REDERIVE %d %s bits %d'%(v,'T' if v in T else '',v.bit_length()), 'old',A[v],'new',[(op,x if x not in add else 'N%d'%x, y if y not in add else 'N%d'%y) for op,x,y in ds][:3])
