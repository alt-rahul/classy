import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from anat import der
st=store('work')
pid=sys.argv[1]; p=P[pid]; prog=st[pid]['prog']; D=der(p,prog); T=set(p.targets)
uses=collections.Counter()
for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1
print(pid,FAM[pid],'len',len(prog),'targets',len(T),'limit bits',p.limit.bit_length(),'sv',p.sv)
def tag(x): return ('T' if x in T else 's' if x in p.sv else '')+str(x.bit_length())
for v,(op,x,y) in D.items():
    print('%-3s %2d fan%d  = %-4s %s %-4s   %d'%('T' if v in T else '',v.bit_length(),uses[v],tag(x),op,tag(y),v))
