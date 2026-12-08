# greedy hub descent on stale programs with known slack (20 Nov store, git 531da57): scan -> apply all wins -> rescan.
# usage: t_desc.py TIME MAXIT pid...   (compare: stock walk recovers ~70 of 142 in 12 x 60 CPU-s on the 12 pure controls)
import sys, json, subprocess, re
from hlib import *
tl,maxit=sys.argv[1],int(sys.argv[2])
old=json.loads(subprocess.check_output(['git','-C','/home/user/classy/elf','show','531da57:./store/best.json']))
st=json.load(open('/home/user/classy/elf/store/best.json'))
TOT=[0,0,0.0]
for pid in sys.argv[3:]:
    p=P[pid]; steps=prune(p,order(p,old[pid]['prog'])); L0=len(steps); cpu=0; log=[]
    for it in range(maxit):
        wins,s=scan(p,steps,['--maxd','3','--time',tl],tag=pid); cpu+=s.get('cpu',0)
        wins.sort(key=lambda w:-int(re.search(r'gain (\d+)',w).group(1))); n=0
        for w in wins:
            ns=apply(p,steps,w)
            if ns is not None and len(ns)<len(steps): steps=ns; n+=1
        log.append('%d(%dw)'%(len(steps),len(wins)))
        if n==0: break
    TOT[0]+=L0-len(steps); TOT[1]+=L0-st[pid]['len']; TOT[2]+=cpu
    print(pid,cls(pid),'bits',max(p.targets).bit_length(),'start',L0,'today',st[pid]['len'],'end',len(steps),' '.join(log),'cpu %.0f'%cpu,flush=True)
print('TOTAL recovered',TOT[0],'of slack',TOT[1],'cpu %.0f'%TOT[2])
