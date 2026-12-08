# round 13 helpers: hub scan driver, application of a WIN line, exact set-level check.
import sys, os, subprocess, json, resource
sys.path.insert(0,'/home/user/classy/elf/research/round12/anatomy')
from alib import P, der, cls, events
HERE=os.path.dirname(os.path.abspath(__file__)); BIN=os.environ.get('HUBBIN',os.path.join(HERE,'..','bin','hub'))
OPS={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a//b}
def order(p,prog):
    """computed values in program order with first derivation"""
    r=list(p.sv)+[0]*(64-len(p.sv)); out=[]; seen=set(p.sv)
    for op,i,j,d in prog:
        a,b=r[i],r[j]; v=OPS[op](a,b); r[d]=v
        if v not in seen: seen.add(v); out.append((v,op,a,b))
    return out
def prune(p,steps):
    D={v:(op,a,b) for v,op,a,b in steps}; live=set(); st=[t for t in p.targets if t in D]
    while st:
        v=st.pop()
        if v in live: continue
        live.add(v)
        for z in D[v][1:]:
            if z in D and z not in live: st.append(z)
    return [s for s in steps if s[0] in live]
def mkinput(p,steps):
    L=[str(p.limit),'%d %s'%(len(p.sv),' '.join(map(str,p.sv))),str(len(steps))]
    L+=['%d %s %d %d'%s for s in steps]
    L.append('%d %s'%(len(p.targets),' '.join(map(str,p.targets))))
    return '\n'.join(L)+'\n'
def scan(p,steps,args=(),tag='x'):
    r=subprocess.run(['nice','-n','15',BIN,'--tag',tag]+list(map(str,args)),input=mkinput(p,steps),capture_output=True,text=True)
    wins=[l for l in r.stdout.splitlines() if l.startswith('WIN') or l.startswith('LAT')]; stat=[l for l in r.stdout.splitlines() if l.startswith('STAT')]
    st={}
    if stat:
        f=stat[0].split()
        for i in range(2,len(f)-1,2): st[f[i]]=float(f[i+1])
    return wins,st
def apply(p,steps,win):
    """returns new step list (topologically ordered, pruned) or None if invalid"""
    new=[x.split() for x in win.split('|')[1].strip().split(';') if x.strip()]
    D={v:(op,a,b) for v,op,a,b in steps}
    for v,op,a,b in new: D[int(v)]=(op,int(a),int(b))
    sv=set(p.sv); T=[t for t in p.targets if t not in sv]
    out=[]; state={}
    def visit(v):
        st=[(v,0)]
        while st:
            v,ph=st.pop()
            if v in sv: continue
            if ph==0:
                if state.get(v)==2: continue
                if state.get(v)==1: return False
                if v not in D: return False
                state[v]=1; st.append((v,1))
                for z in D[v][1:]:
                    if z not in sv and state.get(z)!=2:
                        if state.get(z)==1: return False
                        st.append((z,0))
            else:
                if state[v]!=2:
                    state[v]=2; op,a,b=D[v]
                    if OPS[op](a,b)!=v or (op=='-' and a<=b) or (op=='/' and a%b) or not (1<=v<=p.limit): return False
                    out.append((v,op,a,b))
        return True
    for t in T:
        if not visit(t): return None
    return out
def reorder(p,old_steps,new_steps):
    """order new_steps like old_steps: kept values keep their old rank, new values go just before their first user."""
    import heapq
    rank={s[0]:i for i,s in enumerate(old_steps)}; D={s[0]:s for s in new_steps}; sv=set(p.sv)
    us={}
    for v,op,a,b in new_steps:
        for z in (a,b):
            if z in D: us.setdefault(z,[]).append(v)
    pr={}
    def prio(v,depth=0):
        if v in pr: return pr[v]
        if v in rank: pr[v]=float(rank[v])
        else: pr[v]=min([prio(u,depth+1) for u in us.get(v,[])] or [1e9])-0.01
        return pr[v]
    indeg={v:len({z for z in D[v][2:] if z in D}) for v in D}
    h=[(prio(v),v) for v in D if indeg[v]==0]; heapq.heapify(h); out=[]
    while h:
        _,v=heapq.heappop(h); out.append(D[v])
        for u in set(us.get(v,[])):
            indeg[u]-=1
            if indeg[u]==0: heapq.heappush(h,(prio(u),u))
    return out if len(out)==len(new_steps) else None
