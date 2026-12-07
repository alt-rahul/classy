import pandas as pd, numpy as np
from rdkit import Chem
from rdkit.Chem.Descriptors import ExactMolWt
S='scripts/class3_probes/_out/'
d=pd.read_parquet(S+'deco_np.parquet')
npt=pd.read_parquet('data/processed/db/np/np.parquet',columns=['ik14','mono_mass']); mass=dict(zip(npt.ik14,npt.mono_mass))
d['mass']=d.ik14.map(mass)
cm={c:ExactMolWt(Chem.MolFromSmiles(c)) for c in d.core.unique()}
d['core_mass']=d.core.map(cm); d['delta']=d.mass-d.core_mass
cores=d.groupby('core_ik').agg(cmass=('core_mass','median'),nmem=('ik14','nunique')).reset_index().sort_values('cmass')
cmass=cores.cmass.values; cn=cores.nmem.values; cik=cores.core_ik.values
dv=d.groupby('units').agg(n=('ik14','size'),delta=('delta','median')).reset_index(); dv=dv[dv.n>=5]
dl=dv.delta.values; dn=dv.n.values; du=dv.units.values
t=pd.read_parquet(S+'deco_truth.parquet'); t=t[t.fam_reach_m==True]; t=pd.concat([t[t.set=='NP-TIMS'],t[t.set=='NP-OTHER'].sample(220,random_state=0)])
q=pd.concat([pd.read_parquet('data/processed/va/valpack/queries_np_tims.parquet'),pd.read_parquet('data/processed/va/valpack/queries_np_other.parquet')])
qg={k:g for k,g in q[q.molecule_id.isin(t.molecule_id)].groupby('molecule_id')}
H=1.007276; W=18.010565
def evid_vec(ks,g):
    best=np.zeros(len(ks))
    for s in g.itertuples():
        mz=np.asarray(s.ms2_mzs,float); it=np.asarray(s.ms2_normalized_intensities,float); o=np.argsort(mz); mz=mz[o]; it=it[o]
        if len(mz)==0: continue
        offs=[H,H-W,H-2*W,H-3*W]+([22.98922] if 'Na' in s.adduct else []) if s.ionization_mode=='positive' else [-H,-H-W]
        for off in offs:
            x=ks+off; j=np.clip(np.searchsorted(mz,x),1,len(mz)-1)
            for jj in (j-1,j):
                ok=np.abs(mz[jj]-x)<np.maximum(0.004,x*8e-6)
                best=np.maximum(best,np.where(ok,it[jj],0))
    return best
out=[]
for r in t.itertuples():
    M=r.mono_mass; g=qg.get(r.molecule_id)
    P=[]
    for delta,n,u in zip(dl,dn,du):
        lo=np.searchsorted(cmass,(M-delta)-M*10e-6); hi=np.searchsorted(cmass,(M-delta)+M*10e-6)
        for j in range(lo,hi): P.append((cik[j],u,cn[j],n,cmass[j]))
    if not P: out.append(dict(mid=r.molecule_id,n=0)); continue
    p=pd.DataFrame(P,columns=['core','units','nmem','nfreq','cmass'])
    p['true']=(p.core==r.core_ik)&(p.units==r.units)
    p.loc[p.true,'nmem']=max(r.nmem,1)
    p['prior']=np.log(p.nmem)+0.5*np.log(p.nfreq)
    u=p.drop_duplicates('core'); ev=dict(zip(u.core,evid_vec(u.cmass.values.astype(float),g))) if g is not None else {}
    p['ev']=p.core.map(ev).fillna(0)
    p['sc']=p.prior+3.0*(p.ev>=0.02)+2*p.ev
    def rk(col,sub=None):
        x=p if sub is None else p[sub]
        if not x.true.any(): return 0
        return int((x[col]>x[col][x.true].max()).sum())+1
    out.append(dict(mid=r.molecule_id,set=r.set,k=r.k,n=len(p),ncore=p.core.nunique(),has_true=bool(p.true.any()),true_ev=float(p.ev[p.true].max()) if p.true.any() else np.nan,n_ev=int((p.ev>=0.02).sum()),ncore_ev=p[p.ev>=0.02].core.nunique(),rk_prior=rk('prior'),rk_sc=rk('sc'),place=r.place))
o=pd.DataFrame(out); o.to_parquet(S+'deco_win.parquet')
print(o[['n','ncore','n_ev','ncore_ev','place']].describe(percentiles=[.5,.9]).round(1))
print('true pair in window',o.has_true.mean().round(3),'true core ion seen (>=0.02)',(o.true_ev>=0.02).mean().round(3))
for st,g in o.groupby('set'):
    print(st,len(g),'pair-level top1 prior',(g.rk_prior==1).mean().round(3),'top5',((g.rk_prior>0)&(g.rk_prior<=5)).mean().round(3),'| prior+core-ion top1',(g.rk_sc==1).mean().round(3),'top5',((g.rk_sc>0)&(g.rk_sc<=5)).mean().round(3),'top20',((g.rk_sc>0)&(g.rk_sc<=20)).mean().round(3))
print(o.groupby(o.k.clip(1,4)).agg(n=('n','size'),win=('n','median'),win_ev=('n_ev','median'),top1=('rk_sc',lambda x:(x==1).mean()),top5=('rk_sc',lambda x:((x>0)&(x<=5)).mean()),ev=('true_ev',lambda x:(x>=0.02).mean())).round(3))
