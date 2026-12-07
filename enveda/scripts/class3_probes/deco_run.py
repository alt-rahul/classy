import sys; sys.path.insert(0,'scripts/class3_probes')
import pandas as pd, numpy as np, time
from deco import decompose
from rdkit import Chem
np_=pd.read_parquet('data/processed/db/np/np.parquet',columns=['ik14','smiles','mono_mass','in_coconut','in_lotus','in_npatlas'])
np_=np_[(np_.in_coconut|np_.in_lotus|np_.in_npatlas)&(np_.mono_mass<1300)]
print(len(np_),flush=True)
t=time.time(); rows=[]
for i,(k,s) in enumerate(zip(np_.ik14,np_.smiles)):
    if 'O' not in s: continue
    try: r=decompose(s)
    except Exception: r=None
    if r: rows.append((k,r[0],r[1],';'.join(r[2])))
    if i==3000: print('rate ms',(time.time()-t)/3000*1e3,flush=True)
d=pd.DataFrame(rows,columns=['ik14','core','nsite','units'])
def ik(s):
    try: return Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14]
    except Exception: return None
u=d.core.drop_duplicates(); mp=dict(zip(u,[ik(x) for x in u])); d['core_ik']=d.core.map(mp)
d.to_parquet('scripts/class3_probes/_out/deco_np.parquet')
print('done',len(d),d.core_ik.nunique(),time.time()-t)
