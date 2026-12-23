import json,subprocess,sys,csv,io,zipfile,statistics as S,collections
R='/home/user/classy/elf'; F=R+'/research/round17/forensics/'
sys.path.insert(0,R+'/src')
from common import load_puzzles
P={p.id:p for p in load_puzzles()}
def load(h): return json.loads(subprocess.check_output(['git','-C',R,'show',h+':elf/store/best.json']))
a=load(sys.argv[1]); b=load(sys.argv[2]); only=sys.argv[3] if len(sys.argv)>3 else None
az={r['id']:r for r in csv.DictReader(io.StringIO(zipfile.ZipFile(F+'dl/azusa_ds/ds.zip').read('sources.csv').decode('utf-8-sig')))}
OP={'+':lambda x,y:x+y,'-':lambda x,y:x-y,'*':lambda x,y:x*y,'/':lambda x,y:x//y}
def vals(p,prog):
    regs=list(p.sv)+[None]*(p.nreg-len(p.sv)); out={}
    for op,i,j,d in prog:
        v=OP[op](regs[i],regs[j]); regs[d]=v; out[v]=(op,regs[i] if d!=i else None)
    return set(out)
rows=[]
for k in a:
    if b[k]['len']<a[k]['len'] and (not only or (az[k]['source']==only and int(az[k]['instructions'])==b[k]['len'])):
        va,vb=vals(P[k],a[k]['prog']),vals(P[k],b[k]['prog'])
        rows.append((k,a[k]['len'],b[k]['len'],len(va-vb),len(vb-va),len(va&vb)/len(va|vb)))
print(len(rows),'pairs, gain',sum(r[1]-r[2] for r in rows))
print('median jaccard %.2f, median removed %d, added %d'%(S.median(r[5] for r in rows),S.median(r[3] for r in rows),S.median(r[4] for r in rows)))
h=collections.Counter(min(r[4]//5*5,60) for r in rows); print('added-values histogram (bucket 5):',sorted(h.items()))
for d in (1,2,3):
    rr=[r for r in rows if r[1]-r[2]==d]
    if rr: print('step',d,len(rr),'median removed/added',S.median(r[3] for r in rr),S.median(r[4] for r in rr),'jacc %.2f'%S.median(r[5] for r in rr))
small=sorted(rows,key=lambda r:r[4])[:12]; print(small)
json.dump(rows,open(F+'data/pairs_%s_%s.json'%(sys.argv[1],sys.argv[2]),'w'))
