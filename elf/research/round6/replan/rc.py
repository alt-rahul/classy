# variant (c): keep the frontier values with reach >= r, re-plan every target over them (no liveness), schedule
import sys
from rg import *
pid=sys.argv[1]; r=int(sys.argv[2]); extra=sys.argv[3] if len(sys.argv)>3 else ''
res,pr=run_group(pid,[],extra,seed=1,minreach=r,sched_tl=60)
print(json.dumps(res),flush=True)
if pr:
    lineage(pid,pr,'rc%d'%r)
    if maybe_store(pid,pr): print('STORED',len(pr))
