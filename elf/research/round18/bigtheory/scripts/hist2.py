import sys, os, json, subprocess
ROOT='/home/user/classy'
ch=json.load(open(ROOT+'/elf/research/round17/scdata/data/changes.json'))
last=max(x[0] for c in ch.values() for x in c)
revs={}
for R in ['HEAD','FETCH_HEAD']:
    for l in subprocess.run(['git','-C',ROOT,'log','--format=%H %ct',R,'--','elf/store/best.json'],capture_output=True,text=True,check=True).stdout.split('\n'):
        if l.strip() and int(l.split()[1])>last-7200: revs[l.split()[0]]=int(l.split()[1])
n=0
for h,t in sorted(revs.items(),key=lambda x:x[1]):
    txt=subprocess.run(['git','-C',ROOT,'show','%s:elf/store/best.json'%h],capture_output=True,text=True).stdout
    try: d=json.loads(txt)
    except ValueError: continue
    n+=1
    for k,v in d.items():
        if not isinstance(v,dict) or 'len' not in v: continue
        c=ch.setdefault(k,[])
        if not c or v['len']<min(x[2] for x in c): c.append([t,h[:7],v['len'],v.get('tag','')])
# working tree store
d=json.load(open(ROOT+'/elf/store/best.json')); import time
for k,v in d.items():
    c=ch[k]
    if v['len']<min(x[2] for x in c): c.append([int(time.time()),'worktree',v['len'],v.get('tag','')])
json.dump(ch,open('data/changes.json','w')); print('added versions',n,'last before',last)
