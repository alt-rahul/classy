"""tf_facts: hard spectral facts -> structural requirements, for filtering / demoting generated
candidate windows (VA rows, T1 anchor products, BRICS products) and library-derived list heads.

Importable (rdkit, numpy, pandas only):

    from tf_facts import spectral_facts, structure_features, contradictions, filter_window
    facts = spectral_facts(spectra_of_one_molecule)        # DataFrame rows of test.parquet format
    keep  = filter_window(facts, window_df.smiles)         # bool array, True = no contradiction

A fact is a neutral loss from the precursor ion (or a diagnostic ion) seen above an intensity
floor in at least one spectrum; each fact maps to a requirement on the candidate (a SMARTS
feature or an element count). Thresholds and the list of active facts were chosen on the C3h
mock (scripts/class3_probes/tf_eval.py); see docs/TEST_FORENSICS_1207.md for the numbers.
"""
from __future__ import annotations
import re
import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
RDLogger.DisableLog('rdApp.*')

# ---------------------------------------------------------------- candidate features
SMARTS = {
 # O/N/S-glycoside-like: ring acetal carbon in a saturated O-heterocycle carrying >= 2 more ring C-O
 # sugar ring, any linkage (O-, N-, S-, C-glycoside): saturated oxane / oxolane with >= 2 ring C-O/N
 'glyc': '[CX4;R]1([#6,#7,#8,#16])[OX2;R][CX4;R][CX4;R]([OX2,NX3])[CX4;R]([OX2,NX3])[CX4;R]1',
 'glyc5': '[CX4;R]1([#7,#8,#16])[OX2;R][CX4;R][CX4;R]([OX2,NX3])[CX4;R]1[OX2,NX3]',
 'acetyl_O': '[CH3]C(=O)[OX2][#6]',
 'acetyl_N': '[CH3]C(=O)[NX3]',
 'methoxy': '[CH3][OX2][#6]',
 'nmethyl': '[CH3][#7]',
 'cooh': '[CX3](=O)[OX2H1,OX1-]',
 'ester': '[CX3](=O)[OX2][#6]',
 'oh': '[OX2H1][#6;!$(C=O)]',
 'oh_aliph': '[OX2H1][CX4]',
 'nh2': '[NX3H2]',
 'sulf': '[SX4](=O)(=O)',
 'benzoyl': 'O=C([OX2,NX3])c1ccccc1',
 'cinnamoyl': 'O=C([OX2,NX3])C=Cc1ccccc1',
 'galloyl': 'O=C([OX2])c1cc([OX2])c([OX2])c([OX2])c1',
 'arom': 'a',
 'benzene': 'c1ccccc1',
 'prenyl': '[CH3]C([CH3])=C[CH2]',
}
_PATS = {k: Chem.MolFromSmarts(v) for k, v in SMARTS.items()}
_EL = re.compile(r'([A-Z][a-z]?)(\d*)')
VAL = {'C': 4, 'N': 3, 'P': 3, 'H': 1, 'F': 1, 'Cl': 1, 'Br': 1, 'I': 1, 'Si': 4, 'B': 3}

def parse_formula(f: str) -> dict:
    d = {}
    for e, n in _EL.findall(f.split('+')[0].split('-')[0]):
        d[e] = d.get(e, 0) + int(n or 1)
    return d

def structure_features(smiles: str) -> dict | None:
    """SMARTS counts + element counts (el_X) + rdbe of one candidate; None if unparsable."""
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    r = {k: len(m.GetSubstructMatches(p, maxMatches=20)) for k, p in _PATS.items()}
    r['glyc'] = max(r['glyc'], r.pop('glyc5'))
    f = parse_formula(CalcMolFormula(m))
    for e in ('C', 'H', 'N', 'O', 'S', 'P', 'Cl', 'Br', 'F'):
        r['el_' + e] = f.get(e, 0)
    r['rdbe'] = 1 + sum(n * (VAL.get(e, 2) - 2) for e, n in f.items()) / 2
    r['rings'] = m.GetRingInfo().NumRings()
    return r

# ---------------------------------------------------------------- spectral facts
PROTON = 1.007276
ADDUCT_SHIFT = {'[M+H]+': 1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158,
                '[M-H2O+H]+': -17.00274, '[M-2H2O+H]+': -35.0133, '[M-H]-': -1.007276,
                '[M-H2O-H]-': -19.01784, '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402}
# adducts whose precursor-referenced neutral losses are interpretable
LOSS_ADDUCTS = ('[M+H]+', '[M-H]-', '[M+NH4]+', '[M+Na]+', '[M-H2O+H]+')
# name: (loss mass, loss formula, polarity or None)
LOSSES = {
 'hex':    (162.05282, 'C6H10O5', None),
 'hexH2O': (180.06339, 'C6H12O6', None),
 'dhex':   (146.05791, 'C6H10O4', None),
 'dhexH2O':(164.06848, 'C6H12O5', None),
 'pent':   (132.04226, 'C5H8O4', None),
 'pentH2O':(150.05282, 'C5H10O5', None),
 'glcA':   (176.03209, 'C6H8O6', None),
 'AcOH':   (60.02113, 'C2H4O2', None),
 'ketene': (42.01056, 'C2H2O', None),
 'MeOH':   (32.02621, 'CH4O', None),
 'CH3':    (15.02348, 'CH3', None),
 'CO2':    (43.98983, 'CO2', None),
 'HCOOH':  (46.00548, 'CH2O2', None),
 'H2O':    (18.01056, 'H2O', None),
 '2H2O':   (36.02113, 'H4O2', None),
 'NH3':    (17.02655, 'H3N', None),
 'HCN':    (27.01090, 'CHN', None),
 'CH3NH2': (31.04220, 'CH5N', None),
 'SO3':    (79.95682, 'O3S', None),
 'SO2':    (63.96190, 'O2S', None),
 'H2S':    (33.98772, 'H2S', None),
 'HCl':    (35.97668, 'HCl', None),
 'HF':     (20.00623, 'HF', None),
 'HBr':    (79.92616, 'HBr', None),
 'benzoic':(122.03678, 'C7H6O2', None),
 'coumaric':(164.04734, 'C9H8O3', None),
 'coumaroyl':(146.03678, 'C9H6O2', None),
 'caffeic':(180.04226, 'C9H8O4', None),
 'caffeoyl':(162.03169, 'C9H6O3', None),
 'ferulic':(194.05791, 'C10H10O4', None),
 'feruloyl':(176.04734, 'C10H8O3', None),
 'gallic': (170.02152, 'C7H6O5', None),
 'galloyl':(152.01096, 'C7H4O4', None),
 'malonyl':(86.00039, 'C3H2O3', None),
 'C5H8':   (68.06260, 'C5H8', None),
 'C4H8':   (56.06260, 'C4H8', None),
}
# diagnostic ions (positive mode): name: (m/z, ion formula without charge)
IONS_POS = {
 'ion_benzyl': (91.05423, 'C7H7'), 'ion_phenyl': (77.03858, 'C6H5'), 'ion_benzoyl': (105.03349, 'C7H5O'),
 'ion_hexoxon': (163.06007, 'C6H11O5'), 'ion_hex145': (145.04954, 'C6H9O4'), 'ion_hex127': (127.03897, 'C6H7O3'),
 'ion_dhex147': (147.06519, 'C6H11O4'), 'ion_dhex129': (129.05462, 'C6H9O3'),
 'ion_caffeoyl': (163.03897, 'C9H7O3'), 'ion_coumaroyl': (147.04406, 'C9H7O2'), 'ion_feruloyl': (177.05462, 'C10H9O3'),
 'ion_galloyl': (153.01823, 'C7H5O4'),
}

def spectral_facts(spec, tol_da: float = 0.004, tol_ppm: float = 10.0) -> dict:
    """Max relative intensity (0..1) per fact over the molecule's spectra.

    ``spec``: DataFrame (or iterable of rows) with ms2_mzs, ms2_normalized_intensities,
    precursor_mz, adduct. Losses are taken from the precursor m/z of LOSS_ADDUCTS spectra; a
    loss is recorded with the intensity of the product peak. Keys: loss names, 'ion_*', plus
    'n_spec' (spectra usable for losses)."""
    out: dict = {}
    n = 0
    rows = spec.itertuples() if hasattr(spec, 'itertuples') else spec
    for r in rows:
        mz = np.asarray(r.ms2_mzs, float); it = np.asarray(r.ms2_normalized_intensities, float)
        if len(mz) == 0:
            continue
        it = it / (it.max() or 1.0)
        tol = max(tol_da, tol_ppm * 1e-6 * r.precursor_mz)
        if r.adduct in LOSS_ADDUCTS:
            n += 1
            for k, (lm, _, _) in LOSSES.items():
                t = r.precursor_mz - lm
                if t < 40:
                    continue
                j = np.nonzero(np.abs(mz - t) <= tol)[0]
                if len(j):
                    out[k] = max(out.get(k, 0.0), float(it[j].max()))
        if r.adduct in ('[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+'):
            for k, (im, _) in IONS_POS.items():
                j = np.nonzero(np.abs(mz - im) <= 0.003)[0]
                if len(j):
                    out[k] = max(out.get(k, 0.0), float(it[j].max()))
    out['n_spec'] = n
    return out

# ---------------------------------------------------------------- fact -> requirement
def _need_formula(loss):            # the candidate must contain the loss formula
    need = parse_formula(LOSSES[loss][1])
    return lambda f: all(f.get('el_' + e, 0) >= c for e, c in need.items() if e != 'H')

# name: (fact key, min intensity, requirement on the feature dict)
# RULES_ACTIVE is the subset that passed the truth-retention test (see tf_eval.py output)
RULES = {
 'hex->glyc':      ('hex', 0.05, lambda f: f['glyc'] > 0),
 'hexH2O->glyc':   ('hexH2O', 0.05, lambda f: f['glyc'] > 0),
 'dhex->glyc':     ('dhex', 0.05, lambda f: f['glyc'] > 0),
 'pent->glyc':     ('pent', 0.05, lambda f: f['glyc'] > 0),
 'glcA->glyc':     ('glcA', 0.05, lambda f: f['glyc'] > 0),
 'AcOH->acetylO':  ('AcOH', 0.10, lambda f: f['acetyl_O'] > 0),
 'ketene->acetyl': ('ketene', 0.10, lambda f: f['acetyl_O'] + f['acetyl_N'] > 0),
 'MeOH->OMe':      ('MeOH', 0.10, lambda f: f['methoxy'] > 0),
 'CH3->Me':        ('CH3', 0.10, lambda f: f['methoxy'] + f['nmethyl'] > 0),
 'CO2->carboxyl':  ('CO2', 0.10, lambda f: f['cooh'] + f['ester'] > 0),
 'H2O->O':         ('H2O', 0.05, lambda f: f['el_O'] > 0),
 '2H2O->O2':       ('2H2O', 0.05, lambda f: f['el_O'] > 1),
 'NH3->N':         ('NH3', 0.05, lambda f: f['el_N'] > 0),
 'HCN->N':         ('HCN', 0.05, lambda f: f['el_N'] > 0),
 'SO3->S':         ('SO3', 0.05, lambda f: f['el_S'] > 0),
 'SO2->S':         ('SO2', 0.05, lambda f: f['el_S'] > 0),
 'HCl->Cl':        ('HCl', 0.05, lambda f: f['el_Cl'] > 0),
 'hex->O5':        ('hex', 0.05, _need_formula('hex')),
 'dhex->O4':       ('dhex', 0.05, _need_formula('dhex')),
 'pent->O4':       ('pent', 0.05, _need_formula('pent')),
 'benzoic->benzoyl': ('benzoic', 0.10, lambda f: f['benzoyl'] > 0),
 'ion_benzoyl->benzoyl': ('ion_benzoyl', 0.20, lambda f: f['benzoyl'] > 0 or f['benzene'] > 0),
 'ion_benzyl->benzene': ('ion_benzyl', 0.20, lambda f: f['benzene'] > 0),
 'caffeoyl->cinn': ('caffeoyl', 0.10, lambda f: f['cinnamoyl'] > 0),
 'coumaroyl->cinn': ('coumaroyl', 0.10, lambda f: f['cinnamoyl'] > 0),
 'feruloyl->cinn': ('feruloyl', 0.10, lambda f: f['cinnamoyl'] > 0),
 'ion_caffeoyl->cinn': ('ion_caffeoyl', 0.20, lambda f: f['cinnamoyl'] > 0),
 'galloyl->galloyl': ('galloyl', 0.10, lambda f: f['galloyl'] > 0),
 'C5H8->prenyl':   ('C5H8', 0.10, lambda f: f['prenyl'] > 0),
}
# rules with truth precision >= 0.985 (n >= 30) on 3,250 C3h truths; thresholds in ACTIVE_THR
RULES_ACTIVE: tuple = ('H2O->O', '2H2O->O2', 'hex->O5', 'dhex->O4')
ACTIVE_THR = {'H2O->O': 0.05, '2H2O->O2': 0.05, 'hex->O5': 0.2, 'dhex->O4': 0.2}

def contradictions(facts: dict, feats: dict | None, rules=None, thr: dict | None = None) -> list:
    """Names of the rules whose fact fires for the spectra and whose requirement the candidate fails."""
    if feats is None:
        return []
    bad = []
    for name in (RULES_ACTIVE if rules is None else rules):
        key, t, req = RULES[name]
        if thr and name in thr:
            t = thr[name]
        elif rules is None:
            t = ACTIVE_THR.get(name, t)
        if facts.get(key, 0.0) >= t and not req(feats):
            bad.append(name)
    return bad

def filter_window(facts: dict, smiles, rules=None, cache: dict | None = None) -> np.ndarray:
    """True for the candidates with no contradiction (unparsable SMILES are kept)."""
    keep = []
    for s in smiles:
        if cache is not None and s in cache:
            f = cache[s]
        else:
            f = structure_features(s)
            if cache is not None:
                cache[s] = f
        keep.append(len(contradictions(facts, f, rules)) == 0)
    return np.asarray(keep, bool)
