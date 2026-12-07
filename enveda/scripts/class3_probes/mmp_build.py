import sys, hashlib, numpy as np, pandas as pd, pickle
from collections import Counter
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
PT=Chem.GetPeriodicTable()
def h64(s): return int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little',signed=True)
def cuts(smi, maxR=14):
    m=Chem.MolFromSmiles(smi)
    if m is None or m.GetNumAtoms()>90: return []
    am=[PT.GetMostCommonIsotopeMass(a.GetAtomicNum())+a.GetTotalNumHs()*1.00782503 for a in m.GetAtoms()]
    out=[]
    for b in m.GetBonds():
        if b.IsInRing() or b.GetBondType()!=Chem.BondType.SINGLE: continue
        try:
            fm=Chem.FragmentOnBonds(m,[b.GetIdx()],addDummies=True,dummyLabels=[(0,0)])
            fr=Chem.GetMolFrags(fm)
            if len(fr)!=2: continue
            a,c=fr
            if len(a)>len(c): a,c=c,a   # a = R (small)
            nR=len(a)-1
            if nR>maxR or len(c)-1<6: continue
            rs=Chem.MolFragmentToSmiles(fm,atomsToUse=list(a)); cs=Chem.MolFragmentToSmiles(fm,atomsToUse=list(c))
            rm=sum(am[i] for i in a if i<len(am))
            cm=sum(am[i] for i in c if i<len(am))
            out.append((cs,rs,cm,rm))
        except Exception: pass
    return out
if __name__=='__main__':
    part=int(sys.argv[1]); npart=int(sys.argv[2]); out=sys.argv[3]
    s=pd.read_parquet('data/processed/va_inputs/seeds.parquet',columns=['ik14','smiles','source','mono_mass'])
    v=pd.read_parquet('data/processed/va/valpack/molecules.parquet'); excl=set(v.ik14)|set(v.ik14_group)
    st=pd.read_parquet('data/processed/train/structures.parquet',columns=['ik14','in_pubchem','n_lib_enveda-180'])
    excl|=set(st[(st['n_lib_enveda-180']>0)&(~st.in_pubchem)].ik14)
    s=s[~s.ik14.isin(excl)&(s.mono_mass<900)]
    s=s.iloc[part::npart]
    H=[];Mm=[];Src=[];RC=Counter()
    for smi,src in zip(s.smiles,s.source):
        code=0 if src=='np' else (1 if src=='train' else 2)
        for cs,rs,cm,rm in cuts(smi):
            H.append(h64(cs)); Mm.append(cm); Src.append(code); RC[(rs,code==2)]+=1
    np.save(out+f'_h{part}.npy',np.array(H,dtype=np.int64)); np.save(out+f'_m{part}.npy',np.array(Mm,dtype=np.float32)); np.save(out+f'_s{part}.npy',np.array(Src,dtype=np.int8))
    pickle.dump(RC,open(out+f'_r{part}.pkl','wb'))
    print('done',part,len(H),len(RC))
