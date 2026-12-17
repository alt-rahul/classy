import sys, json
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from winx import *
P={p.id:p for p in load_puzzles()}; st=load_store()
ok=bad=to=0
for k in ('scored_0701','scored_0914','scored_0773'):
    p=P[k]; steps=dce(p,steps_of(p,st[k]['prog']))
    W=[w for w in windows(p,steps) if 1<=len(w[1])<=4]
    for R,excl,pool,desc in W[:25]:
        cur=len(R)+len(excl)
        res,sol=solve(p,pool,list(R),cur,4)
        if res=='opt' and len(sol)==cur: ok+=1
        elif res=='timeout': to+=1
        else: bad+=1; print('BAD',k,R,len(excl),res,sol if res!='opt' else len(sol))
print('windows re-solved at their current size: found', ok, 'timeout', to, 'other', bad)
