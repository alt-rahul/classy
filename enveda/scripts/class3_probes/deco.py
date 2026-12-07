import sys; sys.path.insert(0,'scripts/class3_probes')
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
from sug import sugar_rings
EST=Chem.MolFromSmarts('[CX3;!R](=O)[OX2;!R][#6]')   # acyclic C and O -> not lactone
EST2=Chem.MolFromSmarts('[CX3](=O)!@[OX2]!@[#6]')
def decompose(smi):
    """-> (core_smiles, n_sites, tuple(sorted unit smiles)) or None if undecorated/failed"""
    m=Chem.MolFromSmiles(smi)
    if m is None: return None
    bonds=set(); 
    for c,o1,o,c2 in m.GetSubstructMatches(EST2):
        bonds.add(m.GetBondBetweenAtoms(c,o).GetIdx())
    for ring,(c,o) in sugar_rings(m):
        if m.GetAtomWithIdx(o).GetDegree()==2: bonds.add(m.GetBondBetweenAtoms(c,o).GetIdx())
    if not bonds: return None
    fm=Chem.FragmentOnBonds(m,sorted(bonds),addDummies=True,dummyLabels=[(0,0)]*len(bonds))
    try: frs=Chem.GetMolFrags(fm,asMols=True)
    except Exception: return None
    frs=sorted(frs,key=lambda x:-x.GetNumHeavyAtoms())
    core=frs[0]
    nsite=sum(1 for a in core.GetAtoms() if a.GetAtomicNum()==0)
    def clean(f):
        # replace dummies by H (delete)
        rw=Chem.RWMol(f)
        for a in sorted([a.GetIdx() for a in rw.GetAtoms() if a.GetAtomicNum()==0],reverse=True): rw.RemoveAtom(a)
        try:
            x=rw.GetMol(); Chem.SanitizeMol(x); return Chem.MolToSmiles(x)
        except Exception: return None
    cs=clean(core)
    if cs is None or core.GetNumHeavyAtoms()-nsite<6: return None
    units=[]
    for f in frs[1:]:
        u=Chem.MolToSmiles(f)   # keep dummies: encodes connectivity (acyl *C(=O)R ; sugar with several *)
        units.append(u)
    return cs,nsite,tuple(sorted(units))
if __name__=='__main__':
    import time
    for s in ['CC(=O)OC1CC(O)C(OC(=O)C(C)=CC)C1OC2OC(CO)C(O)C(O)C2O','C=C1CC23CCC4C(C)(C(=O)OC5OC(CO)C(O)C(O)C5O)CCCC4(C)C2CCC1(OC1OC(CO)C(O)C(OC2OC(CO)C(O)C(O)C2O)C1OC1OC(CO)C(O)C(O)C1O)C3','COC(=O)c1ccccc1']:
        print(decompose(s))
