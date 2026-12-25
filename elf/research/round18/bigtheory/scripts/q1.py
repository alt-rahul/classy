import json, time, collections
ch=json.load(open('data/changes.json')); rec=json.load(open('data/rec.json'))
g=json.load(open('/home/user/classy/elf/research/round17/forensics/data/gaps.json'))
now=max(x[0] for c in ch.values() for x in c)
def cls(n): return '200-224' if 200<=n<225 else '225-249' if 225<=n<250 else '250+' if n>=250 else '175-199' if n>=175 else '150-174' if n>=150 else '125-149' if n>=125 else '<125'
D=lambda t: time.strftime('%d%b',time.gmtime(t))
def src(tag):
    if tag.startswith('pub:'): return 'pub:'+tag[4:].split('/')[0]
    return 'own:'+tag.split('@')[-1][:14]
# gains by class and day since 10 Dec
days=sorted({D(x[0]) for c in ch.values() for x in c if x[0]>now-16*86400}, key=lambda s: time.strptime(s+'2026','%d%b%Y'))
tab=collections.defaultdict(lambda: collections.Counter()); srcs=collections.defaultdict(collections.Counter); nch=collections.defaultdict(collections.Counter)
for k,c in ch.items():
    cl=cls(rec[k]['len'])
    for i in range(1,len(c)):
        if c[i][0]>now-16*86400:
            tab[cl][D(c[i][0])]+=c[i-1][2]-c[i][2]; srcs[cl][src(c[i][3])]+=c[i-1][2]-c[i][2]; nch[cl][D(c[i][0])]+=1
N=collections.Counter(cls(rec[k]['len']) for k in rec); tot=collections.Counter()
for k in rec: tot[cls(rec[k]['len'])]+=rec[k]['len']
print('instructions removed per day by class (current length class); last 16 days')
print('%-8s %4s %6s '%('class','n','instr')+' '.join('%5s'%d for d in days)+'   sum  per1000instr/day(last7)')
for cl in ['<125','125-149','150-174','175-199','200-224','225-249','250+']:
    l7=sum(tab[cl][d] for d in days[-7:])
    print('%-8s %4d %6d '%(cl,N[cl],tot[cl])+' '.join('%5d'%tab[cl][d] for d in days)+' %5d  %.2f'%(sum(tab[cl].values()),1000*l7/7/tot[cl]))
print()
for cl in ['150-174','175-199','200-224','225-249','250+']:
    print(cl,'sources last 16 d:',', '.join('%s %d'%x for x in srcs[cl].most_common(9)))
# whole-history relative drop: first public-era length vs now
print()
for d0 in [20,14,7,3]:
    t0=now-d0*86400; r=collections.defaultdict(lambda:[0,0,0,0])
    for k,c in ch.items():
        cl=cls(rec[k]['len']); a=[x[2] for x in c if x[0]<=t0]
        if not a: continue
        r[cl][0]+=min(a); r[cl][1]+=rec[k]['len']; r[cl][2]+=1; r[cl][3]+= rec[k]['len']<min(a)
    print('last %d days: '%d0+'; '.join('%s -%.2f%% (%d of %d puzzles moved)'%(cl,100*(v[0]-v[1])/v[0],v[3],v[2]) for cl,v in sorted(r.items())))
# gaps
print(); gg=collections.defaultdict(list)
for k,b in g['best'].items(): gg[cls(rec[k]['len'])].append(rec[k]['len']-b)
for cl,v in sorted(gg.items()): print('published-best gaps now, class',cl,'n',len(v),'sum remaining',sum(max(0,x) for x in v),'list',sorted(v))
# ipt and age of record
print()
for cl in ['125-149','150-174','175-199','200-224','225-249','250+']:
    ks=[k for k in rec if cls(rec[k]['len'])==cl]
    age=sorted((now-ch[k][-1][0])/86400 for k in ks)
    print(cl,'n',len(ks),'ipt %.2f'%(sum(rec[k]['len'] for k in ks)/sum(rec[k]['nt'] for k in ks)),'record age d: median %.1f, <3d %d, >14d %d'%(age[len(age)//2],sum(a<3 for a in age),sum(a>14 for a in age)),
      'changes per puzzle (all history) %.1f'%(sum(len(ch[k])-1 for k in ks)/len(ks)))
