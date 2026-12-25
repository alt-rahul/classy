import re,json,zipfile,datetime,bisect,sys
R='/home/user/classy/elf'
rows=[]
for l in open(R+'/PROGRESS.md'):
    m=re.match(r'- (\d+) Dec ~?(\d\d):(\d\d) UTC hourly pass',l)
    if not m: continue
    s=re.search(r'silver (\d{3},\d{3})',l); st=re.search(r'[Ss]tore \**(\d{3},\d{3})',l)
    rk=re.search(r'rank (\d+) of ([\d,]+)',l); g=re.search(r'gold (\d{3},\d{3})',l); b=re.search(r'bronze (\d{3},\d{3})',l)
    if s and rk:
        t=datetime.datetime(2026,12,int(m[1]),int(m[2]),int(m[3]))
        rows.append((t,int(s[1].replace(',','')),int(st[1].replace(',','')) if st else None,int(rk[1]),int(rk[2].replace(',','')),int(g[1].replace(',','')) if g else None,int(b[1].replace(',','')) if b else None))
z=zipfile.ZipFile(R+'/research/round18/newpub/dl/ds_gp/ds.zip')
pub=[]
for l in z.read('public_history_ts.csv').decode().splitlines()[1:]:
    a,b=l.split(',')
    if not b: continue
    pub.append((datetime.datetime.strptime(a,'%Y-%m-%d %H:%M')-datetime.timedelta(hours=9),int(b)))
pt=[p[0] for p in pub]
def pubat(t):
    i=bisect.bisect_right(pt,t)-1; return pub[i][1]
out=[]
for t,s,st,rk,n,g,b in rows:
    p=pubat(t); out.append(dict(t=t.isoformat(),silver=s,store=st,rank=rk,teams=n,gold=g,bronze=b,public=p))
    print(t.strftime('%d %H:%M'),'silver',s,'store',st,'pub',p,'pub-silver',p-s,'pub-store',(p-st) if st else None,'silver-store',(s-st) if st else None,'gold',g,'bronze',b,'pub-bronze',(p-b) if b else None,'teams',n)
json.dump(out,open(R+'/research/round18/newpub/data/silver_series.json','w'))
