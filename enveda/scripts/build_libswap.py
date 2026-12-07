"""W7: build the "libswap" spectral library: public MS/MS rows of structures that the 0.527 fork cannot see.

The fork's library sources (docs/W7_LIBRARIES.md section 1): train.parquet (Engine 1, entropy similarity, plus the
NP knowledge table's 751 external spectra of train structures), taeyangg4/casmi26-extlib-gnps-full (ExtLib Source A)
and samartalwar/casmi-2026-spectral-library-massbankharmonized (Source B). A structure is NEW when neither its
InChIKey14 nor its metric key (RDKit tautomer-canonical InChIKey14) is a structure of those three.

Inputs (all already on disk or staged by the W7 scratch scripts; nothing third-party is executed):
  --extlib DIR      data/processed/extlib (casmi-extlib v1 final files: massbank, gnps, mona, msnlib, massspecgym,
                    enveda180; gnps_multiplex and kaggle_gnpsfull are left out: combinatorial products / a subset of
                    Source A)
  --staged P ...    extra normalised parquet files (columns of stage_libs.COLS + optional exact_mass), e.g.
                    MS-DIAL VS19, MetaSci MSV000101494, Enveda labdanes
  --fork-keys P     parquet (ik14, smiles, mkey, lib) of the fork's library structures
Output (--out DIR): libswap_meta.parquet, libswap_offsets.npy (int64, N+1), libswap_mz.npy, libswap_in.npy (float32,
peaks sorted by m/z, base peak 1), libswap_structures.parquet, build_info.json (row counts and drops per filter).

Filters per row: MS2, one of the ten test adducts (or [M+H]+ / [M-H]- inferred from the precursor when the adduct is
missing), polarity consistent with the adduct, finite precursor within 20 ppm of the structure's adduct m/z, at least
4 peaks after dropping peaks above precursor + 2 Da, neutral single-component structure, no provenance field naming
NIST (GNPS-NIST14-MATCHES excepted). Peaks: relative intensity >= 0.5 %, at most 128 most intense.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TEST_ADDUCTS = {"[M+H]+": (1.007276, 1), "[M+NH4]+": (18.033823, 1), "[M-H2O+H]+": (-17.003289, 1),
                "[M-2H2O+H]+": (-35.013854, 1), "[M+Na]+": (22.989218, 1), "[M+K]+": (38.963158, 1),
                "[M-H]-": (-1.007276, -1), "[M-H2O-H]-": (-19.017841, -1), "[M+CH2O2-H]-": (44.998201, -1),
                "[M+Cl]-": (34.969402, -1)}
ALIASES = {"[M+H-H2O]+": "[M-H2O+H]+", "[M+H-2H2O]+": "[M-2H2O+H]+", "[M-H-H2O]-": "[M-H2O-H]-",
           "[M+HCOO]-": "[M+CH2O2-H]-", "[M+FA-H]-": "[M+CH2O2-H]-", "[M+CHO2]-": "[M+CH2O2-H]-",
           "[M+HCOOH-H]-": "[M+CH2O2-H]-", "[M+H]": "[M+H]+", "[M-H]": "[M-H]-", "M+H": "[M+H]+", "M-H": "[M-H]-",
           "[M+NH4]": "[M+NH4]+", "[M+Na]": "[M+Na]+", "M+Na": "[M+Na]+", "M+NH4": "[M+NH4]+",
           "[M]+": None, "[M]-": None}
NIST_RE = re.compile(r"\bNIST", re.I)
EXT_SOURCES = ("massbank", "gnps", "mona", "msnlib", "massspecgym", "enveda180")


def norm_adduct(a: str | None) -> str | None:
    a = (a or "").strip().replace(" ", "")
    if a in TEST_ADDUCTS:
        return a
    return ALIASES.get(a, None) if a in ALIASES else None


def nist(text: str) -> bool:
    text = text if isinstance(text, str) else ""
    return bool(text) and bool(NIST_RE.search(text)) and "GNPS-NIST14-MATCHES" not in text


def clean_peaks(mz, it, prec, floor=0.005, top=128):
    mz = np.asarray(mz, np.float64)
    it = np.asarray(it, np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0) & (mz <= prec + 2.0)
    mz, it = mz[ok], it[ok]
    if not len(mz):
        return mz, it
    it = it / it.max()
    keep = it >= floor
    mz, it = mz[keep], it[keep]
    if len(mz) > top:
        o = np.argsort(-it, kind="stable")[:top]
        mz, it = mz[o], it[o]
    o = np.argsort(mz, kind="stable")
    return mz[o], it[o]


def structure_table(smiles: pd.Series) -> pd.DataFrame:
    """smiles -> ik14 (RDKit InChIKey of the parsed molecule), formula, mono mass, charge, components."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcExactMolWt, CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    rows = []
    for s in pd.unique(smiles.dropna()):
        m = Chem.MolFromSmiles(s)
        if m is None:
            rows.append((s, None, None, np.nan, 99, 99))
            continue
        try:
            ik = Chem.MolToInchiKey(m)[:14]
        except Exception:
            ik = None
        rows.append((s, ik, CalcMolFormula(m), CalcExactMolWt(m), sum(a.GetFormalCharge() for a in m.GetAtoms()),
                     len(Chem.GetMolFrags(m))))
    return pd.DataFrame(rows, columns=["smiles", "rd_ik14", "formula", "mono_mass", "charge", "n_frag"])


def fork_mkeys_for(formulas: set, fork: pd.DataFrame) -> set:
    """Metric keys of the fork's non-train structures whose formula is in ``formulas`` (train mkeys are given)."""
    from casmi.metric import mkey
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    out = set(fork.mkey.dropna())
    extra = fork[fork.lib != "train"].drop_duplicates("ik14")
    n = 0
    for s in extra.smiles.dropna():
        m = Chem.MolFromSmiles(s)
        if m is None or CalcMolFormula(m) not in formulas:
            continue
        k = mkey(s)
        n += 1
        if k:
            out.add(k)
    print(f"  fork non-train structures keyed (same formula as a candidate): {n}", flush=True)
    return out


def load_ext(extlib: Path, sources) -> pd.DataFrame:
    cols = ["normalized_smiles", "inchikey14", "adduct", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities",
            "polarity", "instrument_type", "collision_energy_orig", "spectrum_id", "source_id", "sub_lib", "licence",
            "mkey"]
    out = []
    for s in sources:
        d = pd.read_parquet(extlib / f"extlib_{s}.parquet", columns=cols)
        d = d.rename(columns={"normalized_smiles": "smiles", "inchikey14": "src_ik14", "ms2_mzs": "mzs",
                              "ms2_normalized_intensities": "ints", "instrument_type": "instrument",
                              "collision_energy_orig": "ce", "source_id": "record_id"})
        d["source"] = s
        d["prov_text"] = (d.sub_lib.astype(str) + " | " + d.record_id.astype(str) + " | " + d.licence.astype(str) + " | "
                          + d.instrument.astype(str) + " | " + d.spectrum_id.astype(str))
        out.append(d)
    return pd.concat(out, ignore_index=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extlib", default=str(ROOT / "data/processed/extlib"))
    ap.add_argument("--ext-sources", default=",".join(EXT_SOURCES))
    ap.add_argument("--staged", nargs="*", default=[])
    ap.add_argument("--fork-keys", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from casmi.metric import mkey

    fork = pd.read_parquet(a.fork_keys)
    fork_ik = set(fork.ik14)
    rows = [load_ext(Path(a.extlib), [s for s in a.ext_sources.split(",") if s])]
    for p in a.staged:
        d = pd.read_parquet(p)
        d["src_ik14"] = d["inchikey"].astype(str).str[:14]
        d["mkey"] = None
        rows.append(d)
    keep_cols = ["source", "sub_lib", "record_id", "smiles", "src_ik14", "adduct", "polarity", "precursor_mz",
                 "instrument", "ce", "licence", "prov_text", "mzs", "ints", "mkey"]
    df = pd.concat([r.reindex(columns=keep_cols) for r in rows], ignore_index=True)
    info = {"rows_in": int(len(df)), "by_source_in": df.source.value_counts().to_dict(), "drops": {}}

    def drop(mask, why):
        n = int(mask.sum())
        info["drops"][why] = info["drops"].get(why, 0) + n
        return df[~mask].reset_index(drop=True)

    df = drop(df.prov_text.fillna("").astype(object).map(lambda t: nist(str(t))), "nist")
    df = drop(df.smiles.isna() | (df.smiles.astype(str).str.len() == 0), "no_structure")
    st = structure_table(df.smiles)
    df = df.merge(st, on="smiles", how="left")
    df = drop(df.rd_ik14.isna() | (df.charge != 0) | (df.n_frag != 1), "bad_or_charged_structure")
    # new vs the fork: InChIKey14 (source key or RDKit's) first
    df = drop(df.rd_ik14.isin(fork_ik) | df.src_ik14.isin(fork_ik), "in_fork_ik14")
    cand = df.drop_duplicates("smiles")
    fk_m = fork_mkeys_for(set(cand.formula.dropna()), fork)
    mk = {s: (m if isinstance(m, str) and m else mkey(s)) for s, m in zip(cand.smiles, cand.mkey)}
    df["mkey"] = df.smiles.map(mk)
    df = drop(df.mkey.isin(fk_m) | df.mkey.isin(fork_ik), "in_fork_mkey")
    # adducts and precursor
    ad = [norm_adduct(x) for x in df.adduct.astype(str)]
    prec = df.precursor_mz.astype(float).to_numpy()
    mono = df.mono_mass.astype(float).to_numpy()
    pol = df.polarity.fillna(0).astype(int).to_numpy()
    for i in range(len(df)):
        if ad[i] is None and not (isinstance(df.adduct.iat[i], str) and df.adduct.iat[i].strip()):
            # missing adduct: infer [M+H]+ / [M-H]- from the precursor (within 20 ppm)
            for cand_ad in ("[M+H]+", "[M-H]-"):
                d, z = TEST_ADDUCTS[cand_ad]
                if (pol[i] in (0, z)) and math.isfinite(prec[i]) and abs(prec[i] - (mono[i] + d)) <= 20e-6 * prec[i]:
                    ad[i] = cand_ad
    df["adduct"] = ad
    df = drop(df.adduct.isna(), "adduct_not_in_test_set")
    exp = np.array([df.mono_mass.iat[i] + TEST_ADDUCTS[df.adduct.iat[i]][0] for i in range(len(df))])
    z = np.array([TEST_ADDUCTS[x][1] for x in df.adduct])
    p = df.precursor_mz.astype(float).to_numpy()
    p = np.where(np.isfinite(p), p, exp)        # missing precursor: the adduct m/z of the structure
    df["precursor_mz"] = p
    df["exact_mass"] = df.mono_mass.astype(float)
    pp = df.polarity.fillna(0).astype(int).to_numpy()
    df = drop((pp != 0) & (pp != z), "polarity_mismatch")
    z = np.array([TEST_ADDUCTS[x][1] for x in df.adduct])
    exp = np.array([df.mono_mass.iat[i] + TEST_ADDUCTS[df.adduct.iat[i]][0] for i in range(len(df))])
    df["polarity"] = z
    df["ppm"] = (df.precursor_mz - exp) / exp * 1e6
    df = drop(df.ppm.abs() > 20, "ppm_gt_20")
    # peaks
    mzs, ins = [], []
    for m, i, pr in zip(df.mzs, df.ints, df.precursor_mz):
        x, y = clean_peaks(m, i, pr)
        mzs.append(x.astype(np.float32)); ins.append(y.astype(np.float32))
    df["mzs"], df["ints"] = mzs, ins
    df["n_peaks"] = [len(x) for x in mzs]
    df = drop(df.n_peaks < 4, "lt_4_peaks")
    # exact duplicates (same structure, adduct, peaks)
    h = [hashlib.sha1(np.round(x, 3).tobytes() + s.encode() + a_.encode()).hexdigest()
         for x, s, a_ in zip(df.mzs, df.rd_ik14, df.adduct)]
    df["dup"] = pd.Series(h).duplicated().to_numpy()
    df = drop(df.dup, "duplicate")
    df = df.sort_values(["precursor_mz", "source", "record_id"], kind="mergesort").reset_index(drop=True)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    off = np.zeros(len(df) + 1, np.int64)
    off[1:] = np.cumsum(df.n_peaks.to_numpy())
    np.save(out / "libswap_offsets.npy", off)
    np.save(out / "libswap_mz.npy", np.concatenate(df.mzs.to_list()).astype(np.float32))
    np.save(out / "libswap_in.npy", np.concatenate(df.ints.to_list()).astype(np.float32))
    meta = df[["smiles", "rd_ik14", "mkey", "formula", "exact_mass", "adduct", "polarity", "precursor_mz", "ppm",
               "source", "sub_lib", "record_id", "instrument", "ce", "licence", "n_peaks"]].rename(
        columns={"rd_ik14": "inchikey14"})
    meta["ionization_mode"] = np.where(meta.polarity > 0, "positive", "negative")
    for c in ("sub_lib", "record_id", "instrument", "ce", "licence"):
        meta[c] = meta[c].astype(str)
    meta.to_parquet(out / "libswap_meta.parquet", index=False)
    stc = meta.groupby("inchikey14").agg(smiles=("smiles", "first"), mkey=("mkey", "first"), formula=("formula", "first"),
                                         exact_mass=("exact_mass", "first"), n_spectra=("smiles", "size"),
                                         sources=("source", lambda x: ";".join(sorted(set(x))))).reset_index()
    stc.to_parquet(out / "libswap_structures.parquet", index=False)
    info.update(rows_out=int(len(meta)), structures_out=int(meta.inchikey14.nunique()),
                by_source_out=meta.source.value_counts().to_dict(),
                structures_by_source={s: int(g.inchikey14.nunique()) for s, g in meta.groupby("source")},
                adducts=meta.adduct.value_counts().to_dict(), n_peaks_total=int(off[-1]))
    (out / "build_info.json").write_text(json.dumps(info, indent=1, default=int) + "\n")
    print(json.dumps(info, indent=1, default=int))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
