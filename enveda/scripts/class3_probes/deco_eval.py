import sys; sys.path.insert(0,'scripts/class3_probes')
import pandas as pd, numpy as np
from collections import Counter
from deco import decompose
from rdkit import Chem
from rdkit.Chem.Descriptors import ExactMolWt
from math import comb, factorial
S='scripts/class3_probes/_out/'
d=pd.read_parquet(S+'deco_np.parquet')
npt=pd.read_parquet('data/processed/db/np/np.parquet',columns=['ik14','mono_mass']); mass=dict(zip(npt.ik14,npt.mono_mass)); npk=set(npt.ik14)
d['mass']=d.ik14.map(mass)
cm={}
for c in d.core.unique():
    try: cm[c]=ExactMolWt(Chem.MolFromSmiles(c))
    except Exception: cm[c]=np.nan
d['core_mass']=d.core.map(cm); d['delta']=d.mass-d.core_mass
print('decorated NPs',len(d),'distinct cores',d.core_ik.nunique(),'cores with >=2 members',(d.core_ik.value_counts()>=2).sum(),'bare core is NP',d.core_ik.isin(npk).mean().round(3))
uc=Counter(); 
for u in d.units: uc.update(u.split(';'))
print('unit vocab top',uc.most_common(40))
dv=d.groupby('units').agg(n=('ik14','size'),delta=('delta','median')).reset_index()
print('distinct unit multisets',len(dv),'freq>=5',(dv.n>=5).sum(),'coverage of mols by freq>=5 multisets',dv[dv.n>=5].n.sum()/len(d))
fam=d.groupby('core_ik').ik14.apply(set).to_dict()
# truths
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set!='SYN-TIMS']
c=pd.read_parquet('data/processed/va_insert/calib_rows.parquet'); c=c[c.cell=='C3h']
m=m.merge(c[['molecule_id','rr','top1','top5']],on='molecule_id')
nb=pd.read_parquet('data/processed/validation/c3h_neighbours.parquet'); nbd={k:set(v.split(';')) for k,v in zip(nb.mkey,nb.ik14)}
def ik(s):
    try: return Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14]
    except Exception: return None
OH=Chem.MolFromSmarts('[OX2H]')
vocab={u for u,n in uc.items() if n>=50}; dvs=set(dv[dv.n>=5].units)
rows=[]
for r in m.itertuples():
    x=decompose(r.smiles)
    if not x: rows.append(dict(molecule_id=r.molecule_id,deco=False)); continue
    core,ns,units=x; ck=ik(core); mask=nbd.get(r.mkey,set())|{r.ik14,r.truth_ik14}
    mem=(fam.get(ck,set())-mask); bare=(ck in npk) and (ck not in mask)
    cmol=Chem.MolFromSmiles(core); noh=len(cmol.GetSubstructMatches(OH)); k=len(units)
    cnt=Counter(units); perms=factorial(k)
    for v in cnt.values(): perms//=factorial(v)
    rows.append(dict(molecule_id=r.molecule_id,deco=True,k=k,nsite=ns,core=core,core_ik=ck,nmem=len(mem),bare=bare,units_ok=all(u in vocab for u in units),mset_ok=(';'.join(units) in dvs),noh=noh,place=comb(max(noh,ns),ns)*perms if ns<=noh else np.nan,core_mass=ExactMolWt(cmol),units=';'.join(units)))
t=m.merge(pd.DataFrame(rows),on='molecule_id'); t['va']=t.rr>0
t['fam_reach']=t.deco&((t.nmem>0)|(t.bare==True))&(t.units_ok==True)
t['fam_reach_m']=t.fam_reach&(t.mset_ok==True)
t.to_parquet(S+'deco_truth.parquet')
for st,g in t.groupby('set'):
    print(st,'n',len(g),'decorated',g.deco.mean().round(3),'VA(n_seeds>=2,top25) reach',g.va.mean().round(3),'deco reach',g.fam_reach.mean().round(3),'(mset vocab)',g.fam_reach_m.mean().round(3),'union',(g.va|g.fam_reach).mean().round(3),'new over VA',(g.fam_reach&~g.va).mean().round(3),'new over VA top5',(g.fam_reach&(g.top5==0)).mean().round(3))
    gd=g[g.deco]; print('  among decorated: VA',gd.va.mean().round(3),'VA top1',gd.top1.mean().round(3),'deco reach',gd.fam_reach.mean().round(3),'by k:'); print(gd.groupby(gd.k.clip(1,5)).agg(n=('va','size'),va=('va','mean'),vatop1=('top1','mean'),deco=('fam_reach','mean'),deco_m=('fam_reach_m','mean'),place_med=('place','median'),nmem=('nmem','median')).round(3))
