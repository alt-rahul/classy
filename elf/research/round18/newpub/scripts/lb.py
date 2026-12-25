import csv,io,zipfile,datetime,bisect,collections,json,math
R='/home/user/classy/elf/research/round18/newpub'
def rd(b):
    r=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
    return r
z=zipfile.ZipFile(R+'/dl/lb/lb.zip'); now=rd(z.read(z.namelist()[0]))
print(now[0].keys(), len(now))
zh=zipfile.ZipFile(R+'/dl/ds_lbhist/ds.zip')
snaps={n[40:59]:n for n in zh.namelist() if n.startswith('snapshots/')}
ks=sorted(snaps); print(ks[-4:])
zg=zipfile.ZipFile(R+'/dl/ds_gp/ds.zip')
pub=[]
for l in zg.read('public_history_ts.csv').decode().splitlines()[1:]:
    a,b=l.split(',')
    if b: pub.append((datetime.datetime.strptime(a,'%Y-%m-%d %H:%M')-datetime.timedelta(hours=9),int(b)))
pt=[p[0] for p in pub]
def pubat(t): return pub[max(0,bisect.bisect_right(pt,t)-1)][1]
def parse(rows):
    d={}
    for r in rows:
        t=datetime.datetime.strptime(r['LastSubmissionDate'][:19],'%Y-%m-%d %H:%M:%S')
        d[r['TeamId']]=(int(r['Rank']),r['TeamName'],float(r['Score']),t)
    return d
N=parse(now); n=len(N)
def lines(D):
    n=len(D); s=sorted(v[2] for v in D.values())
    # kaggle medals for 1000+ teams: gold top 10 + 0.2%, silver top 5%, bronze top 10%
    g=10+math.floor(n*0.002); si=math.floor(n*0.05); br=math.floor(n*0.10)
    return n,g,s[g-1],si,s[si-1],br,s[br-1],s[0]
print('now',lines(N))
for k in ks[-2:]:
    D=parse(rd(zh.read(snaps[k]))); print(k,lines(D))
P=pubat(datetime.datetime(2026,12,25,15,31))
print('public now',P)
# distribution of teams by private holding: public frontier at their last submission minus score
sc=sorted(N.values())
def hold(v): return pubat(v[3])-v[2]
us=[v for v in N.values() if 'ograhul' in v[1].lower()]; print('us',us, [hold(u) for u in us])
# count teams with score below public-now by >= x
for x in (1,5,10,20,30,35,40,50,60,80,100,150,200,300,500,1000,2000):
    print('teams at least',x,'below current public frontier:',sum(1 for v in N.values() if P-v[2]>=x))
# ranks 300..460 table
print('rank score holding_at_submit last_sub')
for v in sc:
    if 330<=v[0]<=440 and v[0]%5==0: print(v[0],int(v[2]),int(hold(v)),v[3])
# freshness of teams in rank 200-376
import statistics
band=[v for v in sc if 250<=v[0]<=376]
age=[(datetime.datetime(2026,12,25,15,31)-v[3]).total_seconds()/3600 for v in band]
print('rank 250-376: n',len(band),'median age h',statistics.median(age),'share <6h',sum(a<6 for a in age)/len(age),'share <24h',sum(a<24 for a in age)/len(age))
# movement since 24 Dec 23:13 snapshot
k=ks[-1]; O=parse(rd(zh.read(snaps[k]))); t0=datetime.datetime(2026,12,24,23,13); dP=pubat(t0)-P
print('public moved',dP,'between',k,'and now', (datetime.datetime(2026,12,25,15,31)-t0))
res=[]
for tid,v in N.items():
    if tid in O and v[0]<=450 and v[0]>25:
        res.append((v[0],v[1],O[tid][2]-v[2],O[tid][2],v[2],pubat(O[tid][3])-O[tid][2],hold(v)))
mv=[r for r in res if r[2]>0]
print('teams rank 26-450 in both:',len(res),'moved:',len(mv))
dh=[r[6]-r[5] for r in mv]
print('holding change among movers: median',statistics.median(dh),'mean',statistics.mean(dh), 'share gaining holding',sum(d>0 for d in dh)/len(dh))
c=collections.Counter(min(10,max(-10,int(d))) for d in dh); print(sorted(c.items()))
# same for 19 Dec -> 24 Dec
k2=ks[-2]; O2=parse(rd(zh.read(snaps[k2])))
res2=[]
for tid,v in O.items():
    if tid in O2 and 25<v[0]<=450:
        h1=pubat(v[3])-v[2]; h0=pubat(O2[tid][3])-O2[tid][2]
        if O2[tid][2]>v[2]: res2.append(h1-h0)
print(k2,'->',k,'movers',len(res2),'holding change median',statistics.median(res2),'mean',statistics.mean(res2))
json.dump(dict(now=lines(N)),open(R+'/data/lb_now.json','w'))
# holdings histogram for ranks 100-600
for lo,hi in ((26,100),(100,200),(200,300),(300,376),(377,450),(451,600),(601,752)):
    hs=[hold(v) for v in sc if lo<=v[0]<=hi]; cur=[P-v[2] for v in sc if lo<=v[0]<=hi]
    print('ranks',lo,hi,'holding at submit median',statistics.median(hs),'min',min(hs),'max',max(hs),'| below current public: median',statistics.median(cur))
