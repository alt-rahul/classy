import sys, json, time
from rp import *
pid=sys.argv[1]; tag=sys.argv[2]; secs=float(sys.argv[3]); rounds=int(sys.argv[4])
cfgs=["--cap 2 --T 0.2 --rb 0.85 --deep 0.4","--cap 1 --T 0.2 --rb 0.6 --deep 0.1","--cap 3 --T 0.2 --rb 0.85 --deep 0.2","--cap 2 --T 0.2 --rb 0.6 --deep 0.1"]
best=None
for ln in open('../lineages.jsonl'):
    r=json.loads(ln)
    if r['k']==pid and r['tag']==tag and (best is None or len(r['p'])<len(best)): best=r['p']
p=P[pid]; print(pid,'start',len(best),'frontier',frontier(pid)[1],flush=True)
for k in range(rounds):
    t0=time.time(); nb=polish(p,best,secs=secs,seed=k+7,cfg=cfgs[k%len(cfgs)])
    print('round',k,len(best),'->',len(nb),'%.0fs'%(time.time()-t0),flush=True)
    if len(nb)<len(best): best=nb; lineage(pid,best,tag+'+twlong')
    if maybe_store(pid,best): print('STORED',len(best))
