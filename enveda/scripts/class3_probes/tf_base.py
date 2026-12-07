"""tf_base: per test molecule: neutral mass (adduct consensus), mode set, n spectra, top-list formulas."""
import numpy as np, pandas as pd, collections
from rdkit import Chem, RDLogger
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
OUT='scripts/class3_probes/_out/'
AD={'[M+H]+':1.007276,'[M+Na]+':22.989218,'[M+NH4]+':18.033823,'[M+K]+':38.963158,'[M-H]-':-1.007276,'[M+CH2O2-H]-':44.998201,'[M+Cl]-':34.969402}
t=pd.read_parquet('data/raw/test.parquet')
t['nm']=t.precursor_mz-t.adduct.map(AD)
s=pd.read_csv('submissions/20261127_r1_ranker.csv').set_index('molecule_id').smiles
rows=[]
for m,g in t.groupby('molecule_id'):
    nms=g.groupby('adduct').nm.median()
    nm=np.median(g.nm); spread=(g.nm.max()-g.nm.min())
    sm=s[m].split(';'); fs=[];ms=[]
    for x in sm:
        mol=Chem.MolFromSmiles(x)
        if mol is None: fs.append(None); ms.append(np.nan); continue
        fs.append(CalcMolFormula(mol)); ms.append(ExactMolWt(mol))
    c=collections.Counter(fs)
    rows.append(dict(molecule_id=m,nm=nm,nm_spread=spread,adducts=','.join(f'{a}x{n}' for a,n in g.adduct.value_counts().items()),
        modes=''.join(sorted(set(x[0] for x in g.ionization_mode))),nspec=len(g),maxbpi=g.base_peak_intensity.max(),
        top1=sm[0],f1=fs[0],m1=ms[0],ppm1=(ms[0]-nm)/nm*1e6,nform=len(c),fmaj=c.most_common(1)[0][0],fmaj_n=c.most_common(1)[0][1],nlist=len(sm),
        forms=';'.join(f'{k}:{v}' for k,v in c.most_common(5))))
d=pd.DataFrame(rows); d.to_parquet(OUT+'tf_base.parquet')
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',70)
print(d.modes.value_counts()); print(d.nm.describe()); print(d.ppm1.abs().describe()); print((d.ppm1.abs()>10).sum())
print(d[d.ppm1.abs()>10][['molecule_id','nm','adducts','f1','m1','ppm1','forms']].to_string())
print(d.nm_spread.describe()); print(d[d.nm_spread>0.01][['molecule_id','nm','nm_spread','adducts']].to_string())
print(d[['molecule_id','nm','adducts','f1','top1']].head(60).to_string())
