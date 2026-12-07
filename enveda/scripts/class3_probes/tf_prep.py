"""tf_prep: SMILES for every row of the C3h / C3e VA windows (data/processed/va_score/oof_scores.parquet)."""
import pandas as pd, glob
OUT='scripts/class3_probes/_out/'
o=pd.read_parquet('data/processed/va_score/oof_scores.parquet',columns=['ik14'])
need=set(o.ik14.unique()); print('need',len(need))
got={}
for f in sorted(glob.glob('data/processed/db/va/mass_*.parquet')):
    d=pd.read_parquet(f,columns=['ik14','smiles','formula'])
    d=d[d.ik14.isin(need)]
    for a,b,c in zip(d.ik14,d.smiles,d.formula): got[a]=(b,c)
print('va',len(got))
s=pd.read_parquet('data/processed/train/structures.parquet',columns=['ik14','smiles','formula'])
for a,b,c in zip(s.ik14,s.smiles,s.formula):
    if a in need and a not in got: got[a]=(b,c)
print('+train',len(got))
m=pd.read_parquet('data/processed/va_score/molecules.parquet')
print('truth ik14 covered', m.ik14.isin(set(s.ik14)).mean())
pd.DataFrame([(k,v[0],v[1]) for k,v in got.items()],columns=['ik14','smiles','formula']).to_parquet(OUT+'tf_window_smiles.parquet')
print('missing',len(need-set(got)))
