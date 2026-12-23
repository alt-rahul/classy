import json,subprocess,sys,collections,csv,os
R='/home/user/classy/elf'
revs=[l.split() for l in open(R+'/research/round17/forensics/data/revs.txt')]
revs=[(h,t) for h,t in revs if t>='2026-12-16'][::-1]
fam={}
for r in csv.DictReader(open(R+'/kaggle/families.csv')): fam[r.get('puzzle') or r.get('id') or list(r.values())[0]]=r
def load(h): return json.loads(subprocess.check_output(['git','-C',R,'show',h+':elf/store/best.json']))
prev=None;events=[]
for h,t in revs:
    b=load(h)
    if prev:
        for k,v in b.items():
            d=prev[k]['len']-v['len']
            if d>0: events.append((t,h,k,prev[k]['len'],v['len'],v['tag']))
    prev=b
json.dump(events,open(R+'/research/round17/forensics/data/events.json','w'))
print(len(events),sum(e[3]-e[4] for e in events))
