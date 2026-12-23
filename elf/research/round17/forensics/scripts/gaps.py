import json,zipfile,csv,io,glob,sys,collections
R='/home/user/classy/elf'
sys.path.insert(0,R+'/src')
st=json.load(open(R+'/store/best.json'))
fam={r['id']:r['fam'] for r in csv.DictReader(open(R+'/kaggle/families.csv'))}
from common import load_puzzles
nt={p.id:len(p.targets) for p in load_puzzles()}
L={}
for f in sorted(glob.glob(R+'/research/round17/forensics/dl/len_*/ds.zip')):
    z=zipfile.ZipFile(f); n=z.infolist()[0]
    rows=list(csv.reader(io.StringIO(z.read(n).decode('utf-8-sig'))))
    who=f.split('len_')[1].split('/')[0]
    d={}
    for r in rows[1:]:
        try: d[r[0]]=int(r[1])
        except: pass
    L[who]=d
    below={k:st[k]['len']-v for k,v in d.items() if k in st and v<st[k]['len']}
    print(who,rows[0],len(d),'total',sum(d.values()),'below store on',len(below),'puzzles, sum',sum(below.values()))
best={k:min(d.get(k,10**9) for d in L.values()) for k in st}
gap={k:st[k]['len']-best[k] for k in st if best[k]<st[k]['len']}
print('union: puzzles',len(gap),'sum',sum(gap.values()))
def ipc(k):
    i=st[k]['len']/nt[k]; return '<3.9' if i<3.9 else '3.9-5' if i<5 else '5-6' if i<6 else '6+'
c=collections.Counter();n=collections.Counter()
for k,g in gap.items(): c[(fam[k],ipc(k))]+=g; n[(fam[k],ipc(k))]+=1
for k in sorted(c): print(k,n[k],c[k])
print(collections.Counter(gap.values()))
json.dump({'gap':gap,'best':{k:best[k] for k in gap}},open(R+'/research/round17/forensics/data/gaps.json','w'))
