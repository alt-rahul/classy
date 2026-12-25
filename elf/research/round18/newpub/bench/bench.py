"""Round 18 newpub bench for moranzavdi's vsa / sched (Apache 2.0 notebook code, v44 source). One process, nice 10.
usage: bench.py sched <secs>            - fit the record value sets of all 200+ records of the current store
       bench.py vsa <store.json> <pid> <hi> <rb> <seed> [scale]  - one standard run (600*(n/100)^2*scale CPU-s) from that store's program"""
import json,os,subprocess,sys,time,resource
R='/home/user/classy/elf'; B=R+'/research/round18/newpub/bench/'
sys.path.insert(0,R+'/src')
from common import load_puzzles, check
P={p.id:p for p in load_puzzles()}
OP={'+':lambda x,y:x+y,'-':lambda x,y:x-y,'*':lambda x,y:x*y,'/':lambda x,y:x//y}
def values(p,prog):
    regs=list(p.sv)+[None]*(p.nreg-len(p.sv)); vs=[]
    for op,i,j,d in prog:
        v=OP[op](regs[i],regs[j]); regs[d]=v; vs.append(v)
    return [v for v in dict.fromkeys(vs) if v not in set(p.sv)]
def text(p,vals):
    t=sorted(set(p.targets)); return ' '.join(map(str,[p.id,p.limit,len(p.sv),*p.sv,len(t),*t,len(vals),*vals]))+'\n'
def sched(p,vals,secs,seed):
    o=subprocess.run(['nice','-n','10',B+'bin/sched',str(secs),str(seed)],input=text(p,vals),capture_output=True,text=True).stdout
    if not o.startswith('P'): return None,o[:80]
    x=o.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    return (pr if check(p,pr) is None else None),o.split('|')[0]
def cpu(): return resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime
if sys.argv[1]=='sched':
    st=json.load(open(R+'/store/best.json')); secs=sys.argv[2]; out=B+'sched200.jsonl'
    for pid in sorted(k for k,v in st.items() if v['len']>=200):
        p=P[pid]; prog=st[pid]['prog']; vals=values(p,prog); c0=cpu()
        pr,head=sched(p,vals,secs,1)
        rec=dict(pid=pid,n=len(prog),nvals=len(vals),fit=bool(pr),plen=len(pr) if pr else None,cpu=round(cpu()-c0,1),head=head.strip())
        open(out,'a').write(json.dumps(rec)+'\n'); print(rec,flush=True)
else:
    st=json.load(open(sys.argv[2])); pid,hi,rb,seed=sys.argv[3],sys.argv[4],sys.argv[5],sys.argv[6]; scale=float(sys.argv[7]) if len(sys.argv)>7 else 1.0
    p=P[pid]; prog=st[pid]['prog']; n0=len(prog); secs=round(600*(n0/100)**2*scale,1)
    n=n0+len(p.sv)+45; w=3 if n<=192 else 4 if n<=256 else 5
    c0=cpu(); t0=time.time()
    res=subprocess.run(['nice','-n','10',B+'bin/vsa%d'%w,str(secs),seed,hi,'0.1',rb,str(n0),'10'],input=text(p,values(p,prog)),capture_output=True,text=True)
    c1=cpu(); lines=res.stdout.splitlines(); sets=[]
    for l in lines:
        if l.startswith('V '):
            f=l.split(); sets.append((int(f[2]),list(map(int,f[3:]))))
    sets.sort(key=lambda s:s[0]); got=None; tried=[]
    seen=set()
    for nn,vals in sets:
        if nn>=n0 or len(tried)>=12: break
        key=tuple(sorted(vals))
        if key in seen: continue
        seen.add(key)
        pr,head=sched(p,vals,20,len(tried)+1); tried.append((nn,bool(pr),head.strip()))
        if pr and len(pr)<n0: got=pr; break
    rec=dict(pid=pid,n0=n0,w=w,hi=hi,rb=rb,seed=seed,secs=secs,vsa_cpu=round(c1-c0),wall=round(time.time()-t0),rc=res.returncode,nsets=len(sets),set_sizes=sorted(set(s[0] for s in sets))[:8],tried=tried,valid=len(got) if got else None,last=lines[-1][:300] if lines else res.stderr[-300:],prog=got)
    open(B+'vsa_runs.jsonl','a').write(json.dumps(rec)+'\n'); print({k:v for k,v in rec.items() if k!='prog'},flush=True)
