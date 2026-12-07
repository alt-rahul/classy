import pandas as pd, numpy as np
S='scripts/class3_probes/_out/'
L='data/processed/library/'
meta=pd.read_parquet(L+'meta.parquet',columns=['ik14','precursor_mz','adduct','polarity','n_peaks'])
off=np.load(L+'offsets.npy',mmap_mode='r'); PM=np.load(L+'peaks_mz.npy',mmap_mode='r'); PI=np.load(L+'peaks_int.npy',mmap_mode='r')
print(meta.polarity.unique()[:4], meta.adduct.value_counts().head(5).to_dict())
ok=meta.adduct.isin(['[M+H]+','[M-H]-','[M-H2O+H]+'])&(meta.n_peaks>=5)
lib=meta[ok].reset_index().rename(columns={'index':'row'}).sort_values('precursor_mz').reset_index(drop=True)
lpm=lib.precursor_mz.values; lpos=lib.polarity.astype(str).str.startswith('pos').values if lib.polarity.dtype==object else (lib.polarity.values>0)
d=pd.read_parquet(S+'deco_np.parquet'); core_of=dict(zip(d.ik14,d.core_ik))
t=pd.read_parquet(S+'deco_truth.parquet'); t=t[t.deco==True]
t=pd.concat([t[t.set=='NP-TIMS'],t[t.set=='NP-OTHER'].sample(330,random_state=0)])
nb=pd.read_parquet('data/processed/validation/c3h_neighbours.parquet'); nbd={k:set(v.split(';')) for k,v in zip(nb.mkey,nb.ik14)}
q=pd.concat([pd.read_parquet('data/processed/va/valpack/queries_np_tims.parquet'),pd.read_parquet('data/processed/va/valpack/queries_np_other.parquet')])
qg={k:g for k,g in q[q.molecule_id.isin(t.molecule_id)].groupby('molecule_id')}
U={'hex':162.05282,'dhex':146.05791,'pen':132.04226,'hexA':176.03209,'Ac':42.01056,'C5H6O':82.04186,'C4H6O':70.04186,'C5H8O':84.05751,'Bz':104.02621,'cinn':130.04186,'coum':146.03678,'caff':162.03169,'fer':176.04734,'gall':152.01096,'mal':86.00039,'Me':14.01565}
import itertools
NL=set()
for k in (1,2,3):
    for c in itertools.combinations_with_replacement(list(U.values()),k): NL.add(round(sum(c),4))
NL=np.array(sorted(NL)); W=18.010565
def cos(qmz,qit,lmz,lit,tol=0.01):
    if len(qmz)==0 or len(lmz)==0: return 0,0
    j=np.clip(np.searchsorted(lmz,qmz),1,len(lmz)-1)
    best=np.where(np.abs(lmz[j-1]-qmz)<np.abs(lmz[j]-qmz),j-1,j); okm=np.abs(lmz[best]-qmz)<=tol
    if okm.sum()==0: return 0,0
    # one-to-one approx: keep best intensity per lib peak
    s=0.0; used={}
    for a,b in zip(np.where(okm)[0],best[okm]):
        v=qit[a]*lit[b]
        if v>used.get(b,0): used[b]=v
    s=sum(used.values())
    return s/(np.linalg.norm(qit)*np.linalg.norm(lit)+1e-12),len(used)
out=[]
for r in t.itertuples():
    g=qg.get(r.molecule_id); 
    if g is None: continue
    mask=nbd.get(r.mkey,set())|{r.ik14,r.truth_ik14}
    hits=[]
    for s in g.itertuples():
        pos=s.ionization_mode=='positive'
        if s.adduct not in ('[M+H]+','[M-H]-','[M+NH4]+'): continue
        mz=np.asarray(s.ms2_mzs,float); it=np.asarray(s.ms2_normalized_intensities,float); o=np.argsort(mz); mz=mz[o]; it=it[o]
        pm=s.precursor_mz-(17.02655 if s.adduct=='[M+NH4]+' else 0)
        for f,fi in zip(mz,it):
            if fi<0.05 or f<120: continue
            loss=pm-f
            if loss<40: continue
            dd=np.abs(NL-loss).min(); dd2=np.abs(NL+W-loss).min()
            if min(dd,dd2)>0.006: continue
            lo=np.searchsorted(lpm,f-0.006); hi=np.searchsorted(lpm,f+0.006)
            k=mz<=f+0.01; qmz=mz[k]; qit=np.sqrt(it[k])
            # drop the pseudo-precursor peak itself
            kk=np.abs(qmz-f)>0.02; qmz=qmz[kk]; qit=qit[kk]
            if len(qmz)<4: continue
            for j in range(lo,hi):
                if lpos[j]!=pos: continue
                ik=lib.ik14.values[j]
                if ik in mask: continue
                row=lib.row.values[j]; a,b=off[row],off[row+1]
                lmz=np.asarray(PM[a:b],float); lit=np.sqrt(np.asarray(PI[a:b],float)); kk2=np.abs(lmz-f)>0.02
                c,n=cos(qmz,qit,lmz[kk2],lit[kk2])
                if n>=5: hits.append((c,n,ik,round(loss,4)))
    hits.sort(reverse=True)
    top=hits[0] if hits else (0,0,None,None)
    out.append(dict(mid=r.molecule_id,set=r.set,k=r.k,core_ik=r.core_ik,fam_reach=r.fam_reach,va=r.va,top1=r.top1,cos=top[0],hit=top[2],hit_is_core=(top[2]==r.core_ik),hit_same_family=(core_of.get(top[2])==r.core_ik) or (top[2]==r.core_ik),nhits=len(hits)))
o=pd.DataFrame(out); o.to_parquet(S+'ms3.parquet')
print('truths',len(o),'with any pseudo-MS3 hit',(o.nhits>0).mean().round(3))
for thr in (0.6,0.7,0.8):
    s=o[o.cos>=thr]; print('best cos>=',thr,'fires on',round(len(s)/len(o),3),'of decorated truths; hit = exact stripped core:',s.hit_is_core.mean().round(3),'; hit in same core family:',s.hit_same_family.mean().round(3),'; fired & VA missed:',((~s.va)).mean().round(3))
print(o.groupby('set').apply(lambda g: pd.Series(dict(n=len(g),fire07=(g.cos>=0.7).mean(),correct07=((g.cos>=0.7)&g.hit_is_core).mean(),correct_new=((g.cos>=0.7)&g.hit_is_core&(g.top1==0)).mean()))).round(3))
