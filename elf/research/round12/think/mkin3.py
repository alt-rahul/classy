import sys
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from mkin import write
old=store('bd31540'); st=store('work')
ids=[pid for pid in sorted(P) if FAM[pid]=='independent' and max(P[pid].targets).bit_length()>=58 and len(P[pid].targets)>=28 and check(P[pid],old[pid]['prog']) is None]
def peak(prog):
    live=set(); pk=0
    for op,i,j,d in reversed(prog): live.discard(d); live.add(i); live.add(j); pk=max(pk,len(live))
    return pk
import random; random.seed(5); sel=random.sample(ids,6)
print([(i,old[i]['len'],st[i]['len'],peak(old[i]['prog'])) for i in sel],'slack',sum(old[i]['len']-st[i]['len'] for i in sel))
for pid in sel:
    for r in (48,64): write(pid,r,'e3/in_%s_r%d.txt'%(pid[7:],r),old[pid]['prog'])
