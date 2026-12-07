"""Labelled bank: a fake test set in the exact test.parquet schema with known answers, for offline runs
of the public fork (BANK_MODE) and of our own pipeline.

    python -I scripts/build_bank.py fetch --out-raw data/processed/bank/zen_raw_subset.jsonl.gz   # about 9 min
    python -I scripts/build_bank.py build --zen-raw data/processed/bank/zen_raw_subset.jsonl.gz \
        --v7c-dir <istinetz/v7c-100mol-val files> --lib-dir <dir with <owner>/<slug>/<file> library files>
    python -I scripts/build_bank.py score --preds <submission.csv>      # MRR@25 of a run on the bank

Sources (molecules absent from train.parquet by the metric key AND by the plain InChIKey14):
- Enveda-180 Zenodo release (record 21346580, CC BY 4.0), Bruker timsTOF Pro 2: the structures of
  ``data/processed/extlib/extlib_enveda180.parquet`` with ``in_train`` False. Peaks are the RAW Zenodo
  peaks (``--zen-raw``: the records of those spectra streamed from ``enveda-180.jsonl.gz``), cleaned
  like the test (see ``test_clean``), because the extlib file holds our own cleaned peaks.
- ``istinetz/v7c-100mol-val`` (Kaggle, CC0): its molecules absent from train (MetaSci timsTOF Pro 2
  standards from MassIVE MSV000101494 and the Enveda labdane record), timsTOF spectra only, kept as
  published (their collision energies are unknown and base_peak_intensity is null).

Cleaning (``calibrate``, checked on the 1,213 public test spectra, which are enveda-180 rows): the test
spectra are the Zenodo peaks with m/z and precursor m/z rounded half-up to 4 decimals and intensities
divided by the largest one (base_peak_intensity = that raw maximum). The Zenodo peaks already end at
precursor + 2.19 Da, so the competition's "+ 2 Da" cut is applied at ``--cut`` 2.5 Da (no effect on
Enveda data; 2.0 would remove peaks the test keeps).

Selection: test adducts of data/raw/test.parquet only, raw base peak >= 1,000 counts, precursor error
<= ``--max-ppm``, >= ``--min-peaks`` peaks after cleaning; molecules with >= 2 such spectra; up to
``--n`` molecules, spread over mass bins with equal quotas, NP-likeness (RDKit Contrib NP_Score)
first inside a bin; per molecule k spectra (k drawn from the public test pmf for k >= 2, capped by
availability), picked greedily for new polarity, new collision-energy class and new adduct.

Leakage: every bank molecule whose metric key or InChIKey14 is in a spectral library the fork can read
(``--lib-dir``: taeyangg4/casmi26-extlib-gnps-full ext_meta.parquet, samartalwar MassBank harmonised
spectra.parquet, the DreaMS Enveda-180 index of the v4g assets, the external reference spectra of the
NP knowledge table, sanpier's catalogue panel labels and spectrum-model molecules) is dropped; the
counts are in ``leakage.json``.

Outputs in ``data/processed/bank/``: bank_test.parquet (test schema, validated against
data/raw/test.parquet), bank_truth.parquet, bank_sample_submission.csv, bank_info.json, leakage.json.
Downloads are untrusted data: only parsed, never run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi import paths  # noqa: E402
from casmi.io import TEST_COLUMNS  # noqa: E402

OUT = paths.PROCESSED / "bank"
SEED = "casmi-bank-v1"
MASS_EDGES = (0.0, 250.0, 300.0, 350.0, 400.0, 1e9)
CORE_ADDUCTS = {"[M+H]+": 0, "[M-H]-": 0}   # 95 percent of the public test spectra


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------

def _u(key: str, *salt: str) -> float:
    h = hashlib.sha1("|".join((SEED, *salt, key)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2.0 ** 64


def _hex(key: str, n: int, *salt: str) -> str:
    return hashlib.sha1("|".join((SEED, *salt, key)).encode()).hexdigest()[:n]


def ce_class(ev: list | None) -> str:
    a = np.abs(np.asarray(ev if ev is not None else [], np.float64))
    a = a[np.isfinite(a)]
    if not len(a):
        return "unknown"
    if len(a) > 1:
        return "merged"
    for v in (20.0, 40.0, 60.0):
        if abs(a[0] - v) <= 2.5:
            return f"{v:g}"
    return "other"


def round_half_up(x, decimals: int = 4) -> np.ndarray:
    """Decimal half-up rounding of the Zenodo values (strings with 6 decimals), as the host did
    (115.054750 -> 115.0548, where np.round gives 115.0547)."""
    f = 10.0 ** decimals
    return np.floor(np.asarray(x, np.float64) * f + 0.5 + 1e-6) / f


def test_clean(mz, it, prec: float, cut: float, decimals: int = 4) -> tuple[list, list, float]:
    """Raw peaks -> the test's peaks: m/z rounded to ``decimals`` (the public test's m/z are the
    Zenodo values rounded to 4 decimals), drop peaks above precursor + ``cut`` Da (and non-positive
    or non-finite ones), sort by m/z, divide by the largest kept intensity. Returns (mz, intensity,
    base_peak_intensity = that largest raw intensity). Checked by ``calibrate``."""
    mz = round_half_up(mz, decimals)
    it = np.asarray(it, np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz <= prec + cut)
    mz, it = mz[ok], it[ok]
    o = np.argsort(mz, kind="mergesort")
    mz, it = mz[o], it[o]
    if not it.size:
        return [], [], float("nan")
    bpi = float(it.max())
    return mz.tolist(), (it / bpi).tolist(), bpi


ZENODO_URL = "https://zenodo.org/api/records/21346580/files/enveda-180.jsonl.gz/content"


def fetch(a: argparse.Namespace) -> None:
    """Stream enveda-180.jsonl.gz (1.86 GB, not stored) and keep the records of the out-of-train
    structures (by title = extlib source_id) and of the public test structures (by InChIKey first
    block, for ``calibrate``), flagged ``_bank`` / ``_pubtest``."""
    import gzip
    import subprocess

    lib = pd.read_parquet(paths.PROCESSED / "extlib" / "extlib_enveda180.parquet", columns=["source_id", "in_train"])
    ids = set(lib.loc[~lib["in_train"], "source_id"].astype(str))
    ik = set(pd.read_parquet(paths.PROCESSED / "train" / "public_test_truth.parquet", columns=["ik14"])["ik14"])
    proc = subprocess.Popen(["curl", "-sL", "--retry", "3", ZENODO_URL], stdout=subprocess.PIPE)
    n = kept = 0
    t0 = time.perf_counter()
    with gzip.open(a.out_raw, "wt") as out:
        for raw in gzip.GzipFile(fileobj=proc.stdout):
            n += 1
            line = raw.strip()
            if not line.startswith(b"{"):
                continue
            r = json.loads(line)
            bank, pub = str(r.get("title")) in ids, str(r.get("inchikey") or "")[:14] in ik
            if bank or pub:
                r["_bank"], r["_pubtest"] = bank, pub
                out.write(json.dumps(r) + "\n")
                kept += 1
            if n % 200000 == 0:
                print(f"{n} lines, {kept} kept, {time.perf_counter() - t0:.0f} s", flush=True)
    if proc.wait() != 0:
        raise RuntimeError(f"curl exit {proc.returncode}")
    print(f"done: {n} lines, {kept} kept", flush=True)


def read_zen(path: Path) -> pd.DataFrame:
    import gzip

    rows = []
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)) as fh:
        for line in fh:
            r = json.loads(line)
            rows.append({"title": str(r.get("title")), "bank": bool(r.get("_bank")),
                         "pubtest": bool(r.get("_pubtest")),
                         "ik14": str(r.get("inchikey") or "")[:14], "pepmass": float(r.get("pepmass")),
                         "ce_raw": str(r.get("collision_energies") or ""),
                         "adduct_raw": r.get("adduct"), "ionmode": r.get("ionmode"),
                         "instrument": r.get("instrument"),
                         "mzs": np.asarray([float(x) for x in r.get("mzs") or []], np.float64),
                         "ints": np.asarray([float(x) for x in r.get("intensities") or []], np.float64)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# cleaning calibration against the public test (identical copies of enveda-180 train rows)
# --------------------------------------------------------------------------------------

def calibrate(zen: pd.DataFrame, cut: float) -> dict:
    """Rebuild the public test spectra from their raw Zenodo records with ``test_clean`` and count
    exact matches (peaks, intensities, base_peak_intensity)."""
    test = pd.read_parquet(paths.TEST_PARQUET)
    truth = pd.read_parquet(paths.PROCESSED / "train" / "public_test_truth.parquet", columns=["molecule_id", "ik14"])
    test = test.merge(truth, on="molecule_id")
    z = zen[zen["pubtest"]]
    by = {k: g for k, g in z.groupby("ik14")}
    n = found = same_peaks = same_int = same_bpi = 0
    for r in test.itertuples(index=False):
        n += 1
        g = by.get(r.ik14)
        if g is None:
            continue
        cand = g[(np.abs(round_half_up(g["pepmass"]) - r.precursor_mz) < 1e-6)
                 & (g["ce_raw"] == str(r.collision_energy_orig))]
        tm = np.asarray(r.ms2_mzs, np.float64)
        best = None
        for c in cand.itertuples(index=False):
            mz, it, bpi = test_clean(c.mzs, c.ints, r.precursor_mz, cut)
            if len(mz) == len(tm) and np.allclose(mz, tm, atol=1e-6, rtol=0):
                best = (mz, it, bpi)
                break
        if best is None:
            continue
        found += 1
        same_peaks += 1
        same_int += bool(np.allclose(best[1], r.ms2_normalized_intensities, atol=1e-9, rtol=1e-6))
        same_bpi += bool(abs(best[2] - r.base_peak_intensity) <= 1e-6 * max(1.0, r.base_peak_intensity))
    return {"public_test_spectra": n, "rebuilt_exactly_peaks": same_peaks, "same_intensities": same_int,
            "same_base_peak_intensity": same_bpi, "peak_cut_da": cut}


# --------------------------------------------------------------------------------------
# leakage: structures of the spectral libraries the fork can read
# --------------------------------------------------------------------------------------

LIBS = {
    # name: (relative file, ik14 column or None, smiles column, formula column or None, read by the fork?)
    "taeyangg4/casmi26-extlib-gnps-full (ext_meta.parquet, Source A of the apex-extlib overlay)":
        ("taeyangg4/casmi26-extlib-gnps-full/ext_meta.parquet", "inchikey14", "normalized_smiles", None, True),
    "samartalwar/casmi-2026-spectral-library-massbankharmonized (spectra.parquet, Source B)":
        ("samartalwar/casmi-2026-spectral-library-massbankharmonized/spectra.parquet", "inchikey", "smiles", None, True),
    "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets (DreaMS Enveda-180 index; attached, not read)":
        ("dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets/hengck23-dreams-enveda-casmi26/"
         "Enveda180_DreaMS_index.parquet", "inchikey14", "normalized_smiles", "molecular_formula", False),
    "dmitriigluzdov/casmi26-natural-product-knowledge-table (external_reference_spectra; attached, not read)":
        ("dmitriigluzdov/casmi26-natural-product-knowledge-table/external_reference_spectra/"
         "external_structure_coverage.parquet", "scorer_key", "smiles", None, False),
    "sanpier/catalogue-experiment-saner (catalogue panel labels; attached)":
        ("sanpier/catalogue-experiment-saner/catalogue_replay_checkpoint/panel/labels.parquet", "true_key", None, None, False),
    "sanpier/casmi-spectrum-model-v1 (training molecules of the spectrum model)":
        ("sanpier/casmi-spectrum-model-v1/casmi_spectrum_model_v1/molecules.parquet", "key", "smiles", "formula", True),
}


def lib_hits(bank: pd.DataFrame, lib_dir: Path, train_ik: set) -> tuple[dict, set]:
    """Per library: structures, and bank molecules found by InChIKey14 or by metric key (the key is
    computed for library structures whose formula equals a bank formula and whose InChIKey14 is not
    a train structure: a train structure's key is a train key, and no bank key is one)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula

    from casmi.metric import mkey

    RDLogger.DisableLog("rdApp.*")
    bik, bmk, bform = set(bank["ik14"]), set(bank["mkey"]), set(bank["formula"])
    out, hit_all = {}, set()
    for name, (rel, ikc, smc, fc, read) in LIBS.items():
        p = lib_dir / rel
        if not p.exists():
            out[name] = {"verified": False, "reason": f"missing {rel}"}
            continue
        cols = [c for c in (ikc, smc, fc) if c]
        d = pd.read_parquet(p, columns=cols)
        d = d.dropna(subset=[smc]).drop_duplicates(smc) if smc else d.drop_duplicates(ikc)
        ik = set(d[ikc].dropna().astype(str).str[:14]) if ikc else set()
        hits = {m for m, i in zip(bank["mkey"], bank["ik14"]) if i in ik or m in ik}
        sub = d.iloc[:0]
        if smc:
            if fc:
                forms = d[fc].astype(str)
            else:
                forms = []
                for s in d[smc]:
                    mol = Chem.MolFromSmiles(s)
                    forms.append(CalcMolFormula(mol) if mol is not None else None)
                forms = pd.Series(forms, index=d.index)
            sub = d[forms.isin(bform).to_numpy()]
            if ikc:
                sub = sub[~sub[ikc].astype(str).str[:14].isin(train_ik).to_numpy()]
            mk = {mkey(s) for s in sub[smc]}
            hits |= mk & bmk
        out[name] = {"verified": True, "read_by_fork": read, "structures": int(len(d)),
                     "same_formula_non_train_structures_keyed": int(len(sub)), "bank_hits": sorted(hits)}
        print("leakage", name, out[name]["structures"], len(sub), len(hits), flush=True)
        hit_all |= hits
    return out, hit_all


# --------------------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------------------

def _pick(c: pd.DataFrame, k: int) -> list[int]:
    """Greedy: each step takes the spectrum adding the most new (polarity, CE class, adduct)
    coverage, with a penalty for adducts other than [M+H]+ / [M-H]- (the test is 95 percent those);
    ties by adduct rank, then base peak (desc), then spectrum id."""
    order = c.sort_values(["adduct_rank", "bpi", "sid"], ascending=[True, False, True], kind="mergesort").index.tolist()
    picked: list[int] = []
    modes, ces, adds = set(), set(), set()
    while len(picked) < k and len(picked) < len(order):
        best, best_s = None, -1.0
        for i in order:
            if i in picked:
                continue
            r = c.loc[i]
            s = (2.0 * (r["mode"] not in modes) + 1.0 * (r["ce_cls"] not in ces) + 0.25 * (r["adduct"] not in adds)
                 - 0.75 * (r["adduct_rank"] > 0))
            if s > best_s:
                best, best_s = i, s
        picked.append(best)
        r = c.loc[best]
        modes.add(r["mode"]); ces.add(r["ce_cls"]); adds.add(r["adduct"])
    return picked


def build(a: argparse.Namespace) -> None:
    from casmi.chem import np_score
    from casmi.metric import ik14 as plain_ik14
    from casmi.metric import mkey

    t0 = time.perf_counter()
    out = paths.ensure_dir(Path(a.out))
    test = pd.read_parquet(paths.TEST_PARQUET)
    vocab = sorted(set(test["adduct"]))
    test_ids = set(test["molecule_id"]); test_sids = set(test["spectrum_id"])
    pmf = test.groupby("molecule_id").size().value_counts().sort_index()
    pmf = pmf[pmf.index >= 3]   # bank target: about 3-4 spectra (hidden test: ~1,500 spectra / ~400 molecules)
    pmf = (pmf / pmf.sum())
    ts = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet", columns=["ik14", "mkey"])
    train_mk, train_ik = set(ts["mkey"].dropna()), set(ts["ik14"])
    info: dict = {"adduct_vocab": vocab, "max_ppm": a.max_ppm, "min_peaks": a.min_peaks,
                  "min_bpi": a.min_bpi, "peak_cut_da": a.cut}

    # ---- Enveda-180 Zenodo spectra -------------------------------------------------
    zen = read_zen(Path(a.zen_raw))
    info["calibration"] = calibrate(zen, a.cut)
    print("calibration", info["calibration"], flush=True)
    cols = ["source_id", "inchikey14", "mkey", "in_train", "adduct", "ionization_mode", "precursor_mz",
            "precursor_error_ppm", "collision_energy_ev", "collision_energy_orig",
            "collision_energy_orig_units", "normalized_smiles", "molecular_formula", "mono_mass"]
    lib = pd.read_parquet(paths.PROCESSED / "extlib" / "extlib_enveda180.parquet", columns=cols)
    lib = lib[~lib["in_train"] & ~lib["mkey"].isin(train_mk) & ~lib["inchikey14"].isin(train_ik)]
    info["enveda_out_of_train"] = {"spectra": int(len(lib)), "molecules": int(lib["mkey"].nunique())}
    zb = zen[zen["bank"]].drop_duplicates("title").set_index("title")
    lib = lib[lib["source_id"].isin(zb.index)].copy()
    info["enveda_with_raw_peaks"] = {"spectra": int(len(lib)), "molecules": int(lib["mkey"].nunique())}
    rows = []
    for r in lib.itertuples(index=False):
        z = zb.loc[r.source_id]
        mz, it, bpi = test_clean(z["mzs"], z["ints"], float(r.precursor_mz), a.cut)
        # the test lists energies ascending and unsigned ("-60,-40,-20" -> [20, 40, 60])
        ev = None if r.collision_energy_ev is None else sorted(abs(float(x)) for x in r.collision_energy_ev)
        rows.append({"sid": r.source_id, "mkey": r.mkey, "ik14": r.inchikey14, "adduct": r.adduct,
                     "mode": r.ionization_mode, "precursor_mz": float(round_half_up(float(r.precursor_mz))),
                     "ppm": float(r.precursor_error_ppm), "ce_ev": ev, "ce_orig": r.collision_energy_orig,
                     "ce_units": r.collision_energy_orig_units, "ce_cls": ce_class(ev),
                     "mz": mz, "it": it, "bpi": bpi, "n_peaks": len(mz),
                     "smiles": r.normalized_smiles, "formula": r.molecular_formula, "mono_mass": float(r.mono_mass)})
    sp = pd.DataFrame(rows)
    keep = (sp["adduct"].isin(vocab) & (sp["bpi"] >= a.min_bpi) & (sp["ppm"].abs() <= a.max_ppm)
            & (sp["n_peaks"] >= a.min_peaks))
    info["spectrum_filter"] = {"in": int(len(sp)), "adduct_in_vocab": int(sp["adduct"].isin(vocab).sum()),
                               "kept": int(keep.sum())}
    sp = sp[keep].reset_index(drop=True)
    sp["adduct_rank"] = sp["adduct"].map(CORE_ADDUCTS).fillna(1).astype(int)
    navail = sp.groupby("mkey").size()
    ncore = sp[sp["adduct_rank"] == 0].groupby("mkey").size()
    mol = (sp.groupby("mkey").agg(ik14=("ik14", "first"), smiles=("smiles", "first"), formula=("formula", "first"),
                                  mono_mass=("mono_mass", "first")).reset_index())
    mol["n_available"] = mol["mkey"].map(navail).astype(int)
    mol["n_core"] = mol["mkey"].map(ncore).fillna(0).astype(int)
    mol = mol[mol["n_available"] >= 2].reset_index(drop=True)
    mol["np_score"] = [np_score(s) for s in mol["smiles"]]
    mol["source"] = "enveda180_zenodo"
    mol["class_tag"] = "enveda180_out_of_train"
    info["eligible_enveda_molecules"] = int(len(mol))

    # ---- v7c extras -------------------------------------------------------------------
    vdir = Path(a.v7c_dir)
    vt = pd.read_parquet(vdir / "test.parquet")
    vtr = pd.read_parquet(vdir / "truth.parquet")
    vtr["mkey"] = [mkey(s) for s in vtr["smiles"]]
    vtr["ik14_plain"] = [plain_ik14(s) for s in vtr["smiles"]]
    vtr = vtr[~vtr["mkey"].isin(train_mk) & ~vtr["ik14_plain"].isin(train_ik)]
    vt = vt[vt["molecule_id"].isin(set(vtr["molecule_id"]))
            & vt["instrument_type"].str.contains("tims", case=False, na=False) & vt["adduct"].isin(vocab)]
    vtr = vtr[vtr["molecule_id"].isin(set(vt["molecule_id"]))]
    vmol = pd.DataFrame({"mkey": vtr["mkey"], "ik14": vtr["ik14_plain"], "smiles": vtr["smiles"],
                         "formula": vtr["formula"], "mono_mass": vtr["mass"].astype(float),
                         "n_available": vtr["molecule_id"].map(vt.groupby("molecule_id").size()).astype(int),
                         "np_score": [np_score(s) for s in vtr["smiles"]],
                         "source": "v7c:" + vtr["source"].astype(str),
                         "class_tag": vtr["novelty_class"].astype(str) + "|" + vtr["sub_regime"].astype(str),
                         "v7c_id": vtr["molecule_id"]}).reset_index(drop=True)
    info["v7c_non_train_molecules"] = int(len(vmol))

    # ---- tier membership (class mix) ------------------------------------------------------
    allm = pd.concat([mol, vmol], ignore_index=True)
    npt = pq.read_table(paths.PROCESSED / "db" / "np" / "np.parquet", columns=["ik14"]).column("ik14").to_pylist()
    npset = set(npt)
    allm["in_np"] = allm["ik14"].isin(npset) | allm["mkey"].isin(npset)
    hit = np.zeros(len(allm), bool)
    keys = allm["ik14"].to_numpy(object)
    keys2 = allm["mkey"].to_numpy(object)
    shard = (np.floor(allm["mono_mass"].to_numpy(np.float64) / 10.0) * 10).astype(int)
    for b in sorted(set(shard)):   # mass_XXXX.parquet holds [XXXX, XXXX + 10) Da
        p = paths.PROCESSED / "db" / "pubchem" / f"mass_{b:04d}.parquet"
        if not p.exists():
            continue
        pk = set(pq.read_table(p, columns=["ik14"]).column("ik14").to_pylist())
        sel_b = shard == b
        hit[sel_b] = [(k in pk) or (k2 in pk) for k, k2 in zip(keys[sel_b], keys2[sel_b])]
    allm["in_pubchem"] = hit
    allm["np_like"] = allm["in_np"] | (allm["np_score"] >= a.np_like_min)

    # ---- leakage ----------------------------------------------------------------------------
    leak, hits = lib_hits(allm, Path(a.lib_dir), train_ik)
    info["leakage"] = {k: {kk: (len(vv) if kk == "bank_hits" else vv) for kk, vv in v.items()} for k, v in leak.items()}
    (out / "leakage.json").write_text(json.dumps(leak, indent=2))
    allm["leak"] = allm["mkey"].isin(hits)
    info["leakage_dropped"] = int(allm["leak"].sum())
    allm = allm[~allm["leak"]].reset_index(drop=True)

    # ---- molecule selection -------------------------------------------------------------------
    ext = allm[allm["source"].str.startswith("v7c:")]
    env = allm[~allm["source"].str.startswith("v7c:")].copy()
    n_env = max(0, a.n - len(ext))
    env["bin"] = np.searchsorted(np.asarray(MASS_EDGES[1:-1]), env["mono_mass"].to_numpy(), side="right")
    env["u"] = [_u(m, "tie") for m in env["mkey"]]
    env = env.sort_values(["bin", "np_score", "u"], ascending=[True, False, True], kind="mergesort")

    def allocate(pool: pd.DataFrame, n: int) -> tuple[pd.DataFrame, dict]:
        """Equal quotas per mass bin (capped by availability, leftovers to the other bins); NP
        score first inside a bin."""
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
        got = pd.concat([pool[pool["bin"] == b].head(quota[b]) for b in bins], ignore_index=True) if bins else pool.iloc[:0]
        return got, {f"{MASS_EDGES[b]:g}-{MASS_EDGES[b + 1]:g}": {"available": int(avail[b]), "chosen": int(quota[b])}
                     for b in bins}

    # molecules with >= 2 [M+H]+ / [M-H]- spectra first (adduct mix of the test), then the rest
    core = env[env["n_core"] >= 2]
    chosen, info["mass_bins_core"] = allocate(core, n_env)
    if len(chosen) < n_env:
        more, info["mass_bins_rest"] = allocate(env[env["n_core"] < 2], n_env - len(chosen))
        chosen = pd.concat([chosen, more], ignore_index=True)
    sel = pd.concat([chosen, ext], ignore_index=True)

    # ---- ids --------------------------------------------------------------------------------------
    mids, used = [], set(test_ids)
    for m in sel["mkey"]:
        salt = 0
        while True:
            mid = "m_" + _hex(m, 6, "mol", str(salt))
            if mid not in used:
                break
            salt += 1
        used.add(mid)
        mids.append(mid)
    sel["molecule_id"] = mids

    # ---- spectra per molecule -------------------------------------------------------------------
    qrows, sused = [], set(test_sids)

    def sid_of(key: str) -> str:
        salt = 0
        while True:
            s = "s_" + _hex(key, 8, "spec", str(salt))
            if s not in sused:
                sused.add(s)
                return s
            salt += 1

    by_mk = {k: g for k, g in sp.groupby("mkey")}
    ks = pmf.index.to_numpy()
    for r in sel.itertuples(index=False):
        if r.source.startswith("v7c:"):
            g = vt[vt["molecule_id"] == r.v7c_id].sort_values("spectrum_id", kind="mergesort")
            for p in g.itertuples(index=False):
                qrows.append({"molecule_id": r.molecule_id, "spectrum_id": sid_of(p.spectrum_id),
                              "ms2_mzs": [float(x) for x in p.ms2_mzs],
                              "ms2_normalized_intensities": [float(x) for x in p.ms2_normalized_intensities],
                              "base_peak_intensity": float(p.base_peak_intensity) if p.base_peak_intensity is not None else np.nan,
                              "adduct": p.adduct, "ionization_mode": p.ionization_mode, "instrument_type": "timsTOF",
                              "precursor_mz": float(p.precursor_mz), "collision_energy_orig": p.collision_energy_orig,
                              "collision_energy_ev": [float(x) for x in (p.collision_energy_ev if p.collision_energy_ev is not None else [])],
                              "collision_energy_orig_units": p.collision_energy_orig_units})
            continue
        c = by_mk[r.mkey].reset_index(drop=True)
        u = _u(r.mkey, "k")
        k = int(ks[min(np.searchsorted(np.cumsum(pmf.to_numpy()), u, side="right"), len(ks) - 1)])
        k = max(2, min(k, len(c)))
        for i in sorted(_pick(c, k), key=lambda i: c.loc[i, "sid"]):
            p = c.loc[i]
            qrows.append({"molecule_id": r.molecule_id, "spectrum_id": sid_of(p["sid"]),
                          "ms2_mzs": p["mz"], "ms2_normalized_intensities": p["it"],
                          "base_peak_intensity": float(p["bpi"]), "adduct": p["adduct"],
                          "ionization_mode": p["mode"], "instrument_type": "timsTOF",
                          "precursor_mz": float(p["precursor_mz"]), "collision_energy_orig": p["ce_orig"],
                          "collision_energy_ev": p["ce_ev"], "collision_energy_orig_units": p["ce_units"]})
    q = pd.DataFrame(qrows, columns=list(TEST_COLUMNS))
    q = q.sort_values(["molecule_id", "spectrum_id"], kind="mergesort").reset_index(drop=True)
    sel["n_spectra"] = sel["molecule_id"].map(q.groupby("molecule_id").size()).astype(int)

    # ---- write + validate -----------------------------------------------------------------------
    tschema = pq.read_schema(paths.TEST_PARQUET)
    schema = pa.schema([tschema.field(c) for c in TEST_COLUMNS])
    tab = pa.Table.from_pandas(q, schema=schema, preserve_index=False)
    pq.write_table(tab, out / "bank_test.parquet")
    back = pq.read_schema(out / "bank_test.parquet")
    assert back.names == tschema.names, (back.names, tschema.names)
    for f in tschema:
        assert back.field(f.name).type == f.type, (f.name, back.field(f.name).type, f.type)
    tp = pd.read_parquet(paths.TEST_PARQUET)
    bp = pd.read_parquet(out / "bank_test.parquet")
    assert list(bp.dtypes.astype(str)) == list(tp.dtypes.astype(str)), (bp.dtypes, tp.dtypes)
    assert bp["spectrum_id"].is_unique and not set(bp["molecule_id"]) & test_ids and not set(bp["spectrum_id"]) & test_sids
    assert bp["molecule_id"].str.fullmatch(r"m_[0-9a-f]{6}").all() and bp["spectrum_id"].str.fullmatch(r"s_[0-9a-f]{8}").all()
    assert set(bp["adduct"]) <= set(vocab) and (bp["instrument_type"] == "timsTOF").all()

    truth = pd.DataFrame({"molecule_id": sel["molecule_id"], "smiles": sel["smiles"], "ik14": sel["mkey"],
                          "ik14_plain": sel["ik14"], "source": sel["source"], "np_like": sel["np_like"].astype(bool),
                          "np_score": sel["np_score"].astype(float), "class_tag": sel["class_tag"],
                          "in_pubchem": sel["in_pubchem"].astype(bool), "in_np": sel["in_np"].astype(bool),
                          "formula": sel["formula"], "mono_mass": sel["mono_mass"].astype(float),
                          "n_spectra": sel["n_spectra"], "n_available": sel["n_available"].astype(int)})
    truth = truth.sort_values("molecule_id", kind="mergesort").reset_index(drop=True)
    truth.to_parquet(out / "bank_truth.parquet", index=False)
    pd.DataFrame({"molecule_id": truth["molecule_id"], "smiles": ";".join(["CCO"] * 25)}).to_csv(
        out / "bank_sample_submission.csv", index=False)

    info.update({
        "molecules": int(len(truth)), "spectra": int(len(bp)),
        "spectra_per_molecule": bp.groupby("molecule_id").size().value_counts().sort_index().to_dict(),
        "sources": truth["source"].value_counts().to_dict(),
        "adducts": bp["adduct"].value_counts().to_dict(), "modes": bp["ionization_mode"].value_counts().to_dict(),
        "ce_orig": bp["collision_energy_orig"].value_counts().to_dict(),
        "both_modes_molecules": int((bp.groupby("molecule_id")["ionization_mode"].nunique() > 1).sum()),
        "np_like": int(truth["np_like"].sum()), "np_score_median": float(truth["np_score"].median()),
        "in_pubchem": int(truth["in_pubchem"].sum()), "in_np": int(truth["in_np"].sum()),
        "in_pubchem_or_np": int((truth["in_pubchem"] | truth["in_np"]).sum()),
        "mono_mass": {"min": float(truth["mono_mass"].min()), "median": float(truth["mono_mass"].median()),
                      "max": float(truth["mono_mass"].max())},
        "seconds": round(time.perf_counter() - t0, 1),
    })
    for f in ("bank_test.parquet", "bank_truth.parquet", "bank_sample_submission.csv"):
        info[f"sha256_{f}"] = hashlib.sha256((out / f).read_bytes()).hexdigest()
    (out / "bank_info.json").write_text(json.dumps(info, indent=2, default=str))
    print(json.dumps(info, indent=2, default=str))


# --------------------------------------------------------------------------------------
# NP bank: the 250 enveda-np-examples as a test set (their spectra leave the library in the kernel)
# --------------------------------------------------------------------------------------

NP_SEED = "casmi-bank-np-v1"


def build_np(a: argparse.Namespace) -> None:
    """The np-example spectra in the test schema (test adducts only; k spectra per molecule drawn from the public
    test's spectra-per-molecule pmf, picked greedily for new polarity / CE class / adduct as in ``build``; m/z and
    precursor m/z rounded half-up to 4 decimals and CE strings comma-separated as in the test), plus
    ``bank_exclude_ik14.txt``: every train InChIKey14 whose metric key or InChIKey14 is a bank structure's. The bank
    kernel drops those rows from its copy of train.parquet, so no library (the fork's train-built libraries and the
    frozen pipeline's spectrum cache) holds a bank structure's spectrum: a class-2 setting on real Enveda timsTOF NPs.
    External libraries are not filtered; their hits are flagged in the truth (``ext_*``)."""
    global SEED
    SEED = NP_SEED                                   # ids from their own namespace (_hex / _u read SEED)
    t0 = time.perf_counter()
    out = paths.ensure_dir(Path(a.out))
    test = pd.read_parquet(paths.TEST_PARQUET)
    vocab = sorted(set(test["adduct"]))
    test_ids, test_sids = set(test["molecule_id"]), set(test["spectrum_id"])
    pmf = test.groupby("molecule_id").size().value_counts().sort_index()
    pmf = pmf / pmf.sum()
    min_peaks = int(test["ms2_mzs"].map(len).min())
    tr = pq.read_table(paths.TRAIN_PARQUET, filters=[("ingest_lib", "==", "enveda-np-examples")]).to_pandas()
    st = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet",
                         columns=["ik14", "mkey", "formula", "mono_mass", "smiles", "in_np", "in_pubchem", "np_score"])
    ex_ik = set(tr["inchikey14"])
    exs = st[st["ik14"].isin(ex_ik)].set_index("ik14")
    assert set(exs.index) == ex_ik and exs["mkey"].notna().all()
    bank_mk = set(exs["mkey"])
    excl = sorted(set(st.loc[st["mkey"].isin(bank_mk) | st["ik14"].isin(ex_ik), "ik14"]))
    info: dict = {"source": "train.parquet ingest_lib == enveda-np-examples", "adduct_vocab": vocab,
                  "np_rows": int(len(tr)), "np_structures": len(ex_ik), "min_peaks": min_peaks,
                  "exclude_ik14": len(excl), "exclude_extra_same_mkey": len(set(excl) - ex_ik)}
    tm = pq.read_table(paths.TRAIN_PARQUET, columns=["ingest_lib", "inchikey14"]).to_pandas()
    gone = tm[tm["inchikey14"].isin(set(excl))]
    info["train_rows_removed"] = int(len(gone))
    info["train_rows_removed_by_lib"] = gone["ingest_lib"].value_counts().to_dict()
    del tm, gone
    rows = []
    for i, r in enumerate(tr.itertuples(index=False)):
        if r.adduct not in vocab:
            continue
        prec = float(round_half_up(float(r.precursor_mz)))
        mz = round_half_up(np.asarray(r.ms2_mzs, np.float64))
        it = np.asarray(r.ms2_normalized_intensities, np.float64)
        ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz <= prec + a.cut)
        mz, it = mz[ok], it[ok]
        if len(mz) < min_peaks:
            continue
        o = np.argsort(mz, kind="mergesort")
        mz, it = mz[o], it[o]
        top = float(it.max())
        ev = None if r.collision_energy_ev is None else sorted(abs(float(x)) for x in r.collision_energy_ev)
        rows.append({"sid": f"np{i:05d}", "ik14": r.inchikey14, "mkey": exs.loc[r.inchikey14, "mkey"],
                     "adduct": r.adduct, "mode": r.ionization_mode, "precursor_mz": prec, "ce_ev": ev,
                     "ce_orig": str(r.collision_energy_orig).replace(";", ","), "ce_units": r.collision_energy_orig_units,
                     "ce_cls": ce_class(ev), "mz": mz.tolist(), "it": (it / top).tolist(),
                     "bpi": float(r.base_peak_intensity) * top, "inst": r.instrument_type})
    sp = pd.DataFrame(rows)
    sp["adduct_rank"] = sp["adduct"].map(CORE_ADDUCTS).fillna(1).astype(int)
    info["spectra_kept"] = int(len(sp))
    mids, used = {}, set(test_ids)
    for m in sorted(sp["mkey"].unique()):
        salt = 0
        while ("m_" + _hex(m, 6, "mol", str(salt))) in used:
            salt += 1
        mids[m] = "m_" + _hex(m, 6, "mol", str(salt))
        used.add(mids[m])
    sused = set(test_sids)

    def sid_of(k: str) -> str:
        salt = 0
        while ("s_" + _hex(k, 8, "spec", str(salt))) in sused:
            salt += 1
        sused.add("s_" + _hex(k, 8, "spec", str(salt)))
        return "s_" + _hex(k, 8, "spec", str(salt))

    ks = pmf.index.to_numpy()
    qrows, nav = [], {}
    for m, c in sp.groupby("mkey", sort=True):
        c = c.reset_index(drop=True)
        nav[m] = len(c)
        u = _u(m, "k")
        k = int(ks[min(np.searchsorted(np.cumsum(pmf.to_numpy()), u, side="right"), len(ks) - 1)])
        k = max(1, min(k, len(c)))
        for i in sorted(_pick(c, k), key=lambda i: c.loc[i, "sid"]):
            p = c.loc[i]
            qrows.append({"molecule_id": mids[m], "spectrum_id": sid_of(p["sid"]), "ms2_mzs": p["mz"],
                          "ms2_normalized_intensities": p["it"], "base_peak_intensity": float(p["bpi"]),
                          "adduct": p["adduct"], "ionization_mode": p["mode"], "instrument_type": p["inst"],
                          "precursor_mz": float(p["precursor_mz"]), "collision_energy_orig": p["ce_orig"],
                          "collision_energy_ev": p["ce_ev"], "collision_energy_orig_units": p["ce_units"]})
    q = pd.DataFrame(qrows, columns=list(TEST_COLUMNS)).sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    q = q.reset_index(drop=True)
    tschema = pq.read_schema(paths.TEST_PARQUET)
    schema = pa.schema([tschema.field(c) for c in TEST_COLUMNS])
    pq.write_table(pa.Table.from_pandas(q, schema=schema, preserve_index=False), out / "bank_test.parquet")
    back = pq.read_schema(out / "bank_test.parquet")
    assert back.names == tschema.names and all(back.field(f.name).type == f.type for f in tschema)
    bp = pd.read_parquet(out / "bank_test.parquet")
    assert list(bp.dtypes.astype(str)) == list(test.dtypes.astype(str)), (bp.dtypes, test.dtypes)
    assert bp["spectrum_id"].is_unique and not set(bp["molecule_id"]) & test_ids and not set(bp["spectrum_id"]) & test_sids
    assert set(bp["adduct"]) <= set(vocab) and (bp["instrument_type"] == "timsTOF").all()

    # external libraries (not filtered in the kernel): which bank structures they hold, by InChIKey14 or metric key
    ext = {}
    lib_dir = Path(a.lib_dir) if a.lib_dir else None
    for name, rel, col in (("gnps_full", "taeyangg4/casmi26-extlib-gnps-full/ext_meta.parquet", "inchikey14"),
                           ("knowledge_ext_ref", "dmitriigluzdov/casmi26-natural-product-knowledge-table/"
                            "external_reference_spectra/external_structure_coverage.parquet", "scorer_key"),
                           ("dreams_enveda180", "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets/"
                            "hengck23-dreams-enveda-casmi26/Enveda180_DreaMS_index.parquet", "inchikey14")):
        p = lib_dir / rel if lib_dir else None
        if p is None or not p.is_file():
            ext[name] = None
            continue
        ks_ = set(pd.read_parquet(p, columns=[col])[col].dropna().astype(str).str[:14])
        ext[name] = ks_
    exm = exs.reset_index().drop_duplicates("mkey").set_index("mkey")
    sel = sorted(mids)
    truth = pd.DataFrame({
        "molecule_id": [mids[m] for m in sel], "smiles": [exm.loc[m, "smiles"] for m in sel], "ik14": sel,
        "ik14_plain": [exm.loc[m, "ik14"] for m in sel], "source": "enveda-np-examples",
        "np_score": [float(exm.loc[m, "np_score"]) for m in sel], "in_np": [bool(exm.loc[m, "in_np"]) for m in sel],
        "in_pubchem": [bool(exm.loc[m, "in_pubchem"]) for m in sel], "formula": [exm.loc[m, "formula"] for m in sel],
        "mono_mass": [float(exm.loc[m, "mono_mass"]) for m in sel],
        "n_spectra": [int((bp["molecule_id"] == mids[m]).sum()) for m in sel], "n_available": [nav[m] for m in sel]})
    for name, ks_ in ext.items():
        truth[f"ext_{name}"] = None if ks_ is None else [(m in ks_) or (exm.loc[m, "ik14"] in ks_) for m in sel]
    truth = truth.sort_values("molecule_id", kind="mergesort").reset_index(drop=True)
    truth.to_parquet(out / "bank_truth.parquet", index=False)
    pd.DataFrame({"molecule_id": truth["molecule_id"], "smiles": ";".join(["CCO"] * 25)}).to_csv(
        out / "bank_sample_submission.csv", index=False)
    (out / "bank_exclude_ik14.txt").write_text("\n".join(excl) + "\n")
    info.update({
        "molecules": int(len(truth)), "spectra": int(len(bp)),
        "spectra_per_molecule": bp.groupby("molecule_id").size().value_counts().sort_index().to_dict(),
        "adducts": bp["adduct"].value_counts().to_dict(), "modes": bp["ionization_mode"].value_counts().to_dict(),
        "negative_only_molecules": int((bp.groupby("molecule_id")["ionization_mode"].agg(set) == {"negative"}).sum()),
        "both_modes_molecules": int((bp.groupby("molecule_id")["ionization_mode"].nunique() > 1).sum()),
        "ext_hits": {k: (None if v is None else int(truth[f"ext_{k}"].sum())) for k, v in ext.items()},
        "seconds": round(time.perf_counter() - t0, 1)})
    for f in ("bank_test.parquet", "bank_truth.parquet", "bank_sample_submission.csv", "bank_exclude_ik14.txt"):
        info[f"sha256_{f}"] = hashlib.sha256((out / f).read_bytes()).hexdigest()
    (out / "bank_info.json").write_text(json.dumps(info, indent=2, default=str))
    print(json.dumps(info, indent=2, default=str))


# --------------------------------------------------------------------------------------
# score a run
# --------------------------------------------------------------------------------------

def score(a: argparse.Namespace) -> None:
    from casmi.metric import reciprocal_ranks

    truth = pd.read_parquet(Path(a.out) / "bank_truth.parquet")
    preds = pd.read_csv(a.preds, dtype=str).fillna("")
    pm = dict(zip(preds["molecule_id"], preds["smiles"]))
    rr = reciprocal_ranks({m: pm.get(m, "") for m in truth["molecule_id"]},
                          dict(zip(truth["molecule_id"], truth["smiles"])), n_jobs=2)
    truth["rr"] = [rr[m] for m in truth["molecule_id"]]
    res = {"n": int(len(truth)), "mrr25": float(truth["rr"].mean()), "top1": int((truth["rr"] == 1).sum()),
           "in_top25": int((truth["rr"] > 0).sum())}
    for name, m in (("enveda", ~truth["source"].str.startswith("v7c:")), ("v7c", truth["source"].str.startswith("v7c:")),
                    ("np_like", truth["np_like"]), ("in_pubchem_or_np", truth["in_pubchem"] | truth["in_np"])):
        s = truth[m]
        res[name] = {"n": int(len(s)), "mrr25": float(s["rr"].mean()) if len(s) else None,
                     "top1": int((s["rr"] == 1).sum()), "in_top25": int((s["rr"] > 0).sum())}
    print(json.dumps(res, indent=2))
    if a.save:
        Path(a.save).write_text(json.dumps(res, indent=2))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--zen-raw", required=True)
    b.add_argument("--v7c-dir", required=True)
    b.add_argument("--lib-dir", required=True)
    b.add_argument("--out", default=str(OUT))
    b.add_argument("--n", type=int, default=400)
    b.add_argument("--max-ppm", type=float, default=5.0)
    b.add_argument("--min-peaks", type=int, default=4)
    b.add_argument("--min-bpi", type=float, default=1000.0)
    b.add_argument("--cut", type=float, default=2.5)
    b.add_argument("--np-like-min", type=float, default=0.0)
    f = sub.add_parser("fetch")
    f.add_argument("--out-raw", default=str(OUT / "zen_raw_subset.jsonl.gz"))
    n = sub.add_parser("np")
    n.add_argument("--out", default=str(paths.PROCESSED / "bank_np"))
    n.add_argument("--lib-dir", default=None, help="dir with <owner>/<slug>/<file> library files (ext_* flags)")
    n.add_argument("--cut", type=float, default=2.5)
    s = sub.add_parser("score")
    s.add_argument("--preds", required=True)
    s.add_argument("--out", default=str(OUT))
    s.add_argument("--save", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        paths.ensure_dir(Path(a.out_raw).parent)
    {"build": build, "score": score, "fetch": fetch, "np": build_np}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
