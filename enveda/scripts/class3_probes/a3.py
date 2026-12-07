import pandas as pd, numpy as np, glob
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); m=m[m.set!='SYN-TIMS']
m=m.sample(1200,random_state=0)
res=[]
cache={}
def shard(b):
    if b not in cache:
        try: cache[b]=pd.read_parquet(f'data/processed/db/va/mass_{b:04d}.parquet',columns=['ik14','formula','mono_mass','n_seeds'])
        except Exception: cache[b]=None
    return cache[b]
for r in m.itertuples():
    M=r.mono_mass; lo,hi=M*(1-10e-6),M*(1+10e-6)
    bs={int(lo//10*10),int(hi//10*10)}
    w=pd.concat([shard(b) for b in bs if shard(b) is not None])
    w=w[(w.mono_mass>=lo)&(w.mono_mass<=hi)&(w.ik14!=r.ik14)]
    w5=w[(w.mono_mass>=M*(1-5e-6))&(w.mono_mass<=M*(1+5e-6))]
    same=(w.formula==r.formula)
    vc=w.formula.value_counts()
    res.append(dict(n=len(w),n5=len(w5),nform=w.formula.nunique(),nform5=w5.formula.nunique(),nsame=int(same.sum()),top_is_true=(len(vc)>0 and vc.index[0]==r.formula),mass=M,
        rank_true_by_count=(list(vc.index).index(r.formula)+1 if r.formula in vc.index else 0)))
d=pd.DataFrame(res)
print(d[['n','n5','nform','nform5','nsame']].describe(percentiles=[.25,.5,.75,.9]).round(1))
print('share rows with true formula (median of ratio)',(d.nsame/d.n.clip(1)).median().round(3),'mean',(d.nsame/d.n.clip(1)).mean().round(3))
print('majority formula is true',d.top_is_true.mean().round(3), 'true formula present',(d.nsame>0).mean().round(3))
print(d.groupby(pd.cut(d.mass,[0,250,350,450,600,800,1300])).agg(n=('n','median'),nsame=('nsame','median'),nform=('nform','median'),maj=('top_is_true','mean')).round(2))
