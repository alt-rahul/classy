# Price of a register in instructions: greedy rematerialisation on frontier programs (fixed order).
# For k = 0..K recomputations, what peak live count can be reached? (upper bound on the price; no reordering)
import sys, collections, math, random
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import *
st=store('work')
def seq(p,prog):
    r=list(p.sv)+[0]*(p.nreg-len(p.sv)); out=[]
    for op,i,j,d in prog:
        a,b=r[i],r[j]; v=a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b
        r[d]=v; out.append((v,a,b))
    return out
def peak_of(p,S):
    # S: list of (v,a,b) computations (v may repeat = remat). live interval of each *instance*.
    # instance of value x used at step k = the latest computation of x before k (or start).
    n=len(S); lastdef={x:-1 for x in p.sv}; inst_last={}   # (x,defstep)->last use
    T=set(p.targets)
    for k,(v,a,b) in enumerate(S):
        for x in (a,b): inst_last[(x,lastdef[x])]=k
        lastdef[v]=k; inst_last.setdefault((v,k),k)
    # a value is live from def to last use; at step k the result may overwrite an operand dying at k
    delta=[0]*(n+2)
    for (x,d),l in inst_last.items():
        s=d+1 if d>=0 else 0     # occupies register after step d (start: from 0)
        # live during steps s..l (as operand at l). result of step l can reuse it -> occupancy counted at step indices s..l-1 plus needed at l as operand
        if l>=s: delta[s]+=1; delta[l+1]-=1
        elif d>=0: delta[s]+=0
    live=[];c=0
    for k in range(n+1): c+=delta[k]; live.append(c)
    # at step k: operands live (counted, interval includes k), result needs a register unless an operand dies at k: approximate peak = max over k of live[k] + (0 if some operand dies at k else 1)
    pk=0; npk=0
    for k,(v,a,b) in enumerate(S):
        dies=any(inst_last[(x,ld)]==k for x,ld in ((a,None),(b,None)) if False)
    return live
def analyse(p,prog,K=8):
    S=seq(p,prog); res=[]
    for k in range(K+1):
        n=len(S); lastdef={x:-1 for x in p.sv}; uses=collections.defaultdict(list); defs={}
        for i,(v,a,b) in enumerate(S):
            for x in (a,b): uses[(x,lastdef[x])].append(i)
            lastdef[v]=i; defs[(v,i)]=(a,b)
        occ=[0]*(n+1)
        iv={}
        for key,us in uses.items():
            s=key[1]+1; l=us[-1]; iv[key]=(s,l)
            for t in range(s,l+1): occ[t]+=1
        # register need at step t (computing S[t]): operands live incl. t; result reuses a dying operand's register if any, else +1
        need=[]
        for t,(v,a,b) in enumerate(S):
            dying=any(iv[kx][1]==t for kx in iv if False)
            need.append(occ[t])
        # refine: result register: if no operand dies at t, need occ[t]+1
        lastuse={}
        for key,(s,l) in iv.items(): lastuse.setdefault(l,[]).append(key)
        need=[occ[t]+(0 if t in lastuse else 1) for t in range(n)]
        pk=max(need); res.append((k,len(S),pk,sum(1 for x in need if x==pk)))
        if k==K: break
        # candidate remats: instance (x,d) non-start-or-start? with a gap between consecutive uses u_i<u_{i+1} covering peak steps; recompute x right before u_{i+1}
        peaks=[t for t in range(n) if need[t]==pk]
        best=None
        for key,us in uses.items():
            x,d=key
            if d<0: continue      # start values cannot be recomputed
            a,b=defs[key]
            pts=[d]+us
            for i in range(len(pts)-1):
                g0,g1=pts[i],pts[i+1]   # value idle in (g0,g1); remat at position g1 (before step g1)
                cov=[t for t in peaks if g0<t<g1]
                if not cov: continue
                # operands must be available at g1: their latest instance must be live through g1, else it extends (costly). require live.
                ok=True;ext=0
                for y in (a,b):
                    # latest def of y before g1
                    ky=None
                    for kk in iv:
                        if kk[0]==y and kk[1]<g1 and (ky is None or kk[1]>ky[1]): ky=kk
                    if ky is None: ok=False;break
                    if iv[ky][1]<g1-0: 
                        # extension needed over (iv end, g1): adds occupancy there; allow only if it covers no peak or near-peak step
                        if any(need[t]>=pk-1 for t in range(iv[ky][1],g1)): ok=False;break
                        ext+=1
                if not ok: continue
                sc=(len(cov),-(ext))
                if best is None or sc>best[0]: best=(sc,key,g1,a,b)
        if best is None: break
        _,key,g1,a,b=best
        S=S[:g1]+[(key[0],a,b)]+S[g1:]
    return res
if __name__=='__main__':
    random.seed(1)
    for bits in (60,50,40):
        ids=[pid for pid in sorted(P) if FAM[pid]=='independent' and len(P[pid].targets)>=28 and (sorted(P[pid].targets)[len(P[pid].targets)//2].bit_length()+5)//10*10==bits]
        ids=random.sample(ids,8)
        agg=collections.defaultdict(list)
        for pid in ids:
            r=analyse(P[pid],st[pid]['prog'])
            print(bits,pid,' '.join('k%d:%d(%d)'%(k,pk,npk) for k,L,pk,npk in r))
