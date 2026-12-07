from lib import *
import random
random.seed(2)
store=json.load(open(R+'/store/best.json'))
OPF={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
def anc(p):
    regs=list(p.sv)+[None]*(48-len(p.sv));d={}
    for op,i,j,dd in store[p.id]['prog']:
        a,b=regs[i],regs[j];v=OPF[op](a,b);regs[dd]=v
        if v not in d: d[v]=(a,b)
    A={}
    def cl(t):
        seen=set();st=[t]
        while st:
            v=st.pop()
            if v in seen or v not in d: continue
            seen.add(v);st+=d[v]
        return seen
    return {t:cl(t) for t in p.t},d
def rel(a,b,maxm=5000):
    # best CF relation: returns (surprise_bits,p,q,r) with q*a - p*b = r
    best=(-99,0,0,0);x,y=a,b;p0,q0,p1,q1=0,1,1,0
    while y:
        z=x//y;x,y=y,x-z*y;p0,q0,p1,q1=p1,q1,z*p1+p0,z*q1+q0
        if q1>maxm or p1>maxm:break
        r=a*q1-b*p1
        s=math.log2(b)-math.log2(p1 or 1)-math.log2(q1)-math.log2(abs(r)+1)
        if s>best[0]: best=(s,p1,q1,r)
    return best
