import json, collections, statistics as st, zipfile, csv, io
B='/home/user/classy/elf/research/round19/moves/runs/'
F='/home/user/classy/elf/research/round17/forensics/'
def rd(zp,n): return {r['id']:r for r in csv.DictReader(io.StringIO(zipfile.ZipFile(F+zp).read(n).decode('utf-8-sig')))}
try: az=rd('dl/azusa_ds/ds.zip','sources.csv')
except Exception as ex: az={}; print('no azusa',ex)
E=[json.loads(l) for l in open(B+'classified2.jsonl')]
def src(e):
    s=e['src'] or ''
    if not s and az and e['pid'] in az and int(az[e['pid']]['instructions'])<=e['new_len']<int(az[e['pid']]['baseline_instructions']) and '2026-12-22T18'<=e['date']<'2026-12-23T12': return 'azusa'
    s=s or e['tag']
    for k,n in [('goodpjw','goodpjw'),('moranzavdi','moranzavdi'),('liuyfu','liuyfu'),('ozertuu','ozertuu(cosmorin)'),('fleongg','fleongg/slowcool'),('slowcool','fleongg/slowcool'),('alexchilton','alexchilton'),('sefacicek','sefacicek'),('viktorbarbarich','viktorbarbarich')]:
        if k in s: return n
    return 'others'
def band(n): return '100-149' if n<150 else '150-199' if n<200 else '200+'
def cls(e):
    g=e['old_len']-e['new_len']
    d=[x for x in e['direct'] if -x['delta']>=g]
    if d: return 'A single', min(d,key=lambda x:x['depth'])
    cum=0; nlat=0; nup=0; mxup=0
    for i,(ist,c,rem,dl,bits) in enumerate(e['path']):
        cum+=dl; nup+=dl>0; nlat+=dl==0; mxup=max(mxup,cum)
        if cum<=-g:
            n=i+1
            if nup==0 and nlat==0: return 'B several singles', n
            if nup==0: return ('C laterals(<=5)+single' if n<=6 else 'D lateral walk+single'), n
            return ('E joint (uphill), <=6 steps' if n<=6 else 'F reshuffle'), n
    return 'G other', None
cs=['A single','B several singles','C laterals(<=5)+single','D lateral walk+single','E joint (uphill), <=6 steps','F reshuffle','G other']
N=collections.Counter(); G=collections.Counter(); T=collections.defaultdict(collections.Counter)
strict=collections.defaultdict(collections.Counter); nsteps=collections.defaultdict(list)
for e in E:
    c,x=cls(e); g=e['old_len']-e['new_len']; N[c]+=1; G[c]+=g
    for k in ('band '+band(e['old_len']), 'src '+src(e)): T[k][c]+=1
    if x is not None and c!='A single': nsteps[c].append(x)
    # strict steps on the path up to the point where the gain is reached
    if c!='G other':
        if c=='A single': strict['all'][(x['depth'],x['removed'])]+=1; strict[band(e['old_len'])][x['depth']]+=1; strict['src '+src(e)][x['depth']]+=1; strict['root is target'][x['is_target']]+=1
        else:
            cum=0
            for ist,cc,rem,dl,bits in e['path']:
                cum+=dl
                if dl<0: strict['all'][(cc,rem)]+=1; strict[band(e['old_len'])][cc]+=1; strict['src '+src(e)][cc]+=1; strict['root is target'][ist]+=1
                if cum<=-g: break
print('events',len(E),'gain',sum(e['old_len']-e['new_len'] for e in E))
print('%-26s'%'',*['%5s'%c[0] for c in cs],' n')
print('%-26s'%'events',*['%5d'%N[c] for c in cs]); print('%-26s'%'gain',*['%5d'%G[c] for c in cs])
for k in sorted(T): print('%-26s'%k,*['%5d'%T[k][c] for c in cs],'%4d'%sum(T[k].values()))
for c in nsteps: print(c,'steps median',st.median(nsteps[c]),'max',max(nsteps[c]))
for k in sorted(strict): print('strict steps',k,sorted(strict[k].items()))
print('median values changed per event: added',st.median(e['added'] for e in E),'recipes changed',st.median(e['redef'] for e in E))
dl=collections.Counter(); 
for e in E:
    for x in e['direct']:
        if x['delta']<0: dl[(x['depth'],x['removed'],x['is_target'])]+=1
print('direct strict options on the real old program',sorted(dl.items()),'events with one',sum(1 for e in E if any(x['delta']<0 for x in e['direct'])))
print('direct laterals per event',st.mean(sum(1 for x in e['direct'] if x['delta']==0) for e in E), 'depth',sorted(collections.Counter(min(x['depth'],8) for e in E for x in e['direct'] if x['delta']==0).items()))
print('end_len-new_len',sorted(collections.Counter(min(e['end_len']-e['new_len'],5) for e in E).items()))
print('---- clean subset: classes A, C, D (no uphill step needed)')
S2=collections.defaultdict(collections.Counter); lat=collections.Counter(); tg=collections.Counter(); bits=collections.Counter()
for e in E:
    c,x=cls(e); g=e['old_len']-e['new_len']
    if c[0] not in 'ACD': continue
    if c[0]=='A': rows=[(x['is_target'],x['depth'],x['removed'],x['delta'],x['bits'])]
    else: rows=e['path']
    cum=0
    for ist,cc,rem,dl,b in rows:
        cum+=dl
        if dl<0:
            for k in ('all','band '+band(e['old_len']),'src '+src(e)): S2[k][cc]+=1
            S2['(depth,removed)'][(cc,rem)]+=1; tg[bool(ist)]+=1; bits[b//10*10]+=1
        else: lat[min(cc,8)]+=1
        if cum<=-g: break
for k in sorted(S2, key=str): print('  ',k,sorted(S2[k].items()))
print('   root is a target',dict(tg),'root bits',sorted(bits.items())); print('   laterals by depth',sorted(lat.items()))
print('---- gain by source and band (instructions), 11-25 Dec, programs of 100+')
SB=collections.defaultdict(collections.Counter)
for e in E: SB[src(e)][band(e['old_len'])]+=e['old_len']-e['new_len']; SB['ALL'][band(e['old_len'])]+=e['old_len']-e['new_len']
for k in sorted(SB,key=lambda k:-sum(SB[k].values())): print('   %-20s'%k,[SB[k][b] for b in ('100-149','150-199','200+')],sum(SB[k].values()))
days=collections.Counter()
for e in E:
    if e['date'][:10]>='2026-12-23': days[(e['date'][:10],src(e))]+=e['old_len']-e['new_len']
print(sorted(days.items()))
