import json, collections, sys
B='/home/user/classy/elf/research/round19/moves/runs/'
ev=[json.loads(l) for l in open(B+'classified.jsonl')]
def cls(e):
    g=e['old_len']-e['new_len']
    d=[x for x in e['direct'] if -x['delta']>=g]
    if d:
        b=min(d,key=lambda x:x['depth']); return 'single', b
    d1=[x for x in e['direct'] if x['delta']<0]
    # path analysis
    cum=0; mx=0; nlat=0; nup=0; reached=None
    for i,(ti,c,rem,dl) in enumerate(e['path']):
        cum+=dl; 
        if dl>0: nup+=1
        if dl==0: nlat+=1
        mx=max(mx,cum)
        if cum<=-g and reached is None: reached=(i+1,mx,nlat,nup); break
    if reached:
        n,mx,nlat,nup=reached
        if nup==0 and nlat==0: return 'multi-single', n
        if nup==0: return 'lateral+single', n
        if n<=4: return 'shared(uphill,<=4 targets)', n
        return 'reshuffle', n
    return 'other', None
def band(n): return '100-149' if n<150 else '150-199' if n<200 else '200+'
def srcname(e):
    s=e['src'] or e['tag']
    for k in ['goodpjw','moranzavdi','takuyakataiwa','azusa','liuyfu','ozertuu','fleongg','alexchilton','sefacicek','viktorbarbarich','deepios','eldlabl0','royalacecat','slowcool','ishankarnick','peer:']:
        if k in s: return k
    return 'others'
if __name__=='__main__':
    since=sys.argv[1] if len(sys.argv)>1 else '2026-12-11'
    E=[e for e in ev if e['date'][:10]>=since and e['old_len']>=100]
    print('events',len(E),'gain',sum(e['old_len']-e['new_len'] for e in E), 'valuelen mismatch', sum(1 for e in E if e['vo']!=e['old_len'] or e['vn']!=e['new_len']))
    T=collections.defaultdict(lambda: collections.Counter()); G=collections.Counter(); N=collections.Counter()
    dep=collections.defaultdict(collections.Counter)
    for e in E:
        c,x=cls(e); g=e['old_len']-e['new_len']
        N[c]+=1; G[c]+=g
        T['band '+band(e['old_len'])][c]+=1; T['src '+srcname(e)][c]+=1
        T['day '+e['date'][:10]][c]+=1
        T['gain %d'%min(g,4)][c]+=1
        if c=='single': dep['all'][x['depth']]+=1; dep[band(e['old_len'])][x['depth']]+=1; dep['src '+srcname(e)][x['depth']]+=1
    cs=['single','multi-single','lateral+single','shared(uphill,<=4 targets)','reshuffle','other']
    print('%-22s'%'', *['%8s'%c[:8] for c in cs])
    print('%-22s'%'ALL events', *['%8d'%N[c] for c in cs]); print('%-22s'%'ALL gain', *['%8d'%G[c] for c in cs])
    for k in sorted(T): print('%-22s'%k, *['%8d'%T[k][c] for c in cs])
    print('depth distribution of single:')
    for k in sorted(dep): print('  %-18s'%k, dict(sorted(dep[k].items())))
    import statistics as st
    for c in cs:
        X=[e for e in E if cls(e)[0]==c]
        if X: print(c,'median added',st.median(e['added'] for e in X),'removed',st.median(e['removed'] for e in X),'redef',st.median(e['redef'] for e in X))
    S=[cls(e)[1] for e in E if cls(e)[0]=='single']
    print('single: pool median',st.median(x['pool'] for x in S),'removed dist',dict(sorted(collections.Counter(x['removed'] for x in S).items())),'excl dist',dict(sorted(collections.Counter(x['excl'] for x in S).items())))
    print('shapes',collections.Counter(x['shape'] for x in S).most_common(25))
    print('nleaf',dict(sorted(collections.Counter(x['nleaf'] for x in S).items())))
