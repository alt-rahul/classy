import json,sys,collections,csv
R='/home/user/classy/elf'
sys.path.insert(0,R+'/src')
from common import load_puzzles
P={p.id:p for p in load_puzzles()}
p0=next(iter(P.values())) if isinstance(P,dict) else P[0]
fam={r['id']:r['fam'] for r in csv.DictReader(open(R+'/kaggle/families.csv'))}
ev=json.load(open(R+'/research/round17/forensics/data/events.json'))
def nt(k):
    p=P[k]; 
    return len(p['targets'] if isinstance(p,dict) else p.targets)
def src(tag):
    if tag.startswith('pub:'): return tag[4:].split('/')[0]
    if tag.startswith('pubnb:'): return 'nb:'+'/'.join(tag[6:].split('/')[:2])[:50]
    if 'slowcool' in tag: return 'OURS:slowcool'
    return 'OURS:'+tag[:30]
def ipc(k,l):
    i=l/nt(k)
    return '<3.9' if i<3.9 else '3.9-5' if i<5 else '5-6' if i<6 else '6+'
days=sorted({e[0][:10] for e in ev})
def tab(keyf,title):
    c=collections.defaultdict(lambda: collections.Counter()); n=collections.Counter()
    for e in ev:
        c[keyf(e)][e[0][:10]]+=e[3]-e[4]; n[keyf(e)]+=1
    print('\n'+title); print('| key | '+' | '.join(d[5:] for d in days)+' | total | events |'); print('|---|'+'---:|'*(len(days)+2))
    for k in sorted(c,key=lambda k:-sum(c[k].values())):
        print('| %s | '%k+' | '.join(str(c[k][d] or '') for d in days)+' | %d | %d |'%(sum(c[k].values()),n[k]))
    print('| ALL | '+' | '.join(str(sum(c[k][d] for k in c)) for d in days)+' | %d | %d |'%(sum(sum(x.values()) for x in c.values()),len(ev)))
tab(lambda e:src(e[5]),'by source tag')
tab(lambda e:fam[e[2]],'by family')
tab(lambda e:ipc(e[2],e[4]),'by ipt')
tab(lambda e:('pub ' if e[5].startswith('pub') else 'own ')+ipc(e[2],e[4]),'pub/own by ipt')
tab(lambda e:'step %d'%min(e[3]-e[4],4),'by step')
