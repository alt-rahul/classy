# Mini instances: the starts of a tiny random-like puzzle and j of its targets. Exact optimum (exact.cpp) against the
# public walk engine (triwalk) started from the frontier program cut down to those targets.
import sys, json, random, subprocess, time, copy
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
from winx import steps_of, dce, alloc, HERE
TW='/home/user/classy/elf/research/round14/frontier/bench/bin/triwalk'
def enc_elf(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
def parse_elf(text):
    lines = text.split('\n'); best = None; k = 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] == 'R' and len(ln) >= 4:
            n = int(ln[3]); prog = [[t[0], int(t[1]), int(t[2]), int(t[3])] for t in (l.split() for l in lines[k + 1:k + 1 + n])]
            if best is None or len(prog) < len(best): best = prog
            k += n
        k += 1
    return best
P={p.id:p for p in load_puzzles()}; st=load_store()
rnd=random.Random(15)
spec=sys.argv[1].split(','); tl=float(sys.argv[2]); wsec=float(sys.argv[3]); out=open(HERE+'/out/mini.jsonl','a')
for sp in spec:
    pid,j,rep=sp.split(':'); j=int(j)
    for _ in range(int(rep)):
        p0=P[pid]; p=copy.copy(p0); p.targets=sorted(rnd.sample(p0.targets,j))
        steps=dce(p,steps_of(p0,st[pid]['prog'])); prog=alloc(p,steps); assert check(p,prog) is None
        L0=len(prog); best=prog
        for seed in (1,2):
            r=subprocess.run(['nice','-n','10',TW,'--time','%g'%wsec,'--seed',str(seed),'--rb','0.85','--deep','0.4','--pu0','0.02','--pu1','0.0005'],input=enc_elf(p,best),capture_output=True,text=True)
            new=parse_elf(r.stdout)
            if new and len(new)<len(best) and check(p,new) is None: best=new
        inp='%d %d %s %d %s %d %d %g'%(p.limit,len(p.sv),' '.join(map(str,p.sv)),j,' '.join(map(str,p.targets)),j,len(best),tl)
        t0=time.time(); r=subprocess.run(['nice','-n','10',HERE+'/exact'],input=inp,capture_output=True,text=True)
        ln=r.stdout.strip().split('\n'); lb=None; opt=None; sol=None
        if ln[0].startswith('OPT'): opt=int(ln[0].split()[1]); sol=ln[1:]
        elif ln[0].startswith('TIMEOUT'): lb=int(ln[0].split('L>=')[1].split()[0])
        rec={'id':pid,'targets':p.targets,'n0':len(p.sv),'cut_frontier':L0,'walk':len(best),'exact_opt':opt,'exact_lb':lb,'exact_wall':round(time.time()-t0,1),'sol':sol,'walk_prog':best}
        out.write(json.dumps(rec)+'\n'); out.flush()
        print({k:v for k,v in rec.items() if k not in('sol','walk_prog')},flush=True)
