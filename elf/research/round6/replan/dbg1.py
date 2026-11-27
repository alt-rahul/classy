import sys
from rp import *
pid=sys.argv[1]; f=float(sys.argv[2])
prog,L=frontier(pid); p=P[pid]; nodes,order=dag(p,prog); R=reach(p,nodes); T=set(p.targets)
order=[v for v in order if R[v]]; n=int(round(f*len(order))); pre=set(order[:n]); BIG=min(p.targets)>>3
pos={v:i for i,v in enumerate(order)}
for v in order[n:]:
    op,a,b=nodes[v]
    def d(x): return ('s' if x in p.sv else ('P%d'%pos[x] if x in pre else 'N%d'%pos[x]))+('!' if x>=BIG and x not in p.sv else '')
    print('%3d %s %2d bits = %s %s %s reach %d'%(pos[v],'T' if v in T else ' ',v.bit_length(),d(a),op,d(b),len(R[v])))
