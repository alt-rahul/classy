# variant (b): remove the joint exclusive cone of a target group G, re-plan G with cons7 over all remaining values (no liveness),
# then schedule into 48 registers.
import sys, random, json, time
from rp import *
sys.path.insert(0, os.path.join(ROOT, 'research/round4/beyond'))
import wlib
def gargs(extra):
    A=list(ARGS)+['0','0.5','1','1','4000','20000','0','1','-1','4']
    A[9]='10000'; A[10]='220'   # REGCAP huge (no liveness), PCAP
    for kv in extra.split(','):
        if kv: i,v=kv.split('='); A[int(i)-1]=v
    return A
def run_group(pid, G, extra='', seed=1, sched_tl=20, minreach=None, prog=None):
    p=P[pid]
    if prog is None: prog,L=frontier(pid)
    nodes,order=dag(p,prog); R=reach(p,nodes); G=set(G)
    order=[v for v in order if R[v]]
    if minreach: K=[v for v in order if len(R[v])>=minreach and v not in set(p.targets)]
    else: K=[v for v in order if not R[v]<=G]
    jc=len(order)-len(K)
    init=[(nodes[v][0],nodes[v][1],nodes[v][2],v) for v in K]
    A=gargs(extra); A[3]=str(seed)
    inp='%d %d %s\n%d %s\n%d\n'%(p.limit,len(p.sv),' '.join(map(str,p.sv)),len(p.targets),' '.join(map(str,p.targets)),len(init))
    inp+=''.join('%s %d %d %d\n'%s for s in init)
    t0=time.time()
    r=subprocess.run(['nice','-n','19',os.path.join(HERE,'cons7')]+A,input=inp,capture_output=True,text=True,timeout=1200)
    steps=[(f[1],int(f[2]),int(f[3]),int(f[4])) for f in (ln.split() for ln in r.stdout.split('\n')) if f and f[0]=='S']
    new=steps[len(init):]
    res={'pid':pid,'G':len(G),'jc':jc,'new':len(new) if steps else None,'t':round(time.time()-t0)}
    if not steps: return res,None
    if len(new)>jc+int(os.environ.get('SLACK','0')): return res,None
    # schedule
    nn={v:nodes[v] for v in K}
    for op,a,b,v in new:
        if v not in nn and v not in p.sv: nn[v]=(op,a,b)
    base=[v for v in K]
    cands=[base+[s[3] for s in new]]
    pr=wlib.try_emit2(p,nn,cands,base,tries=60,seed=seed)
    if pr is None:
        od=wlib.c_sched(p,nn,cands[0],p.nreg,sched_tl,seed,4)
        if od: pr=wlib.try_emit(p,nn,[od])
    res['sched']=len(pr) if pr else None
    return res,pr
if __name__=='__main__':
    pid=sys.argv[1]; sizes=[int(x) for x in sys.argv[2].split(',')]; n=int(sys.argv[3]); extra=sys.argv[4] if len(sys.argv)>4 else ''
    p=P[pid]; rnd=random.Random(int(os.environ.get('SEED','1')))
    T=[t for t in p.targets if t not in p.sv]
    mode=os.environ.get('GMODE','rand')
    prog0,_=frontier(pid); nodes0,order0=dag(p,prog0); R0=reach(p,nodes0)
    hubs=[v for v in order0 if 2<=len(R0[v])<=max(sizes)]
    for k in range(n):
        for s in sizes:
            if mode=='hub':
                hs=[v for v in hubs if len(R0[v])==s] or hubs
                G=sorted(R0[rnd.choice(hs)])
            else: G=rnd.sample(T,s)
            res,pr=run_group(pid,G,extra,seed=k+1)
            print(json.dumps(res),flush=True)
            if pr:
                lineage(pid,pr,'rg')
                pol=float(os.environ.get('POL','0'))
                if pol>0:
                    pp=polish(p,pr,secs=pol,seed=k+11); print('  polish',len(pr),'->',len(pp),flush=True)
                    if len(pp)<len(pr): lineage(pid,pp,'rg+tw'); pr=pp
                if maybe_store(pid,pr): print('STORED',len(pr),flush=True)
