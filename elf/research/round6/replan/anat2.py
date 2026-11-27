import sys, collections, json
from rp import *
def summ(pid, prog, label):
    p=P[pid]; nodes,order=dag(p,prog); R=reach(p,nodes); T=set(p.targets)
    order=[v for v in order if R[v]]
    rc=collections.Counter(min(len(R[v]),9) for v in order if v not in T)
    priv=sum(1 for v in order if len(R[v])==1)
    print('%-10s len %d  shared %3d private %3d (%.2f/target)  reach hist %s'%(label,len(prog),len(order)-priv,priv,priv/len(T),sorted(rc.items())))
pid=sys.argv[1]; prog,L=frontier(pid); summ(pid,prog,'frontier')
for ln in open('../lineages.jsonl'):
    r=json.loads(ln)
    if r['k']==pid: summ(pid,r['p'],r['tag'][:30])
