import sys
from rp import *
pid=sys.argv[1]; f=float(sys.argv[2]); extra=sys.argv[3].split(',')
prog,L=frontier(pid); p=P[pid]; nodes,order=dag(p,prog); R=reach(p,nodes); T=set(p.targets)
order=[v for v in order if R[v]]; n=int(round(f*len(order))); pre=set(order[:n])
init=init_prefix(p,prog,f)
os.environ['DBGT']='1'
pr,log,dt=cons(p,init,args=ARGS+extra,binary='cons7')
first=[l for l in log.split('\n') if l.startswith('TMIN')][0].split()
tm={int(x.split(':')[0]):int(x.split(':')[1]) for x in first[1:] if ':' in x}
print(first[-6:])
# frontier private cost (values after prefix exclusively for t) and shared-after-prefix
for t in sorted(tm, key=lambda t: order.index(t)):
    cone=[v for v in order[n:] if t in R[v]]
    excl=[v for v in cone if len(R[v])==1]
    print(t, 'cons tmin', tm[t], 'frontier cone after prefix', len(cone), 'exclusive', len(excl))
