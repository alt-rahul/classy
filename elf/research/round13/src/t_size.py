# size-vs-class control: SMALL random-like programs with known slack (20 Nov store, git 531da57), 60 CPU-s stock walk each.
# compare: pure 20 Nov control ~70 of 142 per 12 x 60 s (340 / CPU-h); large rand (bigctl) 4.4 / CPU-h.
# usage: t_size.py N SECS SEED LMIN LMAX
import sys, json, subprocess, random, re, resource
from hlib import *
from alib import check
TW='/home/user/classy/elf/research/round12/bigctl/bin/tw'
n,secs,seed,lmin,lmax=int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
old=json.loads(subprocess.check_output(['git','-C','/home/user/classy/elf','show','531da57:./store/best.json']))
st=json.load(open('/home/user/classy/elf/store/best.json'))
c=[pid for pid in sorted(st) if cls(pid)=='rand' and lmin<=st[pid]['len']<=lmax and 5<=old[pid]['len']-st[pid]['len']<=25 and check(P[pid],old[pid]['prog']) is None]
random.Random(2026).shuffle(c); c=c[:n]; tot=0; sl=0
def pblock(p,pid,prog):
    s=['P',pid,str(len(p.sv))]+[str(x) for x in p.sv]+[str(len(p.targets))]+[str(x) for x in p.targets]+[str(p.limit),str(p.nreg),str(len(prog))]
    return '\n'.join([' '.join(s)]+['%s %d %d %d'%tuple(x) for x in prog])+'\n'
for pid in c:
    p=P[pid]; r=subprocess.run(['nice','-n','15',TW,'--cpu','--time',secs,'--seed',str(seed),'--rb','0.85','--deep','0.4','--pu0','0.02','--pu1','0.0005','--verbose'],input=pblock(p,pid,old[pid]['prog']),capture_output=True,text=True)
    m=re.search(r'(\d+) -> (\d+)\s*$',r.stderr.strip().splitlines()[-1]); a,b=int(m.group(1)),int(m.group(2))
    A=set(x[0] for x in order(p,old[pid]['prog'])); B=set(x[0] for x in order(p,st[pid]['prog']))
    tot+=a-b; sl+=a-st[pid]['len']
    print(pid,'bits',max(p.targets).bit_length(),'start',a,'today',st[pid]['len'],'end',b,'J(20Nov,today) %.2f'%(len(A&B)/len(A|B)),flush=True)
print('TOTAL recovered',tot,'of slack',sl,'in',len(c),'x',secs,'CPU-s')
