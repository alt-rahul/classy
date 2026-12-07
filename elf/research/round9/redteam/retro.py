# retrospective control: per-family drop of the store between git snapshots
import json,subprocess,sys,collections,csv,math
sys.path.insert(0,'/home/user/classy/elf/src')
csv.field_size_limit(10**9)
R='/home/user/classy/elf'
fam=json.load(open(R+'/research/round4/beyond/fam.json'))
P={r['id']:r for r in csv.DictReader(open(R+'/data/puzzles.csv'))}
def cls(i):
    t=json.loads(P[i]['targets']); f=fam[i]
    if f=='independent': return 'indep%d'%len(str(max(t)))
    # mixed-like: >=12 targets in one 12/15/18 decade
    c=collections.Counter(len(str(x)) for x in t)
    ml=any(c.get(k,0)>=12 for k in (12,15,18))
    if len(t)<20: return 'small(<20t)'
    return f+('-mixedlike' if ml else '-pure')
snaps=[('bd31540','20Nov'),('667991c','27Nov'),('HEAD','now')]
S={}
for h,n in snaps:
    if h=='HEAD': d=json.load(open(R+'/store/best.json'))
    else: d=json.loads(subprocess.check_output(['git','-C',R,'show',h+':./store/best.json']))
    S[n]={k:v['len'] for k,v in d.items()}
    print(n,sum(S[n].values()))
agg=collections.defaultdict(lambda:[0,0,0,0,0,0])
for i in P:
    c=cls(i);a=agg[c];a[0]+=1;a[1]+=len(json.loads(P[i]['targets']))
    for j,(h,n) in enumerate(snaps): a[2+j]+=S[n][i]
    a[5]+= S['now'][i]<S['20Nov'][i]
print('%-24s %4s %6s %7s %7s %7s %7s %7s %5s'%('class','n','tgts','20Nov','27Nov','now','d20-27','d27-now','nimp'))
for c,a in sorted(agg.items()):
    print('%-24s %4d %6d %7d %7d %7d %6.2f%% %6.2f%% %5d  now/t %.2f'%(c,a[0],a[1],a[2],a[3],a[4],100*(a[3]/a[2]-1),100*(a[4]/a[3]-1),a[5],a[4]/a[1]))
json.dump(S,open('snaps.json','w'))
