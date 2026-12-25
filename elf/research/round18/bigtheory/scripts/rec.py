# per-puzzle facts about the record programs: length, distinct values, recomputation, live peak
import json, csv, sys, collections
csv.field_size_limit(10**9)
ROOT='/home/user/classy/elf/'
P={}
for r in csv.DictReader(open(ROOT+'data/puzzles.csv')):
    P[r['id']]=(json.loads(r['starting_values']),json.loads(r['targets']),int(r['value_limit']))
B=json.load(open(ROOT+'store/best.json'))
out={}
for k,e in B.items():
    st,tg,L=P[k]; prog=e['prog']; n=len(prog)
    reg={i:v for i,v in enumerate(st)}
    vals=[]; 
    for op,a,b,d in prog:
        x,y=reg[a],reg[b]
        v=x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x//y
        reg[d]=v; vals.append(v)
    dist=set(vals); 
    # liveness (backward): register r live before step i if read at >=i before being overwritten
    live=set(); peak_after=[0]*n; 
    lv=[0]*(n+1)
    for i in range(n-1,-1,-1):
        op,a,b,d=prog[i]
        # need during step i: registers live after i (incl d if used later) ... compute "need" as engine: live-before minus dying +1
        after=set(live)
        live.discard(d); live.add(a); live.add(b)
        before=set(live)
        dying=len([r for r in {a,b} if r not in after or r==d and False])
        # need = |before| - |{operands not live after (or overwritten by d)}| + 1
        die=len([r for r in {a,b} if (r not in after) or r==d])
        # if r==d and r in after, operand value dies (overwritten) 
        lv[i]=len(before)-die+1
    ops=collections.Counter(p[0] for p in prog)
    tset=set(tg)
    # values at 48 / >=47 / >=46
    out[k]=dict(len=n,dist=len(dist),dup=n-len(dist),dup_start=len([v for v in vals if v in st]),ns=len(st),nt=len(tg),L=L,
                peak=max(lv),n48=sum(1 for x in lv if x>=48),n47=sum(1 for x in lv if x>=47),n44=sum(1 for x in lv if x>=44),mean=sum(lv)/n,
                ops=dict(ops),tag=e.get('tag',''),maxreg=max(max(p[1:]) for p in prog)+1,
                ntused=len(tset&dist))
json.dump(out,open('data/rec.json','w'))
def row(name,ks):
    if not ks: return
    m=lambda f: sum(out[k][f] for k in ks)/len(ks)
    print('%-10s n %3d len %6.1f dup %5.2f (puz with dup %3d) ns %4.1f nt %5.1f ipt %4.2f peak %5.1f peak48 %3d%% steps>=48 %5.1f%% >=47 %5.1f%% >=44 %5.1f%% meanlive %5.1f'%(name,len(ks),m('len'),m('dup'),sum(1 for k in ks if out[k]['dup']),m('ns'),m('nt'),sum(out[k]['len'] for k in ks)/sum(out[k]['nt'] for k in ks),m('peak'),100*sum(1 for k in ks if out[k]['peak']>=48)/len(ks),
      100*sum(out[k]['n48'] for k in ks)/sum(out[k]['len'] for k in ks),100*sum(out[k]['n47'] for k in ks)/sum(out[k]['len'] for k in ks),100*sum(out[k]['n44'] for k in ks)/sum(out[k]['len'] for k in ks),m('mean')))
for lo,hi in [(0,50),(50,100),(100,125),(125,150),(150,175),(175,200),(200,225),(225,250),(250,400)]:
    row('%d-%d'%(lo,hi),[k for k in out if lo<=out[k]['len']<hi])
