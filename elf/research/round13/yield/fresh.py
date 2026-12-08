# fresh queue: class of fresh puzzles, class of our gain puzzles, changes per day by class from the store history
import json,sys,pickle,collections,time
sys.path.insert(0,'kaggle'); sys.path.insert(0,'src')
import queues
import common
P={p.id:p for p in common.load_puzzles()}
fam=queues.families()
s=json.load(open('store/kaggle_state.json'))
st=json.load(open('store/best.json'))
cl={k:queues.pclass(P[k],fam.get(k)) for k in st}
print('classes',collections.Counter(cl.values()), 'score by class',{c:sum(st[k]['len'] for k in st if cl[k]==c) for c in set(cl.values())})
now=time.time()
print('fresh queue',len(s['fresh']),collections.Counter(cl[k] for k in s['fresh']),'ages h',sorted(round((s['at'] if 'at' in s else now)-t)//3600 for t in s['fresh'].values())[:40] if False else '')
print('fresh ages h', sorted(int((s['table_at']-t)/3600) for t in s['fresh'].values()))
print('gain puzzles class',collections.Counter(cl[k] for k in s['gains']), {k:(cl[k],fam.get(k),v) for k,v in s['gains'].items()})
snaps=pickle.load(open('research/round13/yield/hist.pkl','rb'))
# changes since 12-07 02:08 snapshot
i0=[i for i,x in enumerate(snaps) if x[0]=='301a3d6'][0]
a=snaps[i0][2]; b=snaps[-1][2]
d=collections.Counter(); n=collections.Counter()
for k in a:
    if b[k][0]<a[k][0]: d[cl[k]]+=a[k][0]-b[k][0]; n[cl[k]]+=1
print('store drop 12-07 02:08 -> now (%.1f h):'%((snaps[-1][1]-snaps[i0][1])/3600),dict(d),dict(n))
i1=[i for i,x in enumerate(snaps) if x[0]=='1d32806'][0]
a=snaps[i1][2]; b=snaps[i0][2]
d=collections.Counter(); n=collections.Counter()
for k in a:
    if b[k][0]<a[k][0]: d[cl[k]]+=a[k][0]-b[k][0]; n[cl[k]]+=1
print('store drop 11-28 -> 12-07:',dict(d),dict(n))
# rand by length band
bands=collections.Counter(); 
for k in st:
    if cl[k]=='rand': bands[min(st[k]['len']//50*50,250)]+=1
print('rand puzzles by len band',sorted(bands.items()))
