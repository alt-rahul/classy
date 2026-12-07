# positive control + past-frontier scan: run the hub scan on the BEFORE program of public steps.
import sys, time, pickle
from hlib import *
ev=events(); idxs=[int(x) for x in sys.argv[3:]]; maxd=sys.argv[1]; tl=sys.argv[2]
for i in idxs:
    e=ev[i]; p=P[e['pid']]; steps=prune(p,order(p,e['prog0']))
    wins,st=scan(p,steps,['--maxd',maxd,'--time',tl,'--cap4','300'],tag='s%d'%i)
    best=0
    for w in wins:
        ns=apply(p,steps,w)
        if ns is not None: best=max(best,len(steps)-len(ns))
    print(i,e['pid'],'bits',max(p.targets).bit_length(),'L',len(steps),'wins',len(wins),'bestvalid',best,'public gain',e['lo']-e['ln'],{k:int(v) for k,v in st.items() if k in('E','gateP','optS','optP','verif','winS','winP','d3','d4','skip4','cpu','timeout')},flush=True)
    for w in wins[:3]: print('   ',w[:400])
