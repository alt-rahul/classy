"""Improvement events of store/best.json before 9 Dec (all earlier history). Output runs/events_old.jsonl"""
import subprocess, json, os
ROOT='/home/user/classy/elf'
OUT=os.path.join(ROOT,'research/round19/moves/runs/events_old.jsonl')
log=subprocess.check_output(['git','-C',ROOT,'log','--format=%H %aI','--','store/best.json'],text=True).split('\n')
commits=[l.split() for l in log if l][::-1]
prev=None; n=0
with open(OUT,'w') as f:
    for h,d in commits:
        if d[:10] >= '2026-12-09': break
        try: cur=json.loads(subprocess.check_output(['git','-C',ROOT,'show',h+':elf/store/best.json']))
        except Exception as e: print('skip',h,e); continue
        if prev is not None:
            for pid,rec in cur.items():
                o=prev.get(pid)
                if o and rec['len']<o['len'] and o['len']>=60:
                    f.write(json.dumps({'pid':pid,'commit':h[:7],'date':d,'prev_date':prevd,'old':o,'new':rec},separators=(',',':'))+'\n'); n+=1
        prev=cur; prevd=d
print(n)
