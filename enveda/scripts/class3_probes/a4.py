import sys; sys.path.insert(0,'scripts/class3_probes')
import pandas as pd, numpy as np, itertools
from sug import strip
from rdkit import Chem
from rdkit.Chem.Descriptors import ExactMolWt
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set!='SYN-TIMS']
q=pd.concat([pd.read_parquet('data/processed/va/valpack/queries_np_tims.parquet'),pd.read_parquet('data/processed/va/valpack/queries_np_other.parquet')])
r=[strip(s) for s in m.smiles]; m['nsug']=[x[0] for x in r]; m['agly']=[x[1] for x in r]
m['agly_mass']=[ExactMolWt(Chem.MolFromSmiles(a)) if (n>0 and a) else np.nan for n,a in r]
U={'hex':162.05282,'dhex':146.05791,'pen':132.04226,'hexA':176.03209}
combos=[]
for k in (1,2,3):
    for c in itertools.combinations_with_replacement(U,k): combos.append((c,sum(U[x] for x in c)))
EXTRA=[0,17.02655,18.01056,35.0371]
def detect(mz,it,p,thr=0.03):
    mz=np.asarray(mz); it=np.asarray(it); keep=it>=thr; mz=mz[keep]; it=it[keep]
    best=(0,None,0)
    for c,L in combos:
        for e in EXTRA:
            t=p-L-e
            if t<60: continue
            j=np.abs(mz-t)<max(0.005,t*10e-6)
            if j.any():
                # chain consistency: for k>=2 require an intermediate loss too
                ok=True
                if len(c)>=2:
                    ok=False
                    for cc in set(c):
                        t2=p-U[cc]
                        if any((np.abs(mz-(t2-e2))<0.006).any() for e2 in EXTRA): ok=True
                    # relax: accept anyway but lower
                sc=len(c) if ok else 0
                if sc>best[0] or (sc==best[0] and sc>0 and it[j].max()>best[2]): best=(sc,(c,e,round(t,4)),it[j].max())
    return best
rows=[]
for mid,g in q.groupby('molecule_id'):
    b=(0,None,0); bpos=(0,None,0)
    for s in g.itertuples():
        d=detect(s.ms2_mzs,s.ms2_normalized_intensities,s.precursor_mz)
        if d[0]>b[0]: b=d
        if s.ionization_mode=='positive' and d[0]>bpos[0]: bpos=d
    rows.append(dict(molecule_id=mid,det=b[0],detpos=bpos[0],info=b[1],haspos=(g.ionization_mode=='positive').any(),nspec=len(g)))
d=m.merge(pd.DataFrame(rows),on='molecule_id')
d['ns']=d.nsug.clip(0,3)
print(pd.crosstab([d.set,d.ns],d.det))
print('pos-only detection'); dp=d[d.haspos]; print(pd.crosstab([dp.set,dp.ns],dp.detpos))
# aglycone ion correctness: detected lowest ion corresponds to aglycone mass?
g=d[(d.nsug>0)&(d.det>0)&d.agly_mass.notna()]
print('n glyc detected w/ aglycone',len(g))
print('precision of detection: P(glycoside | det>=1)',(d[d.det>=1].nsug>0).mean().round(3),' det>=2:',(d[d.det>=2].nsug>0).mean().round(3), 'n',(d.det>=1).sum(),(d.det>=2).sum())
print('recall: det>=1 | glycoside',(d[d.nsug>0].det>=1).mean().round(3),'n glyc',(d.nsug>0).sum())
print('count match: det==nsug among glyc',(d[d.nsug>0].det==d[d.nsug>0].ns).mean().round(3))
