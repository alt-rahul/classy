import sys, collections
from alib import *
ev=events()
def comps(p,A,B):
    R=set(A)-set(B); N=set(B)-set(A); K=set(A)&set(B); par={}
    def f(x):
        while par.setdefault(x,x)!=x:
            par[x]=par[par[x]]; x=par[x]
        return x
    def un(a,b): par[f(a)]=f(b)
    for r in R:
        f(('R',r))
        for x in A[r][1:]:
            if x in R: un(('R',r),('R',x))
    for n in N:
        f(('N',n))
        for x in B[n][1:]:
            if x in N: un(('N',n),('N',x))
    for v in K:
        ch=[('R',x) for x in A[v][1:] if x in R]+[('N',x) for x in B[v][1:] if x in N]
        for c in ch[1:]: un(ch[0],c)
    comp=collections.defaultdict(lambda:(set(),set()))
    for k in list(par): comp[f(k)][0 if k[0]=='R' else 1].add(k[1])
    return sorted(comp.values(),key=lambda c:-(len(c[0])+len(c[1])))
if __name__=='__main__':
    i=int(sys.argv[1]); e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); T=set(p.targets); UA=users(A); UB=users(B)
    print(e['pid'],'starts',p.sv,'LA',len(A),'LB',len(B),'targets',len(T),'bits',max(T).bit_length(),'src',e['src'][:30])
    def tag(x): return ('s' if x in p.sv else '')+('T' if x in T else '')+('K' if x in A and x in B else 'R' if x in A else 'N' if x in B else '')
    for Rc,Nc in comps(p,A,B):
        if len(Rc)<=len(Nc): continue
        print('--- winning comp rem %d add %d'%(len(Rc),len(Nc)))
        for r in sorted(Rc): op,x,y=A[r]; print('  R %d = %d[%s] %s %d[%s]   users(A): %s'%(r,x,tag(x),op,y,tag(y),' '.join('%d[%s]'%(u,tag(u)) for u in UA[r])))
        for n in sorted(Nc): op,x,y=B[n]; print('  N %d = %d[%s] %s %d[%s]   users(B): %s'%(n,x,tag(x),op,y,tag(y),' '.join('%d[%s]'%(u,tag(u)) for u in UB[n])))
        ku={u for r in Rc for u in UA[r] if u in B}|{u for n in Nc for u in UB[n] if u in A}
        for u in sorted(ku): print('  K %d%s : A %s  ->  B %s'%(u,'T' if u in T else '',' '.join(map(str,A[u])),' '.join(map(str,B[u]))))
