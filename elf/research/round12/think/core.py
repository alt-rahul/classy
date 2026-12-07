# Rigid core of the cloud: how often each value of the frontier program is present in the states of a fixed-temperature walk
import sys, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
from anat import der
st=store('work')
def core(pid, f, out=None):
    p=P[pid]; T=set(p.targets); D=der(p,st[pid]['prog']); uses=collections.Counter()
    for v,(op,x,y) in D.items(): uses[x]+=1; uses[y]+=1
    cnt=collections.Counter(); n=0; tb=max(T).bit_length()
    for l in open(f):
        l=l.split()
        if l[0]!='D': continue
        n+=1
        for v in l[4:]: cnt[int(v)]+=1
    rows=[]
    for v in D:
        if v in T: continue
        cl='small' if v<4096 else 'big' if v.bit_length()>tb-8 else 'mid'
        rows.append((cnt[v]/n,cl,uses[v],v))
    tab=collections.defaultdict(lambda:[0,0,0,0])
    for fr,cl,u,v in rows:
        a=tab[cl]; a[0]+=1; a[1]+= fr>=0.98; a[2]+= 0.5<=fr<0.98; a[3]+= fr<0.5
    print(pid,'dumps',n,'non-target values',len(rows))
    for cl in ('small','mid','big'): a=tab[cl]; print('   %-5s n %3d  rigid (>=98%% of states) %3d  semi %3d  soft (<50%%) %3d'%(cl,*a))
    fan=collections.defaultdict(list)
    for fr,cl,u,v in rows: fan['rigid' if fr>=0.98 else 'soft' if fr<0.5 else 'semi'].append(u)
    print('   mean fan-out: '+'  '.join('%s %.2f (n %d)'%(k,sum(x)/len(x),len(x)) for k,x in fan.items()))
    if out: open(out,'w').write('\n'.join(str(v) for fr,cl,u,v in rows if fr>=0.98)+'\n')
core('scored_0010','e6/tr_0.002.scored_0010','e8/core_0010.txt')
core('scored_0002','e6/trn_0.002.scored_0002','e8/core_0002.txt')
core('scored_0895','e6/tr_0.002.scored_0895')
