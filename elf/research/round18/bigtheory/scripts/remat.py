# Rematerialisation post-pass on an infeasible one-shot schedule (dump of probe2): greedy, one recomputation at a time.
# A recomputation of value x before its use at position u (its previous use is at position t < u) ends x's register at t and
# adds one instruction just before u, with any derivation of x whose operands are alive there (or are extended to there).
import sys
R=48
def load(path):
    out=[]; cur=None
    for l in open(path):
        p=l.split()
        if p[0]=='S': cur={'id':p[1],'tag':p[2],'N':int(p[3]),'k':int(p[4]),'opts':{},'val':{}}; out.append(cur)
        elif p[0]=='v':
            i=int(p[1]); cur['val'][i]=int(p[2]); m=int(p[3]); cur['opts'][i]=[(int(p[4+2*j]),int(p[5+2*j])) for j in range(m)]
        elif p[0]=='o':
            q=list(map(int,p[1:])); cur['order']=[(q[2*j],q[2*j+1]) for j in range(len(q)//2)]
    return out
def profile(prog,k):
    # prog: list of (inst, a, b); instances < k are starts. returns need list, last use dict
    last={}
    for i,(x,a,b) in enumerate(prog): last[a]=i; last[b]=i
    cur=sum(1 for s in range(k) if s in last); need=[]; die=[0]*(len(prog)+1)
    for s in range(k):
        if s in last: die[last[s]]+=1
    for i,(x,a,b) in enumerate(prog):
        need.append(cur-die[i]+1); cur-=die[i]
        if last.get(x,-1)>i: cur+=1; die[last[x]]+=1
    return need,last
def over(need): return sum(max(0,v-R) for v in need)
def run(S):
    k=S['k']; prog=[(x,)+S['opts'][x][c] for x,c in S['order']]; valof={i:i for i in range(S['N'])}   # instance -> value id
    nxt=S['N']; need,last=profile(prog,k); o0=over(need); pk0=max(need); m=0; hist=[]
    while over(need)>0:
        ov=over(need); pos={x:i for i,(x,a,b) in enumerate(prog)}
        uses={}
        for i,(x,a,b) in enumerate(prog):
            uses.setdefault(a,[]).append(i)
            if b!=a: uses.setdefault(b,[]).append(i)
        hot=[i for i,v in enumerate(need) if v>R]
        best=None
        # live instances of each value at a position: instance defined before and (start or pos<u)
        inst_of={}
        for ins,v in valof.items(): inst_of.setdefault(v,[]).append(ins)
        for x,us in uses.items():
            if x<k: continue
            for j in range(len(us)-1):
                t,u=us[j],us[j+1]
                if not any(t<=h<u for h in hot): continue
                for (p,q) in S['opts'][valof[x]]:
                    # choose instances of p and q available at u: defined before u; prefer ones alive at u
                    ok=True; ch=[]
                    for w in (p,q):
                        c=[i for i in inst_of.get(w,[]) if (i<k or pos.get(i,10**9)<u) and i!=x]
                        if not c: ok=False; break
                        c.sort(key=lambda i:-(last.get(i,-1))); ch.append(c[0])
                    if not ok: continue
                    np_=[]
                    for i,(y,a,b) in enumerate(prog):
                        if i==u: np_.append((nxt,ch[0],ch[1]))
                        if i>=u: np_.append((y,nxt if a==x else a,nxt if b==x else b))
                        else: np_.append((y,a,b))
                    nd,_=profile(np_,k); o=over(nd)
                    if o<ov and (best is None or o<best[0]): best=(o,np_,x)
        if best is None: break
        prog=best[1]; valof[nxt]=valof[best[2]]; nxt+=1; m+=1; need,last=profile(prog,k); hist.append(over(need))
    S['prog_out']=prog; S['valof']=valof
    return dict(id=S['id'],tag=S['tag'],n=len(S['order']),peak0=pk0,over0=o0,hot0=None,remats=m,over_end=over(need),peak_end=max(need),hist=hist,len_end=len(prog))
def emit_check(S,P):
    # registers by first-free; exact check against the puzzle (48 registers, values in [1,L], exact division, all targets made)
    st,tg,L=P[S['id']]; k=S['k']; prog=S['prog_out']; valof=S['valof']; val=S['val']
    last={}
    for i,(x,a,b) in enumerate(prog): last[a]=i; last[b]=i
    reg={}; occ=[None]*48
    for s in range(k):
        r=st.index(val[s]); reg[s]=r
        if s in last: occ[r]=s
    out=[]; R=list(st)+[0]*(48-len(st)); made=set(st)
    for i,(x,a,b) in enumerate(prog):
        ra,rb=reg[a],reg[b]; va,vb=R[ra],R[rb]; v=val[valof[x]]
        assert va==val[valof[a]] and vb==val[valof[b]], 'clobbered operand'
        op=None
        for o,f in (('+',va+vb),('-',va-vb),('*',va*vb),('/',va//vb if vb and va%vb==0 else -1)):
            if f==v: op=o; break
        assert op and 1<=v<=L, 'no op'
        if last[a]==i: occ[ra]=None
        if last[b]==i: occ[rb]=None
        d=next((r for r in range(48) if occ[r] is None),None)
        assert d is not None, 'no free register at %d'%i
        out.append([op,ra,rb,d]); R[d]=v; reg[x]=d; made.add(v)
        if last.get(x,-1)>i: occ[d]=x
    assert all(t in made for t in tg), 'target missing'
    return out
if __name__=='__main__':
    import csv,json
    csv.field_size_limit(10**9)
    P={r['id']:(json.loads(r['starting_values']),json.loads(r['targets']),int(r['value_limit'])) for r in csv.DictReader(open('/home/user/classy/elf/data/puzzles.csv'))}
    B=json.load(open('/home/user/classy/elf/store/best.json')); res=[]
    for S in load(sys.argv[1]):
        r=run(S); chk='-'
        if r['over_end']==0:
            try: q=emit_check(S,P); chk='VALID program of %d (record %d)'%(len(q),B[S['id']]['len']); res.append({'id':S['id'],'tag':S['tag'],'prog':q})
            except AssertionError as e: chk='CHECK FAILED: %s'%e
        print('%s %s n %d peak %d overflow %d -> remats %d, overflow left %d, peak %d, length %d  steps %s | %s'%(r['id'],r['tag'],r['n'],r['peak0'],r['over0'],r['remats'],r['over_end'],r['peak_end'],r['len_end'],r['hist'],chk)); sys.stdout.flush()
    if len(sys.argv)>2: json.dump(res,open(sys.argv[2],'w'))
