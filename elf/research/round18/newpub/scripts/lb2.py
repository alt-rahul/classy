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
for tid,v in N.items():
    if 'ograhul' in v[4].lower() or 'ograhul' in v[1].lower(): print('US',v, 'old',O.get(tid),O2.get(tid)); us=tid
T1=datetime.datetime(2026,12,25,15,31); T0=datetime.datetime(2026,12,24,23,13); T00=datetime.datetime(2026,12,19,22,55)
hrs=(T1-T0).total_seconds()/3600
def q(x,p): x=sorted(x); return x[min(len(x)-1,int(p*len(x)))]
for lo,hi in ((200,300),(300,340),(340,376),(377,420),(421,480),(481,600)):
    rows=[]
    for tid,v in N.items():
        if lo<=v[0]<=hi and tid in O:
            h1=pubat(v[3])-v[2]; h0=pubat(O[tid][3])-O[tid][2]
            # only teams that submitted within 6h of both snapshots (fresh merges) so holdings are comparable
            fresh=(T1-v[3]).total_seconds()<6*3600 and (T0-O[tid][3]).total_seconds()<6*3600
            rows.append((h1-h0,fresh,v[5]-O[tid][5]))
    fr=[r[0] for r in rows if r[1]]
    print(f'ranks {lo}-{hi}: in both {len(rows)}, fresh both {len(fr)}; private gain in {hrs:.1f} h: q10 {q(fr,.1)} q25 {q(fr,.25)} median {q(fr,.5)} q75 {q(fr,.75)} q90 {q(fr,.9)}; per day median {q(fr,.5)*24/hrs:.1f}; subs median {statistics.median([r[2] for r in rows if r[1]])}')
# 5-day window 19->24 Dec
hrs2=(T0-T00).total_seconds()/3600
for lo,hi in ((200,300),(300,340),(340,376),(377,420),(421,480)):
    fr=[]
    for tid,v in O.items():
        if lo<=v[0]<=hi and tid in O2:
            h1=pubat(v[3])-v[2]; h0=pubat(O2[tid][3])-O2[tid][2]
            if (T0-v[3]).total_seconds()<6*3600 and (T00-O2[tid][3]).total_seconds()<6*3600: fr.append(h1-h0)
    print(f'19->24 Dec ranks(24 Dec) {lo}-{hi}: fresh both {len(fr)}; private gain in {hrs2:.0f} h: q25 {q(fr,.25)} median {q(fr,.5)} q75 {q(fr,.75)}; per day median {q(fr,.5)*24/hrs2:.1f}')
# where were today's rank 340-376 teams 5 days ago and how many new entrants
new=sum(1 for tid,v in N.items() if v[0]<=376 and tid not in O2); print('teams in top 376 now that were not on LB 19 Dec:',new)
new=sum(1 for tid,v in N.items() if v[0]<=376 and tid in O2 and O2[tid][0]>335); print('teams in top 376 now that were outside silver (rank>335) on 19 Dec:',new)
out=sum(1 for tid,v in O2.items() if v[0]<=335 and (tid not in N or N[tid][0]>376)); print('teams in silver 19 Dec now outside:',out)
# stale teams
st=[v for v in N.values() if v[0]<=376 and (T1-v[3]).total_seconds()>24*3600]; print('top-376 teams not submitted for 24h:',len(st))
# density near line
for d in (5,10,16,20,30):
    print('teams between silver line and silver+%d:'%d, sum(1 for v in N.values() if 123738<v[2]<=123738+d), ' between silver-%d and silver:'%d, sum(1 for v in N.values() if 123738-d<=v[2]<=123738))
