# read-only replay of kaggle/queues.build_tasks for the 5 CPU slots as the fleet launches them (first slot takes its
# puzzles, later slots see them as busy). Prints planned CPU-h by queue per slot. Nothing is saved.
import json,sys,copy,collections,random
sys.path.insert(0,'kaggle'); sys.path.insert(0,'src')
import queues,common
P={p.id:p for p in common.load_puzzles()}
st=common.load_store()
cfg=json.load(open('kaggle/fleet_config.json'))
s=json.load(open('store/kaggle_state.json'))
def run(pc,label,budgets=(39600,39600,14400,14400,14400)):
    busy=set(); busy_lid=set(); tot=collections.Counter(); print(label)
    ss=copy.deepcopy(s)
    for i,b in enumerate(budgets):
        tasks,progs,lins,fu=queues.build_tasks(pc,ss,st,P,busy,busy_lid,b,rng=random.Random(i))
        for k in fu: ss['fresh'].pop(k,None)
        q=collections.Counter(); 
        for t in tasks: q[t['q']]+=t['secs']/3600
        cap=b*4/3600; plan=sum(q.values())
        # the runner cycles the list until the budget is used: realised share = planned share
        real={a:round(v/plan*cap,1) for a,v in q.items()} if plan else {}
        for a,v in real.items(): tot[a]+=v
        print('  slot c%02d budget %4.1f h cap %5.1f CPU-h: %3d tasks on %3d puzzles, planned %5.1f CPU-h; realised CPU-h by queue %s'%(
            i+1,b/3600,cap,len(tasks),len({t['k'] for t in tasks}),plan,dict(sorted(real.items()))))
        busy|={t['k'] for t in tasks}; busy_lid|={t['lid'] for t in tasks if t.get('lid')}
    T=sum(tot.values()); print('  fleet CPU-h per launch round by queue:',{a:'%.0f (%.0f%%)'%(v,100*v/T) for a,v in sorted(tot.items(),key=lambda x:-x[1])})
pc=dict(cfg['profiles']['tasks']); pc['workers']=4
run(pc,'CURRENT profile tasks')
