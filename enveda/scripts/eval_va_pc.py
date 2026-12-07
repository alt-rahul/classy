"""VA-PC offline go / kill test (row 3 of docs/FABLE_LEVERS_1207C.md): add the one-edit
products that ARE PubChem compounds (dropped from the VA tier at build time) to the VA windows.

Stages (outputs in ``data/processed/va_score/pc/``)::

    python scripts/eval_va_pc.py targets               # query molecules, simulated query masses, window bounds
    python scripts/eval_va_pc.py push [--n-shards 3]   # code dataset + Kaggle CPU kernels (enum shards, vt)
    # in the kernels:
    python scripts/eval_va_pc.py enum --inputs DIR --pubchem-dir DIR --targets F --shard i --n-shards n --out DIR
    python scripts/eval_va_pc.py vt --vt-dir DIR --targets F --out DIR
    python scripts/eval_va_pc.py fetch                  # kernel outputs -> pc/enum, pc/vt
    python scripts/eval_va_pc.py rows                   # per-molecule VA-PC rows (masked counts) + compact rows
    python scripts/eval_va_pc.py score                  # encoder scores (C3h + leak-free PC-syn queries)
    python scripts/eval_va_pc.py eval                   # top-1 with / without VA-PC rows, C3h decoy change, refits

Query sets (``targets``):
- C3h: the 3,250 E2 molecules (``va_score/molecules.parquet``: simulated timsTOF query mass q_sim, folds);
- PC-train: PubChem-only NP-like train structures (np_score > 0.5, 200-700 Da, not enveda-180, in PubChem,
  not in the NP tier, db_filter_ok): 3,523. Their spectra trained the E1 encoder, so only the family part of
  the joint score is leak-free on them;
- PC-syn: SYN-TIMS holdout molecules (enveda-180 timsTOF spectra, never seen by E1) that are PubChem-only
  with np_score > 0 (960; 222 with np_score > 0.5 = the NP-like subset). Leak-free for the full joint score.
PC queries get q_sim = mono_mass x (1 + e) with e drawn from the NP-TIMS errors (the E2 recipe for
NP-OTHER). Masking (C3h): truth keys and Morgan-2 Tanimoto >= 0.75 neighbours (NP tier + train) removed
from the seeds; optionally the same neighbours removed from the VA-PC rows.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from casmi import paths  # noqa: E402
    from casmi.config import Config  # noqa: E402
except ImportError:  # pragma: no cover - kernel without the package on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from casmi import paths  # noqa: E402
    from casmi.config import Config  # noqa: E402

OUT = paths.PROCESSED / "va_score" / "pc"
VS = paths.PROCESSED / "va_score"
VAL = paths.PROCESSED / "validation"
ENUM_PPM = (-4.5, 8.5)     # enumeration windows (evaluation windows -4..+8 lie inside)
CODE_DS = "casmi-vapc-code"
SLUG = "casmi-vapc-enum"
VT_DATASET = "ishankarnick/casmi26-vt0"


def _log():
    from casmi.log import get_logger
    return get_logger("eval_va_pc")


# ======================================================================================
# targets
# ======================================================================================

def stage_targets(a: argparse.Namespace) -> int:
    from casmi import va_pc as vp

    log = _log()
    cfg = Config()
    OUT.mkdir(parents=True, exist_ok=True)
    m = pd.read_parquet(VS / "molecules.parquet")
    tr = pd.concat([pd.read_parquet(VAL / f"truth_{s}.parquet") for s in ("np_tims", "np_other")])
    smi = dict(zip(tr["molecule_id"].astype(str), tr["smiles"].astype(str)))
    c3 = pd.DataFrame({"molecule_id": m["molecule_id"].astype(str), "set": "C3h", "ik14": m["ik14"].astype(str),
                       "ik14_group": m["ik14_group"].astype(str), "mkey": m["mkey"].astype(str),
                       "smiles": [smi[x] for x in m["molecule_id"].astype(str)],
                       "mono_mass": m["mono_mass"].to_numpy(), "e_sim": m["e_sim"].to_numpy(),
                       "q_sim": m["q_sim"].to_numpy(), "fold": m["fold"].astype(int).to_numpy(),
                       "np_score": np.nan, "np_like": True})
    err = m.loc[m["set"] == "NP-TIMS", "e_sim"].to_numpy()
    rng = np.random.default_rng(int(cfg.seed) + 17)
    S = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet",
                        columns=["ik14", "smiles", "mono_mass", "np_score", "n_lib_enveda-180", "in_pubchem", "in_np",
                                 "db_filter_ok", "mkey"])
    hold = set(pd.read_parquet(paths.PROCESSED / "va_inputs" / "holdout_ik14.parquet")["ik14"].astype(str))
    sel = ((S["np_score"] > 0.5) & S["mono_mass"].between(200, 700) & (S["n_lib_enveda-180"] == 0)
           & S["in_pubchem"].astype(bool) & ~S["in_np"].astype(bool) & S["db_filter_ok"].astype(bool)
           & ~S["ik14"].isin(hold))
    P1 = S[sel].sort_values("ik14").reset_index(drop=True)
    e1 = rng.choice(err, len(P1))
    pt = pd.DataFrame({"molecule_id": "PT_" + P1["ik14"].astype(str), "set": "PC-train", "ik14": P1["ik14"].astype(str),
                       "ik14_group": P1["ik14"].astype(str), "mkey": P1["mkey"].astype(str),
                       "smiles": P1["smiles"].astype(str), "mono_mass": P1["mono_mass"].to_numpy(), "e_sim": e1,
                       "q_sim": P1["mono_mass"].to_numpy() * (1 + e1 * 1e-6),
                       "fold": [int(k, 36) % 5 for k in P1["ik14"].str[:6]], "np_score": P1["np_score"].to_numpy(),
                       "np_like": True})
    T = pd.read_parquet(VAL / "truth_syn_tims.parquet")
    T = T[(~T["in_np"].astype(bool)) & T["in_pubchem"].astype(bool) & (T["np_score"] > 0)]
    T = T.sort_values("molecule_id").reset_index(drop=True)
    e2 = rng.choice(err, len(T))
    ps = pd.DataFrame({"molecule_id": T["molecule_id"].astype(str), "set": "PC-syn", "ik14": T["ik14"].astype(str),
                       "ik14_group": T["ik14_group"].astype(str), "mkey": T["mkey"].astype(str),
                       "smiles": T["smiles"].astype(str), "mono_mass": T["mono_mass"].to_numpy(), "e_sim": e2,
                       "q_sim": T["mono_mass"].to_numpy() * (1 + e2 * 1e-6), "fold": T["fold"].astype(int).to_numpy(),
                       "np_score": T["np_score"].to_numpy(),
                       "np_like": (T["np_score"] > 0.5).to_numpy() & T["mono_mass"].between(200, 700).to_numpy()})
    Q = pd.concat([c3, pt, ps], ignore_index=True)
    lo, hi = vp.window_bounds(Q["q_sim"].to_numpy(), *ENUM_PPM)
    Q["lo"], Q["hi"] = lo, hi
    Q.to_parquet(OUT / "queries.parquet", index=False)
    Q[["molecule_id", "set", "q_sim", "lo", "hi"]].to_parquet(OUT / "targets.parquet", index=False)
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["mono_mass"])
    need = vp.targeted_codes(seeds["mono_mass"].to_numpy(), lo, hi)
    info = {"queries": Q["set"].value_counts().to_dict(), "pc_syn_np_like": int(ps["np_like"].sum()),
            "seeds": len(need), "pairs": int(sum(len(v) for v in need.values())), "enum_ppm": list(ENUM_PPM)}
    (OUT / "targets_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("targets: %s", info)
    return 0


# ======================================================================================
# enum (Kaggle CPU kernel): targeted products that are PubChem compounds
# ======================================================================================

def _pubchem_keys(pubchem_dir: Path) -> np.ndarray:
    from casmi import va

    shards = sorted(Path(pubchem_dir).rglob("mass_*.parquet"))
    if not shards:
        raise FileNotFoundError(f"no PubChem shards under {pubchem_dir}")
    return va.keys_from_parquet(shards)


def stage_enum(a: argparse.Namespace) -> int:
    import multiprocessing as mp

    from casmi import va
    from casmi import va_pc as vp

    log = _log()
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inputs = Path(a.inputs)
    seeds = pd.read_parquet(inputs / "seeds.parquet", columns=["seed_id", "ik14", "smiles", "mono_mass", "source"])
    T = pd.read_parquet(a.targets)
    sel = seeds[(seeds["seed_id"].to_numpy() % a.n_shards) == a.shard].reset_index(drop=True)
    need = vp.targeted_codes(sel["mono_mass"].to_numpy(), T["lo"].to_numpy(), T["hi"].to_numpy())
    sid, ssm = sel["seed_id"].to_numpy(), sel["smiles"].astype(str).to_numpy(object)
    items = [(int(sid[i]), str(ssm[i]), c) for i, c in sorted(need.items())]
    if a.max_seeds:
        items = items[:a.max_seeds]
    rng = np.random.default_rng(1000 + a.shard)
    order = rng.permutation(len(items))
    chunks = [[items[j] for j in order[i:i + a.chunk]] for i in range(0, len(items), a.chunk)]
    n_pairs = int(sum(len(c) for _, _, c in items))
    log.info("shard %d/%d: %d seeds, %d seed-rule pairs, %d chunks (%.0f s)", a.shard, a.n_shards, len(items),
             n_pairs, len(chunks), time.time() - t0)
    pck = _pubchem_keys(Path(a.pubchem_dir))
    npk = va.sorted_keys(va.ik14_keys(seeds.loc[seeds["source"] == "np", "ik14"].astype(str).tolist()))
    trk = va.keys_from_parquet([inputs / "train_ik14.parquet"])
    log.info("keys: pubchem %d, np %d, train %d (%.0f s)", len(pck), len(npk), len(trk), time.time() - t0)
    vp.init_keys(pck, npk, trk, Config())
    budget = a.budget_h * 3600 if a.budget_h else None
    stats = {"seeds": 0, "pairs": 0, "products": 0, "pc": 0, "fail": 0, "cut": 0}
    buf, part, done = [], 0, 0
    ctx = mp.get_context("fork")
    cut_short = False
    with ctx.Pool(max(1, a.n_jobs)) as pool:
        for res in pool.imap_unordered(vp.enum_chunk, chunks):
            done += 1
            buf.extend(res["rows"])
            for k, v in res["stats"].items():
                stats[k] += v
            if len(buf) >= a.part_rows or done == len(chunks):
                vp.rows_frame(buf).to_parquet(out / f"pc_s{a.shard}_p{part:03d}.parquet", index=False)
                part += 1
                buf = []
            if done % 50 == 0 or done == len(chunks):
                el = time.time() - t0
                log.info("chunks %d/%d, pairs %d, products %d, pc %d, %.0f s", done, len(chunks), stats["pairs"],
                         stats["products"], stats["pc"], el)
                (out / f"enum_info_s{a.shard}.json").write_text(json.dumps(
                    {"shard": a.shard, "n_shards": a.n_shards, "chunks_done": done, "chunks": len(chunks),
                     "pairs_total": n_pairs, **stats, "seconds": round(el, 1)}, indent=1) + "\n")
            if budget is not None and time.time() - t0 > budget:
                cut_short = True
                pool.terminate()
                break
    if buf:
        vp.rows_frame(buf).to_parquet(out / f"pc_s{a.shard}_p{part:03d}.parquet", index=False)
    info = {"shard": a.shard, "n_shards": a.n_shards, "chunks_done": done, "chunks": len(chunks),
            "pairs_total": n_pairs, **stats, "cut_short": cut_short, "seconds": round(time.time() - t0, 1)}
    (out / f"enum_info_s{a.shard}.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("enum done: %s", info)
    return 0


# ======================================================================================
# vt (Kaggle CPU kernel): public VT rows (casmi26-vt0) in the same windows
# ======================================================================================

def stage_vt(a: argparse.Namespace) -> int:
    log = _log()
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    hits = sorted(Path(a.vt_dir).rglob("vt_mass.npy"), key=lambda p: len(str(p)))
    if not hits:
        raise FileNotFoundError(f"vt_mass.npy not under {a.vt_dir}")
    d = hits[0].parent
    arr = {}
    for f in sorted(d.glob("*.npy")):
        x = np.load(f, mmap_mode="r", allow_pickle=False)
        arr[f.stem] = x
        log.info("%s: shape %s dtype %s", f.name, x.shape, x.dtype)
    mass = np.asarray(arr["vt_mass"], np.float64) if arr["vt_mass"].dtype != np.float64 else arr["vt_mass"]
    off, buf = arr["vt_off"], arr["vt_smiles"]
    npar = arr.get("vt_npar")
    pcf = arr.get("vt_pc")
    tf = arr.get("vt_tfmask")
    T = pd.read_parquet(a.targets)
    i0 = np.searchsorted(mass, T["lo"].to_numpy(), "left")
    i1 = np.searchsorted(mass, T["hi"].to_numpy(), "right")
    cnt, idx = [], []
    for k, (x, y) in enumerate(zip(i0, i1)):
        r = np.arange(x, y)
        pc = np.asarray(pcf[x:y]).astype(bool) if pcf is not None else np.zeros(len(r), bool)
        npr = np.asarray(npar[x:y]).astype(np.int64) if npar is not None else np.zeros(len(r), np.int64)
        cnt.append((T["molecule_id"].iloc[k], len(r), int(pc.sum()), int((pc & (npr >= 2)).sum()),
                    int((npr >= 2).sum())))
        idx.append(r[pc & (npr >= a.min_npar)])
    C = pd.DataFrame(cnt, columns=["molecule_id", "n_all", "n_pc", "n_pc2", "n_np2"])
    C.to_parquet(out / "vt_window_counts.parquet", index=False)
    u = np.unique(np.concatenate(idx)) if idx else np.zeros(0, np.int64)

    def _smi(i: int) -> str:
        return bytes(np.asarray(buf[int(off[i]):int(off[i + 1])])).decode("utf-8", "replace")

    R = pd.DataFrame({"vt_row": u.astype(np.int64), "mono_mass": mass[u],
                      "smiles": [_smi(i) for i in u],
                      "npar": np.asarray(npar[u]).astype(np.int64) if npar is not None else 0,
                      "tfmask": np.asarray(tf[u]).astype(np.int64) if tf is not None else 0})
    R.to_parquet(out / "vt_pc_rows.parquet", index=False)
    info = {"vt_dir": str(d), "arrays": {k: [list(v.shape), str(v.dtype)] for k, v in arr.items()},
            "windows": len(T), "rows_out": len(R), "min_npar": a.min_npar,
            "median_window": float(C["n_all"].median()), "median_pc": float(C["n_pc"].median()),
            "median_pc2": float(C["n_pc2"].median()), "seconds": round(time.time() - t0, 1)}
    (out / "vt_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("vt: %s", info)
    return 0


# ======================================================================================
# push / fetch (local)
# ======================================================================================

def stage_push(a: argparse.Namespace) -> int:
    import kaggle_job as kj
    import kaggle_publish

    if not a.skip_code:
        argv = ["--name", CODE_DS, "--message", f"VA-PC test code at {kj._commit()}", "--exclude", "*.ipynb"]
        for s in kj.CODE_SOURCES:
            argv += ["--src", s]
        argv += ["--src", f"{OUT / 'targets.parquet'}=vapc"]
        rc = kaggle_publish.main(argv)
        if rc:
            return rc
    rc = 0
    for i in range(a.n_shards):
        if a.only_shards and i not in a.only_shards:
            continue
        cmd = ('python "$CODE/scripts/eval_va_pc.py" enum --inputs "$DS_CASMI_VA_INPUTS" '
               '--pubchem-dir "$DS_CASMI_DB_PUBCHEM" --targets "$CODE/vapc/targets.parquet" '
               f'--shard {i} --n-shards {a.n_shards} --out "$WORK/enum" --n-jobs 4 --budget-h {a.budget_h}')
        rc |= kj.main(["push", "--slug", f"{SLUG}-{i}", "--code", CODE_DS, "--dataset", "casmi-va-inputs",
                       "--dataset", "casmi-db-pubchem", "--timeout-hours", str(a.budget_h + 1.0), "--cmd", cmd])
    if a.vt:
        cmd = ('python "$CODE/scripts/eval_va_pc.py" vt --vt-dir "$DS_CASMI26_VT0" '
               '--targets "$CODE/vapc/targets.parquet" --out "$WORK/vt"')
        rc |= kj.main(["push", "--slug", "casmi-vapc-vt", "--code", CODE_DS, "--dataset", VT_DATASET,
                       "--timeout-hours", "2", "--cmd", cmd])
    return rc


def stage_fetch(a: argparse.Namespace) -> int:
    import kaggle_job as kj

    slugs = [f"{SLUG}-{i}" for i in range(a.n_shards)] + (["casmi-vapc-vt"] if a.vt else [])
    for s in slugs:
        sub = "vt" if s.endswith("-vt") else "enum"
        kj.main(["fetch", "--slug", s, "--dest", str(OUT / "kernels" / s)])
        src = OUT / "kernels" / s / sub
        if src.is_dir():
            dst = OUT / sub
            dst.mkdir(parents=True, exist_ok=True)
            for f in src.iterdir():
                f.replace(dst / f.name)
    return 0


# ======================================================================================
# rows (local): masks, VA-PC window rows, compact-tier rows of the PC queries
# ======================================================================================

THR = 0.75


def _pc_neighbours(Q: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Per PC query: ik14 of NP-tier and train structures with Morgan-2 Tanimoto >= 0.75 to the
    truth (the C3h neighbour definition of ``validation.c3h_neighbours``), cached."""
    from casmi.chem import morgan_fps
    from casmi.validation import TanimotoIndex, _np_tier_fps, train_fingerprints

    cache = OUT / "pc_neighbours.parquet"
    if cache.is_file():
        C = pd.read_parquet(cache)
        if set(Q["molecule_id"]) <= set(C["molecule_id"]):
            return C
    log = _log()
    t0 = time.time()
    qfp, ok = morgan_fps(Q["smiles"].astype(str).tolist(), cfg, n_jobs=1)
    found: dict[str, set] = {str(m): set() for m in Q["molecule_id"]}
    mids = Q["molecule_id"].astype(str).to_numpy()
    for name, (ik, fps) in (("np", _np_tier_fps(None)), ("train", train_fingerprints(cfg))):
        idx = TanimotoIndex(np.asarray(fps))
        for i in range(len(Q)):
            if ok[i]:
                found[mids[i]].update(str(x) for x in ik[idx.query(qfp[i], THR)[0]])
        del idx
        log.info("neighbours %s: %d queries (%.0f s)", name, len(Q), time.time() - t0)
    C = pd.DataFrame({"molecule_id": mids, "nb_ik14": [";".join(sorted(found[m])) for m in mids],
                      "n_nb": [len(found[m]) for m in mids], "fp_ok": ok})
    C.to_parquet(cache, index=False)
    return C


def _ik2sid() -> dict[str, list[int]]:
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "ik14"])
    out: dict[str, list[int]] = {}
    for s, k in zip(seeds["seed_id"].to_numpy(), seeds["ik14"].astype(str).to_numpy()):
        out.setdefault(k, []).append(int(s))
    return out


def masks_all(Q: pd.DataFrame, cfg: Config) -> tuple[dict[str, list[int]], dict[str, set]]:
    """(masked seed ids per molecule, truth + neighbour ik14 set per molecule): C3h molecules from
    the E2 masks (``fit_va_score._masks``), PC queries from ``_pc_neighbours``."""
    import fit_va_score as fv

    m = pd.read_parquet(VS / "molecules.parquet")
    masked = dict(fv._masks(m)["c3h"])
    nb = pd.read_parquet(VAL / "c3h_neighbours.parquet")
    near: dict[str, set] = {}
    for mk, v in zip(nb["mkey"].astype(str), nb["ik14"]):
        if isinstance(v, str) and v and True:
            near.setdefault(mk, set()).update(v.split(";"))
    excl: dict[str, set] = {}
    for x in m.itertuples(index=False):
        excl[str(x.molecule_id)] = set(str(x.ik14_group).split(";")) | {str(x.ik14)} | near.get(str(x.mkey), set())
    P = Q[Q["set"] != "C3h"].reset_index(drop=True)
    C = _pc_neighbours(P, cfg).set_index("molecule_id")
    i2s = _ik2sid()
    for x in P.itertuples(index=False):
        mid = str(x.molecule_id)
        v = C.loc[mid, "nb_ik14"]
        ex = set(str(x.ik14_group).split(";")) | {str(x.ik14)} | (set(v.split(";")) if isinstance(v, str) and v else set())
        excl[mid] = ex
        masked[mid] = sorted({s for k in ex for s in i2s.get(k, ())})
    return masked, excl


def _enum_parts() -> pd.DataFrame:
    files = sorted((OUT / "enum").glob("pc_s*_p*.parquet"))
    if not files:
        raise FileNotFoundError(f"no enum parts under {OUT / 'enum'} (run push / fetch first)")
    P = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    return P.drop_duplicates(["seed_id", "ik14"]).reset_index(drop=True)


def _truth_keys(Q: pd.DataFrame) -> dict[str, set]:
    """Correct keys per molecule: C3h from the E2 truth table (ik14 group + tautomers by metric
    key), PC queries their ik14 group (rows of the truth's formula with its metric key are added
    in ``stage_rows``)."""
    import fit_va_score as fv

    m = pd.read_parquet(VS / "molecules.parquet")
    masked = fv._masks(m)["c3h"]
    t = fv._truth(m, masked)
    keys = {str(r.molecule_id): set(str(r.keys).split(";")) for r in t.itertuples(index=False)}
    for x in Q[Q["set"] != "C3h"].itertuples(index=False):
        keys[str(x.molecule_id)] = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
    return keys


def _mkey_truths(R: pd.DataFrame, Q: pd.DataFrame) -> np.ndarray:
    """PC-query rows with the truth's formula whose metric key equals the truth's mkey."""
    from casmi.metric import mkey

    out = np.zeros(len(R), bool)
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors

    tf = {}
    for x in Q[Q["set"] != "C3h"].itertuples(index=False):
        mol = Chem.MolFromSmiles(str(x.smiles))
        tf[str(x.molecule_id)] = (rdMolDescriptors.CalcMolFormula(mol) if mol is not None else "", str(x.mkey))
    for i, (mid, f, s) in enumerate(zip(R["molecule_id"], R["formula"], R["smiles"])):
        t = tf.get(str(mid))
        if t is None or f != t[0]:
            continue
        try:
            out[i] = mkey(str(s)) == t[1]
        except Exception:  # noqa: BLE001
            pass
    return out


def stage_rows(a: argparse.Namespace) -> int:
    """VA-PC rows (masked and full counts) for every query window, and the compact-tier rows of
    the PC queries with C3h-masked counts (the C3h molecules' compact rows are E2's windows.parquet)."""
    from casmi import va
    from casmi import va_pc as vp

    log = _log()
    cfg = Config()
    t0 = time.time()
    Q = pd.read_parquet(OUT / "queries.parquet")
    masked, excl = masks_all(Q, cfg)
    log.info("masks: %d molecules, median masked seeds %.0f (%.0f s)", len(masked),
             float(np.median([len(v) for v in masked.values()])), time.time() - t0)
    pd.DataFrame({"molecule_id": list(masked), "seeds": [";".join(map(str, v)) for v in masked.values()],
                  "excl_ik14": [";".join(sorted(excl.get(k, ()))) for k in masked]}).to_parquet(
        OUT / "masks.parquet", index=False)
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "pri", "source"])
    pri = np.zeros(int(seeds["seed_id"].max()) + 1, np.int64)
    pri[seeds["seed_id"].to_numpy()] = seeds["pri"].to_numpy()
    drop_only = seeds.loc[seeds["source"] == "train_x", "seed_id"].to_numpy()
    tk = _truth_keys(Q)
    if not a.skip_pc:
        P = _enum_parts()
        log.info("enum rows %d (seeds %d, unique ik14 %d)", len(P), P["seed_id"].nunique(), P["ik14"].nunique())
        R = vp.window_rows(P, Q[["molecule_id", "q_sim"]], masked, pri, tk, lo_ppm=-4.0, hi_ppm=8.0,
                           drop_only=drop_only)
        mk = _mkey_truths(R, Q)
        R["is_truth"] = R["is_truth"].to_numpy(bool) | mk
        R["excl"] = [k in excl.get(m, ()) for m, k in zip(R["molecule_id"], R["ik14"])]
        R.to_parquet(OUT / "rows_pc.parquet", index=False)
        log.info("VA-PC rows %d over %d molecules; truth rows %d (+%d by mkey) (%.0f s)", len(R),
                 R["molecule_id"].nunique(), int(R["is_truth"].sum()), int(mk.sum()), time.time() - t0)
    # compact-tier rows of the PC queries, masked counts
    if (OUT / "compact_pc.parquet").is_file() and not a.force:
        log.info("compact_pc.parquet exists (use --force to rebuild)")
        return 0
    P2 = Q[Q["set"] != "C3h"].reset_index(drop=True)
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    lo, hi = vp.window_bounds(P2["q_sim"].to_numpy(), -4.0, 8.0)
    W = tier.windows(lo, hi)
    q = W["_q"].to_numpy()
    W["molecule_id"] = P2["molecule_id"].astype(str).to_numpy()[q]
    W["ppm"] = (P2["q_sim"].to_numpy()[q] - W["mono_mass"]) / W["mono_mass"] * 1e6
    dm = vp.rule_delta_mass()
    ssmi = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "smiles", "mono_mass"])
    smass = dict(zip(ssmi["seed_id"].astype(int), ssmi["mono_mass"].astype(float)))
    smi_ = dict(zip(ssmi["seed_id"].astype(int), ssmi["smiles"].astype(str)))
    need: dict[int, set] = {}
    for x, l_, h_ in zip(P2.itertuples(index=False), lo, hi):
        for s in masked[str(x.molecule_id)]:
            pm = smass[s] + dm
            c = np.flatnonzero((pm >= l_) & (pm <= h_))
            if len(c):
                need.setdefault(s, set()).update(int(v) for v in c)
    rows = []
    for s, cs in sorted(need.items()):
        try:
            pr, _, _ = va.seed_products(smi_[s], cfg, cfg.va_seed_time_s, codes=sorted(cs))
        except Exception:  # noqa: BLE001
            pr = []
        rows.extend((s, p[0], int(p[5])) for p in pr)
    prods = pd.DataFrame(rows, columns=["seed_id", "ik14", "n_rules"])
    import fit_va_score as fv

    ds, dp = fv._delta_counts(W, {k: masked[k] for k in P2["molecule_id"].astype(str)}, prods)
    W["n_seeds_m"] = W["n_seeds"].to_numpy() - ds
    W["n_pairs_m"] = W["n_pairs"].to_numpy() - dp
    W["is_truth"] = [k in tk.get(m, ()) for m, k in zip(W["molecule_id"], W["ik14"])]
    W = W.drop(columns=["_q", "formula"])
    W.to_parquet(OUT / "compact_pc.parquet", index=False)
    log.info("compact rows of PC queries: %d (%d masked seeds' products: %d seeds) (%.0f s)", len(W), len(prods),
             len(need), time.time() - t0)
    return 0


# ======================================================================================
# score (local): E1 encoder scores of VA-PC rows and of the PC-syn compact rows
# ======================================================================================

def _encode_pcsyn(ids: list[str], threads: int) -> dict[str, np.ndarray]:
    """E1 (tta) encodings of PC-syn queries (valpack SYN-TIMS spectra; E1 never saw them)."""
    import torch

    from casmi import encoder as E
    from casmi.io import mass_tables

    import fit_va_score as fv

    path = OUT / "enc_pcsyn_tta.npz"
    if path.is_file():
        d = np.load(path, allow_pickle=False)
        if set(ids) <= set(d["molecule_id"].astype(str)):
            return {k: d[k] for k in d.files}
    cfg = Config()
    torch.set_num_threads(threads)
    model = E.EncoderModel.load(fv.ENC_PATH, "cpu")
    q = pd.read_parquet(VAL / "queries_syn_tims.parquet")   # all 3,000 SYN-TIMS (valpack holds a subset)
    q = q[q["molecule_id"].astype(str).isin(set(ids))].reset_index(drop=True)
    mt = mass_tables(q, cfg)[0]
    parts = {k: [] for k in ("molecule_id", "M", "z", "logits")}
    for i0 in range(0, len(mt), 200):
        mc = mt.iloc[i0:i0 + 200].reset_index(drop=True)
        qq = q[q["molecule_id"].isin(set(mc["molecule_id"]))].reset_index(drop=True)
        e = model.encode_frame(qq, cfg, mc)
        parts["molecule_id"].append(np.asarray(e["molecule_id"]).astype(str))
        parts["M"].append(mc.set_index("molecule_id").loc[e["molecule_id"], "M"].to_numpy(np.float64))
        parts["z"].append(e["z"])
        parts["logits"].append(e["logits"])
    d = {k: np.concatenate(v) for k, v in parts.items()}
    np.savez(path, **d)
    return d


def stage_score(a: argparse.Namespace) -> int:
    from casmi import chem
    from casmi import encoder as E

    import fit_va_score as fv

    log = _log()
    cfg = Config()
    t0 = time.time()
    Q = pd.read_parquet(OUT / "queries.parquet")
    R = pd.read_parquet(OUT / "rows_pc.parquet")
    Wc = pd.read_parquet(OUT / "compact_pc.parquet")
    syn = Q.loc[Q["set"] == "PC-syn", "molecule_id"].astype(str).tolist()
    enc_s = _encode_pcsyn(syn, a.threads)
    log.info("PC-syn encodings: %d (%.0f s)", len(enc_s["molecule_id"]), time.time() - t0)
    with np.load(VS / "enc_c3h_tta.npz", allow_pickle=False) as d:   # read each array once
        enc_c = {k: d[k] for k in ("molecule_id", "z", "logits")}
    Z: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for e_ in (enc_c, enc_s):
        for i, k in enumerate(e_["molecule_id"]):
            Z[str(k)] = (e_["z"][i], e_["logits"][i])
    # fingerprints: every VA-PC row (encoder + Tanimoto to the truth), compact rows of PC-syn windows
    Wc_s = Wc[Wc["molecule_id"].astype(str).isin(set(syn))]
    usmi = np.sort(pd.unique(np.r_[R["smiles"].astype(str).to_numpy(), Wc_s["smiles"].astype(str).to_numpy(),
                                   Q["smiles"].astype(str).to_numpy()]))
    fp_path = OUT / "fps.npz"
    if fp_path.is_file() and len(np.load(fp_path, allow_pickle=True)["smiles"]) == len(usmi):
        d = np.load(fp_path, allow_pickle=True)
        fp, ok = d["fp"], d["ok"]
    else:
        fp, ok = chem.morgan_fps(list(usmi), cfg, n_jobs=a.n_jobs)
        np.savez(fp_path, smiles=usmi.astype(object), fp=fp, ok=ok)
    log.info("fingerprints: %d (%d failed) (%.0f s)", len(usmi), int((~ok).sum()), time.time() - t0)
    model = E.EncoderModel.load(fv.ENC_PATH, "cpu")
    qsm = dict(zip(Q["molecule_id"].astype(str), Q["smiles"].astype(str)))

    def _score(D: pd.DataFrame, with_tan: bool) -> pd.DataFrame:
        D = D.sort_values(["molecule_id", "mono_mass", "ik14"], kind="mergesort").reset_index(drop=True)
        fi = np.searchsorted(usmi, D["smiles"].astype(str).to_numpy())
        sc = {k: np.full(len(D), np.nan, np.float32) for k in fv.ENC}
        tan = np.full(len(D), np.nan, np.float32)
        mids = D["molecule_id"].astype(str).to_numpy()
        b = fv._bounds(mids)
        for b0, b1 in zip(b[:-1], b[1:]):
            m_ = mids[b0]
            ff, oo = fp[fi[b0:b1]], ok[fi[b0:b1]]
            if with_tan:
                ti = np.searchsorted(usmi, qsm[m_])
                if ok[ti]:
                    from casmi.chem import tanimoto
                    tan[b0:b1] = np.where(oo, tanimoto(fp[ti], ff), np.nan)
            z = Z.get(m_)
            if z is None:
                continue
            s_ = model.score(z[0], 1.0 / (1.0 + np.exp(-z[1].astype(np.float64))), ff, cfg)
            for k in fv.ENC:
                sc[k][b0:b1] = np.where(oo, np.asarray(s_[k], np.float64), np.nan)
        for k in fv.ENC:
            D[f"enc_{k}"] = sc[k]
        if with_tan:
            D["tan_truth"] = tan
        D["fp_ok"] = ok[fi]
        return D

    _score(R, True).to_parquet(OUT / "rows_pc_scored.parquet", index=False)
    _score(Wc, False).to_parquet(OUT / "compact_pc_scored.parquet", index=False)
    log.info("scored rows written (%.0f s)", time.time() - t0)
    return 0


# ======================================================================================
# eval (local): with / without VA-PC rows, fixed E2 weights and cross-fitted refits
# ======================================================================================

RAW = ["molecule_id", "ik14", "virtual", "is_truth", "n_seeds", "n_pairs", "tb", "rate", "ppm",
       "enc_con", "enc_fpcos", "enc_bern", "pc"]
WIN = (-4.0, 8.0)


def _raw_pc(R: pd.DataFrame, pub: np.ndarray, rate: np.ndarray, world: str) -> pd.DataFrame:
    """VA-PC rows as raw score inputs: world "m" = masked counts (C3h), "full" = all seeds (C2)."""
    s = R["n_seeds_m" if world == "m" else "n_seeds"].to_numpy(np.float64)
    pp = R["n_pairs_m" if world == "m" else "n_pairs"].to_numpy(np.float64)
    keep = (s >= 2) & (R["ppm"].to_numpy() >= WIN[0]) & (R["ppm"].to_numpy() <= WIN[1])
    R = R[keep]
    sid, rl = R["seed_id"].to_numpy(np.int64), R["rule"].to_numpy(np.int64)
    D = pd.DataFrame({"molecule_id": R["molecule_id"].astype(str).to_numpy(), "ik14": R["ik14"].astype(str).to_numpy(),
                      "virtual": False, "is_truth": R["is_truth"].to_numpy(bool), "n_seeds": s[keep],
                      "n_pairs": pp[keep],
                      "tb": np.log1p(np.maximum(pub[np.clip(sid, 0, len(pub) - 1)], 0.0)),
                      "rate": np.where(rl >= 0, rate[np.clip(rl, 0, len(rate) - 1)], np.nan),
                      "ppm": R["ppm"].to_numpy(np.float64), "pc": 1.0})
    for k in ("con", "fpcos", "bern"):
        D[f"enc_{k}"] = R[f"enc_{k}"].to_numpy(np.float64) if f"enc_{k}" in R else np.nan
    D["tan_truth"] = R["tan_truth"].to_numpy(np.float64) if "tan_truth" in R else np.nan
    D["excl"] = R["excl"].to_numpy(bool) if "excl" in R else False
    return D


def _raw_compact(W: pd.DataFrame, pub: np.ndarray, rate: np.ndarray) -> pd.DataFrame:
    s = W["n_seeds_m"].to_numpy(np.float64)
    keep = (s >= 2) & (W["ppm"].to_numpy() >= WIN[0]) & (W["ppm"].to_numpy() <= WIN[1])
    W = W[keep]
    sid, rl = W["seed_id"].to_numpy(np.int64), W["rule"].to_numpy(np.int64)
    D = pd.DataFrame({"molecule_id": W["molecule_id"].astype(str).to_numpy(), "ik14": W["ik14"].astype(str).to_numpy(),
                      "virtual": False, "is_truth": W["is_truth"].to_numpy(bool), "n_seeds": s[keep],
                      "n_pairs": W["n_pairs_m"].to_numpy(np.float64),
                      "tb": np.log1p(np.maximum(pub[np.clip(sid, 0, len(pub) - 1)], 0.0)),
                      "rate": np.where(rl >= 0, rate[np.clip(rl, 0, len(rate) - 1)], np.nan),
                      "ppm": W["ppm"].to_numpy(np.float64), "pc": 0.0})
    for k in ("con", "fpcos", "bern"):
        D[f"enc_{k}"] = W[f"enc_{k}"].to_numpy(np.float64) if f"enc_{k}" in W else np.nan
    return D


def _near(D: pd.DataFrame) -> np.ndarray:
    """VA-PC rows that are known C3h neighbours of the truth (Tanimoto >= 0.75 or an excluded
    key) and not the truth itself: absent in a strict C3h world."""
    nb = (D["tan_truth"].to_numpy(np.float64) >= THR) | D["excl"].to_numpy(bool)
    return nb & ~D["is_truth"].to_numpy(bool)


def _feats(D: pd.DataFrame, rate_fill: float) -> pd.DataFrame:
    import fit_va_score as fv

    D = D.sort_values(["molecule_id", "virtual", "ik14"], kind="mergesort").reset_index(drop=True)
    return fv.add_features(D, rate_fill)


def _sizes(D: pd.DataFrame, mols: np.ndarray, pc: bool | None = None) -> dict:
    x = D if pc is None else D[(D["pc"] > 0) == pc]
    n = x.groupby("molecule_id").size().reindex(mols, fill_value=0).to_numpy()
    return {"median": float(np.median(n)), "mean": round(float(n.mean()), 1), "p90": float(np.percentile(n, 90)),
            "share_nonzero": round(float((n > 0).mean()), 3)}


def _xfit(D_fit: pd.DataFrame, cols: tuple, fold: dict, apply: dict[str, pd.DataFrame]
          ) -> tuple[dict[str, np.ndarray], np.ndarray, list]:
    """Cross-fitted conditional logit: weights fitted on D_fit without fold f score the rows of
    fold f of every frame in ``apply``; also the all-data weights."""
    import fit_va_score as fv

    X = D_fit[list(cols)].to_numpy(np.float64)
    y = D_fit["is_truth"].to_numpy()
    mid = D_fit["molecule_id"].to_numpy()
    fo = D_fit["molecule_id"].map(fold).to_numpy()
    out = {k: np.zeros(len(v)) for k, v in apply.items()}
    fos = {k: v["molecule_id"].map(fold).to_numpy() for k, v in apply.items()}
    ws = []
    for f in sorted(set(fold.values())):
        w = fv.fit_clogit(X[fo != f], y[fo != f], mid[fo != f])
        ws.append(w)
        for k, v in apply.items():
            sel = fos[k] == f
            out[k][sel] = v.loc[sel, list(cols)].to_numpy(np.float64) @ w
    wall = fv.fit_clogit(X, y, mid)
    return out, wall, ws


def stage_eval(a: argparse.Namespace) -> int:
    from casmi import va

    import fit_va_score as fv

    log = _log()
    t0 = time.time()
    Q = pd.read_parquet(OUT / "queries.parquet")
    fold = dict(zip(Q["molecule_id"].astype(str), Q["fold"].astype(int)))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    pub = tier.seeds()["pubmed_count"].astype(np.float64)
    rate = np.asarray(tier.rule_np_rate(), np.float64)
    A = pd.read_parquet(VS / "windows.parquet")
    rate_fill = float(np.nanmedian(A["rate_c3h"].to_numpy()))
    c3 = Q.loc[Q["set"] == "C3h", "molecule_id"].astype(str).to_numpy()
    R = pd.read_parquet(OUT / "rows_pc_scored.parquet")
    R["molecule_id"] = R["molecule_id"].astype(str)
    rep: dict = {"window_ppm": list(WIN), "rate_fill": rate_fill, "n": Q["set"].value_counts().to_dict()}
    JOINT, FAM = fv.SETS["joint"], fv.FAMILY
    # ---------------- C3h: base windows (E2) and with VA-PC decoys
    D0r = fv.world_rows(A, "c3h", WIN[0], WIN[1], rate_fill)
    base = D0r[[c for c in RAW if c in D0r]].assign(pc=0.0)
    base["rate"] = D0r["rate"].to_numpy()
    pc3 = _raw_pc(R[R["molecule_id"].isin(set(c3))], pub, rate, "m")
    # a VA-PC row with a truth key is the truth itself as a PubChem drawing (metric-equivalent):
    # the C3h world has no known copy of the truth, so these rows do not exist there
    rep["c3h_pc_truth_key_rows_removed"] = {"rows": int(pc3["is_truth"].sum()),
                                            "molecules": int(pc3.loc[pc3["is_truth"], "molecule_id"].nunique())}
    pc3 = pc3[~pc3["is_truth"].to_numpy(bool)].reset_index(drop=True)
    pc3_nb = pc3[~_near(pc3)]
    frames = {"base": _feats(base, rate_fill),
              "pc_all": _feats(pd.concat([base, pc3[RAW]], ignore_index=True), rate_fill),
              "pc_nbrm": _feats(pd.concat([base, pc3_nb[RAW]], ignore_index=True), rate_fill)}
    pcfull = _raw_pc(R[R["molecule_id"].isin(set(c3)) & ~R["is_truth"].to_numpy(bool)], pub, rate, "full")
    rep["c3h_window_rows"] = {"compact_masked": _sizes(frames["base"], c3),
                              "pc_masked": _sizes(frames["pc_all"], c3, True),
                              "pc_masked_nbrm": _sizes(frames["pc_nbrm"], c3, True),
                              "pc_full_counts": _sizes(pcfull.assign(pc=1.0), c3, True),
                              "pc_truth_rows_c3h": int(pc3["is_truth"].sum())}
    log.info("C3h window rows: %s", rep["c3h_window_rows"])
    C3: dict = {}
    for cols_name, cols in (("joint", JOINT), ("family", FAM), ("n_seeds", ("ls",))):
        oof_b, w_b, _ = _xfit(frames["base"], cols, fold, frames)
        r = {"weights_base": dict(zip(cols, np.round(w_b, 4).tolist()))}
        for k, D in frames.items():
            r[f"fixed_{k}"] = fv.rank_metrics(D, oof_b[k], c3)
        for k in ("pc_all", "pc_nbrm"):
            oof_r, w_r, _ = _xfit(frames[k], cols, fold, {k: frames[k]})
            r[f"refit_{k}"] = fv.rank_metrics(frames[k], oof_r[k], c3)
            r[f"weights_refit_{k}"] = dict(zip(cols, np.round(w_r, 4).tolist()))
        C3[cols_name] = r
        log.info("C3h %s: %s", cols_name, {k: v for k, v in r.items() if not k.startswith("weights")})
    rep["c3h"] = C3
    # ---------------- PC queries: compact rows (masked) + VA-PC rows (masked)
    Wc = pd.read_parquet(OUT / "compact_pc_scored.parquet")
    Wc["molecule_id"] = Wc["molecule_id"].astype(str)
    PCQ: dict = {}
    wts = {}
    for cols_name, cols in (("joint", JOINT), ("family", FAM), ("n_seeds", ("ls",))):
        wts[(cols_name, "base")] = fv.fit_clogit(frames["base"][list(cols)].to_numpy(np.float64),
                                                 frames["base"]["is_truth"].to_numpy(),
                                                 frames["base"]["molecule_id"].to_numpy())
        for k in ("pc_all", "pc_nbrm"):
            wts[(cols_name, k)] = fv.fit_clogit(frames[k][list(cols)].to_numpy(np.float64),
                                                frames[k]["is_truth"].to_numpy(), frames[k]["molecule_id"].to_numpy())
    subsets = {"PC-syn NP-like": Q[(Q["set"] == "PC-syn") & Q["np_like"].astype(bool)],
               "PC-syn all (np_score > 0)": Q[Q["set"] == "PC-syn"],
               "PC-train NP-like (encoder-leaky)": Q[Q["set"] == "PC-train"]}
    Rq = R[R["molecule_id"].isin(set(Q.loc[Q["set"] != "C3h", "molecule_id"].astype(str)))]
    pcq = _raw_pc(Rq, pub, rate, "m")
    pcq_nb = pcq[~_near(pcq)]
    cq = _raw_compact(Wc, pub, rate)
    fr_q = {"without_pc": _feats(cq, rate_fill), "with_pc": _feats(pd.concat([cq, pcq[RAW]], ignore_index=True), rate_fill),
            "with_pc_nbrm": _feats(pd.concat([cq, pcq_nb[RAW]], ignore_index=True), rate_fill)}
    for name, S in subsets.items():
        mols = S["molecule_id"].astype(str).to_numpy()
        r = {"n": len(mols), "rows_compact": _sizes(fr_q["without_pc"], mols),
             "rows_pc": _sizes(fr_q["with_pc"], mols, True)}
        for fk, D in fr_q.items():
            Dm = D[D["molecule_id"].isin(set(mols))]
            for (cols_name, wk), w in wts.items():
                if fk == "without_pc" and wk != "base":
                    continue
                if fk == "with_pc_nbrm" and wk == "pc_all":
                    continue
                if fk == "with_pc" and wk == "pc_nbrm":
                    continue
                cols = JOINT if cols_name == "joint" else FAM if cols_name == "family" else ("ls",)
                r[f"{fk}|{cols_name}|w_{wk}"] = fv.rank_metrics(Dm, Dm[list(cols)].to_numpy(np.float64) @ w, mols)
        PCQ[name] = r
        log.info("%s: %s", name, {k: v for k, v in r.items() if "|joint|" in k or "|family|" in k})
    rep["pc_queries"] = PCQ
    # ---------------- mixture refit with a VA-PC indicator (C3h + PC-syn, cross-fitted by fold)
    mix: dict = {}
    syn = Q.loc[Q["set"] == "PC-syn", "molecule_id"].astype(str).to_numpy()
    Dsyn = fr_q["with_pc"][fr_q["with_pc"]["molecule_id"].isin(set(syn))].reset_index(drop=True)
    for k in ("pc_all",):
        Dmix = pd.concat([frames[k], Dsyn], ignore_index=True)
        for cols_name, cols in (("joint", JOINT), ("joint+pc", (*JOINT, "pc"))):
            oof, w, _ = _xfit(Dmix, cols, fold, {"c3h": frames[k], "syn": Dsyn})
            npl = Q.loc[(Q["set"] == "PC-syn") & Q["np_like"].astype(bool), "molecule_id"].astype(str).to_numpy()
            mix[f"{k}|{cols_name}"] = {"weights": dict(zip(cols, np.round(w, 4).tolist())),
                                       "c3h": fv.rank_metrics(frames[k], oof["c3h"], c3),
                                       "pc_syn_all": fv.rank_metrics(Dsyn, oof["syn"], syn),
                                       "pc_syn_np_like": fv.rank_metrics(Dsyn[Dsyn["molecule_id"].isin(set(npl))],
                                                                         oof["syn"][Dsyn["molecule_id"].isin(set(npl)).to_numpy()],
                                                                         npl)}
            log.info("mix %s %s: %s", k, cols_name, {kk: v for kk, v in mix[f"{k}|{cols_name}"].items() if kk != "weights"})
    rep["mixture_refit"] = mix
    rep["seconds"] = round(time.time() - t0, 1)
    (OUT / "eval_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    log.info("wrote %s (%.0f s)", OUT / "eval_report.json", time.time() - t0)
    return 0


# ======================================================================================
# sens (local): gate variants and a leak-free transfer estimate for the PC-train queries
# ======================================================================================

def stage_sens(a: argparse.Namespace) -> int:
    """(1) VA-PC rows gated by n_seeds >= k (k = 2..5): C3h joint top-1 (cross-fitted E2 weights)
    and PC-train top-1 (E2 weights; no encoder for train structures, so family terms only).
    (2) Transfer estimate of the joint top-1 on PC-train: P(top-1 | truth reached) by the
    truth's masked n_seeds on C3h with VA-PC decoys (cross-fitted, encoder included), weighted by
    the PC-train reached truths' n_seeds distribution, times the PC-train reach."""
    from casmi import va

    import fit_va_score as fv

    log = _log()
    Q = pd.read_parquet(OUT / "queries.parquet")
    fold = dict(zip(Q["molecule_id"].astype(str), Q["fold"].astype(int)))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    pub = tier.seeds()["pubmed_count"].astype(np.float64)
    rate = np.asarray(tier.rule_np_rate(), np.float64)
    A = pd.read_parquet(VS / "windows.parquet")
    rate_fill = float(np.nanmedian(A["rate_c3h"].to_numpy()))
    c3 = Q.loc[Q["set"] == "C3h", "molecule_id"].astype(str).to_numpy()
    pt = Q.loc[Q["set"] == "PC-train", "molecule_id"].astype(str).to_numpy()
    R = pd.read_parquet(OUT / "rows_pc_scored.parquet")
    R["molecule_id"] = R["molecule_id"].astype(str)
    D0r = fv.world_rows(A, "c3h", WIN[0], WIN[1], rate_fill)
    base = D0r[[c for c in RAW if c in D0r]].assign(pc=0.0)
    base["rate"] = D0r["rate"].to_numpy()
    Fb = _feats(base, rate_fill)
    pc3 = _raw_pc(R[R["molecule_id"].isin(set(c3))], pub, rate, "m")
    pc3 = pc3[~pc3["is_truth"].to_numpy(bool)]
    Wc = pd.read_parquet(OUT / "compact_pc_scored.parquet")
    Wc["molecule_id"] = Wc["molecule_id"].astype(str)
    cq = _raw_compact(Wc[Wc["molecule_id"].isin(set(pt))], pub, rate)
    pq_ = _raw_pc(R[R["molecule_id"].isin(set(pt))], pub, rate, "m")
    JOINT = fv.SETS["joint"]
    w_all = fv.fit_clogit(Fb[list(JOINT)].to_numpy(np.float64), Fb["is_truth"].to_numpy(), Fb["molecule_id"].to_numpy())
    rep: dict = {"gate": []}
    for k in (2, 3, 4, 5, 8):
        Fc = _feats(pd.concat([base, pc3.loc[pc3["n_seeds"] >= k, RAW]], ignore_index=True), rate_fill)
        oof, _, _ = _xfit(Fb, JOINT, fold, {"c": Fc})
        Fp = _feats(pd.concat([cq, pq_.loc[pq_["n_seeds"] >= k, RAW]], ignore_index=True), rate_fill)
        r = {"min_seeds_pc": k, "c3h": fv.rank_metrics(Fc, oof["c"], c3),
             "pc_rows_c3h": _sizes(Fc, c3, True),
             "pc_train": fv.rank_metrics(Fp, Fp[list(JOINT)].to_numpy(np.float64) @ w_all, pt)}
        rep["gate"].append(r)
        log.info("gate n_seeds >= %d: C3h %s | PC-train %s", k, r["c3h"], r["pc_train"])
    # transfer estimate
    Fc = _feats(pd.concat([base, pc3[RAW]], ignore_index=True), rate_fill)
    oof, _, _ = _xfit(Fc, JOINT, fold, {"c": Fc})
    Fc = Fc.assign(score=oof["c"])
    bins = [2, 3, 4, 6, 10, 10 ** 9]
    lab = ["2", "3", "4-5", "6-9", "10+"]

    def _per_truth(F: pd.DataFrame, score: np.ndarray) -> pd.DataFrame:
        rows = []
        F = F.assign(_s=score)
        for mid, g in F.groupby("molecule_id", sort=False):
            t = g[g["is_truth"]]
            if not len(t):
                continue
            best = t["_s"].max()
            above = int((g["_s"] > best).sum())
            tie = int((g["_s"] == best).sum())
            rows.append({"molecule_id": mid, "n_seeds": float(t["n_seeds"].max()), "top1": float(above == 0) / tie,
                         "nw": len(g)})
        return pd.DataFrame(rows)

    T3 = _per_truth(Fc, Fc["score"].to_numpy())
    Fp = _feats(pd.concat([cq, pq_[RAW]], ignore_index=True), rate_fill)
    Tp = _per_truth(Fp, Fp[list(JOINT)].to_numpy(np.float64) @ w_all)
    T3["bin"] = pd.cut(T3["n_seeds"], bins, right=False, labels=lab)
    Tp["bin"] = pd.cut(Tp["n_seeds"], bins, right=False, labels=lab)
    p3 = T3.groupby("bin", observed=False)["top1"].mean()
    share = Tp["bin"].value_counts(normalize=True).reindex(lab).fillna(0.0)
    reach_pt = len(Tp) / len(pt)
    est = float(reach_pt * (share * p3.reindex(lab).fillna(0.0)).sum())
    rep["transfer"] = {"c3h_top1_given_reach_by_truth_nseeds": {k: round(float(v), 3) for k, v in p3.items()},
                       "c3h_reached_by_bin": T3["bin"].value_counts().reindex(lab).fillna(0).astype(int).to_dict(),
                       "pc_train_reached_by_bin": Tp["bin"].value_counts().reindex(lab).fillna(0).astype(int).to_dict(),
                       "pc_train_reach": round(reach_pt, 4),
                       "pc_train_top1_family_terms": round(float(Tp["top1"].sum() / len(pt)), 4),
                       "pc_train_top1_transfer_estimate": round(est, 4),
                       "pc_train_top1_ceiling": round(reach_pt, 4),
                       "c3h_median_window_reached": float(T3["nw"].median()),
                       "pc_train_median_window_reached": float(Tp["nw"].median())}
    log.info("transfer: %s", rep["transfer"])
    (OUT / "sens_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    return 0


# ======================================================================================
# vtcmp (local): the public VT rows (vt_pc, npar >= 2) as the cheap source, against ours
# ======================================================================================

def stage_vtcmp(a: argparse.Namespace) -> int:
    """Overlap of the public VT PubChem rows (npar >= 2) with our VA-PC rows in the same
    windows, and the unmasked reach of both on the PC queries (VT parents are not stored, so a
    C3h mask cannot be applied to npar)."""
    from rdkit import Chem, RDLogger

    log = _log()
    RDLogger.DisableLog("rdApp.*")
    V = pd.read_parquet(OUT / "vt" / "vt_pc_rows.parquet")
    C = pd.read_parquet(OUT / "vt" / "vt_window_counts.parquet")
    ikp = OUT / "vt" / "vt_pc_rows_ik14.parquet"
    if ikp.is_file():
        V = V.merge(pd.read_parquet(ikp), on="vt_row", how="left")
    else:
        ks = []
        for smi in V["smiles"].astype(str):
            m = Chem.MolFromSmiles(smi)
            try:
                ks.append(Chem.MolToInchiKey(m)[:14] if m is not None else "")
            except Exception:  # noqa: BLE001
                ks.append("")
        V["ik14"] = ks
        V[["vt_row", "ik14"]].to_parquet(ikp, index=False)
    Q = pd.read_parquet(OUT / "queries.parquet")
    R = pd.read_parquet(OUT / "rows_pc.parquet")
    from casmi import va_pc as vp

    lo, hi = vp.window_bounds(Q["q_sim"].to_numpy(), *WIN)
    vm = V.sort_values("mono_mass").reset_index(drop=True)
    mass = vm["mono_mass"].to_numpy()
    i0, i1 = np.searchsorted(mass, lo, "left"), np.searchsorted(mass, hi, "right")
    vt_keys = {str(mid): set(vm["ik14"].iloc[x:y]) for mid, x, y in zip(Q["molecule_id"], i0, i1)}
    vt_np = {str(mid): dict(zip(vm["ik14"].iloc[x:y], vm["npar"].iloc[x:y])) for mid, x, y in zip(Q["molecule_id"], i0, i1)}
    full = R[R["n_seeds"] >= 2]
    ours = {k: set(g["ik14"]) for k, g in full.groupby("molecule_id")}
    ours_m = {k: set(g["ik14"]) for k, g in R[R["n_seeds_m"] >= 2].groupby("molecule_id")}
    tk = {str(x.molecule_id): set(str(x.ik14_group).split(";")) | {str(x.ik14)} for x in Q.itertuples(index=False)}
    rep: dict = {"vt_rows_npar2_in_windows": len(V), "vt_window_counts": {
        k: {"median": float(C[k].median()), "mean": round(float(C[k].mean()), 1)} for k in ("n_all", "n_pc", "n_pc2")}}
    for st in ("C3h", "PC-syn", "PC-train"):
        mids = Q.loc[Q["set"] == st, "molecule_id"].astype(str).tolist()
        a_ = np.array([len(ours.get(m, set())) for m in mids])
        b_ = np.array([len(vt_keys.get(m, set())) for m in mids])
        both = np.array([len(ours.get(m, set()) & vt_keys.get(m, set())) for m in mids])
        r = {"ours_full_n2_median": float(np.median(a_)), "vt_pc_npar2_median": float(np.median(b_)),
             "overlap_share_of_ours": round(float(both.sum() / max(a_.sum(), 1)), 3),
             "overlap_share_of_vt": round(float(both.sum() / max(b_.sum(), 1)), 3)}
        if st != "C3h":
            r["truth_in_vt_npar2_unmasked"] = round(float(np.mean([bool(tk[m] & vt_keys.get(m, set())) for m in mids])), 4)
            r["truth_in_ours_n2_unmasked"] = round(float(np.mean([bool(tk[m] & ours.get(m, set())) for m in mids])), 4)
            r["truth_in_ours_n2_masked"] = round(float(np.mean([bool(tk[m] & ours_m.get(m, set())) for m in mids])), 4)
            npl = Q.loc[(Q["set"] == st) & Q["np_like"].astype(bool), "molecule_id"].astype(str).tolist()
            if st == "PC-syn":
                r["np_like_truth_in_vt_npar2_unmasked"] = round(float(np.mean([bool(tk[m] & vt_keys.get(m, set())) for m in npl])), 4)
                r["np_like_truth_in_ours_n2_masked"] = round(float(np.mean([bool(tk[m] & ours_m.get(m, set())) for m in npl])), 4)
        # npar against our n_seeds on shared rows
        sh = full[full["molecule_id"].isin(set(mids))]
        npv = [vt_np.get(m, {}).get(k) for m, k in zip(sh["molecule_id"], sh["ik14"])]
        ok = np.array([v is not None for v in npv])
        if ok.any():
            xs = sh["n_seeds"].to_numpy()[ok]
            ys = np.array([v for v in npv if v is not None], np.float64)
            r["spearman_nseeds_npar"] = round(float(pd.Series(xs).rank().corr(pd.Series(ys).rank())), 3)
        rep[st] = r
        log.info("vtcmp %s: %s", st, r)
    (OUT / "vtcmp_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    return 0


# ======================================================================================
# main
# ======================================================================================

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=("targets", "enum", "vt", "push", "fetch", "rows", "score", "eval", "vtcmp", "sens"))
    p.add_argument("--inputs", default=str(paths.PROCESSED / "va_inputs"))
    p.add_argument("--pubchem-dir", default=str(paths.PROCESSED / "db" / "pubchem"))
    p.add_argument("--targets", default=str(OUT / "targets.parquet"))
    p.add_argument("--vt-dir", default="")
    p.add_argument("--out", default=str(OUT / "enum"))
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--n-shards", type=int, default=3)
    p.add_argument("--only-shards", type=int, nargs="*", default=[])
    p.add_argument("--n-jobs", type=int, default=2)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--chunk", type=int, default=100)
    p.add_argument("--part-rows", type=int, default=300_000)
    p.add_argument("--max-seeds", type=int, default=0)
    p.add_argument("--budget-h", type=float, default=4.0)
    p.add_argument("--min-npar", type=int, default=2)
    p.add_argument("--skip-code", action="store_true")
    p.add_argument("--vt", action="store_true")
    p.add_argument("--skip-pc", action="store_true", help="rows: only masks and compact rows")
    p.add_argument("--force", action="store_true", help="rows: rebuild compact_pc.parquet")
    a = p.parse_args(argv)
    fn = globals().get(f"stage_{a.stage}")
    if fn is None:
        raise SystemExit(f"stage {a.stage} not implemented yet")
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
