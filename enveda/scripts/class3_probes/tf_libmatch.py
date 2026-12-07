"""tf_libmatch: for each test spectrum, best binned cosine to train spectra of the same adduct
and precursor (+-10 ppm). Writes _out/tf_libmatch.parquet (per test molecule) and
_out/tf_trainsub.parquet (matched train rows, without peaks)."""
import numpy as np, pandas as pd, pyarrow.parquet as pq, time
OUT='scripts/class3_probes/_out/'
t=pd.read_parquet('data/raw/test.parquet')
def vec(mz,it,pmz,bw=0.02):
    mz=np.asarray(mz,float); it=np.asarray(it,float)
    k=(mz<pmz-1.5)&(it>0)
    if k.sum()==0: k=it>0
    b=np.round(mz[k]/bw).astype(np.int64); v=np.sqrt(it[k])
    d={}
    for bb,vv in zip(b,v): d[bb]=d.get(bb,0)+vv
    n=np.sqrt(sum(x*x for x in d.values())) or 1
    return {a:x/n for a,x in d.items()}
def cos(a,b):
    if len(a)>len(b): a,b=b,a
    s=0.
    for k,x in a.items():
        y=b.get(k)
        if y is None:
            y=b.get(k+1) or b.get(k-1)
        if y: s+=x*y
    return min(s,1.0)
tv=[vec(r.ms2_mzs,r.ms2_normalized_intensities,r.precursor_mz) for r in t.itertuples()]
t['best']=0.; t['best_smiles']=None; t['best_ik']=None; t['nlib']=0
order={}
for a,g in t.groupby('adduct'):
    idx=g.index.values; p=g.precursor_mz.values; o=np.argsort(p); order[a]=(p[o],idx[o])
f=pq.ParquetFile('data/raw/train.parquet')
cols=['normalized_smiles','inchikey14','molecular_formula','adduct','precursor_mz','ms2_mzs','ms2_normalized_intensities','ingest_lib','instrument_type']
t0=time.time(); sub=[]
best=np.zeros(len(t)); bs=[None]*len(t); bi=[None]*len(t); bf=[None]*len(t); nl=np.zeros(len(t),int)
iks=[set() for _ in range(len(t))]
for rg in range(f.metadata.num_row_groups):
    d=f.read_row_group(rg,columns=cols).to_pandas()
    for a,g in d.groupby('adduct'):
        if a not in order: continue
        ps,ix=order[a]
        pm=g.precursor_mz.values
        lo=np.searchsorted(ps,pm*(1-10e-6)); hi=np.searchsorted(ps,pm*(1+10e-6))
        for j in np.nonzero(hi>lo)[0]:
            r=g.iloc[j]
            v=vec(r.ms2_mzs,r.ms2_normalized_intensities,r.precursor_mz)
            for k in range(lo[j],hi[j]):
                ti=ix[k]; c=cos(tv[ti],v); nl[ti]+=1; iks[ti].add(r.inchikey14)
                if c>best[ti]: best[ti]=c; bs[ti]=r.normalized_smiles; bi[ti]=r.inchikey14; bf[ti]=r.molecular_formula
    print(rg,f.metadata.num_row_groups,round(time.time()-t0),flush=True)
t['best']=best; t['best_smiles']=bs; t['best_ik']=bi; t['best_formula']=bf; t['nlib']=nl; t['nlib_mol']=[len(x) for x in iks]
t.drop(columns=['ms2_mzs','ms2_normalized_intensities','collision_energy_ev']).to_parquet(OUT+'tf_libmatch_spec.parquet')
