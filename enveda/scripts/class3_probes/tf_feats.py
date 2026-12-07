"""tf_feats: structure features (tf_facts.structure_features) for all window rows + truths; spectral facts for the mock queries."""
import sys, pandas as pd, numpy as np
sys.path.insert(0,'scripts/class3_probes')
import tf_facts as T
from multiprocessing import Pool
OUT='scripts/class3_probes/_out/'
def f(s):
    try: return T.structure_features(s)
    except Exception: return None
if __name__=='__main__':
    w=pd.read_parquet(OUT+'tf_window_smiles.parquet')
    m=pd.read_parquet('data/processed/va_score/molecules.parquet')
    s=pd.read_parquet('data/processed/train/structures.parquet',columns=['ik14','smiles'])
    tr=s[s.ik14.isin(set(m.ik14))]
    a=pd.concat([w[['ik14','smiles']],tr]).drop_duplicates('ik14')
    with Pool(3) as p: r=p.map(f,a.smiles.tolist(),chunksize=2000)
    ok=[x is not None for x in r]
    F=pd.DataFrame([x for x in r if x is not None]); F.insert(0,'ik14',a.ik14.values[ok])
    F.to_parquet(OUT+'tf_feats.parquet'); print('feats',F.shape)
    q=pd.concat([pd.read_parquet('data/processed/validation/queries_np_other.parquet'),pd.read_parquet('data/processed/validation/queries_np_tims.parquet')])
    q=q[q.molecule_id.isin(set(m.molecule_id))]
    rows=[]
    for mid,g in q.groupby('molecule_id'):
        d=T.spectral_facts(g); d['molecule_id']=mid; d['adducts']=','.join(sorted(set(g.adduct))); rows.append(d)
    Q=pd.DataFrame(rows).fillna(0.0); Q.to_parquet(OUT+'tf_qfacts.parquet'); print('facts',Q.shape); print((Q.drop(columns=['molecule_id','adducts'])>=0.05).mean().round(3).to_string())
