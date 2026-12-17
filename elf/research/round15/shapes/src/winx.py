# Exact window rebuild: remove a set R of targets plus their exclusive helper cone from a program, then find by
# exhaustive search (exact.cpp) the minimum number of instructions that rebuilds R from the remaining values.
import sys, json, subprocess, itertools, time, os
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
HERE='/home/user/classy/elf/research/round15/shapes'
def steps_of(p,prog):
    seen=set(p.sv); out=[]
    for v,op,x,y in trace(p,prog):
        if v in seen: continue
        seen.add(v); out.append((v,op,x,y))
    return out
def dce(p,steps):
    need=set(p.targets); keep=[]
    for v,op,x,y in reversed(steps):
        if v in need: keep.append((v,op,x,y)); need.add(x); need.add(y)
    return keep[::-1]
def alloc(p,steps):
    last={}
    for i,(v,op,x,y) in enumerate(steps): last[x]=last[y]=i
    reg={v:i for i,v in enumerate(p.sv)}; free=list(range(p.nreg-1,len(p.sv)-1,-1))
    for v in list(reg):
        if v not in last: free.append(reg.pop(v))
    prog=[]
    for i,(v,op,x,y) in enumerate(steps):
        rx,ry=reg[x],reg[y]
        for z in {x,y}:
            if last[z]==i: free.append(reg.pop(z))
        if not free: return None
        d=free.pop(); prog.append([op,rx,ry,d])
        if last.get(v,-1)>i: reg[v]=d
        else: free.append(d)
    return prog
def windows(p,steps,maxr=4,pairs=True):
    T=set(p.targets); S=set(p.sv)
    der={v:(op,x,y) for v,op,x,y in steps}
    users={}
    for v,op,x,y in steps:
        users.setdefault(x,set()).add(v); users.setdefault(y,set()).add(v)
    order=[v for v,_,_,_ in steps]
    # target descendants of each helper
    tdesc={}
    for v in reversed(order):
        s=set()
        for u in users.get(v,()):
            if u in T: s.add(u)
            else: s|=tdesc.get(u,set())   # stop at targets
        tdesc[v]=s
    Rs=set()
    tl=[t for t in order if t in T]
    for t in tl: Rs.add((t,))
    for v in order:
        if v not in T and 1<=len(tdesc[v])<=maxr: Rs.add(tuple(sorted(tdesc[v])))
    if pairs:
        for a,b in itertools.combinations(tl,2): Rs.add(tuple(sorted((a,b))))
    anc={}
    for v in order:
        op,x,y=der[v]; a=set()
        for z in (x,y):
            if z in der: a.add(z); a|=anc[z]
        anc[v]=a
    out=[]; seenR=set()
    for R in Rs:
        Rset=set(R)
        while True:
            # exclusive helpers: non-target values all of whose users are in the window
            excl=set(); ch=True
            while ch:
                ch=False
                for v in reversed(order):
                    if v in T or v in excl or v in Rset: continue
                    us=users.get(v,set())
                    if us and all(u in Rset or u in excl for u in us): excl.add(v); ch=True
            # values that depend on R
            desc=set()
            for v in order:
                if v in Rset: continue
                op,x,y=der[v]
                if x in Rset or y in Rset or x in desc or y in desc: desc.add(v)
            # a value between two members of R that is also needed outside must be rebuilt too: make it an output
            needR=set().union(*[anc[t] for t in Rset])
            inner=set(v for v in desc if v in needR and v not in excl)
            if not inner: break
            Rset|=inner
        key=tuple(sorted(Rset))
        if key in seenR or len(Rset)>maxr+2: continue
        seenR.add(key)
        pool=[v for v in p.sv]+[v for v in order if v not in Rset and v not in excl and v not in desc]
        out.append((key,excl,pool,desc))
    return out
def solve(p,pool,R,Lmax,tl,exe=HERE+'/exact2'):
    inp='%d %d %s %d %s %d %d %g'%(p.limit,len(pool),' '.join(map(str,pool)),len(R),' '.join(map(str,R)),len(R),Lmax,tl)
    r=subprocess.run(['nice','-n','10',exe],input=inp,capture_output=True,text=True)
    ln=r.stdout.strip().split('\n')
    if ln[0].startswith('OPT'):
        return 'opt',[(int(a),b,int(c),int(d)) for a,b,c,d in (l.split() for l in ln[1:])]
    return ('timeout' if ln[0].startswith('TIMEOUT') else 'none'),ln[0]
def splice(p,steps,R,excl,desc,new):
    Rset=set(R)
    a=[s for s in steps if s[0] not in Rset and s[0] not in excl and s[0] not in desc]
    b=[s for s in steps if s[0] in desc]
    return dce(p,a+list(new)+b)
def scan(p,prog,tl=10,budget=300,maxexcl=6,maxr=4,pairs=True,log=None,minexcl=1):
    steps=dce(p,steps_of(p,prog)); cur=len(steps)
    W=windows(p,steps,maxr,pairs)
    W=[w for w in W if minexcl<=len(w[1])<=maxexcl]
    W.sort(key=lambda w:(len(w[1]),len(w[0])))
    t0=time.time(); stat={'opt':0,'none':0,'timeout':0,'win':0,'windows':len(W)}
    best=None
    for R,excl,pool,desc in W:
        if time.time()-t0>budget: stat['budget_hit']=1; break
        curw=len(R)+len(excl)
        res,sol=solve(p,pool,list(R),curw-1,tl)
        stat[res]+=1
        if log: log.write(json.dumps({'id':p.id,'r':len(R),'excl':len(excl),'pool':len(pool),'res':res})+'\n'); log.flush()
        if res=='opt':
            ns=splice(p,steps,R,excl,desc,sol); pr=alloc(p,ns)
            if pr is not None and len(pr)<len(prog) and check(p,pr) is None:
                stat['win']+=1
                if best is None or len(pr)<len(best): best=pr
                return best,stat   # take the first win; caller may iterate
    return best,stat
if __name__=='__main__':
    src=sys.argv[1]; ids=sys.argv[2].split(','); tl=float(sys.argv[3]); budget=float(sys.argv[4]); tag=sys.argv[5]
    P={p.id:p for p in load_puzzles()}
    store=load_store() if src=='cur' else json.load(open(src))
    cur=load_store()
    log=open(HERE+'/out/%s.windows.jsonl'%tag,'a'); res=open(HERE+'/out/%s.jsonl'%tag,'a')
    for k in ids:
        p=P[k]; prog=store[k]['prog']; L0=len(prog); t0=time.time(); tot={}
        while True:
            new,stat=scan(p,prog,tl=tl,budget=budget,log=log)
            for a,b in stat.items(): tot[a]=tot.get(a,0)+b
            if new is None: break
            prog=new
        rec={'id':k,'start':L0,'end':len(prog),'cur_store':cur[k]['len'],'stat':tot,'wall':round(time.time()-t0,1)}
        if len(prog)<L0: rec['prog']=prog
        res.write(json.dumps(rec)+'\n'); res.flush()
        print({a:b for a,b in rec.items() if a!='prog'},flush=True)
