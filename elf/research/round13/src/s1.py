# essential-diff steps: shape of the added group. And store format probe.
import sys, pickle, collections, json
sys.path.insert(0,'/home/user/classy/elf/research/round12/anatomy')
from alib import *
ev=events()
ess=pickle.load(open('/home/user/classy/elf/research/round12/anatomy/data/ess2.pkl','rb'))
print(len(ev), ev[0].keys(), type(ev[0]['prog']), ev[0]['prog'][:2])
st=json.load(open('/home/user/classy/elf/store/best.json'))
k=next(iter(st)); print(k, st[k].keys(), str(st[k]['prog'])[:200])
for i,(S,lb) in sorted(ess.items()):
    e=ev[i]; p=P[e['pid']]; A=der(p,e['prog0']); B=der(p,e['prog'])
    add=S-set(A); rem=set(A)-S
    if len(S)>len(B) : continue
    T=set(p.targets)
    print(i,e['pid'],'bits',max(T).bit_length(),'LA',len(A),'LS',len(S),'add',len(add),'rem',len(rem),'lb',lb,'targets removed',len(rem&T), 'N',len(A))
