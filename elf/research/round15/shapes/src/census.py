import sys, json, math, collections
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from lib import *
P=load_puzzles(); st=load_store()
lg=lambda x: math.log2(x) if x>0 else 0
def band(L): return '<150' if L<150 else ('150-199' if L<200 else '200+')
agg=collections.defaultdict(lambda: collections.Counter())
rows=[]
for p in P:
    c=cls(p)
    if c=='small': continue
    prog=st[p.id]['prog']; tr=trace(p,prog); L=len(prog)
    key=c if c=='pure' else 'rand'+band(L)
    A=agg[key]
    T=set(p.targets); S=set(p.sv)
    # liveness
    last={}
    for i,(op,a,b,d) in enumerate(prog): last[(a,'r')]=i
    # value-level: producer index of each operand
    reg=[None]*p.nreg
    for i in range(len(p.sv)): reg[i]=-1-i   # start ids negative
    prod=[]; uses=collections.defaultdict(list)
    live_counts=[]
    # compute last use index per (register, definition)
    defn=[None]*p.nreg
    for i in range(len(p.sv)): defn[i]=-1-i
    lastuse={}
    seq=[]
    for i,(op,a,b,d) in enumerate(prog):
        da,db=defn[a],defn[b]; lastuse[da]=i; lastuse[db]=i
        seq.append((da,db)); uses[da].append(i); uses[db].append(i); defn[d]=i
    # live count before instr i: defs with def< i and lastuse>=i
    ev=collections.Counter()
    for dd,lu in lastuse.items():
        ev[max(dd,-1)+1]+=1; ev[lu+1]-=1
    cur=0; live=[]
    for i in range(L):
        cur+=ev.get(i,0); live.append(cur)
    lb=lg(p.limit)
    tb=sum(lg(t) for t in T-S)  # crude target bits
    A['puz']+=1; A['ins']+=L; A['tbits']+=tb
    A['cap_chain']+=sum(lg(4*max(l-1,1)) for l in live)
    A['cap_full']+=sum(lg(2*l*l) for l in live)
    A['live_sum']+=sum(live)
    fan=[len(set(uses[i])) for i in range(L)]
    for i,(v,op,x,y) in enumerate(tr):
        da,db=seq[i]
        A['op'+op]+=1
        ist=v in T
        f=fan[i]
        A['fan%d'%min(f,4)+('T' if ist else 'N')]+=1
        # operand classes
        def oc(dd,val):
            if dd<0: return 'S'
            if tr[dd][0] in T: return 'T'
            return 'p' if fan[dd]==1 else 'h'   # private intermediate / shared intermediate
        k=''.join(sorted(oc(da,x)+oc(db,y)))
        A['opnd_'+k]+=1
        # chain step: one operand is the immediately previous private value
        if (da==i-1 and fan[da]==1) or (db==i-1 and fan[db]==1): A['prev_step']+=1
        # size relations
        r=lg(v)/lb; big=max(x,y); sm=min(x,y)
        sz='L' if r>0.8 else ('M' if r>0.4 else 's')
        A['res_'+sz]+=1
        A['res_%s_op%s'%(sz,op)]+=1
        if op in '+-' and lg(big)-lg(sm)<1.0 and op=='-' and lg(v)<lg(big)-8: A['cancel_sub']+=1
        if op in '+-' and lg(sm)<0.5*lg(big): A['addsmall']+=1
        if op in '+-' and lg(sm)>=0.5*lg(big): A['addbig']+=1
        if ist:
            A['T_op'+op]+=1
            A['T_opnd_'+k]+=1
    # mul-then-div
    for i,(v,op,x,y) in enumerate(tr):
        if op=='/':
            da,db=seq[i]
            if da>=0: A['div_num_from_'+tr[da][1]]+=1
            A['div_res_'+('L' if lg(v)/lb>0.8 else ('M' if lg(v)/lb>0.4 else 's'))]+=1
            A['div_small_divisor']+= (y<64)
    A['max_live']=max(A['max_live'],max(live))
    A['at48']+= sum(1 for l in live if l>=47)
json.dump({k:dict(v) for k,v in agg.items()},open('/home/user/classy/elf/research/round15/shapes/census.json','w'),indent=1)
keys=sorted(agg)
def row(name,f):
    print('%-22s'%name+''.join('%12s'%f(agg[k]) for k in keys))
print(' '*22+''.join('%12s'%k for k in keys))
row('puzzles',lambda A:A['puz']); row('instr',lambda A:A['ins'])
row('tbits/ins',lambda A:'%.2f'%(A['tbits']/A['ins']))
row('cap_chain/ins',lambda A:'%.2f'%(A['cap_chain']/A['ins']))
row('cap_full/ins',lambda A:'%.2f'%(A['cap_full']/A['ins']))
row('mean live',lambda A:'%.1f'%(A['live_sum']/A['ins']))
row('frac live>=47',lambda A:'%.2f'%(A['at48']/A['ins']))
allk=sorted(set(k for A in agg.values() for k in A)-{'puz','ins','tbits','cap_chain','cap_full','live_sum','max_live','at48'})
for k in allk: row(k,lambda A:'%.1f%%'%(100*A[k]/A['ins']))
