# LNS with a constructor repair: destroy the joint exclusive cone of a target group, re-plan it with cons7 over the rest,
# accept ties and improvements; periodic triwalk polish. usage: lns.py pid iters sizes [start: 'frontier'|'lineage'] [polish_every]
import sys, random, json, time
from rg import *
pid=sys.argv[1]; iters=int(sys.argv[2]); sizes=[int(x) for x in sys.argv[3].split(',')]; start=sys.argv[4] if len(sys.argv)>4 else 'lineage'
pe=int(sys.argv[5]) if len(sys.argv)>5 else 10; extra=os.environ.get('EXTRA','')
p=P[pid]; rnd=random.Random(int(os.environ.get('SEED','1')))
if start=='frontier': cur,_=frontier(pid)
else:
    cur=None
    for ln in open('../lineages.jsonl'):
        r=json.loads(ln)
        if r['k']==pid and (cur is None or len(r['p'])<len(cur)): cur=r['p']
F=frontier(pid)[1]; print(pid,'start',len(cur),'frontier',F,flush=True); t00=time.time()
T=[t for t in p.targets if t not in p.sv]
for it in range(iters):
    nodes,order=dag(p,cur); R=reach(p,nodes)
    s=rnd.choice(sizes)
    if rnd.random()<0.5:
        hubs=[v for v in order if 2<=len(R[v])<=s+2]
        G=sorted(R[rnd.choice(hubs)]) if hubs else rnd.sample(T,s)
    else: G=rnd.sample(T,s)
    res,pr=run_group(pid,G,extra,seed=it+1,prog=cur)
    acc=''
    if pr and len(pr)<=len(cur):
        acc='ACC' if len(pr)==len(cur) else 'IMPROVED'
        cur=pr
    if pe and (it+1)%pe==0:
        pp=polish(p,cur,secs=30,seed=it); 
        if len(pp)<len(cur): acc+=' polish %d->%d'%(len(cur),len(pp)); cur=pp
    print('%4d %5.0fs G%d jc %s new %s -> cur %d %s'%(it,time.time()-t00,len(G),res.get('jc'),res.get('new'),len(cur),acc),flush=True)
    if acc and 'IMPROVED' in acc or 'polish' in acc: lineage(pid,cur,'lns')
    if len(cur)<F and maybe_store(pid,cur): print('STORED',len(cur),flush=True)
