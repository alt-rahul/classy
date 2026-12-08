# coherent add-side kick test: frontier program -> exact hub exchange at net +1 (complete valid program of length L+1 with a
# new derivation group) -> cold stock walk T CPU-s -> does it return to L with the group kept / shared values replaced?
# baseline: same cold walk from the unkicked program.   usage: t_kick.py NKICK T SEED pid...
import sys, json, random, os, subprocess, collections, re
os.environ['HUBBIN']=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bin','hub2')
from hlib import *
from alib import users
sys.path.insert(0,'/home/user/classy/elf/research/round12/regwall'); sys.path.insert(0,'/home/user/classy/elf/src')
import land, validate
TW='/home/user/classy/elf/research/round12/lineage/tw_inst'
TWB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bin','tw_ban')
BAN=int(os.environ.get('BAN','0'))
nk,T,seed=int(sys.argv[1]),sys.argv[2],int(sys.argv[3]); rng=random.Random(seed)
st=json.load(open('/home/user/classy/elf/store/best.json'))
def pblock(p,pid,prog):
    s=['P',pid,str(len(p.sv))]+[str(x) for x in p.sv]+[str(len(p.targets))]+[str(x) for x in p.targets]+[str(p.limit),str(p.nreg),str(len(prog))]
    return '\n'.join([' '.join(s)]+['%s %d %d %d'%tuple(x) for x in prog])+'\n'
def walk(p,pid,prog,sd,ban=None):
    ex=[]
    if ban:
        gf='../data/ban_%s.txt'%pid; open(gf,'w').write(' '.join(map(str,ban))+'\n'); ex=['--gfile',gf,'--pkick','0']
    r=subprocess.run(['nice','-n','15',TWB if ban else TW,'--cpu','--time',T,'--seed',str(sd),'--rb','0.85','--deep','0.4','--pu0','0.0005','--pu1','0.0002']+ex,input=pblock(p,pid,prog),capture_output=True,text=True)
    L=r.stdout.splitlines(); best=None
    i=0
    while i<len(L):
        f=L[i].split()
        if f and f[0] in('R','V'):
            n=int(f[3]) if f[0]=='V' else int(f[-1]); pr=[]
            j=i+1
            while j<len(L) and L[j] and L[j][0] in '+-*/': a=L[j].split(); pr.append([a[0],int(a[1]),int(a[2]),int(a[3])]); j+=1
            if best is None or len(pr)<=len(best): best=pr
            i=j
        else: i+=1
    return best if best is not None else prog
AG=collections.Counter(); cpu=0
for pid in sys.argv[4:]:
    p=P[pid]; prog0=st[pid]['prog']; steps=prune(p,order(p,prog0)); L0=len(steps); S0=set(s[0] for s in steps)
    D0={v:(op,a,b) for v,op,a,b in steps}; U=users(D0); shared={v for v in S0 if len(U[v])>=2 and v not in p.targets}
    res,s=scan(p,steps,['--maxd','2','--lat','2','--time','30','--latcap','4000'],tag=pid); cpu+=s.get('cpu',0)
    kicks=[w for w in res if w.startswith('LAT') and ' gain -1 ' in w]; n0=sum(1 for w in res if ' gain 0 ' in w)
    rng.shuffle(kicks); out=[]; done=0
    def shl(w):
        ns=apply(p,steps,w)
        return -1 if ns is None else len(shared-set(x[0] for x in ns))
    kicks=sorted(kicks,key=lambda w:-shl(w)); AG['kicks_avail']+=len(kicks); AG['kicks_sh>=1']+=sum(1 for w in kicks if shl(w)>=1); AG['kicks_sh>=2']+=sum(1 for w in kicks if shl(w)>=2)
    # baseline
    for b in range(3):
        e=walk(p,pid,prog0,100+b); Se=set(x[0] for x in order(p,e)); AG['base_runs']+=1; AG['base_ret']+=len(e)<=L0; AG['base_sharedlost']+=len(shared-Se) if len(e)<=L0 else 0; AG['base_win']+=len(e)<L0
    for w in kicks:
        if done>=nk: break
        ns=apply(p,steps,w)
        if ns is None or len(ns)!=L0+1: continue
        ns2=reorder(p,steps,ns); pr=land.alloc(p.sv,ns2,p.nreg) if ns2 else None
        if pr is None or validate.run(p.sv,p.targets,p.limit,pr,p.nreg) is not None: AG['noalloc']+=1; continue
        newv=set(x[0] for x in ns)-S0; lostsh=len(shared-set(x[0] for x in ns)); X=int(re.search(r' X (\d+)',w).group(1))
        e=walk(p,pid,pr,done+1,ban=sorted(S0-set(x[0] for x in ns)) if BAN else None); Se=set(x[0] for x in order(p,e)); done+=1
        ret=len(e)<=L0; kept=len(newv&Se)
        AG['kicks']+=1; AG['ret']+=ret; AG['ret_keptall']+=ret and kept==len(newv); AG['ret_keptany']+=ret and kept>0; AG['win']+=len(e)<L0
        AG['kick_sharedlost']+=lostsh; AG['ret_sharedlost']+=len(shared-Se) if ret else 0; AG['ret_banned_absent']+=ret and not ((S0-set(x[0] for x in ns))&Se)
        out.append('%d:%s%d/%d,sh%d'%(X,'R' if ret else 'x',kept,len(newv),len(shared-Se)))
        if len(e)<L0 and validate.run(p.sv,p.targets,p.limit,e,p.nreg) is None: json.dump({pid:e},open('../found/%s_%d.json'%(pid,len(e)),'w'))
    print(pid,'L',L0,'shared',len(shared),'net0',n0,'net+1 kicks',len(kicks),' '.join(out),flush=True)
print(dict(AG),'scan cpu %.0f'%cpu)
