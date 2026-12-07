import sys; sys.path.insert(0,'scripts/class3_probes')
import numpy as np, pandas as pd, pickle
from collections import Counter
from mmp_build import cuts, h64
S='scripts/class3_probes/_out/'
H=np.concatenate([np.load(S+f'mmp_h{i}.npy') for i in (0,1)]); Mm=np.concatenate([np.load(S+f'mmp_m{i}.npy') for i in (0,1)]); Sr=np.concatenate([np.load(S+f'mmp_s{i}.npy') for i in (0,1)])
RC=Counter()
for i in (0,1): RC.update(pickle.load(open(S+f'mmp_r{i}.pkl','rb')))
Rn=Counter(); Rx=Counter()
for (r,isx),n in RC.items(): (Rx if isx else Rn)[r]+=n
print('cut records',len(H),'distinct cores',len(np.unique(H)),'distinct R np/train',len(Rn),'train_x',len(Rx))
print('top R np',Rn.most_common(25)); print('top R e180',Rx.most_common(25))
hs_np=set(H[Sr<2].tolist()); hs_x=set(H[Sr==2].tolist())
def reach(smiles,hs,R,ks=(200,1000,5000)):
    voc=[r for r,_ in R.most_common(max(ks))]; rank={r:i for i,r in enumerate(voc)}
    res={k:0 for k in ks}; resbig={k:0 for k in ks}; n=0
    for s in smiles:
        c=cuts(s); n+=1; best=10**9; bestbig=10**9
        for cs,rs,cm,rm in c:
            if h64(cs) in hs and rs in rank:
                best=min(best,rank[rs])
                if rm>60: bestbig=min(bestbig,rank[rs])
        for k in ks:
            res[k]+=best<k; resbig[k]+=bestbig<k
    return {k:round(v/n,3) for k,v in res.items()},{k:round(v/n,3) for k,v in resbig.items()}
m=pd.read_parquet('data/processed/va/valpack/molecules.parquet')
for st in ['NP-TIMS','NP-OTHER']:
    g=m[m.set==st]; g=g.sample(min(len(g),600),random_state=0)
    print(st,'MMP reach (1/3 index; any R / R>60Da) by vocab size',reach(g.smiles,hs_np|hs_x,Rn))
st=pd.read_parquet('data/processed/train/structures.parquet',columns=['smiles','in_pubchem','n_lib_enveda-180','mono_mass'])
e=st[(st['n_lib_enveda-180']>0)&(~st.in_pubchem)].sample(600,random_state=0)
print('e180 non-PubChem: MMP reach with e180 cores+R',reach(e.smiles,hs_x,Rx),' with all cores',reach(e.smiles,hs_x|hs_np,Rx))
# window size
def window(masses,srcmask,R,K):
    u,idx=np.unique(H[srcmask],return_index=True); cmass=np.sort(Mm[srcmask][idx].astype(np.float64))
    voc=[r for r,_ in R.most_common(K)]
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    rmass=[]
    for r in voc:
        try: rmass.append(ExactMolWt(Chem.MolFromSmiles(r.replace('*','[H]'))) -1.00782503)
        except Exception: rmass.append(np.nan)
    rmass=np.array(rmass); out=[]
    for M in masses:
        lo=np.searchsorted(cmass,(M-rmass)-M*10e-6); hi=np.searchsorted(cmass,(M-rmass)+M*10e-6); out.append(int(np.nansum(hi-lo)))
    return np.percentile(out,[25,50,75,90]).round(0)
print('window (core,R) pairs x3 to scale to full index: e180 K=1000',window(e.mono_mass.values[:300],Sr==2,Rx,1000),'K=5000',window(e.mono_mass.values[:300],Sr==2,Rx,5000))
g=m[m.set=='NP-OTHER'].sample(300,random_state=0)
print('NP K=1000',window(g.mono_mass.values,Sr<2,Rn,1000))
