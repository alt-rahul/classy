"""Extract every improvement event from the git history of store/best.json since a date.
Output: runs/events.jsonl  one line per (puzzle, commit) where len dropped."""
import subprocess, json, sys, os
ROOT='/home/user/classy/elf'
OUT=os.path.join(ROOT,'research/round19/moves/runs/events.jsonl')
since=sys.argv[1] if len(sys.argv)>1 else '2026-12-09'
log=subprocess.check_output(['git','-C',ROOT,'log','--format=%H %aI','--','store/best.json'],text=True).split('\n')
commits=[l.split() for l in log if l][::-1]
prev=None; n=0
with open(OUT,'w') as f:
    for h,d in commits:
        if d[:10] < since and not (prev is None):
            pass
        if d[:10] < '2026-12-09': 
            last_old=(h,d); continue
        if prev is None:
            prev=json.loads(subprocess.check_output(['git','-C',ROOT,'show',last_old[0]+':elf/store/best.json']))
            prevd=last_old[1]
        cur=json.loads(subprocess.check_output(['git','-C',ROOT,'show',h+':elf/store/best.json']))
        for pid,rec in cur.items():
            o=prev.get(pid)
            if o and rec['len']<o['len']:
                f.write(json.dumps({'pid':pid,'commit':h[:7],'date':d,'prev_date':prevd,'old':o,'new':rec},separators=(',',':'))+'\n'); n+=1
        prev=cur; prevd=d
print(n)
