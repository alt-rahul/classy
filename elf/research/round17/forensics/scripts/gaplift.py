import json,zipfile,csv,io,glob,calendar,time,collections
R='/home/user/classy/elf'; F=R+'/research/round17/forensics/'
pub={'pawekonrad':'2026-12-12T13:22','yashashmathur01':'2026-12-16T17:16','liuzewen123':'2026-12-19T03:39','shengxianzheng':'2026-12-20T09:10','mfurkanyumsak':'2026-12-21T06:38','englishpatient':'2026-12-22T03:32'}
L={}
for who,t in pub.items():
    z=zipfile.ZipFile(F+'dl/len_%s/ds.zip'%who); rows=list(csv.reader(io.StringIO(z.read(z.infolist()[0]).decode('utf-8-sig'))))
    L[who]=(calendar.timegm(time.strptime(t,'%Y-%m-%dT%H:%M')),{r[0]:int(r[1]) for r in rows[1:] if r[1].isdigit()})
ps=json.load(open(R+'/research/round16/r8fresh/data/passes2.json'))
c=collections.defaultdict(lambda:[0,0,0,0.0])
for p in ps:
    if not p.get('done'): continue
    t=int(p['tag'].split('_')[1]); best=min([d.get(p['k'],10**9) for tt,d in L.values() if tt<t] or [10**9])
    g='gap' if best<p['record'] else 'nogap'
    cell='in' if p.get('ipt',9)<5 else 'out'
    for key in [(g,'all'),(g,cell)]:
        x=c[key]; x[0]+=1; x[1]+=bool(p['gained']); x[2]+=p['gain'] or 0; x[3]+=p['cpu'] or 0
for k in sorted(c): n,h,g,cpu=c[k]; print(k,'passes',n,'hits',h,'(%.0f%%)'%(100*h/n),'gain',g,'cpu-h %.0f'%cpu,'gain/cpu-h %.3f'%(g/cpu if cpu else 0))
