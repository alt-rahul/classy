import sys; sys.path.insert(0,'src')
import pandas as pd, numpy as np
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
from casmi import va
S='scripts/class3_probes/_out/'
p=pd.read_parquet(S+'tt_pairs.parquet'); p=p[(p.cos>=0.6)&p.edit]
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set=='NP-TIMS'].reset_index(drop=True)
def ik(s):
    try: return Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14]
    except Exception: return None
cache={}
def prods(i):
    if i not in cache:
        r=va.seed_products(m.smiles[i])
        cache[i]=r
    return cache[i]
r0=prods(int(p.i.iloc[0])); print(type(r0), (r0.columns.tolist() if hasattr(r0,'columns') else str(r0)[:300]))
res=[]
for r in p.itertuples():
    i,j=int(r.i),int(r.j); out={}
    for a,b in ((i,j),(j,i)):
        pr=prods(a)[0]; Mb=m.mono_mass[b]
        w=[x for x in pr if abs(x[3]-Mb)<Mb*10e-6]
        out[(a,b)]=(len(w), m.ik14[b] in {x[0] for x in w} or m.truth_ik14[b] in {x[0] for x in w})
    res.append(dict(cos=r.cos,tan=r.tan,dm=round(r.dm,4),n_ij=out[(i,j)][0],hit_ij=out[(i,j)][1],n_ji=out[(j,i)][0],hit_ji=out[(j,i)][1]))
o=pd.DataFrame(res)
for thr in (0.6,0.7):
    s=o[o.cos>=thr]
    n=np.r_[s.n_ij,s.n_ji]; h=np.r_[s.hit_ij,s.hit_ji]
    print('cos>=',thr,'directed pairs',len(n),'B is a one-edit product of A:',h.mean().round(3),'| median products of A in B mass window',np.median(n),'| among hits median window',np.median(n[h]) if h.any() else None,' expected top1 if uniform within window',np.mean(np.where(h,1/np.maximum(n,1),0)).round(3))
print(o.sort_values('cos',ascending=False).head(30).to_string())
