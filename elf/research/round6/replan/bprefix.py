# benchmark: prefix re-plan (keep first frac of the frontier's live values), cons6 exact, optional triwalk polish
import sys, json, time
from rp import *
fracs=[float(x) for x in sys.argv[1].split(',')]; seeds=[int(x) for x in sys.argv[2].split(',')]; pol=float(sys.argv[3]); out=sys.argv[4]
ids=sys.argv[5].split(',') if len(sys.argv)>5 else BENCH_ALL
binary=os.environ.get('BIN','cons6'); args=os.environ.get('ARGS',','.join(ARGS)).split(',')
for pid in ids:
    p=P[pid]; prog,L=frontier(pid)
    for f in fracs:
        for s in seeds:
            init=init_prefix(p,prog,f) if f>0 else []
            pr,log,dt=cons(p,init,args=args,binary=binary,seed=s)
            rec={'pid':pid,'front':L,'frac':f,'seed':s,'init':len(init),'len':len(pr) if pr else None,'t':round(dt)}
            if pr:
                lineage(pid,pr,'prefix%.2f'%f)
                if pol>0:
                    t0=time.time(); pp=polish(p,pr,secs=pol,seed=s); rec['pol']=len(pp); rec['tp']=round(time.time()-t0)
                    if len(pp)<len(pr): lineage(pid,pp,'prefix%.2f+tw'%f)
                    pr=pp
                if maybe_store(pid,pr): rec['STORED']=1
            print(json.dumps(rec),flush=True); open(out,'a').write(json.dumps(rec)+'\n')
