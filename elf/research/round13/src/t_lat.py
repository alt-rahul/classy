# lateral walk: from a program, repeat: hub scan with laterals -> if WIN stop (record), else apply a random lateral -> rescan.
# usage: t_lat.py STEPS TIME SEED pid...
import sys, json, random, os
os.environ['HUBBIN']=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bin','hub2')
from hlib import *
sys.path.insert(0,'/home/user/classy/elf/research/round12/regwall'); sys.path.insert(0,'/home/user/classy/elf/src')
import land, validate
nst,tl,seed=int(sys.argv[1]),sys.argv[2],int(sys.argv[3]); rng=random.Random(seed)
st=json.load(open('/home/user/classy/elf/store/best.json'))
tot=0; scans=0; totw=0
for pid in sys.argv[4:]:
    p=P[pid]; steps=prune(p,order(p,st[pid]['prog'])); L0=len(steps); S0=set(s[0] for s in steps); log=[]
    for k in range(nst):
        res,s=scan(p,steps,['--maxd','3','--lat','1','--time',tl,'--latcap','300'],tag=pid); tot+=s.get('cpu',0); scans+=1
        wins=[w for w in res if w.startswith('WIN')]; lats=[w for w in res if w.startswith('LAT')]
        done=False
        for w in wins:
            ns=apply(p,steps,w)
            if ns is not None and len(ns)<L0:
                pr=land.alloc(p.sv,ns,p.nreg); ok=pr is not None and validate.run(p.sv,p.targets,p.limit,pr,p.nreg) is None
                json.dump({'pid':pid,'steps':ns,'store_len':L0},open('../out/latwin_%s_%d_s%d.json'%(pid,len(ns),seed),'w'))
                if ok: json.dump({pid:pr},open('../found/%s_%d.json'%(pid,len(pr)),'w'))
                log.append('WIN@%d(%s)'%(k,'valid48' if ok else 'noalloc')); totw+=1; done=True; break
        if done: break
        rng.shuffle(lats); moved=False
        for w in lats:
            ns=apply(p,steps,w)
            if ns is not None and len(ns)==L0 and set(x[0] for x in ns)!=set(x[0] for x in steps):
                steps=ns; moved=True; break
        S=set(x[0] for x in steps); log.append('%d/%.2f'%(len(lats),len(S&S0)/len(S|S0)))
        if not moved: log.append('stuck'); break
    print(pid,'L',L0,'bits',max(p.targets).bit_length(),' '.join(log),'cpu %.0f'%tot,flush=True)
print('TOTAL scans',scans,'wins',totw,'cpu %.0f'%tot)
