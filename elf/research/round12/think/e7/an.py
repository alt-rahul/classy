import sys, glob, collections
import numpy as np
for f in sorted(glob.glob('tr_c*.scored_*'), key=lambda s:(s.split('.')[-1],int(s.split('_c')[1].split('.')[0]))):
    cyc=[[]]; S0=None; L0=None; wins=0
    for l in open(f):
        l=l.split()
        if l[0]=='C': cyc.append([]); continue
        if l[0]=='W': wins+=1; continue
        if len(l)<5: continue
        S=frozenset(l[4:]); c=int(l[2])
        if S0 is None: S0=S; L0=int(l[3])
        cyc[-1].append((c-L0,len(S&S0)/len(S|S0)))
    cyc=[c for c in cyc if len(c)>=5]
    res=[]
    for c in cyc:
        peak=max(e for e,j in c); jmin=min(j for e,j in c)
        tail=c[int(len(c)*0.6):]
        far=[(e,j) for e,j in tail if j<0.65]
        bt=min(e for e,j in tail); bf=min((e for e,j in far),default=99)
        res.append((peak,jmin,bt,bf,tail[-1][0],tail[-1][1]))
    a=np.array(res); n=len(a)
    print('%-26s cycles %3d wins %d | peak excess %.1f  min J %.2f | end excess %.2f end J %.2f | cycles with a state at J<0.65 in the last 40%%: <=+2: %d  <=+1: %d  <=0: %d | any J: <=+1 %d, <=0 %d'%(f,n,wins,a[:,0].mean(),a[:,1].mean(),a[:,4].mean(),a[:,5].mean(),(a[:,3]<=2).sum(),(a[:,3]<=1).sum(),(a[:,3]<=0).sum(),(a[:,2]<=1).sum(),(a[:,2]<=0).sum()))
