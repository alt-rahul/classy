import pandas as pd, numpy as np, hashlib
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolHash
RDLogger.DisableLog('rdApp.*')
def eg(s):
    try:
        m=Chem.MolFromSmiles(s); Chem.RemoveStereochemistry(m); return rdMolHash.MolHash(m,rdMolHash.HashFunction.ElementGraph)
    except Exception: return None
np_=pd.read_parquet('data/processed/db/np/np.parquet',columns=['ik14','smiles','formula','mono_mass','in_coconut','in_lotus','in_npatlas'])
np_=np_[(np_.in_coconut|np_.in_lotus|np_.in_npatlas)&(np_.mono_mass<900)]
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set!='SYN-TIMS']
m['eg']=[eg(s) for s in m.smiles]
# prefilter NP by heavy-atom formula (formula without H)
import re
def heavy(f): return re.sub(r'H\d*','',f) if isinstance(f,str) else None
m['hf']=m.formula.map(heavy); np_['hf']=np_.formula.map(heavy)
sub=np_[np_.hf.isin(set(m.hf))].copy(); print('NP rows sharing heavy formula',len(sub),flush=True)
sub['eg']=[eg(s) for s in sub.smiles]
fam=sub.groupby('eg').apply(lambda g:list(zip(g.ik14,g.formula))).to_dict()
nb=pd.read_parquet('data/processed/validation/c3h_neighbours.parquet'); nbd={k:set(v.split(';')) for k,v in zip(nb.mkey,nb.ik14)}
c=pd.read_parquet('data/processed/va_insert/calib_rows.parquet'); c=c[c.cell=='C3h']
m=m.merge(c[['molecule_id','rr','top5']],on='molecule_id')
r=[]
for x in m.itertuples():
    mask=nbd.get(x.mkey,set())|{x.ik14,x.truth_ik14}
    mem=[(k,f) for k,f in fam.get(x.eg,[]) if k not in mask]
    r.append((len(mem),sum(1 for k,f in mem if f!=x.formula),sum(1 for k,f in mem if f==x.formula)))
m[['n_eg','n_eg_diffH','n_eg_sameF']]=r
for st,g in m.groupby('set'):
    print(st,'same element graph member (masked) exists',(g.n_eg>0).mean().round(3),'VA reach',(g.rr>0).mean().round(3),'new over VA',((g.n_eg>0)&(g.rr==0)).mean().round(3),'new w/ >=2 members',((g.n_eg>1)&(g.rr==0)).mean().round(3),'same-formula isomer-graph (bond-order isomer) exists',(g.n_eg_sameF>0).mean().round(3))
