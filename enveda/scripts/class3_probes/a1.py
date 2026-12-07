import pandas as pd, numpy as np
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
from rdkit.Chem.Scaffolds import MurckoScaffold
s=pd.read_parquet('data/processed/train/structures.parquet')
e=s[s['n_lib_enveda-np-examples']>0].copy()
print(len(e), 'np-examples; in_np',e.in_np.mean(),'in_pubchem',e.in_pubchem.mean(),'in_coconut',e.in_coconut.mean())
print(e.mono_mass.describe())
print('only in np-examples lib', (e.n_libs==1).mean())
pats={
 'pyranose_glyc':'[C;R]1([O;!R,$([O;R]);!$(O=*)])O[C;R][C;R]([OX2])[C;R]([OX2])[C;R]1[OX2]',
 'acetal_sugar':'[OX2;!R][CX4;R]1[OX2;R][CX4;R][CX4;R]([OX2,OX1H])[CX4;R]([OX2])[CX4;R]1[OX2]',
 'ester':'[CX3](=O)[OX2][#6]',
 'acetate':'CC(=O)O[#6]',
 'cinnamoyl':'O=C(O[#6])C=Cc1ccccc1',
 'benzoyl':'O=C(O[#6])c1ccccc1',
 'galloyl':'O=C(O[#6])c1cc(O)c(O)c(O)c1',
 'methoxy':'[CH3]O[#6]',
 'prenyl':'[CH3]C([CH3])=C[CH2]',
 'lactone':'[CX3;R](=O)[OX2;R]',
 'N':'[#7]',
 'carboxylic':'C(=O)[OH]',
 'aroOH':'c[OH]',
}
pp={k:Chem.MolFromSmarts(v) for k,v in pats.items()}
def feats(df):
    r={k:[] for k in pp}; 
    for smi in df.smiles:
        m=Chem.MolFromSmiles(smi)
        for k,p in pp.items(): r[k].append(len(m.GetSubstructMatches(p)) if m else 0)
    return pd.DataFrame(r,index=df.index)
F=feats(e)
print((F>0).mean().round(3))
print('sugar count dist',F.acetal_sugar.value_counts().sort_index().to_dict())
print('ester count dist',F.ester.value_counts().sort_index().to_dict())
e['glyc']=F.acetal_sugar>0; e['est']=F.ester>0
print('glyc or ester',(e.glyc|e.est).mean(), 'glyc and mass>500',(e.glyc&(e.mono_mass>500)).mean())
print(pd.crosstab(pd.cut(e.mono_mass,[0,250,350,450,600,800,1300]),e.glyc))
# compare other NP sets
for name,mask in [('in_np all train',s.in_np),('timstof any',s.n_inst_timstof>0)]:
    d=s[mask&s.rdkit_ok].sample(3000,random_state=0)
    G=feats(d); print(name,(G>0).mean().round(3).to_dict())
print(e[['smiles','mono_mass','in_np','in_pubchem','libs']].sample(25,random_state=1).to_string())
