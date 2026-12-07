"""tf_guard: hard-fact contradiction as a demotion guard on the head of our ranker's held-out lists
(data/processed/ranker/val_preds_*.parquet: R8 ranker, top 25, truth known)."""
import sys, pandas as pd, numpy as np
sys.path.insert(0,'scripts/class3_probes'); import tf_facts as T
pd.set_option('display.width',250)
q=pd.concat([pd.read_parquet(f'data/processed/validation/queries_{k}.parquet') for k in ('np_other','np_tims','syn_tims')])
SETS={'strict':{'H2O->O':0.05,'2H2O->O2':0.05,'hex->O5':0.2,'dhex->O4':0.2,'pent->O4':0.5,'ion_benzoyl->benzoyl':0.5},
      'medium':{'H2O->O':0.05,'2H2O->O2':0.05,'hex->O5':0.1,'dhex->O4':0.1,'pent->O4':0.1,'ion_benzoyl->benzoyl':0.2,'MeOH->OMe':0.5,'CH3->Me':0.5,'CO2->carboxyl':0.5,'hex->glyc':0.2,'NH3->N':0.1,'HCl->Cl':0.5},
      'loose':{'H2O->O':0.05,'2H2O->O2':0.05,'hex->O5':0.05,'dhex->O4':0.05,'pent->O4':0.05,'ion_benzoyl->benzoyl':0.1,'MeOH->OMe':0.1,'CH3->Me':0.1,'CO2->carboxyl':0.1,'hex->glyc':0.1,'NH3->N':0.05,'HCN->N':0.05,'SO3->S':0.05,'SO2->S':0.05,'HCl->Cl':0.05,'dhex->glyc':0.2,'AcOH->acetylO':0.5,'ketene->acetyl':0.2}}
for cell in ('C1','C2-NP','C2-PC'):
    d=pd.read_parquet(f'data/processed/ranker/val_preds_{cell}.parquet'); d=d[d['rank']<=25].copy()
    qq=q[q.molecule_id.isin(set(d.molecule_id))]
    facts={mid:T.spectral_facts(g) for mid,g in qq.groupby('molecule_id')}
    fc={s:T.structure_features(s) for s in d.smiles.unique()}
    n=d.molecule_id.nunique()
    for sname,ch in SETS.items():
        d['bad']=[len(T.contradictions(facts.get(m,{}),fc[s],rules=list(ch),thr=ch))>0 for m,s in zip(d.molecule_id,d.smiles)]
        top=d[d['rank']==1].set_index('molecule_id'); tr=d[d.is_truth].sort_values('rank').drop_duplicates('molecule_id').set_index('molecule_id')
        right=top[top.is_truth]; wrong=top[~top.is_truth]; wrong_in=wrong[wrong.index.isin(tr.index)]
        tb=tr.bad.reindex(wrong_in.index)
        # guard: stable demotion of contradicting rows below the others
        e=d.sort_values(['molecule_id','bad','rank']); e['nr']=e.groupby('molecule_id').cumcount()+1
        t2=e[e.is_truth].sort_values('nr').drop_duplicates('molecule_id')
        print(f"{cell:6s} {sname:6s} n={n} rows bad {d.bad.mean():.3f} | truth bad {tr.bad.mean():.4f} ({int(tr.bad.sum())}/{len(tr)}) | right top-1 bad {right.bad.mean():.4f} ({int(right.bad.sum())}/{len(right)}) | "
              f"wrong top-1 bad {wrong.bad.mean():.3f} ({int(wrong.bad.sum())}/{len(wrong)}) | wrong top-1 bad and truth in list and clean {int((wrong_in.bad&~tb).sum())}/{len(wrong_in)} | "
              f"guard top1 {(tr['rank']==1).sum()/n:.4f} -> {(t2.nr==1).sum()/n:.4f}, mrr {(1/tr['rank']).sum()/n:.4f} -> {(1/t2.nr).sum()/n:.4f}")
    for s in d.set.unique():
        pass
