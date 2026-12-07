# does the regression residual (frontier length vs simple puzzle features) predict later frontier gains?
# positive control built in: residual at snapshot A vs observed drop A -> B.
from lib import *
import numpy as np
S=json.load(open('snaps.json'))
ps=load('scored')
def cls(p):
    t=p.t
    if len(t)<20: return 'small'
    if p.fam=='independent': return 'indep%d'%len(str(max(t)))
    c=collections.Counter(len(str(x)) for x in t)
    ml=any(c.get(k,0)>=12 for k in (12,15,18))
    return p.fam+('-mixedlike' if ml else '-pure')
G=collections.defaultdict(list)
for p in ps: G[cls(p)].append(p)
def feats(p):
    b=[math.log2(x) for x in p.t]
    return [1,len(p.t),sum(b),sum(x*x for x in b)/50,len(p.sv),math.log2(max(p.sv)+1),math.log2(min(p.sv)+1)]
tot_est=0
print('%-22s %4s %6s | A=20Nov: sd(res) corr(res,drop A->now) slope | A=27Nov: sd corr slope | now: sd  sum(pos res) est.slack'%('class','n','now'))
for c,L in sorted(G.items()):
    if len(L)<30 or c=='small': continue
    X=np.array([feats(p) for p in L],float)
    row=[]
    res={}
    for sn in ('20Nov','27Nov','now'):
        y=np.array([S[sn][p.id] for p in L],float)
        beta=np.linalg.lstsq(X,y,rcond=None)[0];r=y-X@beta;res[sn]=r
    out='%-22s %4d %6d |'%(c,len(L),sum(S['now'][p.id] for p in L))
    slopes=[]
    for sn in ('20Nov','27Nov'):
        y0=np.array([S[sn][p.id] for p in L],float);y1=np.array([S['now'][p.id] for p in L],float)
        drop=y0-y1; r=res[sn]
        cc=np.corrcoef(r,drop)[0,1]; sl=np.polyfit(r,drop,1)[0]
        slopes.append(sl)
        out+=' %5.1f %5.2f %5.2f |'%(r.std(),cc,sl)
    r=res['now'];pos=r[r>0].sum()
    est=pos*max(0,slopes[1])
    tot_est+=est
    out+=' %5.1f %6.0f %6.0f'%(r.std(),pos,est)
    print(out)
    # top residual puzzles now
    idx=np.argsort(-r)[:5]
    print('     top now-residuals:',[(L[i].id,int(S['now'][L[i].id]),round(float(r[i]),1)) for i in idx])
print('sum est slack (pos residual x 27Nov slope)',round(tot_est))
