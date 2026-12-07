import sys
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
st=store('work')
def write(pid,regs,fn,prog=None):
    p=P[pid]; prog=prog or st[pid]['prog']
    s='P %s %d %s %d %s %d %d %d\n'%(p.id,len(p.sv),' '.join(map(str,p.sv)),len(p.targets),' '.join(map(str,p.targets)),p.limit,regs,len(prog))
    s+=''.join('%s %d %d %d\n'%tuple(x) for x in prog); open(fn,'w').write(s)
if __name__=='__main__':
    ids=[pid for pid in sorted(P) if FAM[pid]=='independent' and max(P[pid].targets).bit_length()>=58 and len(P[pid].targets)>=28][:4]
    print(ids,[st[i]['len'] for i in ids])
    for pid in ids:
        for r in (48,64): write(pid,r,'e1/in_%s_r%d.txt'%(pid[7:],r))
