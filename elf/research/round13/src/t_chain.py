# re-core chain: frontier program -> repeat { exact scan for net+1 coherent exchanges; try them (shared-removing first) with the
# removed values + tabu list banned, cold walk T CPU-s; accept the first return to <= L0 } -> how fast does the shared layer change?
# usage: t_chain.py CPU_BUDGET T TABU SEED pid...
import sys, json, random, os, subprocess, re, time
os.environ['HUBBIN']=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bin','hub2')
from hlib import *
from alib import users
sys.path.insert(0,'/home/user/classy/elf/research/round12/regwall'); sys.path.insert(0,'/home/user/classy/elf/src')
import land, validate
TWB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bin','tw_ban')
budget,T,ntabu,seed=float(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); rng=random.Random(seed)
st=json.load(open('/home/user/classy/elf/store/best.json'))
def pblock(p,pid,prog):
    s=['P',pid,str(len(p.sv))]+[str(x) for x in p.sv]+[str(len(p.targets))]+[str(x) for x in p.targets]+[str(p.limit),str(p.nreg),str(len(prog))]
    return '\n'.join([' '.join(s)]+['%s %d %d %d'%tuple(x) for x in prog])+'\n'
def walk(p,pid,prog,sd,ban):
    gf='../data/ban_%s.txt'%pid; open(gf,'w').write(' '.join(map(str,ban))+'\n')
    r=subprocess.run(['nice','-n','15',TWB,'--cpu','--time',T,'--seed',str(sd),'--rb','0.85','--deep','0.4','--pu0','0.0005','--pu1','0.0002','--gfile',gf,'--pkick','0'],input=pblock(p,pid,prog),capture_output=True,text=True)
    L=r.stdout.splitlines(); best=None; i=0
    while i<len(L):
        f=L[i].split()
        if f and f[0] in('R','V'):
            pr=[]; j=i+1
            while j<len(L) and L[j] and L[j][0] in '+-*/': a=L[j].split(); pr.append([a[0],int(a[1]),int(a[2]),int(a[3])]); j+=1
            if best is None or len(pr)<=len(best): best=pr
            i=j
        else: i+=1
    return best if best is not None else prog
for pid in sys.argv[5:]:
    p=P[pid]; prog=st[pid]['prog']; steps=prune(p,order(p,prog)); L0=len(steps); S0=set(s[0] for s in steps)
    D0={v:(op,a,b) for v,op,a,b in steps}; U=users(D0); shared0={v for v in S0 if len(U[v])>=2 and v not in p.targets}
    cpu=0; tabu=[]; acc=0; tried=0; sd=0; log=[]
    while cpu<budget:
        res,s=scan(p,steps,['--maxd','2','--lat','2','--time','20','--latcap','4000'],tag=pid); cpu+=s.get('cpu',0)
        D={v:(op,a,b) for v,op,a,b in steps}; Uc=users(D); S=set(D); shared={v for v in S if len(Uc[v])>=2 and v not in p.targets}
        cands=[]
        for w in res:
            if not (w.startswith('LAT') and ' gain -1 ' in w): continue
            ns=apply(p,steps,w)
            if ns is None or len(ns)!=len(steps)+1: continue
            Sn=set(x[0] for x in ns)
            if Sn&set(tabu): continue
            lost=S-Sn; shl=len(lost&shared&shared0)
            if shl>=1: cands.append((ns,lost))
        rng.shuffle(cands); moved=False
        for ns,lost in cands[:12]:
            ns2=reorder(p,steps,ns); pr=land.alloc(p.sv,ns2,p.nreg) if ns2 else None
            if pr is None or validate.run(p.sv,p.targets,p.limit,pr,p.nreg) is not None: continue
            sd+=1; tried+=1; e=walk(p,pid,pr,sd,sorted(set(tabu)|lost)); cpu+=float(T)
            if len(e)<=L0 and validate.run(p.sv,p.targets,p.limit,e,p.nreg) is None:
                es=prune(p,order(p,e)); Se=set(x[0] for x in es)
                if Se&(set(tabu)|lost): continue
                if len(es)<L0: json.dump({pid:e},open('../found/%s_%d.json'%(pid,len(e)),'w')); log.append('WIN%d'%len(es))
                steps=es; prog=e; tabu=(tabu+sorted(lost))[-ntabu:]; acc+=1; moved=True
                log.append('t%.0f:acc%d sh0lost %d J %.2f'%(cpu,acc,len(shared0-Se),len(Se&S0)/len(Se|S0))); break
        if not moved:
            log.append('t%.0f:nomove(%d cands)'%(cpu,len(cands)))
            if not cands: break
    Se=set(x[0] for x in steps)
    json.dump({pid:prog},open('../out/chain_%s_s%d.json'%(pid,seed),'w'))
    print(pid,'L0',L0,'len',len(steps),'shared0',len(shared0),'kicks tried',tried,'accepted',acc,'shared0 lost',len(shared0-Se),'J %.2f'%(len(Se&S0)/len(Se|S0)),'cpu %.0f'%cpu,'|',' '.join(log),flush=True)
