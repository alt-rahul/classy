import glob,re,collections,pickle,statistics as st,sys
seed=([a for a in sys.argv[1:] if a.isdigit()] or ['1'])[0]
meta={}
for f in glob.glob('data/gk/meta_*.pkl'): meta.update(pickle.load(open(f,'rb')))
R=collections.defaultdict(dict)
for f in glob.glob('out/gk_*_s%s.log'%seed):
    m=re.match(r'out/gk_(\d+)_(\w+)_s',f); i=int(m.group(1)); a=m.group(2); t=open(f).read()
    fin=re.findall(r'(\d+) -> (\d+)\n',t)
    if not fin: continue
    d=dict(win=int(fin[-1][0])-int(fin[-1][1]))
    g=re.search(r'GK \S+ g (\d+) minAlive (\d+) tDead (\S+) kicks (\d+) bottom (-?\d+)',t)
    if g: d.update(g=int(g.group(1)),alive=int(g.group(2)),tdead=float(g.group(3)),bottom=int(g.group(5)))
    R[i][a]=d
full=[i for i in sorted(R) if len(R[i])==5]; print({i:sorted(R[i]) for i in R} if not full else "")
print('steps complete',len(full))
for a in ('oracle','blob','cone','random','stock'):
    rows=[R[i][a] for i in full]
    s='%-7s wins %2d/%d (instr %d)'%(a,sum(r['win']>0 for r in rows),len(rows),sum(r['win'] for r in rows))
    if a!='stock':
        dead=[r for r in rows if r['alive']==0]
        s+=' | group fully removed %2d/%d, removed share %.2f, bottom after removal: %s, bottom<=0: %d'%(len(dead),len(rows),1-sum(r['alive'] for r in rows)/sum(r['g'] for r in rows),sorted(collections.Counter(r['bottom'] for r in dead).items()),sum(r['bottom']<=0 for r in dead))
    print(s)
if '-v' in sys.argv:
    for i in full: print(i,meta[i]['pid'],meta[i]['g'],{a:(d['win'],d.get('alive'),d.get('bottom')) for a,d in R[i].items()})
