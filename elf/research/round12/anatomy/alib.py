# anatomy helpers (round 12). Public history: ishankarnick/santa-2026-frontier-programs (Apache 2.0), parsed data only.
import sys, pickle, collections
sys.path.insert(0,'/home/user/classy/elf/research/round10/learn')
from lib import P, cls, FAM, check
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
def der(p,prog):
    r=list(p.sv)+[0]*(p.nreg-len(p.sv)); D={}
    for op,i,j,d in prog:
        a,b=r[i],r[j]; v=a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b
        r[d]=v
        if v not in D and v not in p.sv: D[v]=(op,a,b)
    return D
def events(after_release=True):
    ev,hist=pickle.load(open(S+'events.pkl','rb'))
    c=collections.Counter(e['v'] for e in ev); vrel=max(c,key=c.get)   # release version = most events
    if after_release: ev=[e for e in ev if e['v']>vrel]
    return ev
def users(D):
    U=collections.defaultdict(list)
    for v,(op,x,y) in D.items():
        U[x].append(v)
        if y!=x: U[y].append(v)
    return U
def allders(v,pool,lim):
    """all (op,x,y) with x,y in pool (set) giving v"""
    out=[]
    for x in pool:
        if x<v:
            y=v-x
            if y>=x and y in pool: out.append(('+',x,y))
            if v%x==0 and x>1:
                y=v//x
                if y>=x and y in pool: out.append(('*',x,y))
        elif x>v:
            y=x-v
            if y in pool: out.append(('-',x,y))
        if x!=v or True:
            # v = y / x  -> y = v*x
            if x>1:
                y=v*x
                if y<=lim and y in pool: out.append(('/',y,x))
    return out
