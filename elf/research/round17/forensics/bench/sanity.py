# pipeline sanity: tell vsa the record is n0+1, so it must print a V set of n0 values; schedule it; referee it.
import json,subprocess,sys
R='/home/user/classy/elf'; B=R+'/research/round17/forensics/bench/'
sys.path.insert(0,R+'/src')
from common import load_puzzles, check
P={p.id:p for p in load_puzzles()}
st=json.load(open(R+'/research/round17/forensics/data/store_7d40184.json'))
OP={'+':lambda x,y:x+y,'-':lambda x,y:x-y,'*':lambda x,y:x*y,'/':lambda x,y:x//y}
for pid in sys.argv[1:]:
    p=P[pid]; prog=st[pid]['prog']; regs=list(p.sv)+[None]*(p.nreg-len(p.sv)); vs=[]
    for op,i,j,d in prog:
        v=OP[op](regs[i],regs[j]); regs[d]=v; vs.append(v)
    vals=[v for v in dict.fromkeys(vs) if v not in set(p.sv)]; t=sorted(set(p.targets))
    tx=lambda vals:' '.join(map(str,[p.id,p.limit,len(p.sv),*p.sv,len(t),*t,len(vals),*vals]))+'\n'
    out=subprocess.run([B+'bin/vsa3','20','5','1.0','0.1','0.4',str(len(prog)+1),'10'],input=tx(vals),capture_output=True,text=True).stdout.splitlines()
    V=[l.split() for l in out if l.startswith('V ')]
    print(pid,'start',len(prog),'V lines',len(V),'sizes',sorted({int(f[2]) for f in V}))
    f=min(V,key=lambda f:int(f[2])); o=subprocess.run([B+'bin/sched','20','3'],input=tx(list(map(int,f[3:]))),capture_output=True,text=True).stdout
    x=o.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    print('  sched',o[:30],'program',len(pr),'referee',check(p,pr))
