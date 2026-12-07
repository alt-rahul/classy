from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
def sugar_rings(m):
    ri=m.GetRingInfo(); out=[]
    for ring in ri.AtomRings():
        if len(ring) not in (5,6): continue
        ats=[m.GetAtomWithIdx(i) for i in ring]
        os_=[a for a in ats if a.GetSymbol()=='O']
        if len(os_)!=1: continue
        cs=[a for a in ats if a.GetSymbol()=='C']
        if len(cs)!=len(ring)-1: continue
        if any(a.GetIsAromatic() or a.GetHybridization()!=Chem.HybridizationType.SP3 for a in cs): continue
        if any(ri.NumAtomRings(i)>1 for i in ring): continue
        rs=set(ring); exo=0; anom=None
        for a in cs:
            for n in a.GetNeighbors():
                if n.GetIdx() in rs: continue
                if n.GetSymbol() in ('O','N'):
                    exo+=1
                    if any(x.GetIdx()==os_[0].GetIdx() for x in a.GetNeighbors()) and n.GetSymbol()=='O': anom=(a.GetIdx(),n.GetIdx())
        if exo>=3 and anom is not None: out.append((ring,anom))
    return out
def strip(smi):
    """returns (n_sugars, aglycone_smiles or None)"""
    m=Chem.MolFromSmiles(smi)
    if m is None: return 0,None
    sr=sugar_rings(m)
    if not sr: return 0,smi
    sug=set()
    for ring,_ in sr: sug|=set(ring)
    bonds=[]
    for ring,(c,o) in sr:
        oa=m.GetAtomWithIdx(o)
        if oa.GetDegree()==2:
            b=m.GetBondBetweenAtoms(c,o); bonds.append(b.GetIdx())
    # also cut C-glycoside? no
    if not bonds: return len(sr),None
    fm=Chem.FragmentOnBonds(m,list(set(bonds)),addDummies=False)
    frags=Chem.GetMolFrags(fm,asMols=False)
    best=None
    for f in frags:
        if set(f)&sug: continue
        if best is None or len(f)>len(best): best=f
    if best is None or len(best)<6: return len(sr),None
    em=Chem.RWMol(fm)
    for i in sorted(set(range(fm.GetNumAtoms()))-set(best),reverse=True): em.RemoveAtom(i)
    try:
        mm=em.GetMol(); Chem.SanitizeMol(mm); return len(sr),Chem.MolToSmiles(mm)
    except Exception: return len(sr),None
