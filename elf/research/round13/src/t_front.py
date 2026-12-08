# hub scan on current programs: store ('store') or equal-length lineages of the pool ('pool').
# usage: t_front.py SRC MAXD TIME CAP4 N SEED [class filter: rand|pure|all] [minL maxL]
import sys, json, random, time, os
from hlib import *
sys.path.insert(0,'/home/user/classy/elf/research/round12/regwall'); sys.path.insert(0,'/home/user/classy/elf/src')
import land, validate
src,maxd,tl,cap4,n,seed=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5]),int(sys.argv[6])
cf=sys.argv[7] if len(sys.argv)>7 else 'all'; minL=int(sys.argv[8]) if len(sys.argv)>8 else 0; maxL=int(sys.argv[9]) if len(sys.argv)>9 else 999
st=json.load(open('/home/user/classy/elf/store/best.json'))
items=[]
if src=='store':
    for pid,r in st.items(): items.append((pid,r['prog'],'store'))
else:
    seen=set()
    for l in open('/home/user/classy/elf/store/lineage_pool.jsonl'):
        d=json.loads(l); pid=d['k']
        if len(d['p'])!=st[pid]['len']+int(os.environ.get('EXC','0')): continue
        vs=frozenset(v for v,_,_,_ in order(P[pid],d['p'])); vs0=frozenset(v for v,_,_,_ in order(P[pid],st[pid]['prog']))
        if vs==vs0 or (pid,vs) in seen: continue
        seen.add((pid,vs)); items.append((pid,d['p'],d['lid']))
items=[it for it in items if (cf=='all' or cls(it[0])==cf) and minL<=st[it[0]]['len']<=maxL and max(P[it[0]].targets)>1000]
random.Random(seed).shuffle(items); items=items[:n]
print('items',len(items),flush=True)
tot=0; nw=0
for pid,prog,tag in items:
    p=P[pid]; steps=prune(p,order(p,prog))
    wins,s=scan(p,steps,['--maxd',maxd,'--time',tl,'--cap4',cap4],tag=pid)
    tot+=s.get('cpu',0); best=0; res=''
    for w in wins:
        ns=apply(p,steps,w)
        if ns is None: res+=' invalid-set'; continue
        g=st[pid]['len']-len(ns); best=max(best,len(steps)-len(ns))
        pr=land.alloc(p.sv,ns,p.nreg)
        ok = pr is not None and validate.run(p.sv,p.targets,p.limit,pr,p.nreg) is None
        res+=' set%+d %s'%(-(len(steps)-len(ns)),'VALID48' if ok else 'noalloc')
        json.dump({'pid':pid,'tag':tag,'steps':ns,'store_len':st[pid]['len']},open('../out/win_%s_%s_%d.json'%(src,pid,len(ns)),'w'))
        if ok and len(pr)<st[pid]['len']:
            json.dump({pid:pr},open('../found/%s_%d.json'%(pid,len(pr)),'w')); res+=' FOUND'
    if wins: nw+=1
    print(pid,cls(pid),'bits',max(p.targets).bit_length(),'L',len(steps),'store',st[pid]['len'],'wins',len(wins),res,{k:int(v) for k,v in s.items() if k in('optP','verif','winS','winP','latP','d4','skip4','cpu','timeout')},flush=True)
print('TOTAL items',len(items),'with wins',nw,'cpu %.0f'%tot)
