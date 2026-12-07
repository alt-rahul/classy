import sys; sys.path.insert(0,'scripts/class3_probes')
import pandas as pd, numpy as np
from sug import strip
from rdkit import Chem
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet')
c=pd.read_parquet('data/processed/va_insert/calib_rows.parquet'); c=c[c.cell=='C3h']
d=m.merge(c[['molecule_id','n','s1','s2','rr','top1','top5']],on='molecule_id')
est=Chem.MolFromSmarts('[CX3](=O)[OX2][#6]')
r=[strip(s) for s in d.smiles]; d['nsug']=[x[0] for x in r]; d['agly']=[x[1] for x in r]
d['nest']=[len(Chem.MolFromSmiles(s).GetSubstructMatches(est)) for s in d.smiles]
d['reach']=d.rr>0
np_=pd.read_parquet('data/processed/db/np/np.parquet',columns=['ik14','cid','npaid','in_coconut','in_npatlas','in_lotus','mono_mass','smiles'])
npk=set(np_.ik14)
def ik(s):
    try: return Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14]
    except Exception: return None
d['agly_ik']=[ik(a) if (n>0 and a) else None for n,a in zip(d.nsug,d.agly)]
d['agly_known']=d.agly_ik.isin(npk)
print('C3h n',len(d)); 
for st,g in d.groupby('set'):
    print(st,'glyc share',(g.nsug>0).mean().round(3),'ester share',(g.nest>0).mean().round(3))
    print(g.groupby(g.nsug.clip(0,3)).agg(n=('rr','size'),reach=('reach','mean'),top1=('top1','mean'),top5=('top5','mean'),agly_known=('agly_known','mean'),mass=('mono_mass','median')).round(3))
    gg=g[g.nsug>0]; print('  glycosides: aglycone known',gg.agly_known.mean().round(3),' unreached-by-VA but aglycone known:',((~gg.reach)&gg.agly_known).sum(),'of',len(gg),'; reached not top5 & agly known',((gg.reach)&(gg.top5==0)&gg.agly_known).sum())
    print(g.groupby(g.nest.clip(0,3)).agg(n=('rr','size'),reach=('reach','mean'),top1=('top1','mean')).round(3))
    print(g.groupby(pd.cut(g.mono_mass,[0,250,350,450,600,800,1300])).agg(n=('rr','size'),reach=('reach','mean'),top1=('top1','mean'),win=('n','median')).round(3))
# NP tier: pubchem-absent share & glycoside share
print('NP tier: no cid share',np_.cid.isna().mean())
sub=np_[np_.cid.isna()].sample(3000,random_state=0); sub2=np_[np_.cid.notna()].sample(3000,random_state=0)
for nm,s in [('no-PubChem NPs',sub),('PubChem NPs',sub2)]:
    r=[strip(x) for x in s.smiles]; ns=np.array([x[0] for x in r])
    ak=np.array([ (ik(a) in npk) if (n>0 and a) else False for n,a in r])
    ne=np.array([len(Chem.MolFromSmiles(x).GetSubstructMatches(est)) for x in s.smiles])
    print(nm,'mass med',s.mono_mass.median().round(1),'glyc',(ns>0).mean().round(3),'>=2 sugars',(ns>1).mean().round(3),'ester',(ne>0).mean().round(3),'aglycone known | glyc',ak[ns>0].mean().round(3), 'src coconut/npatlas/lotus',s.in_coconut.mean().round(2),s.in_npatlas.mean().round(2),s.in_lotus.mean().round(2))
