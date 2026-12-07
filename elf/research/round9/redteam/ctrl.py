"""Positive control for the round-7 'fresh lineages stall above the frontier' verdict.
Start from the PUBLIC program of 20 Nov (git bd31540) and give it the same triwalk polish the fresh lineage got.
If the old public program does not reach the later frontier either, the round-7 test had no power.
Read-only: never writes the store or lineages."""
import sys, os, json, time, subprocess
R='/home/user/classy/elf'
sys.path.insert(0, R+'/research/round6/replan')
import rp
CFG = ["--cap 1 --T 0.2 --rb 0.6 --deep 0.1", "--cap 1 --T 0.2 --rb 0.85 --deep 0.4"]
old=json.loads(subprocess.check_output(['git','-C',R,'show','bd31540:./store/best.json']))
S=json.load(open('snaps.json'))
def say(s):
    print(time.strftime('%H:%M:%S'),s,flush=True)
def ctrl(pid,chunks,secs):
    p=rp.P[pid];best=[tuple(x) if False else x for x in old[pid]['prog']]
    assert rp.check(p,best) is None
    say('%s CONTROL start=20Nov public %d ; frontier 27Nov %d, now %d'%(pid,len(best),S['27Nov'][pid],S['now'][pid]))
    for k in range(chunks):
        nb=rp.polish(p,best,secs=secs,seed=1000+k+1,cfg=CFG[k%2])
        if len(nb)<len(best): best=nb
        say('%s control after %ds: %d'%(pid,(k+1)*secs,len(best)))
def fresh(pid,seed,secs):
    p=rp.P[pid]
    prog,err,dt=rp.cons(p,[],binary='cons7',seed=seed,tl=600)
    if prog is None: say('cons fail');return
    nb=rp.polish(p,prog,secs=secs,seed=seed*1000+1,cfg=CFG[0])
    say('%s FRESH seed %d cons7 %d -> %d after %ds'%(pid,seed,len(prog),min(len(nb),len(prog)),secs))
for job in sys.argv[1:]:
    a=job.split(':')
    if a[0]=='c': ctrl(a[1],int(a[2]),int(a[3]))
    else: fresh(a[1],int(a[2]),int(a[3]))
