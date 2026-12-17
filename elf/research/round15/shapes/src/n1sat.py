# Exact minimum program inside the "depth-1 universe" of a program: every value of the new program must be a start,
# a value of the current program F, or one instruction away from (starts + F). Any number of simultaneous exchanges,
# any derivation among universe members. CP-SAT, set level, then register allocation and common.check.
import sys, json, time, itertools
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
from winx import steps_of, dce, alloc, HERE
from ortools.sat.python import cp_model
def universe(p,F,depth2_from=None):
    U0=list(dict.fromkeys(list(p.sv)+F)); lim=p.limit; C=set()
    for i,a in enumerate(U0):
        for b in U0[i:]:
            x,y=(a,b) if a>=b else (b,a)
            if x+y<=lim: C.add(x+y)
            if x>y: C.add(x-y)
            if y>1 and x*y<=lim: C.add(x*y)
            if y>1 and x>y and x%y==0: C.add(x//y)
    C-=set(U0); C|=set(t for t in p.targets if t not in U0)
    return U0,sorted(C)
def triples(p,V):
    lim=p.limit; Vs=set(V); S=set(p.sv); out=[]
    V=sorted(V)
    for i,y in enumerate(V):
        for x in V[i:]:
            # x>=y
            r=x+y
            if r in Vs and r not in S: out.append((r,'+',x,y))
            if x>y:
                r=x-y
                if r in Vs and r not in S: out.append((r,'-',x,y))
            if y>1:
                r=x*y
                if r<=lim and r in Vs and r not in S: out.append((r,'*',x,y))
                if x>y and x%y==0:
                    r=x//y
                    if r in Vs and r not in S: out.append((r,'/',x,y))
    return out
def solve(p,prog,tl=300,workers=1,log=False):
    steps=dce(p,steps_of(p,prog)); F=[s[0] for s in steps]; L=len(steps); S=set(p.sv); T=set(p.targets)-S
    U0,C=universe(p,F); V=U0+C; tr=triples(p,V)
    # prune candidates that are never an operand
    while True:
        used=set(); 
        for r,op,x,y in tr: used.add(x); used.add(y)
        dead=set(c for c in C if c not in used and c not in T)
        if not dead: break
        C=[c for c in C if c not in dead]; tr=[t for t in tr if t[0] not in dead]
    V=U0+C
    m=cp_model.CpModel(); use={v:m.NewBoolVar('u%d'%v) for v in V if v not in S}
    lev={v:m.NewIntVar(1,L,'l%d'%v) for v in use}
    by={v:[] for v in use}
    for k,(r,op,x,y) in enumerate(tr):
        b=m.NewBoolVar('t%d'%k); by[r].append(b)
        for z in {x,y}:
            if z in use:
                m.AddImplication(b,use[z]); m.Add(lev[r]>=lev[z]+1).OnlyEnforceIf(b)
    for v in use:
        m.AddBoolOr(by[v]+[use[v].Not()])
    for t in T: m.Add(use[t]==1)
    m.Add(sum(use.values())<=L-1)
    Fs=set(F)
    for v in use: m.AddHint(use[v],1 if v in Fs else 0)
    m.Minimize(sum(use.values()))
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=tl; s.parameters.num_workers=workers; s.parameters.log_search_progress=log
    t0=time.time(); st=s.Solve(m); info={'L':L,'cand':len(C),'triples':len(tr),'status':s.StatusName(st),'wall':round(time.time()-t0,1),'bound':s.BestObjectiveBound()}
    if st in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        chosen=[v for v in use if s.Value(use[v])]; chosen.sort(key=lambda v:s.Value(lev[v]))
        have=set(S); ns=[]
        # rebuild derivations greedily in level order from picked triples
        pick={}
        for k,(r,op,x,y) in enumerate(tr):
            pass
        cs=set(chosen); pend=list(chosen); prog2=[]
        trby={}
        for r,op,x,y in tr:
            if r in cs: trby.setdefault(r,[]).append((op,x,y))
        ch=True
        while pend and ch:
            ch=False
            for v in list(pend):
                for op,x,y in trby.get(v,()):
                    if x in have and y in have: ns.append((v,op,x,y)); have.add(v); pend.remove(v); ch=True; break
        if not pend:
            ns=dce(p,ns); pr=alloc(p,ns)
            if pr is not None and check(p,pr) is None: info['new_len']=len(pr); return pr,info
        info['rebuild_failed']=1
    return None,info
if __name__=='__main__':
    src=sys.argv[1]; ids=sys.argv[2].split(','); tl=float(sys.argv[3]); tag=sys.argv[4]
    P={p.id:p for p in load_puzzles()}; cur=load_store()
    store=cur if src=='cur' else json.load(open(src)); out=open(HERE+'/out/%s.jsonl'%tag,'a')
    for k in ids:
        p=P[k]; prog=store[k]['prog']; L0=len(prog); infos=[]
        while True:
            new,info=solve(p,prog,tl); infos.append(info)
            if new is None or len(new)>=len(prog): break
            prog=new
        rec={'id':k,'start':L0,'end':len(prog),'cur_store':cur[k]['len'],'rounds':infos}
        if len(prog)<L0: rec['prog']=prog
        out.write(json.dumps(rec)+'\n'); out.flush(); print({a:b for a,b in rec.items() if a!='prog'},flush=True)
