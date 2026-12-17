# Convergence check on the smallest random-like puzzles: run the public walk engine (triwalk) from older, longer
# programs and from the current frontier program; report the end length against the store.
import sys, json, subprocess
sys.path.insert(0,'/home/user/classy/elf/research/round15/shapes/src')
from elfio import *
P={p.id:p for p in load_puzzles()}; cur=load_store()
D='/home/user/classy/elf/research/round14/frontier/data/'
srcs={'531':json.load(open(D+'store_531da57.json')),'1d3':json.load(open(D+'store_1d32806.json')),'cur':cur}
ids=sys.argv[1].split(','); secs=float(sys.argv[2]); out=open(HERE+'/out/walkconv.jsonl','a')
for k in ids:
    p=P[k]
    for nm,s in srcs.items():
        prog=s[k]['prog']; L0=len(prog)
        if nm!='cur' and L0==cur[k]['len']: continue
        for seed in (1,2):
            r=subprocess.run(['nice','-n','10',TW,'--time','%g'%secs,'--seed',str(seed),'--rb','0.85','--deep','0.4','--pu0','0.02','--pu1','0.0005'],input=enc_elf(p,prog),capture_output=True,text=True)
            new=parse_elf(r.stdout); L1=L0
            if new and len(new)<L0 and check(p,new) is None: L1=len(new)
            rec={'id':k,'src':nm,'seed':seed,'start':L0,'end':L1,'store':cur[k]['len']}
            if L1<cur[k]['len']: rec['prog']=new
            out.write(json.dumps(rec)+'\n'); out.flush(); print({a:b for a,b in rec.items() if a!='prog'},flush=True)
