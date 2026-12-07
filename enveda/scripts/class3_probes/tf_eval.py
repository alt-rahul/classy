"""tf_eval: hard-fact filter on the C3h / C3e VA windows (joint score of fit_va_score.py) and as a
demotion guard on our ranker's held-out lists. Usage: python tf_eval.py [world] [window]"""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0,'scripts/class3_probes')
import tf_facts as T
OUT='scripts/class3_probes/_out/'
world=sys.argv[1] if len(sys.argv)>1 else 'c3h'; wkey=sys.argv[2] if len(sys.argv)>2 else '[-4,8]'
pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
m=pd.read_parquet('data/processed/va_score/molecules.parquet')
F=pd.read_parquet(OUT+'tf_feats.parquet').set_index('ik14')
Q=pd.read_parquet(OUT+'tf_qfacts.parquet').set_index('molecule_id')
O=pd.read_parquet('data/processed/va_score/oof_scores.parquet',columns=['molecule_id','ik14','is_truth','score','n_seeds','world','window'])
O=O[(O.world==world)&(O.window==wkey)].drop(columns=['world','window']).reset_index(drop=True)
print('world',world,wkey,'rows',len(O),'mols',O.molecule_id.nunique(),'feat coverage',O.ik14.isin(F.index).mean().round(4))
feat_cols=list(F.columns)
Fd=F.to_dict('index')
tf={r.molecule_id:Fd.get(r.ik14) for r in m.itertuples()}
facts={mid:Q.loc[mid].to_dict() for mid in m.molecule_id if mid in Q.index}
setof=dict(zip(m.molecule_id,m.set)); fold=dict(zip(m.molecule_id,m.fold))
# ---------------- 1. rule precision on the truths (all 3,250 molecules, window-independent)
rows=[]
for name,(key,t0,req) in T.RULES.items():
    for thr in (0.02,0.05,0.1,0.2,0.5):
        fire=[mid for mid in facts if facts[mid].get(key,0)>=thr and tf[mid] is not None]
        if not fire: continue
        ok=np.array([req(tf[mid]) for mid in fire]); tims=np.array([setof[mid]=='NP-TIMS' for mid in fire]); ev=np.array([fold[mid]%2==0 for mid in fire])
        rows.append(dict(rule=name,thr=thr,n=len(fire),truth_ok=ok.mean(),n_bad=int((~ok).sum()),n_tims=int(tims.sum()),ok_tims=ok[tims].mean() if tims.any() else np.nan,
                         ok_even=ok[ev].mean() if ev.any() else np.nan, ok_odd=ok[~ev].mean() if (~ev).any() else np.nan, n_even=int(ev.sum())))
R=pd.DataFrame(rows); R.to_csv(OUT+f'tf_rule_precision.csv',index=False)
print(R.round(3).to_string())
# ---------------- helpers
def metrics(D,keep=None):
    if keep is not None: D=D[keep]
    D=D.sort_values(['molecule_id','score'],ascending=[True,False])
    D['rk']=D.groupby('molecule_id').cumcount()+1
    t=D[D.is_truth]
    n=len(m)
    return dict(top1=(t.rk==1).sum()/n, top5=(t.rk<=5).sum()/n, mrr=(1/t.rk[t.rk<=25]).sum()/n, reach=len(t)/n, rows_med=D.groupby('molecule_id').size().median())
base=metrics(O); print('BASE',{k:round(v,4) for k,v in base.items()})
Ff=F.reindex(O.ik14.values)
has=Ff['glyc'].notna().values
# ---------------- 2. oracle bounds: remove rows whose feature differs from the truth's
print('--- oracle bounds (perfect knowledge of the truth feature; rows with a different value removed)')
T_=pd.DataFrame({mid:(v if v is not None else {}) for mid,v in tf.items()}).T.reindex(O.molecule_id.values)
orc={}
def b(x): return (x>0)
tests={'glyc>0':lambda X:b(X['glyc']),'n_glyc':lambda X:X['glyc'],'acetyl_O>0':lambda X:b(X['acetyl_O']),'acetyl_any>0':lambda X:b(X['acetyl_O']+X['acetyl_N']),
 'methoxy>0':lambda X:b(X['methoxy']),'n_methoxy':lambda X:X['methoxy'],'cooh>0':lambda X:b(X['cooh']),'ester>0':lambda X:b(X['ester']),'oh>0':lambda X:b(X['oh']),'n_oh':lambda X:X['oh'],
 'benzene>0':lambda X:b(X['benzene']),'arom>0':lambda X:b(X['arom']),'cinnamoyl>0':lambda X:b(X['cinnamoyl']),'benzoyl>0':lambda X:b(X['benzoyl']),'prenyl>0':lambda X:b(X['prenyl']),
 'N>0':lambda X:b(X['el_N']),'S>0':lambda X:b(X['el_S']),'nO':lambda X:X['el_O'],'rdbe':lambda X:X['rdbe'],'rings':lambda X:X['rings'],
 'formula':lambda X:X['el_C']*1e6+X['el_H']*1e4+X['el_N']*1e3+X['el_O']*10+X['el_S']}
for k,fn in tests.items():
    a=fn(Ff).values; t=fn(T_).values
    keep=(a==t)|~has|O.is_truth.values
    r=metrics(O,keep); orc[k]=r
    print(f"{k:14s} top1 {r['top1']:.4f} ({r['top1']-base['top1']:+.4f})  mrr {r['mrr']:.4f}  rows kept {keep.mean():.3f}")
allk=np.ones(len(O),bool)
for k in ('glyc>0','acetyl_any>0','methoxy>0','cooh>0','ester>0','oh>0','benzene>0','cinnamoyl>0','benzoyl>0','prenyl>0','N>0','S>0'):
    allk&=(tests[k](Ff).values==tests[k](T_).values)|~has|O.is_truth.values
r=metrics(O,allk); print(f"ALL binary oracles top1 {r['top1']:.4f} ({r['top1']-base['top1']:+.4f}) rows kept {allk.mean():.3f}")
# ---------------- 3. real filter: rules chosen by precision on the opposite fold parity
def choose(par,minp=0.985,minn=30):
    ch={}
    col='ok_even' if par==0 else 'ok_odd'
    for name,g in R.groupby('rule'):
        g=g[(g[col]>=minp)&(g.n>=minn)].sort_values('thr')
        if len(g): ch[name]=float(g.thr.iloc[0])
    return ch
ch_all={}
for name,g in R.groupby('rule'):
    g=g[(g.truth_ok>=0.985)&(g.n>=30)].sort_values('thr')
    if len(g): ch_all[name]=float(g.thr.iloc[0])
print('rules passing (all folds):',ch_all)
def apply(ch_by_par):
    keep=np.ones(len(O),bool); fired=np.zeros(len(O),bool)
    mids=O.molecule_id.values; iks=O.ik14.values
    cache={}
    for i in range(len(O)):
        mid=mids[i]; f=Fd.get(iks[i])
        if f is None or mid not in facts: continue
        ch=ch_by_par[fold[mid]%2]
        k=(mid,)
        bad=T.contradictions(facts[mid],f,rules=list(ch),thr=ch)
        if bad: keep[i]=False
    return keep
for label,chs in (('cross-fit (rules picked on the other fold parity)',{0:choose(1),1:choose(0)}),('in-sample rules',{0:ch_all,1:ch_all})):
    keep=apply(chs)
    r=metrics(O,keep)
    tr=O.is_truth.values
    per=pd.DataFrame({'m':O.molecule_id.values,'k':keep}).groupby('m').k.mean()
    print(label); print('  ',{k:round(v,4) for k,v in r.items()})
    print(f"   d_top1 {r['top1']-base['top1']:+.4f} d_mrr {r['mrr']-base['mrr']:+.4f} | truth retention {keep[tr].mean():.4f} (lost {int((~keep[tr]).sum())} of {int(tr.sum())}) | rows removed {1-keep.mean():.4f} | molecules with any row removed {(per<1).mean():.3f}, median share removed there {1-per[per<1].median():.3f}")
    for s in ('NP-TIMS','NP-OTHER'):
        sel=np.array([setof[x]==s for x in O.molecule_id.values]); ms=set(m.molecule_id[m.set==s]); n=len(ms)
        def t1(D):
            D=D.sort_values(['molecule_id','score'],ascending=[True,False]); D=D.assign(rk=D.groupby('molecule_id').cumcount()+1); return (D[D.is_truth].rk==1).sum()/n
        print(f"   {s}: top1 {t1(O[sel]):.4f} -> {t1(O[sel&keep]):.4f}; truth retention {keep[tr&sel].mean():.4f}")
json.dump({'world':world,'window':wkey,'base':base,'oracle':orc,'rules_all':ch_all},open(OUT+f'tf_eval_{world}.json','w'),indent=1,default=float)
