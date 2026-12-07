# E2 inputs: 25 Nov public programs (first history version) of 60-bit independent puzzles, registers 48 and 64
import sys, pickle
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from mkin import write
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H=pickle.load(open(S+'hist.pkl','rb')); first=H[0][2]; st=store('work')
ids=[pid for pid in sorted(P) if FAM[pid]=='independent' and max(P[pid].targets).bit_length()>=58 and len(P[pid].targets)>=28]
ids=[i for i in ids if check(P[i],first[i]) is None]
ids.sort(key=lambda i: -(len(first[i])-st[i]['len']))
sel=ids[4:10]   # large but not extreme public drops
print([(i,len(first[i]),st[i]['len']) for i in sel], 'slack', sum(len(first[i])-st[i]['len'] for i in sel))
for pid in sel:
    for r in (48,64): write(pid,r,'e2/in_%s_r%d.txt'%(pid[7:],r),first[pid])
