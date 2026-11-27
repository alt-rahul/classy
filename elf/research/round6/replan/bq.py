# batch: prefix re-plan with cons7 (additive + big pool) + triwalk polish. usage: bq.py fracs seeds polish_s out ids [argmods]
import sys, json, time
from rp import *
fracs=[float(x) for x in sys.argv[1].split(',')]; seeds=[int(x) for x in sys.argv[2].split(',')]; pol=float(sys.argv[3]); out=sys.argv[4]
ids=sys.argv[5].split(',') if len(sys.argv)>5 and sys.argv[5] else BENCH_ALL
A=list(ARGS)+['0','0.5','1','1','4000','20000','0','1','-1','4']
if len(sys.argv)>6:
    for kv in sys.argv[6].split(','):
        if kv: i,v=kv.split('='); A[int(i)-1]=v
binary=os.environ.get('BIN','cons7')
for pid in ids:
    p=P[pid]; prog,L=frontier(pid)
    for f in fracs:
        for s in seeds:
            init=init_prefix(p,prog,f) if f>0 else []
            try: pr,log,dt=cons(p,init,args=A,binary=binary,seed=s,tl=3000)
            except Exception as e: pr,log,dt=None,str(e),0
            rec={'pid':pid,'front':L,'frac':f,'seed':s,'init':len(init),'len':len(pr) if pr else None,'t':round(dt)}
            if pr:
                lineage(pid,pr,'bq%.2f'%f)
                if pol>0:
                    t0=time.time(); pp=polish(p,pr,secs=pol,seed=s); rec['pol']=len(pp); rec['tp']=round(time.time()-t0)
                    if len(pp)<len(pr): lineage(pid,pp,'bq%.2f+tw'%f)
                    pr=pp
                if maybe_store(pid,pr,'r6-replan'): rec['STORED']=1
            print(json.dumps(rec),flush=True); open(out,'a').write(json.dumps(rec)+'\n')
