"""W6: inputs for the GLACIER-PosNeg bank scoring kernel (docs/W6_NEGATIVE.md).

For every bank molecule with at least one negative-mode spectrum (drug bank data/processed/bank: 21 negative-only +
66 dual; NP bank data/processed/bank_np: 24 + 111) this writes one runner item: the molecule's NEGATIVE spectra only
(adducts mapped to GLACIER's ion table: [M+CH2O2-H]- -> [M+CHO2]-) and a candidate list = the truth + same-formula
decoys. The decoys stand in for the fork's own lists until tonight's bank run lands (then ``--lists`` adds the
fork's final lists to the same items):

- PubChem tier (data/processed/db/pubchem, same formula): the NPOP most popular (log1p sid + synonym + patent +
  depositor counts) and the NSIM most similar to the truth (Morgan r2 2048 Tanimoto), truth key excluded;
- NP tier (data/processed/db/np, same formula, NP bank only): the NNP most similar.

Only the truth key is used to pick decoys (similar decoys make the test harder, as the fork's FPNet retrieval does);
the scorer never sees which row is the truth.

    python scripts/negl_bank_inputs.py [--lists bank=DIR/submission_pre_rrf.csv --lists banknp=...]

Writes data/processed/negl/bank_inputs/: negl_items.json (runner items, mid = '<bank>:<molecule_id>'),
cands.parquet (bank, molecule_id, smiles, is_truth, source, mkey, fold), negl_items_manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as pds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi import paths  # noqa: E402
from casmi.metric import mkey  # noqa: E402

OUT = paths.PROCESSED / "negl" / "bank_inputs"
BANKS = {"bank": paths.PROCESSED / "bank", "banknp": paths.PROCESSED / "bank_np"}
PUBCHEM = paths.PROCESSED / "db" / "pubchem"
NPDB = paths.PROCESSED / "db" / "np" / "np.parquet"
ADDUCT_MAP = {"[M-H]-": "[M-H]-", "[M+Cl]-": "[M+Cl]-", "[M-H2O-H]-": "[M-H2O-H]-", "[M+CH2O2-H]-": "[M+CHO2]-",
              "[M+CHO2]-": "[M+CHO2]-", "[M+HCOO]-": "[M+CHO2]-", "[M+FA-H]-": "[M+CHO2]-"}
FOLDS = paths.EXTERNAL / "dmitriigluzdov_identity_folds" / "structures.parquet"   # dataset casmi26-identity-disjoint-validation-folds


def _flist(x):
    return [float(v) for v in x] if x is not None else []


def _s(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return str(x)


def neg_spectra(rows: pd.DataFrame) -> list[dict]:
    out = []
    for r in rows.itertuples(index=False):
        if str(r.ionization_mode).lower() != "negative":
            continue
        ad = ADDUCT_MAP.get(str(r.adduct).strip())
        if ad is None:
            continue
        out.append(dict(mz=_flist(r.ms2_mzs), it=_flist(r.ms2_normalized_intensities), prec=float(r.precursor_mz),
                        adduct=ad, mode="negative", instrument=_s(r.instrument_type),
                        ce_ev=_flist(r.collision_energy_ev) if r.collision_energy_ev is not None else None,
                        ce_orig=_s(r.collision_energy_orig), ce_units=_s(r.collision_energy_orig_units)))
    return out


def _fp(smi: str):
    from rdkit import Chem, DataStructs  # noqa: F401
    from rdkit.Chem import rdFingerprintGenerator
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    return rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048).GetFingerprint(m)


def _tanimoto(ref, smis: list[str]) -> np.ndarray:
    from rdkit import DataStructs
    fps = [_fp(s) for s in smis]
    out = np.full(len(smis), -1.0)
    ok = [i for i, f in enumerate(fps) if f is not None]
    if ref is None or not ok:
        return out
    sims = DataStructs.BulkTanimotoSimilarity(ref, [fps[i] for i in ok])
    out[ok] = sims
    return out


def same_formula_pubchem(formula: str, mass: float) -> pd.DataFrame:
    shards = sorted({int(10 * math.floor((mass + d) / 10.0)) for d in (-0.02, 0.0, 0.02)})
    parts = []
    for s in shards:
        p = PUBCHEM / f"mass_{s:04d}.parquet"
        if not p.is_file():
            continue
        ds = pds.dataset(str(p))
        t = ds.to_table(columns=["ik14", "smiles", "formula", "sid_count", "synonym_count", "pc_patent_count",
                                 "n_depositors"], filter=pds.field("formula") == formula).to_pandas()
        parts.append(t)
    if not parts:
        return pd.DataFrame(columns=["ik14", "smiles", "pop"])
    d = pd.concat(parts, ignore_index=True).drop_duplicates("ik14")
    pop = sum(np.log1p(d[c].fillna(0).clip(lower=0).astype(float)) for c in
              ("sid_count", "synonym_count", "pc_patent_count", "n_depositors"))
    return d.assign(pop=pop)[["ik14", "smiles", "pop"]]


def same_formula_np(np_df: pd.DataFrame, formula: str) -> pd.DataFrame:
    return np_df[np_df.formula == formula][["ik14", "smiles"]].drop_duplicates("ik14")


def build(npop: int, nsim: int, nnp: int, lists: dict[str, Path]) -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    fold = {}
    if FOLDS.is_file():
        S = pd.read_parquet(FOLDS, columns=["inchikey14", "fold_identity"])
        fold = dict(zip(S.inchikey14.astype(str).str[:14], S.fold_identity.astype(int)))
    np_df = pd.read_parquet(NPDB, columns=["ik14", "smiles", "formula"])
    fork_lists = {b: dict(pd.read_csv(p, dtype=str, keep_default_na=False).iloc[:, :2].values) for b, p in lists.items()}
    items, rows, stats = [], [], {}
    for bank, d in BANKS.items():
        te = pd.read_parquet(d / "bank_test.parquet")
        tr = pd.read_parquet(d / "bank_truth.parquet").set_index("molecule_id")
        st = dict(molecules=0, neg_only=0, dual=0, spectra=0, cands=0, fork_list_cands=0)
        for mid, g in te.groupby("molecule_id", sort=True):
            modes = set(g.ionization_mode.astype(str).str.lower())
            if "negative" not in modes:
                continue
            sp = neg_spectra(g)
            if not sp:
                continue
            t = tr.loc[mid]
            truth, formula, mass = str(t.smiles), str(t.formula), float(t.mono_mass)
            tkey = mkey(truth)
            cands = [(truth, True, "truth")]
            seen = {tkey}
            pc = same_formula_pubchem(formula, mass)
            pc = pc[pc.ik14 != str(t.ik14)]
            if len(pc):
                pc = pc.assign(sim=_tanimoto(_fp(truth), pc.smiles.tolist()))
                pick = pd.concat([pc.sort_values(["pop", "ik14"], ascending=[False, True]).head(npop).assign(src="pubchem_pop"),
                                  pc.sort_values(["sim", "ik14"], ascending=[False, True]).head(nsim).assign(src="pubchem_sim")])
                for s, src in zip(pick.smiles, pick.src):
                    k = mkey(s)
                    if k and k not in seen:
                        seen.add(k)
                        cands.append((s, False, src))
            if bank == "banknp" and nnp > 0:
                nd = same_formula_np(np_df, formula)
                nd = nd[nd.ik14 != str(t.ik14)]
                if len(nd):
                    nd = nd.assign(sim=_tanimoto(_fp(truth), nd.smiles.tolist())).sort_values(["sim", "ik14"], ascending=[False, True]).head(nnp)
                    for s in nd.smiles:
                        k = mkey(s)
                        if k and k not in seen:
                            seen.add(k)
                            cands.append((s, False, "np_sim"))
            fl = [x for x in str(fork_lists.get(bank, {}).get(mid, "")).split(";") if x][:25]
            for s in fl:
                k = mkey(s)
                if k and k not in seen:
                    seen.add(k)
                    cands.append((s, k == tkey, "fork_list"))
                    st["fork_list_cands"] += 1
            key = f"{bank}:{mid}"
            items.append(dict(mid=key, spectra=sp, cands=[c[0] for c in cands]))
            f = fold.get(str(t.ik14), -1)
            for s, is_t, src in cands:
                rows.append(dict(bank=bank, molecule_id=mid, smiles=s, is_truth=bool(is_t), source=src,
                                 mkey=mkey(s), fold=int(f), polarity="neg" if modes == {"negative"} else "dual"))
            st["molecules"] += 1
            st["neg_only" if modes == {"negative"} else "dual"] += 1
            st["spectra"] += len(sp)
            st["cands"] += len(cands)
        stats[bank] = st
        print(bank, st, f"{time.time() - t0:.0f} s", flush=True)
    (OUT / "negl_items.json").write_text(json.dumps(items))
    cdf = pd.DataFrame(rows)
    cdf.to_parquet(OUT / "cands.parquet", index=False)
    man = dict(stats=stats, npop=npop, nsim=nsim, nnp=nnp, lists={b: str(p) for b, p in lists.items()},
               items=len(items), rows=len(cdf), seconds=round(time.time() - t0, 1),
               sha256_items=hashlib.sha256((OUT / "negl_items.json").read_bytes()).hexdigest())
    (OUT / "negl_items_manifest.json").write_text(json.dumps(man, indent=1))   # not MANIFEST.json (kaggle_publish)
    print(json.dumps(man, indent=1))
    return man


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--npop", type=int, default=15)
    ap.add_argument("--nsim", type=int, default=25)
    ap.add_argument("--nnp", type=int, default=10)
    ap.add_argument("--lists", action="append", default=[], help="BANK=PATH of the fork's final bank lists (csv)")
    a = ap.parse_args(argv)
    lists = {}
    for x in a.lists:
        b, p = x.split("=", 1)
        assert b in BANKS, b
        lists[b] = Path(p)
    build(a.npop, a.nsim, a.nnp, lists)
    return 0


if __name__ == "__main__":
    sys.exit(main())
