import csv,io,zipfile,datetime,bisect,collections,json,math,statistics
R='/home/user/classy/elf/research/round18/newpub'
rd=lambda b:list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
z=zipfile.ZipFile(R+'/dl/lb/lb.zip'); now=rd(z.read(z.namelist()[0]))
zh=zipfile.ZipFile(R+'/dl/ds_lbhist/ds.zip')
sn=sorted(n for n in zh.namelist() if n.startswith('snapshots/'))
zg=zipfile.ZipFile(R+'/dl/ds_gp/ds.zip')
pub=[]
for l in zg.read('public_history_ts.csv').decode().splitlines()[1:]:
    a,b=l.split(',')
    if b: pub.append((datetime.datetime.strptime(a,'%Y-%m-%d %H:%M')-datetime.timedelta(hours=9),int(b)))
pt=[p[0] for p in pub]
pubat=lambda t: pub[max(0,bisect.bisect_right(pt,t)-1)][1]
def parse(rows):
    d={}
    for r in rows:
        t=datetime.datetime.strptime(r['LastSubmissionDate'][:19],'%Y-%m-%d %H:%M:%S')
        d[r['TeamId']]=(int(r['Rank']),r['TeamName'],float(r['Score']),t,r.get('TeamMemberUserNames',''),int(r.get('SubmissionCount') or 0))
    return d
N=parse(now); O=parse(rd(zh.read(sn[-1]))); O2=parse(rd(zh.read(sn[-2])))
T1=datetime.datetime(2026,12,25,15,31); T0=datetime.datetime(2026,12,24,23,13); T00=datetime.datetime(2026,12,19,22,55)
def q(x,p): x=sorted(x); return x[min(len(x)-1,int(p*len(x)))]
def cohort(A,B,Ta,Tb,bands,label):
    Pa=pubat(Ta); Pb=pubat(Tb); h=(Tb-Ta).total_seconds()/3600
    print(label,'public',Pa,'->',Pb,'=',Pa-Pb,'in',round(h,1),'h')
    for lo,hi in bands:
        g=[];act=0
        for tid,v in A.items():
            if lo<=v[0]<=hi and tid in B:
                h0=Pa-v[2]; h1=Pb-B[tid][2]; g.append(h1-h0); act+= B[tid][3]>Ta
        print(f'  cohort rank {lo}-{hi} at start: n {len(g)} resubmitted {act}; change of lead over public: q10 {q(g,.1):.0f} q25 {q(g,.25):.0f} med {q(g,.5):.0f} q75 {q(g,.75):.0f} q90 {q(g,.9):.0f} mean {statistics.mean(g):.1f}; share >0: {sum(x>0 for x in g)/len(g):.2f}; median per day {q(g,.5)*24/h:.1f}')
bands=((100,200),(200,300),(300,340),(340,400),(400,460),(460,600))
cohort(O,N,T0,T1,bands,'24 Dec 23:13 -> 25 Dec 15:31')
cohort(O2,O,T00,T0,bands,'19 Dec 22:55 -> 24 Dec 23:13')
cohort(O2,N,T00,T1,bands,'19 Dec 22:55 -> 25 Dec 15:31')
# biggest movers into silver in last 16h
mv=[]
for tid,v in N.items():
    if tid in O and v[0]<=376 and O[tid][0]>370: mv.append((O[tid][0],v[0],int(O[tid][2]),int(v[2]),v[1][:25]))
print('entered silver since 24 Dec 23:13:',len(mv)); print(sorted(mv)[:40])
newt=[(v[0],int(v[2]),v[1][:20]) for tid,v in N.items() if tid not in O and v[0]<=450]; print('new teams since snapshot within top 450:',len(newt),sorted(newt)[:20])
