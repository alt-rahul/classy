# public repeat hazard from the fleet log 'fresh: N puzzles changed since last look (ids)' lines (hourly looks)
import re,time,calendar,collections,sys,json
sys.path.insert(0,'kaggle'); sys.path.insert(0,'src')
import queues,common
P={p.id:p for p in common.load_puzzles()}; fam=queues.families()
ev=collections.defaultdict(list); looks=[]
for l in open('store/logs/kaggle_fleet.out'):
    m=re.match(r'- (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) UTC fresh: (\d+) puzzles changed since last look \(([^)]*)\)',l)
    if not m: continue
    t=calendar.timegm(time.strptime(m.group(1),'%Y-%m-%d %H:%M:%S')); n=int(m.group(2))
    ids=[x for x in m.group(3).replace('...','').split(',') if x]
    looks.append((t,n,len(ids)))
    if n>12: continue   # truncated list (mass merges)
    for k in ids: ev[k].append(t)
t0=calendar.timegm(time.strptime('2026-12-07 02:30:00','%Y-%m-%d %H:%M:%S')); t1=max(t for t,_,_ in looks)
print('looks',len(looks),'truncated',sum(1 for t,n,m in looks if n>12),'span h since 12-07 02:30: %.1f'%((t1-t0)/3600))
cl=lambda k: queues.pclass(P[k],fam.get(k))
E=[(t,k) for k,ts in ev.items() for t in ts if t>=t0]
print('events',len(E),collections.Counter(cl(k) for t,k in E),'puzzles',len({k for t,k in E}))
# repeat: for each event with >= H hours of follow-up, was there another event on the same puzzle within H h
for H in (6,12,24):
    n=r=0
    for t,k in E:
        if cl(k)!='rand' or t+H*3600>t1: continue
        n+=1; r+=any(t<u<=t+H*3600 for u in ev[k])
    print('rand: repeat within %2d h: %d of %d = %.2f'%(H,r,n,r/max(n,1)))
nr=sum(1 for k in P if cl(k)=='rand'); days=(t1-t0)/86400
print('rand base hazard per puzzle-day %.3f (events %d / %d puzzles / %.2f d)'%(sum(1 for t,k in E if cl(k)=='rand')/nr/days, sum(1 for t,k in E if cl(k)=='rand'),nr,days))
st=json.load(open('store/best.json'))
b=collections.Counter()
for t,k in E:
    if cl(k)=='rand': b[min(st[k]['len']//50*50,250)]+=1
tot=collections.Counter(min(st[k]['len']//50*50,250) for k in P if cl(k)=='rand')
print('rand events by length band (events / puzzles):',[(x,b[x],tot[x]) for x in sorted(tot)])
c=collections.Counter(len(ts) for k,ts in ev.items() if cl(k)=='rand' and any(t>=t0 for t in ts))
print('rand puzzles by number of events since t0',sorted(c.items()))
