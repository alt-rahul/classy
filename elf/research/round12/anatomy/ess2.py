# essential diff (level model): program S inside A u B with |S| <= |B| using the fewest values not in A. Reports upper bound and solver lower bound.
import sys, pickle, time, collections, random
from alib import *
from ortools.sat.python import cp_model
def essential(p,A,B,tl=8.0):
    sv=set(p.sv); U=set(A)|set(B); pool=U|sv; T=set(p.targets)
    m=cp_model.CpModel(); s={v:m.NewBoolVar('') for v in U}; n=len(U)
    lv={v:m.NewIntVar(1,n,'') for v in U}
    posB={v:i+1 for i,v in enumerate(B)}
    for v in U:
        lits=[]
        for op,x,y in allders(v,pool,p.limit):
            d=m.NewBoolVar(''); lits.append(d)
            for z in {x,y}:
                if z in U: m.AddImplication(d,s[z]); m.Add(lv[v]>lv[z]).OnlyEnforceIf(d)
        m.AddBoolOr(lits+[s[v].Not()])
        if v in T: m.Add(s[v]==1)
        m.AddHint(s[v],1 if v in B else 0)
        if v in posB: m.AddHint(lv[v],posB[v])
    m.Add(sum(s.values())<=len(B))
    m.Minimize(sum(s[v] for v in U if v not in A))
    sol=cp_model.CpSolver(); sol.parameters.max_time_in_seconds=tl; sol.parameters.num_workers=1
    st=sol.Solve(m)
    if st not in (cp_model.OPTIMAL,cp_model.FEASIBLE): return None
    return {v for v in U if sol.Value(s[v])}, sol.BestObjectiveBound()
if __name__=='__main__':
    ev=events(); out={}
    tl=float(sys.argv[1]); idx=[int(x) for x in sys.argv[2:]]
    for i in idx:
        e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog']); t=time.process_time()
        r=essential(p,A,B,tl)
        if r is None: print(i,e['pid'],'none',flush=True); continue
        Sset,lb=r; out[i]=(Sset,lb)
        print(i,e['pid'],'LA',len(A),'LB',len(B),'raw add',len(set(B)-set(A)),'ess add',len(Sset-set(A)),'lb',lb,'cpu %.1f'%(time.process_time()-t),flush=True)
        pickle.dump(out,open('data/ess2.pkl','wb'))
