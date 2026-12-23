import json,subprocess,sys
R='/home/user/classy/elf'; sys.path.insert(0,R+'/src')
from common import load_puzzles
P={p.id:p for p in load_puzzles()}
def load(h): return json.loads(subprocess.check_output(['git','-C',R,'show',h+':elf/store/best.json']))
a=load(sys.argv[1]); b=load(sys.argv[2])
OP={'+':lambda x,y:x+y,'-':lambda x,y:x-y,'*':lambda x,y:x*y,'/':lambda x,y:x//y}
def rec(p,prog):
    regs=list(p.sv)+[None]*(p.nreg-len(p.sv)); out={}
    for op,i,j,d in prog:
        x,y=regs[i],regs[j]; v=OP[op](x,y); regs[d]=v; out.setdefault(v,(op,x,y))
    return out
for k in sys.argv[3:]:
    p=P[k]; ra,rb=rec(p,a[k]['prog']),rec(p,b[k]['prog']); T=set(p.targets)
    print('==',k,a[k]['len'],'->',b[k]['len'],'limit bits',p.limit.bit_length())
    # values whose recipe changed but value kept
    kept=[v for v in ra if v in rb and ra[v]!=rb[v]]
    print(' removed',len(set(ra)-set(rb)),'added',len(set(rb)-set(ra)),'kept-but-rerouted',len(kept))
    for name,x,y in (('REMOVED',ra,rb),('ADDED',rb,ra)):
        for v in x:
            if v not in y: op,l,r=x[v]; print('  %s %d%s = %d %s %d  [%db %s %s]'%(name,v,'(T)' if v in T else '',l,op,r,v.bit_length(),'new' if l not in y and l not in p.sv else 'old','new' if r not in y and r not in p.sv else 'old'))
