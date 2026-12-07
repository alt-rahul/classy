"""Labelled bank v2: NEW out-of-train timsTOF molecules (disjoint from bank v1), in shards of the exact
test.parquet schema, each with its own sample submission. The truth is written apart from the shard
directories, so a kernel that attaches a shard dataset holds no answer.

    python -I scripts/build_bank_v2.py build --lib-dir <dir with <owner>/<slug>/<file> library files>
    python -I scripts/build_bank_v2.py score --preds <submission.csv> [--shard 1]
    python -I scripts/build_bank_v2.py commands        # publish / notebook / push commands per shard

Sources, cleaning and spectrum filters are bank v1's (scripts/build_bank.py, imported, not changed): the
Enveda-180 Zenodo records of ``data/processed/bank/zen_raw_subset.jsonl.gz`` (all 12,035 spectra of the
3,161 out-of-train structures), cleaned like the test (``build_bank.test_clean``); adducts of the public
test only, raw base peak >= 1,000, precursor error <= 5 ppm, >= 4 peaks. A molecule is eligible when its
metric key and its plain InChIKey14 are neither a train key nor a bank v1 key, it has >= ``--min-spectra``
spectra left, and no spectral library the fork can read (``build_bank.LIBS``) nor the stock ICEBERG /
GLACIER training set (MassSpecGym 1.5, as staged in data/processed/extlib) holds it.

Selection (up to ``--shard-size`` x ``--max-shards`` = 1,200 molecules): every NP-like molecule first
(``in_np`` or NP_Score >= ``--np-like-min``), then drug-like molecules by mass bin with equal quotas in
tiers: >= 2 [M+H]+ / [M-H]- spectra, then >= 2 spectra, then 1 spectrum (NP_Score first inside a bin).
Up to ``--max-spectra`` spectra per molecule, picked greedily for new polarity, CE class and adduct
(``build_bank._pick``). Shards: ceil(n / shard size) of them, dealt round-robin over the selection order
so every shard gets the same mix.

Outputs in ``data/processed/bank_v2/``:
- ``shards/casmi-bank-v2-s<k>/``: bank_test.parquet (validated against data/raw/test.parquet),
  bank_sample_submission.csv, bank_info.json (aggregate counts only): the Kaggle dataset of shard k;
- ``truth/bank_truth_v2.parquet`` (all shards, column ``shard``) and ``truth/bank_truth_s<k>.parquet``:
  never uploaded with a shard;
- ``leakage.json``, ``bank_info.json``, ``COMMANDS.txt``.
Downloads are untrusted data: only parsed, never run.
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
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from casmi import paths  # noqa: E402
from casmi.io import TEST_COLUMNS  # noqa: E402

import build_bank as bb  # noqa: E402

OUT = paths.PROCESSED / "bank_v2"
V1_DIR = paths.PROCESSED / "bank"
NP_BANK_DIR = paths.PROCESSED / "bank_np"
SEED = "casmi-bank-v2"
OWNER = "ograhulrajkumar"
DATASET_PREFIX = "casmi-bank-v2-s"
CORE = ("[M+H]+", "[M-H]-")
REGIME = {"[M+H]+": "core", "[M-H]-": "core", "[M+NH4]+": "nh4", "[M+Na]+": "na", "[M+K]+": "k",
          "[M+CH2O2-H]-": "formate", "[M+Cl]-": "cl"}
TIER_NAMES = {0: "np_like", 1: "core>=2", 2: "spectra>=2", 3: "spectra=1"}

# Checked by hand on 2026-12-07 (bank v2 build), not rebuilt here; recorded in bank_info.json.
EXTRAS_CHECKED = {
    "enveda_zenodo_extras": "3,161 out-of-train structures, but only 777 have a spectrum with a test adduct (the other "
                            "2,384 have only in-source-fragment or dimer annotations: [M-H2O+H]+, [M-H2N]+, [M+H3]+, "
                            "[2M+H]+, ...); bank v1 holds 392 of the 777",
    "enveda_labdane_zenodo_20772997": "6 compounds, 1 spectrum each; 14-deoxy-17-hydroxyandrographolide is already in "
                                      "bank v1 (via v7c); andrograpanin, andrographiside, andrographolide, "
                                      "14-deoxyandrographolide and 14-epi-andrographolide are train structures: 0 added",
    "metasci_msv000101494": "peak lists not on disk (all 163 MGF downloads of agent W7 are HTTP 429 pages; 106 MB, "
                            "MassIVE rate-limits); of the 460 annotated names in the 117 readable search tables, 267 "
                            "resolve locally (PubChemLite name + formula), 245 are train structures, 12 of the other 22 "
                            "are in a library the fork reads (samartalwar MassBank); the last 10 (87 to 468 Da, 9 in "
                            "our NP-DB, mostly under 200 Da) have no spectra here: 0 added",
    "v7c_100mol_val": "its 12 non-train molecules: 8 are in bank v1, 4 are in samartalwar's MassBank library: 0 added",
    "tims_bench_plasma_respect": "0 structures outside train and the fork's libraries (agent W7)",
}


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------

def _u(key: str, *salt: str) -> float:
    h = hashlib.sha1("|".join((SEED, *salt, key)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2.0 ** 64


def _hex(key: str, n: int, *salt: str) -> str:
    return hashlib.sha1("|".join((SEED, *salt, key)).encode()).hexdigest()[:n]


def new_id(key: str, prefix: str, n: int, kind: str, used: set) -> str:
    """``prefix`` + ``n`` hex digits of sha1(SEED, kind, salt, key), the first salt not in ``used`` (updated)."""
    salt = 0
    while True:
        x = prefix + _hex(key, n, kind, str(salt))
        if x not in used:
            used.add(x)
            return x
        salt += 1


def mass_bin(mono_mass) -> np.ndarray:
    return np.searchsorted(np.asarray(bb.MASS_EDGES[1:-1]), np.asarray(mono_mass, np.float64), side="right")


def allocate(pool: pd.DataFrame, n: int) -> tuple[pd.DataFrame, dict]:
    """Bank v1's rule: equal quotas per mass bin (capped by availability, leftovers to the other bins),
    rows in ``pool`` order inside a bin (the caller sorts NP_Score first)."""
    bins = sorted(pool["bin"].unique())
    avail = pool.groupby("bin").size().to_dict()
    quota = {b: 0 for b in bins}
    left = n
    while left > 0 and any(quota[b] < avail[b] for b in bins):
        open_bins = [b for b in bins if quota[b] < avail[b]]
        share = max(1, left // len(open_bins))
        for b in open_bins:
            take = min(share, avail[b] - quota[b], left)
            quota[b] += take
            left -= take
            if left <= 0:
                break
    got = (pd.concat([pool[pool["bin"] == b].head(quota[b]) for b in bins], ignore_index=True)
           if bins else pool.iloc[:0])
    return got, {f"{bb.MASS_EDGES[b]:g}-{bb.MASS_EDGES[b + 1]:g}": {"available": int(avail[b]), "chosen": int(quota[b])}
                 for b in bins}


def select(mol: pd.DataFrame, n: int) -> tuple[pd.DataFrame, dict]:
    """NP-like molecules first (all of them, up to ``n``), then drug-like by mass bin in tiers. Needs columns
    mkey, np_like, np_score, mono_mass, n_core, n_available. Returns the selection in order with ``tier``
    (0 NP-like, 1 >= 2 core spectra, 2 >= 2 spectra, 3 one spectrum) and ``order``."""
    m = mol.copy()
    m["bin"] = mass_bin(m["mono_mass"])
    m["u"] = [_u(k, "tie") for k in m["mkey"]]
    m["tier"] = np.where(m["np_like"], 0, np.where(m["n_core"] >= 2, 1, np.where(m["n_available"] >= 2, 2, 3)))
    m["sub"] = np.where(m["n_core"] >= 2, 0, np.where(m["n_available"] >= 2, 1, 2))
    info: dict = {}
    npl = m[m["tier"] == 0].sort_values(["sub", "np_score", "u"], ascending=[True, False, True], kind="mergesort")
    parts = [npl.head(n)]
    left = n - len(parts[0])
    info["np_like"] = {"available": int(len(npl)), "chosen": int(len(parts[0]))}
    for t in (1, 2, 3):
        pool = m[m["tier"] == t].sort_values(["bin", "np_score", "u"], ascending=[True, False, True], kind="mergesort")
        got, info[TIER_NAMES[t]] = allocate(pool, max(0, left))
        parts.append(got)
        left -= len(got)
    sel = pd.concat(parts, ignore_index=True)
    sel["order"] = np.arange(len(sel))
    return sel.drop(columns=["sub"]), info


def assign_shards(n: int, shard_size: int, max_shards: int) -> np.ndarray:
    """Shard number (1-based) per position of the selection order: ceil(n / shard_size) shards (at most
    ``max_shards``), dealt round-robin, so each shard gets the same tier and mass mix."""
    k = max(1, min(max_shards, math.ceil(n / max(1, shard_size))))
    return np.arange(n) % k + 1


def shard_name(k: int) -> str:
    return f"{DATASET_PREFIX}{k}"


def known_ids() -> tuple[set, set]:
    """Molecule and spectrum ids already used by the public test, bank v1 and the NP bank."""
    test = pd.read_parquet(paths.TEST_PARQUET, columns=["molecule_id", "spectrum_id"])
    mids, sids = set(test["molecule_id"]), set(test["spectrum_id"])
    for d in (V1_DIR, NP_BANK_DIR):
        p = d / "bank_test.parquet"
        if p.is_file():
            t = pd.read_parquet(p, columns=["molecule_id", "spectrum_id"])
            mids |= set(t["molecule_id"])
            sids |= set(t["spectrum_id"])
    return mids, sids


def validate_shard(path: Path, vocab: list[str], forbid_mids: set, forbid_sids: set) -> pd.DataFrame:
    """Exact test schema (column names, order, arrow types, pandas dtypes) and id rules."""
    tschema = pq.read_schema(paths.TEST_PARQUET)
    back = pq.read_schema(path)
    assert back.names == tschema.names, (back.names, tschema.names)
    for f in tschema:
        assert back.field(f.name).type == f.type, (f.name, back.field(f.name).type, f.type)
    tp = pd.read_parquet(paths.TEST_PARQUET)
    bp = pd.read_parquet(path)
    assert list(bp.dtypes.astype(str)) == list(tp.dtypes.astype(str)), (bp.dtypes, tp.dtypes)
    assert bp["spectrum_id"].is_unique
    assert not set(bp["molecule_id"]) & forbid_mids and not set(bp["spectrum_id"]) & forbid_sids
    assert bp["molecule_id"].str.fullmatch(r"m_[0-9a-f]{6}").all() and bp["spectrum_id"].str.fullmatch(r"s_[0-9a-f]{8}").all()
    assert set(bp["adduct"]) <= set(vocab) and (bp["instrument_type"] == "timsTOF").all()
    assert (bp["ms2_mzs"].map(len) == bp["ms2_normalized_intensities"].map(len)).all()
    return bp


# --------------------------------------------------------------------------------------
# leakage beyond build_bank.LIBS: our staged public libraries (MassSpecGym = stock ICEBERG / GLACIER training set)
# --------------------------------------------------------------------------------------

SCORER_SOURCES = {"ext_massspecgym": "stock ICEBERG / GLACIER weights (MassSpecGym 1.5)"}


def extlib_hits(mol: pd.DataFrame) -> dict:
    """Per source of data/processed/extlib/structures.parquet (except ext_enveda180, the bank's own source):
    structures and bank molecules found by InChIKey14 or metric key."""
    p = paths.PROCESSED / "extlib" / "structures.parquet"
    if not p.is_file():
        return {}
    es = pd.read_parquet(p, columns=["ik14", "mkey", "sources"])
    src = es["sources"].astype(str).str.split(";")
    out = {}
    for s in sorted({x for xs in src for x in xs}):
        if s == "ext_enveda180" or not s:
            continue
        sub = es[src.map(lambda xs, s=s: s in xs).to_numpy()]
        keys = set(sub["ik14"].dropna()) | set(sub["mkey"].dropna())
        hits = sorted({m for m, i in zip(mol["mkey"], mol["ik14"]) if m in keys or i in keys})
        out[s] = {"structures": int(len(sub)), "bank_hits": hits,
                  "scorer_training_set": SCORER_SOURCES.get(s), "read_by_fork": False}
    return out


# --------------------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------------------

def enveda_spectra(a: argparse.Namespace, vocab: list[str], train_keys: set, v1_keys: set,
                   info: dict) -> pd.DataFrame:
    """Bank v1's spectrum rows for every out-of-train Enveda-180 structure not in bank v1, with v1's filters."""
    zen = bb.read_zen(Path(a.zen_raw))
    info["calibration"] = bb.calibrate(zen, a.cut)
    print("calibration", info["calibration"], flush=True)
    cols = ["source_id", "inchikey14", "mkey", "in_train", "adduct", "ionization_mode", "precursor_mz",
            "precursor_error_ppm", "collision_energy_ev", "collision_energy_orig",
            "collision_energy_orig_units", "normalized_smiles", "molecular_formula", "mono_mass"]
    lib = pd.read_parquet(paths.PROCESSED / "extlib" / "extlib_enveda180.parquet", columns=cols)
    out_tr = ~lib["in_train"] & ~lib["mkey"].isin(train_keys) & ~lib["inchikey14"].isin(train_keys)
    info["enveda_out_of_train"] = {"spectra": int(out_tr.sum()), "molecules": int(lib.loc[out_tr, "mkey"].nunique())}
    in_v1 = lib["mkey"].isin(v1_keys) | lib["inchikey14"].isin(v1_keys)
    info["enveda_in_bank_v1"] = {"spectra": int((out_tr & in_v1).sum()), "molecules": int(lib.loc[out_tr & in_v1, "mkey"].nunique())}
    lib = lib[out_tr & ~in_v1]
    zb = zen[zen["bank"]].drop_duplicates("title").set_index("title")
    lib = lib[lib["source_id"].isin(zb.index)].sort_values("source_id", kind="mergesort")
    info["enveda_new_with_raw_peaks"] = {"spectra": int(len(lib)), "molecules": int(lib["mkey"].nunique())}
    rows = []
    for r in lib.itertuples(index=False):
        z = zb.loc[r.source_id]
        mz, it, bpi = bb.test_clean(z["mzs"], z["ints"], float(r.precursor_mz), a.cut)
        ev = None if r.collision_energy_ev is None else sorted(abs(float(x)) for x in r.collision_energy_ev)
        rows.append({"sid": r.source_id, "mkey": r.mkey, "ik14": r.inchikey14, "adduct": r.adduct,
                     "mode": r.ionization_mode, "precursor_mz": float(bb.round_half_up(float(r.precursor_mz))),
                     "ppm": float(r.precursor_error_ppm), "ce_ev": ev, "ce_orig": r.collision_energy_orig,
                     "ce_units": r.collision_energy_orig_units, "ce_cls": bb.ce_class(ev),
                     "mz": mz, "it": it, "bpi": bpi, "n_peaks": len(mz),
                     "smiles": r.normalized_smiles, "formula": r.molecular_formula, "mono_mass": float(r.mono_mass)})
    sp = pd.DataFrame(rows)
    keep = (sp["adduct"].isin(vocab) & (sp["bpi"] >= a.min_bpi) & (sp["ppm"].abs() <= a.max_ppm)
            & (sp["n_peaks"] >= a.min_peaks))
    info["spectrum_filter"] = {"in": int(len(sp)), "adduct_in_vocab": int(sp["adduct"].isin(vocab).sum()),
                               "kept": int(keep.sum()),
                               "kept_by_adduct": sp.loc[keep, "adduct"].value_counts().to_dict(),
                               "dropped_adducts_top": sp.loc[~sp["adduct"].isin(vocab), "adduct"].value_counts().head(12).to_dict()}
    sp = sp[keep].reset_index(drop=True)
    sp["adduct_rank"] = (~sp["adduct"].isin(CORE)).astype(int)
    return sp


def molecule_table(sp: pd.DataFrame, a: argparse.Namespace) -> pd.DataFrame:
    from casmi.chem import np_score

    navail = sp.groupby("mkey").size()
    ncore = sp[sp["adduct_rank"] == 0].groupby("mkey").size()
    mol = (sp.groupby("mkey").agg(ik14=("ik14", "first"), smiles=("smiles", "first"), formula=("formula", "first"),
                                  mono_mass=("mono_mass", "first")).reset_index())
    mol["n_available"] = mol["mkey"].map(navail).astype(int)
    mol["n_core"] = mol["mkey"].map(ncore).fillna(0).astype(int)
    mol = mol[mol["n_available"] >= a.min_spectra].reset_index(drop=True)
    mol["np_score"] = [np_score(s) for s in mol["smiles"]]
    mol["source"] = "enveda180_zenodo"
    mol["class_tag"] = "enveda180_out_of_train"
    npset = set(pq.read_table(paths.PROCESSED / "db" / "np" / "np.parquet", columns=["ik14"]).column("ik14").to_pylist())
    mol["in_np"] = mol["ik14"].isin(npset) | mol["mkey"].isin(npset)
    hit = np.zeros(len(mol), bool)
    keys, keys2 = mol["ik14"].to_numpy(object), mol["mkey"].to_numpy(object)
    shard = (np.floor(mol["mono_mass"].to_numpy(np.float64) / 10.0) * 10).astype(int)
    for b in sorted(set(shard)):   # mass_XXXX.parquet holds [XXXX, XXXX + 10) Da
        p = paths.PROCESSED / "db" / "pubchem" / f"mass_{b:04d}.parquet"
        if not p.exists():
            continue
        pk = set(pq.read_table(p, columns=["ik14"]).column("ik14").to_pylist())
        sel_b = shard == b
        hit[sel_b] = [(k in pk) or (k2 in pk) for k, k2 in zip(keys[sel_b], keys2[sel_b])]
    mol["in_pubchem"] = hit
    mol["np_like"] = mol["in_np"] | (mol["np_score"] >= a.np_like_min)
    return mol


def leakage(mol: pd.DataFrame, lib_dir: Path, train_ik: set, train_n: dict, out: Path) -> tuple[dict, set]:
    """leakage.json: train and bank v1 (0 by construction, counted), every library of build_bank.LIBS, our staged
    public libraries, and each scorer's training set. Returns (report, keys to drop)."""
    rep: dict = {"bank_molecules_checked": int(len(mol)), "train": train_n}
    libs, lib_hit = bb.lib_hits(mol, lib_dir, train_ik)
    rep["fork_libraries"] = libs
    ext = extlib_hits(mol)
    rep["staged_public_libraries"] = ext
    drop = set(lib_hit)
    for s, v in ext.items():
        if v["scorer_training_set"]:
            drop |= set(v["bank_hits"])
    smod = next((v for k, v in libs.items() if "spectrum-model" in k), {})
    dreams = next((v for k, v in libs.items() if "DreaMS" in k), {})
    msg = ext.get("ext_massspecgym", {})
    rep["scorer_training_sets"] = {
        "sanpier v1, bgunshui v2, x1full, popwenman v80, fr3to25, fold-safe FPNets (train.parquet by their configs)":
            {"training_set": "train.parquet", "bank_hits": train_n["bank_hits"]},
        "jnliang v7 to v11 (train.parquet by their kit docstrings)":
            {"training_set": "train.parquet", "bank_hits": train_n["bank_hits"]},
        "fine-tuned GLACIER / ICEBERG (W1, W8, hukumjailer, hjyact: train.parquet)":
            {"training_set": "train.parquet", "bank_hits": train_n["bank_hits"]},
        "sanpier spectrum model v1 (molecules.parquet)":
            {"training_set": "sanpier/casmi-spectrum-model-v1 molecules", "bank_hits": len(smod.get("bank_hits", []))
             if smod.get("verified") else None},
        "hengck23 DreaMS Enveda-180 index (the train rows)":
            {"training_set": "Enveda180_DreaMS_index.parquet", "bank_hits": len(dreams.get("bank_hits", []))
             if dreams.get("verified") else None},
        "stock ICEBERG / GLACIER (MassSpecGym 1.5 weights)":
            {"training_set": "MassSpecGym 1.5 structures outside train that survive our extlib staging filters "
                             "(MassSpecGym structures in train are excluded by the train filter)",
             "structures": msg.get("structures"), "bank_hits": len(msg.get("bank_hits", [])) if msg else None},
    }
    rep["dropped"] = sorted(drop)
    (out / "leakage.json").write_text(json.dumps(rep, indent=2, default=str))
    for k, v in libs.items():
        print("leakage", k[:70], v.get("structures"), len(v.get("bank_hits", [])), flush=True)
    for k, v in ext.items():
        print("leakage", k, v["structures"], len(v["bank_hits"]), flush=True)
    return rep, drop


def build(a: argparse.Namespace) -> None:
    t0 = time.perf_counter()
    out = paths.ensure_dir(Path(a.out))
    test = pd.read_parquet(paths.TEST_PARQUET)
    vocab = sorted(set(test["adduct"]))
    ts = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet", columns=["ik14", "mkey"])
    train_ik = set(ts["ik14"])
    train_keys = set(ts["mkey"].dropna()) | train_ik
    v1 = pd.read_parquet(Path(a.v1_dir) / "bank_truth.parquet", columns=["ik14", "ik14_plain"])
    v1_keys = set(v1["ik14"]) | set(v1["ik14_plain"])
    info: dict = {"seed": SEED, "adduct_vocab": vocab, "max_ppm": a.max_ppm, "min_peaks": a.min_peaks,
                  "min_bpi": a.min_bpi, "peak_cut_da": a.cut, "min_spectra": a.min_spectra,
                  "max_spectra": a.max_spectra, "shard_size": a.shard_size, "max_shards": a.max_shards,
                  "np_like_min": a.np_like_min, "bank_v1_molecules": int(len(v1)), "extras_checked": EXTRAS_CHECKED}

    sp = enveda_spectra(a, vocab, train_keys, v1_keys, info)
    mol = molecule_table(sp, a)
    info["eligible_before_leakage"] = int(len(mol))
    tr_hits = sorted(set(mol["mkey"][mol["mkey"].isin(train_keys) | mol["ik14"].isin(train_keys)]))
    v1_hits = sorted(set(mol["mkey"][mol["mkey"].isin(v1_keys) | mol["ik14"].isin(v1_keys)]))
    assert not tr_hits and not v1_hits, (tr_hits[:3], v1_hits[:3])
    train_n = {"by": "metric key and plain InChIKey14 vs data/processed/train/structures.parquet (ik14, mkey)",
               "train_structures": int(len(ts)), "bank_hits": len(tr_hits), "bank_v1_hits": len(v1_hits)}
    rep, drop = leakage(mol, Path(a.lib_dir), train_ik, train_n, out)
    info["leakage"] = {"fork_libraries": {k: (len(v["bank_hits"]) if v.get("verified") else v.get("reason"))
                                          for k, v in rep["fork_libraries"].items()},
                       "staged_public_libraries": {k: len(v["bank_hits"]) for k, v in rep["staged_public_libraries"].items()},
                       "dropped": len(drop)}
    unverified = [k for k, v in rep["fork_libraries"].items() if not v.get("verified")]
    if unverified and not a.allow_missing_libs:
        raise SystemExit(f"library files missing under --lib-dir: {unverified}")
    mol = mol[~mol["mkey"].isin(drop)].reset_index(drop=True)
    info["eligible"] = int(len(mol))
    info["eligible_np_like"] = int(mol["np_like"].sum())

    # ---- selection and shards ---------------------------------------------------------------
    cap = a.shard_size * a.max_shards
    sel, info["selection"] = select(mol, min(cap, a.n) if a.n else cap)
    sel["shard"] = assign_shards(len(sel), a.shard_size, a.max_shards)
    forbid_mids, forbid_sids = known_ids()
    used_m, used_s = set(forbid_mids), set(forbid_sids)
    sel["molecule_id"] = [new_id(m, "m_", 6, "mol", used_m) for m in sel["mkey"]]
    by_mk = {k: g.sort_values("sid", kind="mergesort").reset_index(drop=True) for k, g in sp.groupby("mkey")}
    qrows, chosen = [], {}
    for r in sel.itertuples(index=False):
        c = by_mk[r.mkey]
        k = max(1, min(a.max_spectra, len(c)))
        idx = sorted(bb._pick(c, k), key=lambda i: c.loc[i, "sid"])
        chosen[r.molecule_id] = c.loc[idx, "adduct"].tolist()
        for i in idx:
            p = c.loc[i]
            qrows.append({"molecule_id": r.molecule_id, "spectrum_id": new_id(p["sid"], "s_", 8, "spec", used_s),
                          "ms2_mzs": p["mz"], "ms2_normalized_intensities": p["it"],
                          "base_peak_intensity": float(p["bpi"]), "adduct": p["adduct"],
                          "ionization_mode": p["mode"], "instrument_type": "timsTOF",
                          "precursor_mz": float(p["precursor_mz"]), "collision_energy_orig": p["ce_orig"],
                          "collision_energy_ev": p["ce_ev"], "collision_energy_orig_units": p["ce_units"],
                          "_shard": r.shard})
    q = pd.DataFrame(qrows)
    sel["n_spectra"] = sel["molecule_id"].map(q.groupby("molecule_id").size()).astype(int)
    sel["core_spectra"] = [sum(x in CORE for x in chosen[m]) for m in sel["molecule_id"]]
    sel["adducts"] = [",".join(sorted(set(chosen[m]))) for m in sel["molecule_id"]]
    sel["regime"] = ["core" if c > 0 else REGIME.get(pd.Series(chosen[m]).mode().iloc[0], "other")
                     for m, c in zip(sel["molecule_id"], sel["core_spectra"])]

    # ---- truth (outside the shard directories) ------------------------------------------------
    truth = pd.DataFrame({
        "molecule_id": sel["molecule_id"], "smiles": sel["smiles"], "ik14": sel["mkey"], "ik14_plain": sel["ik14"],
        "source": sel["source"], "np_like": sel["np_like"].astype(bool), "np_score": sel["np_score"].astype(float),
        "class_tag": sel["class_tag"], "in_pubchem": sel["in_pubchem"].astype(bool), "in_np": sel["in_np"].astype(bool),
        "formula": sel["formula"], "mono_mass": sel["mono_mass"].astype(float), "n_spectra": sel["n_spectra"],
        "n_available": sel["n_available"].astype(int), "shard": sel["shard"].astype(int),
        "tier": sel["tier"].map(TIER_NAMES), "core_spectra": sel["core_spectra"].astype(int),
        "adducts": sel["adducts"], "regime": sel["regime"]})
    truth = truth.sort_values("molecule_id", kind="mergesort").reset_index(drop=True)
    tdir = paths.ensure_dir(out / "truth")
    truth.to_parquet(tdir / "bank_truth_v2.parquet", index=False)

    # ---- shards ---------------------------------------------------------------------------------
    tschema = pq.read_schema(paths.TEST_PARQUET)
    schema = pa.schema([tschema.field(c) for c in TEST_COLUMNS])
    info["shards"] = {}
    for k in sorted(sel["shard"].unique()):
        name = shard_name(int(k))
        sdir = paths.ensure_dir(out / "shards" / name)
        qs = q[q["_shard"] == k][list(TEST_COLUMNS)].sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
        pq.write_table(pa.Table.from_pandas(qs.reset_index(drop=True), schema=schema, preserve_index=False),
                       sdir / "bank_test.parquet")
        bp = validate_shard(sdir / "bank_test.parquet", vocab, forbid_mids, forbid_sids)
        tk = truth[truth["shard"] == k].reset_index(drop=True)
        assert set(tk["molecule_id"]) == set(bp["molecule_id"])
        tk.to_parquet(tdir / f"bank_truth_s{int(k)}.parquet", index=False)
        pd.DataFrame({"molecule_id": tk["molecule_id"], "smiles": ";".join(["CCO"] * 25)}).to_csv(
            sdir / "bank_sample_submission.csv", index=False)
        sinfo = {"dataset": f"{OWNER}/{name}", "bank": "v2", "shard": int(k), "molecules": int(len(tk)),
                 "spectra": int(len(bp)), "truth": "held separately (data/processed/bank_v2/truth), not in this dataset",
                 "sources": "Enveda-180 Zenodo record 21346580 (CC BY 4.0), Bruker timsTOF Pro 2, out-of-train structures",
                 "spectra_per_molecule": bp.groupby("molecule_id").size().value_counts().sort_index().to_dict(),
                 "adducts": bp["adduct"].value_counts().to_dict(), "modes": bp["ionization_mode"].value_counts().to_dict()}
        for f in ("bank_test.parquet", "bank_sample_submission.csv"):
            sinfo[f"sha256_{f}"] = hashlib.sha256((sdir / f).read_bytes()).hexdigest()
        (sdir / "bank_info.json").write_text(json.dumps(sinfo, indent=2, default=str))
        info["shards"][name] = {
            "molecules": int(len(tk)), "spectra": int(len(bp)), "np_like": int(tk["np_like"].sum()),
            "core_regime": int((tk["regime"] == "core").sum()), "regimes": tk["regime"].value_counts().to_dict(),
            "tiers": tk["tier"].value_counts().to_dict(), "adducts": bp["adduct"].value_counts().to_dict(),
            "both_modes_molecules": int((bp.groupby("molecule_id")["ionization_mode"].nunique() > 1).sum()),
            "sha256_bank_test.parquet": sinfo["sha256_bank_test.parquet"],
            "sha256_truth": hashlib.sha256((tdir / f"bank_truth_s{int(k)}.parquet").read_bytes()).hexdigest()}
        assert not (sdir / "bank_truth.parquet").exists() and not (sdir / "bank_exclude_ik14.txt").exists()

    info.update({
        "molecules": int(len(truth)), "spectra": int(len(q)), "n_shards": int(sel["shard"].nunique()),
        "spectra_per_molecule": q.groupby("molecule_id").size().value_counts().sort_index().to_dict(),
        "np_like": int(truth["np_like"].sum()), "np_score_median": float(truth["np_score"].median()),
        "in_np": int(truth["in_np"].sum()), "in_pubchem": int(truth["in_pubchem"].sum()),
        "regimes": truth["regime"].value_counts().to_dict(), "tiers": truth["tier"].value_counts().to_dict(),
        "adducts": q["adduct"].value_counts().to_dict(), "modes": q["ionization_mode"].value_counts().to_dict(),
        "mono_mass": {"min": float(truth["mono_mass"].min()), "median": float(truth["mono_mass"].median()),
                      "max": float(truth["mono_mass"].max())},
        "seconds": round(time.perf_counter() - t0, 1)})
    info["sha256_bank_truth_v2.parquet"] = hashlib.sha256((tdir / "bank_truth_v2.parquet").read_bytes()).hexdigest()
    (out / "bank_info.json").write_text(json.dumps(info, indent=2, default=str))
    (out / "COMMANDS.txt").write_text(commands_text(sorted(info["shards"])) + "\n")
    print(json.dumps({k: v for k, v in info.items() if k not in ("extras_checked", "calibration")}, indent=2, default=str))
    print(commands_text(sorted(info["shards"])))


# --------------------------------------------------------------------------------------
# commands and scoring
# --------------------------------------------------------------------------------------

def commands_text(shards: list[str]) -> str:
    """Exact publish / notebook / push / evaluation commands per shard (nothing here runs them)."""
    lines = ["# Bank v2 commands (run from the enveda checkout). Nothing below has been run.",
             "# Publish a shard (private dataset; the truth stays local):"]
    for s in shards:
        lines.append(f"python scripts/kaggle_publish.py --name {s} --title {s} "
                     f"--src data/processed/bank_v2/shards/{s} --message \"bank v2 {s[-2:]}: test-schema bank, no truth\"")
    lines.append("# Build the bank notebook for a shard (scripts/make_rrf_bank.py via the thin wrapper):")
    for s in shards:
        lines.append(f"python scripts/make_rrf_bank_v2.py notebook --dataset {s}")
    lines.append("# Push (GPU lease protocol inside make_rrf_bank.py push; only once the dataset is READY):")
    for s in shards:
        lines.append(f"python -u scripts/make_rrf_bank_v2.py push --dataset {s} --wait --fetch --max-requeue 1")
    lines.append("# Score (W5 harness; per shard truth and test):")
    for s in shards:
        k = s.rsplit("-s", 1)[1]
        lines.append(f"python scripts/eval_bank_all.py dist/kaggle/output/casmi26-0527-bank-v2-s{k}_v1 "
                     f"--truth data/processed/bank_v2/truth/bank_truth_s{k}.parquet "
                     f"--test data/processed/bank_v2/shards/{s}/bank_test.parquet")
    return "\n".join(lines)


def score(a: argparse.Namespace) -> None:
    from casmi.metric import reciprocal_ranks

    truth = pd.read_parquet(Path(a.out) / "truth" / "bank_truth_v2.parquet")
    if a.shard:
        truth = truth[truth["shard"] == int(a.shard)]
    preds = pd.read_csv(a.preds, dtype=str).fillna("")
    pm = dict(zip(preds["molecule_id"], preds["smiles"]))
    truth = truth[truth["molecule_id"].isin(pm)] if not a.shard else truth
    rr = reciprocal_ranks({m: pm.get(m, "") for m in truth["molecule_id"]},
                          dict(zip(truth["molecule_id"], truth["smiles"])), n_jobs=2)
    truth = truth.assign(rr=[rr[m] for m in truth["molecule_id"]])

    def summ(s: pd.DataFrame) -> dict:
        return {"n": int(len(s)), "mrr25": float(s["rr"].mean()) if len(s) else None,
                "top1": int((s["rr"] == 1).sum()), "in_top25": int((s["rr"] > 0).sum())}

    res = summ(truth)
    res["np_like"] = summ(truth[truth["np_like"]])
    res["by_regime"] = {g: summ(s) for g, s in truth.groupby("regime", sort=True)}
    res["by_shard"] = {int(g): summ(s) for g, s in truth.groupby("shard", sort=True)}
    print(json.dumps(res, indent=2))
    if a.save:
        Path(a.save).write_text(json.dumps(res, indent=2))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--zen-raw", default=str(V1_DIR / "zen_raw_subset.jsonl.gz"))
    b.add_argument("--lib-dir", required=True, help="dir with <owner>/<slug>/<file> library files (build_bank.LIBS)")
    b.add_argument("--v1-dir", default=str(V1_DIR))
    b.add_argument("--out", default=str(OUT))
    b.add_argument("--n", type=int, default=0, help="molecules (0: shard size x max shards)")
    b.add_argument("--shard-size", type=int, default=400)
    b.add_argument("--max-shards", type=int, default=3)
    b.add_argument("--min-spectra", type=int, default=1)
    b.add_argument("--max-spectra", type=int, default=4)
    b.add_argument("--max-ppm", type=float, default=5.0)
    b.add_argument("--min-peaks", type=int, default=4)
    b.add_argument("--min-bpi", type=float, default=1000.0)
    b.add_argument("--cut", type=float, default=2.5)
    b.add_argument("--np-like-min", type=float, default=0.0)
    b.add_argument("--allow-missing-libs", action="store_true")
    s = sub.add_parser("score")
    s.add_argument("--preds", required=True)
    s.add_argument("--shard", default=None)
    s.add_argument("--out", default=str(OUT))
    s.add_argument("--save", default=None)
    c = sub.add_parser("commands")
    c.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if a.cmd == "commands":
        shards = sorted(p.name for p in (Path(a.out) / "shards").glob(f"{DATASET_PREFIX}*") if p.is_dir())
        print(commands_text(shards or [shard_name(1)]))
        return 0
    {"build": build, "score": score}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
