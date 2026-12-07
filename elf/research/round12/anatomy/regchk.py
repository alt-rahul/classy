# does the BEFORE value set already contain a shorter program (ignoring registers)? -> the step is a register/prune win, not a value-set win
import sys, pickle, time
from alib import *
from ortools.sat.python import cp_model
def minsub(p,A,tl=3.0):
    sv=set(p.sv); U=set(A); pool=U|sv; T=set(p.targets)
    m=cp_model.CpModel(); s={v:m.NewBoolVar('') for v in U}; n=len(U); lv={v:m.NewIntVar(1,n,'') for v in U}
    for i,v in enumerate(A):
        lits=[]
        for op,x,y in allders(v,pool,p.limit):
            d=m.NewBoolVar(''); lits.append(d)
            for z in {x,y}:
                if z in U: m.AddImplication(d,s[z]); m.Add(lv[v]>lv[z]).OnlyEnforceIf(d)
        m.AddBoolOr(lits+[s[v].Not()])
        if v in T: m.Add(s[v]==1)
        m.AddHint(s[v],1); m.AddHint(lv[v],i+1)
    m.Minimize(sum(s.values()))
    sol=cp_model.CpSolver(); sol.parameters.max_time_in_seconds=tl; sol.parameters.num_workers=1
    st=sol.Solve(m)
    return int(sol.ObjectiveValue()), st==cp_model.OPTIMAL
if __name__=='__main__':
    ev=events(); rows=pickle.load(open('data/a2.pkl','rb')); out={}
    idx=[r['i'] for r in rows if r['Nw']==0 or r['cat' if 'cat' in r else 'Nw']==0] if sys.argv[1]=='noadd' else [int(x) for x in sys.argv[1:]]
    for i in idx:
        e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); v,opt=minsub(p,A); out[i]=(len(A),v,opt)
        print(i,e['pid'],'LA',len(A),'LB',len(e['prog']),'min subset of A',v,'opt',opt,flush=True)
    n=sum(1 for a,v,o in out.values() if v<a); print('before-set already contains a shorter value set: %d of %d'%(n,len(out)))
    pickle.dump(out,open('data/regchk_%s.pkl'%sys.argv[1],'wb'))
