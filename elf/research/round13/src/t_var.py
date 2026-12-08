# hub scan on walk-generated at-best plateau variants (round 11 xcone var/b_*.txt: "pid tag n v1..vn").
# usage: t_var.py PER_PUZZLE TIME SEED NPUZ [cls]
import sys, json, random, glob, os
from hlib import *
from alib import allders
sys.path.insert(0,'/home/user/classy/elf/research/round12/regwall'); sys.path.insert(0,'/home/user/classy/elf/src')
import land, validate
per,tl,seed,npz=int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); cf=sys.argv[5] if len(sys.argv)>5 else 'rand'
rng=random.Random(seed); st=json.load(open('/home/user/classy/elf/store/best.json'))
def derive(p,vals):
    have=set(p.sv); todo=[v for v in vals if v not in have]; steps=[]
    while todo:
        nxt=[]; prog=False
        for v in todo:
            ds=[d for d in allders(v,have,p.limit) if not (d[0]=='-' and d[1]<=d[2])]
            if ds: op,a,b=rng.choice(ds); steps.append((v,op,a,b)); prog=True; have.add(v)   # available immediately (order kept)
            else: nxt.append(v)
        if not prog: return None
        todo=nxt
    return steps
files=sorted(glob.glob('/home/user/classy/elf/research/round11/xcone/var/b_*.txt')); rng.shuffle(files)
tot=0; nsc=0; nw=0; npu=0
for f in files:
    pid=os.path.basename(f)[2:-4]
    if cls(pid)!=cf: continue
    p=P[pid]; lines=[l.split() for l in open(f)]
    if max(p.targets).bit_length()>46: continue        # cheap scans only (40-bit class)
    if npu>=npz: break
    npu+=1; sel=lines[1:]; rng.shuffle(sel); sel=sel[:per]; res=[]
    for l in sel:
        vals=[int(x) for x in l[3:]]; steps=derive(p,vals)
        if steps is None: res.append('underiv'); continue
        steps=prune(p,steps); L=len(steps)
        wins,s=scan(p,steps,['--maxd','4','--cap4','12','--time',tl],tag=pid); tot+=s.get('cpu',0); nsc+=1
        r='.'
        for w in wins:
            ns=apply(p,steps,w)
            if ns is None: continue
            pr=land.alloc(p.sv,ns,p.nreg); ok=pr is not None and validate.run(p.sv,p.targets,p.limit,pr,p.nreg) is None
            r='W%d(%s,store %d)'%(len(ns),'valid48' if ok else 'noalloc',st[pid]['len']); nw+=1
            json.dump({'pid':pid,'steps':ns,'from':l[1]},open('../out/varwin_%s_%d.json'%(pid,len(ns)),'w'))
            if ok and len(pr)<st[pid]['len']: json.dump({pid:pr},open('../found/%s_%d.json'%(pid,len(pr)),'w')); r+='FOUND'
            break
        res.append('%d%s'%(L,r))
    print(pid,'store',st[pid]['len'],' '.join(res),'cpu %.0f'%tot,flush=True)
print('TOTAL scans',nsc,'wins',nw,'cpu %.0f'%tot)
