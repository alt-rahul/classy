import json,zipfile,csv,io,collections,sys
R='/home/user/classy/elf'; F=R+'/research/round17/forensics/'
sys.path.insert(0,R+'/src')
from common import load_puzzles
nt={p.id:len(p.targets) for p in load_puzzles()}
fam={r['id']:r['fam'] for r in csv.DictReader(open(R+'/kaggle/families.csv'))}
def rd(zp,n): return {r['id']:r for r in csv.DictReader(io.StringIO(zipfile.ZipFile(F+zp).read(n).decode('utf-8-sig')))}
ish=rd('dl/ish/ds.zip','sources.csv'); az=rd('dl/azusa_ds/ds.zip','sources.csv')
ev=json.load(open(F+'data/events.json'))
def origin(e):
    t,h,k,a,b,tag=e
    if not tag.startswith('pub'): return 'OURS'
    if int(ish[k]['instructions'])==b: return ish[k]['source'].split(' ')[0].strip('"')
    if int(az[k]['instructions'])==b: return az[k]['source']
    if int(az[k]['baseline_instructions'])==b: return az[k]['baseline_source']
    if t>'2026-12-22T19:30': return 'post-ish:'+tag.split(':')[1].split('/')[0]
    return 'intermediate:'+tag.split(':')[1].split('/')[0]
days=sorted({e[0][:10] for e in ev})
c=collections.defaultdict(collections.Counter); cls=collections.defaultdict(collections.Counter)
def ipc(k,l):
    i=l/nt[k]; return '<3.9' if i<3.9 else '3.9-5' if i<5 else '5-6' if i<6 else '6+'
for e in ev:
    o=origin(e); c[o][e[0][:10]]+=e[3]-e[4]; cls[o][ipc(e[2],e[4])]+=e[3]-e[4]; cls[o]['fam:'+fam[e[2]][:5]]+=e[3]-e[4]
print('| origin | '+' | '.join(d[5:] for d in days)+' | total | <3.9 | 3.9-5 | 5-6 | 6+ | indep | mixed | shared | mult |'); print('|---|'+'---:|'*(len(days)+9))
for k in sorted(c,key=lambda k:-sum(c[k].values())):
    print('| %s | '%k+' | '.join(str(c[k][d] or '') for d in days)+' | %d | '%sum(c[k].values())+' | '.join(str(cls[k][x] or '') for x in ['<3.9','3.9-5','5-6','6+','fam:indep','fam:mixed','fam:share','fam:multi'])+' |')
# azusa detail
s=[(k,int(r['saved'])) for k,r in az.items() if int(r['saved'])>0]
print('azusa saved',sum(x for _,x in s),len(s)); cc=collections.Counter()
for k,x in s: cc[ipc(k,int(az[k]['instructions']))]+=x; cc['fam:'+fam[k]]+=x; cc['step%d'%x]+=1; cc['len>=150' if int(az[k]['instructions'])>=150 else 'len<150']+=x
print(sorted(cc.items()))
