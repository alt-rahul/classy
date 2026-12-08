# per-kernel stats from store/kaggle_out/*/stats.json (tasks mode): CPU used vs available, arms, timeline, cycles
import json,glob,os,sys,collections
for d in sorted(glob.glob('store/kaggle_out/elf-*')):
    f=os.path.join(d,'stats.json')
    if not os.path.exists(f): continue
    s=json.load(open(f))
    if s.get('mode')!='tasks': continue
    arms=s['arms']; cpu=sum(a['cpu_s'] for a in arms.values()); runs=sum(a['runs'] for a in arms.values())
    w=s.get('workers'); hw=s.get('hw',{})
    el=s['elapsed_s']
    print('%s elapsed %.2f h workers %s cpu %.1f h (%.0f%% of workers*elapsed) runs %d cycle %s pos %s/%s gain %s final %s hw %s'%(
        os.path.basename(d),el/3600,w,cpu/3600,100*cpu/(el*(w if isinstance(w,int) else hw.get('workers',hw.get('ncpu',1)) or 1)) if el else 0,runs,s.get('cycle'),s.get('pos'),s.get('n_tasks'),s.get('gain'),s.get('final'),json.dumps(hw)[:200]))
    for a,v in sorted(arms.items(),key=lambda x:-x[1]['cpu_s']):
        print('    %-24s runs %4d cpu_h %6.1f mean_s %5.0f gain %2d hits %2d lin_gain %3d lin_hits %3d walks %s'%(a,v['runs'],v['cpu_s']/3600,v['cpu_s']/max(1,v['runs']),v['gain'],v['hits'],v['lin_gain'],v.get('lin_hits',0),v.get('walks')))
    if s.get('timeline'): print('    timeline',[(t[0],t[1][-4:],t[2],t[3],t[4]) for t in s['timeline']][:60])
