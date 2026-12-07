import pandas as pd, numpy as np
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import AllChem
RDLogger.DisableLog('rdApp.*')
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set=='NP-TIMS'].reset_index(drop=True)
q=pd.read_parquet('data/processed/va/valpack/queries_np_tims.parquet')
print(len(m),len(q),q.adduct.value_counts().head(6).to_dict())
fp=[AllChem.GetMorganFingerprintAsBitVect(Chem.MolFromSmiles(x),2,2048) for x in m.smiles]
T=np.array([DataStructs.BulkTanimotoSimilarity(f,fp) for f in fp])
idx={k:i for i,k in enumerate(m.molecule_id)}; M=m.mono_mass.values
def prep(mz,it,pmz):
    mz=np.asarray(mz,float); it=np.asarray(it,float); k=(mz<pmz-1.5)&(it>=0.01); mz=mz[k]; it=np.sqrt(it[k])
    return mz,it
def modcos(a,b,shift,tol=0.01):
    mz1,i1=a; mz2,i2=b
    if len(mz1)==0 or len(mz2)==0: return 0.0,0
    cand=[]
    for sh in (0.0,shift) if abs(shift)>tol else (0.0,):
        d=np.abs(mz1[:,None]+sh-mz2[None,:])<=tol
        ii,jj=np.where(d)
        cand+= [(i1[x]*i2[y],x,y) for x,y in zip(ii,jj)]
    cand.sort(reverse=True); u1=set();u2=set();s=0.0;n=0
    for v,x,y in cand:
        if x in u1 or y in u2: continue
        u1.add(x);u2.add(y);s+=v;n+=1
    return s/(np.linalg.norm(i1)*np.linalg.norm(i2)+1e-12),n
sp=[(idx[r.molecule_id],r.adduct,r.precursor_mz,prep(r.ms2_mzs,r.ms2_normalized_intensities,r.precursor_mz)) for r in q.itertuples() if r.molecule_id in idx]
best={}
for a in range(len(sp)):
    ia,ada,pa,sa=sp[a]
    for b in range(a+1,len(sp)):
        ib,adb,pb,sb=sp[b]
        if ia==ib or ada!=adb or abs(pa-pb)>200: continue
        c,n=modcos(sa,sb,pb-pa)
        if n<4: c=0
        k=(min(ia,ib),max(ia,ib))
        if c>best.get(k,0): best[k]=c
D=[14.01565,15.99491,2.01565,162.05282,146.05791,42.01056,18.01056,27.99491,132.04226,30.01056,0.0,28.0313,31.98983,176.03209,43.98983,29.00274-1.00783+0]
rows=[]
for (i,j),c in best.items():
    dm=abs(M[i]-M[j]); ed=min(abs(dm-x) for x in D)<0.004
    rows.append((i,j,c,T[i,j],dm,ed))
p=pd.DataFrame(rows,columns=['i','j','cos','tan','dm','edit'])
print('molecule pairs scored',len(p),'related (T>=0.45):',(p.tan>=0.45).sum())
for thr in (0.5,0.6,0.7,0.8):
    s=p[p.cos>=thr]; se=s[s.edit]
    print('modcos>=',thr,'pairs',len(s),'precision T>=0.45:',(s.tan>=0.45).mean().round(3),'| with edit-like delta: pairs',len(se),'precision',(se.tan>=0.45).mean().round(3),'median tan',se.tan.median().round(2),'molecules covered',len(set(se.i)|set(se.j)))
rel=p[(p.tan>=0.45)&p.edit]; print('related edit pairs (same adduct measured):',len(rel),'recall at cos>=0.6:',(rel.cos>=0.6).mean().round(3),'at 0.7:',(rel.cos>=0.7).mean().round(3))
p.to_parquet('scripts/class3_probes/_out/tt_pairs.parquet')
