# control for overlap.py: how much of a program survives when OUR triwalk (live annealing / spare) improves it?
from lib import *
import subprocess,csv,glob,numpy as np
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
base=json.loads(subprocess.check_output(['git','-C',R,'show','5ee5d0b:./store/best.json']))
P={p.id:p for p in load('scored')}
def vals(p,prog):
    regs=list(p.sv)+[None]*(48-len(p.sv));s=set()
    for op,i,j,d in prog:
        v=OPF[op](regs[i],regs[j]);regs[d]=v;s.add(v)
    return s-set(p.t)-set(p.sv)
rows=collections.defaultdict(list)
for f in glob.glob(R+'/store/kaggle_out/*/improved.csv'):
    for r in csv.DictReader(open(f)):
        p=P[r['id']];prog=json.loads(r['program']);b=base[p.id]
        if len(prog)>=b['len']: continue
        va,vb=vals(p,b['prog']),vals(p,prog)
        rows[r.get('engine','?')].append((len(va&vb)/len(va),b['len']-len(prog),p.fam))
for e,L in rows.items():
    k=np.array([x[0] for x in L])
    print('%-18s improved %3d  old values kept: median %.2f  min %.2f  max %.2f  rebased(<30%%) %d'%(e,len(L),np.median(k),k.min(),k.max(),(k<.3).sum()), collections.Counter(x[2] for x in L).most_common(4))
