import sys, json, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
st=store('work'); C=collections.Counter(); Pz=collections.defaultdict(set); N=collections.Counter()
def key(pid):
    p=P[pid]; T=sorted(p.targets); return (cls(pid),FAM[pid] if cls(pid)=='rand' else 'all',(T[len(T)//2].bit_length()+5)//10*10 if cls(pid)=='rand' else 0)
for pid in P: N[key(pid)]+=1
for l in open('/home/user/classy/elf/store/lineage_pool.jsonl'):
    try: r=json.loads(l)
    except: continue
    pid=r.get('k') or r.get('id'); 
    if pid not in P: continue
    L=r.get('len') or len(r.get('prog',[])); ex=L-st[pid]['len']
    if ex<=1: C[(key(pid),ex)]+=1; Pz[key(pid)].add(pid)
for k in sorted(N): print('%-34s puzzles %3d  with close lineage %3d  lineages excess<=0: %3d  +1: %3d'%(str(k),N[k],len(Pz[k]),sum(v for (kk,e),v in C.items() if kk==k and e<=0),C[(k,1)]))
