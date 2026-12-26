from lib import *
import statistics, collections
# dup targets
allT=collections.defaultdict(list)
for pid,p in P.items():
    for t in p.targets: allT[t].append(pid)
d=[(t,v) for t,v in allT.items() if len(v)>1]
print('dups: max target', max(t for t,_ in d), 'any in 151+:', sum(1 for t,v in d if any(S[x]['len']>=151 for x in v)))
# n_eff model: L = T*(b/log2(n_eff) ) - T  => log2(n_eff) = b*T/(L+T)   (zero-overhead tree model, k+1 leaves per target)
rows=[]
for pid,p in P.items():
    L=S[pid]['len']; T=len(p.targets)
    if L>=151 and L/T>=5:
        B=sum(math.log2(t) for t in p.targets)
        rows.append((L,T,B,B/L,B/(L+T)))
for lo,hi in ((151,175),(176,200),(201,230),(231,400)):
    r=[x for x in rows if lo<=x[0]<=hi]
    L=statistics.mean(x[0] for x in r); T=statistics.mean(x[1] for x in r)
    bpi=statistics.mean(x[3] for x in r); lg=statistics.mean(x[4] for x in r)
    cb=statistics.mean(math.log2(x[0])+2.44 for x in r)
    # leaders: L*(1-s) => n_eff
    out=[]
    for s in (0.033,0.058,0.068):
        lg2=statistics.mean(x[2]/(x[0]*(1-s)+x[1]) for x in r)
        out.append('%.0f'%(2**lg2))
    print(lo,hi,'n',len(r),'L %.0f T %.1f bits/instr %.2f  counting-cap %.2f (%.0f%%)  n_eff %.0f  of L %.0f%%  leaders n_eff'%(L,T,bpi,cb,100*bpi/cb,2**lg,100*2**lg/L),out)
