# print the essential diff (CP-SAT hybrid S from ess2.pkl) of a step
import sys, pickle
from alib import *
ev=events(); out=pickle.load(open('data/ess2.pkl','rb'))
def order(p,S):
    """derivation dict for value set S (grounded order)"""
    sv=set(p.sv); have=set(sv); D={}; rest=set(S); ch=True
    while ch and rest:
        ch=False
        for v in sorted(rest):
            ds=[d for d in allders(v,have,p.limit)]
            if ds: D[v]=ds[0]; have.add(v); rest.discard(v); ch=True
    assert not rest; return D
for i in map(int,sys.argv[1:]):
    e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); S,lb=out[i]; T=set(p.targets); B=order(p,S); UA=users(A)
    R=set(A)-S; N=S-set(A)
    def tag(x): return ('s' if x in p.sv else '')+('T' if x in T else '')+('K' if x in A and x in S else 'R' if x in A else 'N')
    print('==',i,e['pid'],'LA',len(A),'|S|',len(S),'rem',len(R),'add',len(N),'bits',max(T).bit_length())
    for r in sorted(R): op,x,y=A[r]; print('  R %d = %d[%s] %s %d[%s]  users: %s'%(r,x,tag(x),op,y,tag(y),' '.join('%d[%s]'%(u,tag(u)) for u in UA[r])))
    for n in sorted(N): op,x,y=B[n]; print('  N %d = %d[%s] %s %d[%s]'%(n,x,tag(x),op,y,tag(y)))
