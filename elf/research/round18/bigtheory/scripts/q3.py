import json, csv, collections, time
R='/home/user/classy/elf/'
rec=json.load(open(R+'research/round18/bigtheory/data/rec.json')); ch=json.load(open(R+'research/round18/bigtheory/data/changes.json'))
import sys
fam={r['id']:r.get('fam','?') for r in csv.DictReader(open(sys.argv[1]))}
ps=json.load(open(R+'research/round17/scdata/data/passes.json'))
npass=collections.Counter(x['k'] for x in ps); mg=collections.Counter()
for x in ps: mg[x['k']]+=x['merged']
now=max(x[0] for c in ch.values() for x in c)
import math
def stats(name,ks):
    if len(ks)<1: return
    tot=sum(rec[k]['len'] for k in ks)
    d7=sum(min(x[2] for x in ch[k] if x[0]<=now-7*86400)-rec[k]['len'] for k in ks if any(x[0]<=now-7*86400 for x in ch[k]))
    d20=sum(min(x[2] for x in ch[k] if x[0]<=now-20*86400)-rec[k]['len'] for k in ks if any(x[0]<=now-20*86400 for x in ch[k]))
    div=sum(rec[k]['ops'].get('/',0) for k in ks)/tot; mul=sum(rec[k]['ops'].get('*',0) for k in ks)/tot; sub=sum(rec[k]['ops'].get('-',0) for k in ks)/tot
    print('%-26s n %3d instr %6d ipt %4.2f | ops * %2.0f%% / %2.0f%% - %2.0f%% | peak %4.1f | public drop 7d %.2f%% 20d %.2f%% | sc passes %3d on %3d puzzles merged %2d | log10 L %.1f'%(name,len(ks),tot,tot/sum(rec[k]['nt'] for k in ks),100*mul,100*div,100*sub,sum(rec[k]['peak'] for k in ks)/len(ks),100*d7/tot,100*d20/tot,sum(npass[k] for k in ks),sum(1 for k in ks if npass[k]),sum(mg[k] for k in ks),sum(math.log10(rec[k]['L']) for k in ks)/len(ks)))
for f in sorted(set(fam.values())):
    for lo,hi in [(0,100),(100,150),(150,200),(200,400)]:
        stats('%s %d-%d'%(f,lo,hi),[k for k in rec if fam.get(k)==f and lo<=rec[k]['len']<hi])
print()
for a,b in [(0,3),(3,3.9),(3.9,5),(5,6),(6,7),(7,8),(8,20)]:
    stats('ipt %.1f-%.1f'%(a,b),[k for k in rec if a<=rec[k]['len']/rec[k]['nt']<b])
print()
for a,b in [(0,0.02),(0.02,0.05),(0.05,0.1),(0.1,0.2),(0.2,1)]:
    stats('div share %.2f-%.2f'%(a,b),[k for k in rec if a<=rec[k]['ops'].get('/',0)/rec[k]['len']<b])
for a,b in [(0,6),(6,9),(9,12),(12,15),(15,20)]:
    stats('log10 L %d-%d'%(a,b),[k for k in rec if a<=math.log10(rec[k]['L'])<b])
