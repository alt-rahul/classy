import json,subprocess,sys,collections
R='/home/user/classy'
D=R+'/elf/research/round18/newpub/data'
revs=[l.split() for l in open(D+'/revs.txt')][::-1]
def load(h): return json.loads(subprocess.check_output(['git','-C',R,'show',h+':elf/store/best.json']))
prev=None;events=[]
for h,t in revs:
    b=load(h)
    if prev and t>='2026-12-23T16:45':
        for k,v in b.items():
            d=prev[k]['len']-v['len']
            if d>0: events.append((t,h,k,prev[k]['len'],v['len'],v.get('tag','')))
    prev=b
json.dump(events,open(D+'/events.json','w'))
print(len(events),sum(e[3]-e[4] for e in events))
def band(n): return '<150' if n<150 else ('150-199' if n<200 else '200+')
def src(tag):
    if tag.startswith('pubnb:'): return 'nb:'+'/'.join(tag[6:].split('/')[:2])
    if tag.startswith('pub:'): return tag[4:].split('/')[0]+'/'+tag[4:].split('/')[1] if tag.count('/')>1 else tag[4:].split('/')[0]
    return 'OWN:'+tag.split(':')[0][:20]
tab=collections.defaultdict(lambda: collections.Counter())
days=collections.defaultdict(lambda: collections.Counter())
for t,h,k,a,b,tag in events:
    tab[src(tag)][band(a)]+=a-b; tab[src(tag)]['n']+=1
    days[src(tag)][t[8:10]]+=a-b
for s,c in sorted(tab.items(),key=lambda x:-sum(v for k,v in x[1].items() if k!='n')):
    print(f"{s:60s} <150 {c['<150']:3d} 150-199 {c['150-199']:3d} 200+ {c['200+']:3d} events {c['n']:3d}  days {dict(days[s])}")
for e in events: print(*e)
