"""Bench driver for moranzavdi's vsa engine (Apache 2.0 notebook code, compiled from dl/moran_src).
usage: run.py <store.json> <out.jsonl> <jobs> <runs_per_puzzle> <secs_scale> <pid>...
One run = their notebook recipe: secs = 600*(n/100)^2*scale CPU-s, hi in (0.6,1,1.5,2.2), lo 0.1, rb in (.4,.65), age 10."""
import json,os,subprocess,sys,random,time
from concurrent.futures import ThreadPoolExecutor
R='/home/user/classy/elf'; B=R+'/research/round17/forensics/bench/'
sys.path.insert(0,R+'/src')
from common import load_puzzles, check
P={p.id:p for p in load_puzzles()}
store=json.load(open(sys.argv[1])); out=sys.argv[2]; jobs=int(sys.argv[3]); nruns=int(sys.argv[4]); scale=float(sys.argv[5]); pids=sys.argv[6:]
OP={'+':lambda x,y:x+y,'-':lambda x,y:x-y,'*':lambda x,y:x*y,'/':lambda x,y:x//y}
def values(p,prog):
    regs=list(p.sv)+[None]*(p.nreg-len(p.sv)); vs=[]
    for op,i,j,d in prog:
        v=OP[op](regs[i],regs[j]); regs[d]=v; vs.append(v)
    return [v for v in dict.fromkeys(vs) if v not in set(p.sv)]
def text(p,vals):
    t=sorted(set(p.targets)); return ' '.join(map(str,[p.id,p.limit,len(p.sv),*p.sv,len(t),*t,len(vals),*vals]))+'\n'
def one(job):
    pid,r=job; p=P[pid]; prog=store[pid]['prog']; n0=len(prog); rng=random.Random(hash((pid,r))%10**9+7)
    hi=(0.6,1.0,1.5,2.2)[r%4]; rb=(.4,.65)[(r//4)%2] if nruns>4 else rng.choice((.4,.65)); secs=round(600*(n0/100)**2*scale,1); seed=rng.randrange(1,10**9)
    w=3 if n0+len(p.sv)+45<=192 else 4
    t0=time.time()
    res=subprocess.run(['nice','-n','10',B+'bin/vsa%d'%w,str(secs),str(seed),str(hi),'0.1',str(rb),str(n0),'10'],input=text(p,values(p,prog)),capture_output=True,text=True)
    lines=res.stdout.splitlines(); best=None; sets=[]
    for l in lines:
        if l.startswith('V '):
            f=l.split(); sets.append((int(f[2]),list(map(int,f[3:]))))
    sets.sort(key=lambda s:s[0]); minset=sets[0][0] if sets else None; got=None
    for n,vals in sets[:6]:
        if n>=n0: break
        o=subprocess.run(['nice','-n','10',B+'bin/sched','20',str(rng.randrange(1,10**6))],input=text(p,vals),capture_output=True,text=True).stdout
        if not o.startswith('P'): continue
        x=o.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
        if check(p,pr) is None and len(pr)<n0: got=pr; break
    rec=dict(pid=pid,run=r,n0=n0,hi=hi,rb=rb,secs=secs,wall=round(time.time()-t0),rc=res.returncode,minset=minset,valid=len(got) if got else None,last=lines[-1][:200] if lines else res.stderr[-200:],prog=got)
    open(out,'a').write(json.dumps(rec)+'\n'); return rec
with ThreadPoolExecutor(jobs) as ex:
    for rec in ex.map(one,[(pid,r) for r in range(nruns) for pid in pids]): print(rec['pid'],rec['run'],rec['n0'],'->',rec['minset'],rec['valid'],rec['secs'],flush=True)
