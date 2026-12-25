import json, collections
p=json.load(open('/home/user/classy/elf/research/round17/scdata/data/passes.json'))
def row(name, ps):
    if not ps: return
    n=len(ps); cpu=sum(x['cpu'] for x in ps); hits=sum(1 for x in ps if x['gain']>0)
    seeds=[s for x in ps for s in x['seeds']]; none=sum(1 for s in seeds if s[1] is None)
    below=sum(1 for x in ps for s in x['seeds'] if s[1] is not None and s[1]<x['rec'])
    print('%-34s n %3d hits %2d kern %3d merged %3d cpu %6.1f  merged/CPUh %.3f  merged/pass %.2f  None %d/%d  seeds below rec at cut %d'%(name,n,hits,sum(x['gain'] for x in ps),sum(x['merged'] for x in ps),cpu,sum(x['merged'] for x in ps)/cpu,sum(x['merged'] for x in ps)/n,none,len(seeds),below))
for lo,hi in [(100,125),(125,150),(150,175),(175,200),(200,400)]:
    c=[x for x in p if lo<=x['rec']<hi]
    row('rec %d-%d all'%(lo,hi),c); row('   first pass',[x for x in c if x['npass']==0]); row('   first pass T3600',[x for x in c if x['npass']==0 and x['T']==3600])
    row('   first pass, day 18-19 Dec',[x for x in c if x['npass']==0 and x['name'] and x['t0']<1797700000])
    for a,b in [(0,3.9),(3.9,5),(5,6),(6,7),(7,99)]:
        row('   ipt %.1f-%.1f'%(a,b),[x for x in c if a<=x['ipt']<b])
print(sorted(set(x['t0'] for x in p))[:1], sorted(set(x['t0'] for x in p))[-1:])
c=[x for x in p if x['ipt']>=6]; row('ipt 6+ all',c); 
for x in c: 
    if x['gain']>0: print('  hit',x['k'],x['rec'],x['ipt'],x['gain'],x['merged'],x['fam'],x['rec_tag'])
