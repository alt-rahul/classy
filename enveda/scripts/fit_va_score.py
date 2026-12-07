"""E2 / E4 (docs/FABLE_PLAN_1207.md): joint score for virtual-analog (VA) window rows, its
calibration on a weak-group-like mixed set, and the rank-1 replacement check.

Stages (outputs in ``data/processed/va_score/``)::

    python scripts/fit_va_score.py encode  [--threads 3]   # E1 encoder (tta) on the C3h queries
    python scripts/fit_va_score.py windows                  # compact-tier windows + encoder scores
    python scripts/fit_va_score.py fit                      # E2: cross-fitted joint score, C3h / C3e
    python scripts/fit_va_score.py calib                    # p(top VA row correct) on C3h + C2-NP 60/40
    python scripts/fit_va_score.py e4                       # E4 rank-1 replacement under strong agreement

The C3h world (truth and every Tanimoto >= 0.75 neighbour masked, effective seed counts, the
truth as a virtual row) and the simulated timsTOF query mass come from
``scripts/make_va_insert.py`` (E1 calibration; imported, not modified), so E1 and E2 measure on
the same windows.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from casmi import paths  # noqa: E402
from casmi.config import Config  # noqa: E402

OUT = paths.PROCESSED / "va_score"
VALPACK = paths.PROCESSED / "va" / "valpack"
ENC_PATH = paths.MODELS / "encoder" / "v1" / "encoder_e1_focal_con.pt"


def _log():
    from casmi.log import get_logger
    return get_logger("fit_va_score")


# ======================================================================================
# encode: molecule embeddings of the C3h queries (test-schema frames, encode_frame, tta)
# ======================================================================================

def stage_encode(a: argparse.Namespace) -> int:
    import torch

    from casmi import encoder as E
    from casmi.io import mass_tables

    log = _log()
    cfg = Config()
    torch.set_num_threads(a.threads)
    model = E.EncoderModel.load(ENC_PATH, "cpu")
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {k: [] for k in ("molecule_id", "M", "z", "logits")}
    t0 = time.time()
    for slug in ("np_tims", "np_other"):
        q = pd.read_parquet(VALPACK / f"queries_{slug}.parquet")
        mt = mass_tables(q, cfg)[0]
        for i0 in range(0, len(mt), a.chunk):
            mc = mt.iloc[i0:i0 + a.chunk].reset_index(drop=True)
            qq = q[q["molecule_id"].isin(set(mc["molecule_id"]))].reset_index(drop=True)
            e = model.encode_frame(qq, cfg, mc)
            parts["molecule_id"].append(np.asarray(e["molecule_id"]).astype(str))
            parts["M"].append(mc.set_index("molecule_id").loc[e["molecule_id"], "M"].to_numpy(np.float64))
            parts["z"].append(e["z"])
            parts["logits"].append(e["logits"])
            log.info("encoded %s %d/%d molecules (%.0f s)", slug, i0 + len(mc), len(mt), time.time() - t0)
    d = {k: np.concatenate(v) for k, v in parts.items()}
    np.savez(OUT / "enc_c3h_tta.npz", **d)
    log.info("wrote %s: %d molecules in %.0f s", OUT / "enc_c3h_tta.npz", len(d["molecule_id"]), time.time() - t0)
    return 0


# ======================================================================================
# windows: compact-tier rows near the simulated query mass, with C3h / C3e / full counts
# ======================================================================================

WIN_PPM = 10.5      # rows kept around the simulated query mass (evaluation windows lie inside)


def _masks(m: pd.DataFrame) -> dict[str, dict[str, list[int]]]:
    """Seed ids masked per molecule: C3h (truth keys + Tanimoto >= 0.75 neighbours, the E1
    definition) and C3e (truth keys only)."""
    import make_va_insert as vi

    _, masked_h = vi.c3h_frame()
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "ik14"])
    ik2sid: dict[str, list[int]] = {}
    for s, k in zip(seeds["seed_id"].to_numpy(), seeds["ik14"].to_numpy()):
        ik2sid.setdefault(k, []).append(int(s))
    masked_e = {}
    for x in m.itertuples(index=False):
        ex = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
        masked_e[str(x.molecule_id)] = sorted({s for k in ex for s in ik2sid.get(k, ())})
    return {"c3h": masked_h, "c3e": masked_e}


def _truth(m: pd.DataFrame, masked: dict[str, list[int]]) -> pd.DataFrame:
    """``make_va_insert.truth_rows`` plus the preferred allowed seed and its lowest rule code
    (the tier's ``seed_id`` / ``rule`` convention)."""
    import make_va_insert as vi

    t = vi.truth_rows(m, masked)
    V = paths.PROCESSED / "validation"
    hits = pd.read_parquet(V / "va_holdout_hits.parquet")
    sd = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "pri"])
    pri = dict(zip(sd["seed_id"].astype(int), sd["pri"].astype(int)))
    by_mkey = {k: g for k, g in hits.groupby(hits["mkey"].astype(str))}
    by_ik = {k: g for k, g in hits.groupby(hits["ik14"].astype(str))}
    seed_, rule_ = [], []
    for x in m.itertuples(index=False):
        grp = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
        parts = ([by_mkey[str(x.mkey)]] if str(x.mkey) in by_mkey else []) + \
            [by_ik[k] for k in sorted(grp) if k in by_ik]
        cand = pd.concat(parts, ignore_index=True) if parts else hits.iloc[:0]
        own = cand[cand["ik14"].isin(grp) & ~cand["seed_id"].isin(set(masked[str(x.molecule_id)]))]
        rules: dict[int, set] = {}
        for s, rl in zip(own["seed_id"], own["rules"]):
            rules.setdefault(int(s), set()).update(int(r) for r in str(rl).split(";") if r != "")
        if rules:
            best = min(rules, key=lambda s: (pri.get(s, s), s))
            seed_.append(best)
            rule_.append(min(rules[best]))
        else:
            seed_.append(-1)
            rule_.append(-1)
    t["v_seed"] = seed_
    t["v_rule"] = rule_
    return t


def _delta_counts(W: pd.DataFrame, masked: dict[str, list[int]], prods: pd.DataFrame
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Seeds and seed-rule pairs that the masked seeds contribute to each window row
    (``make_va_insert.windows`` logic)."""
    by_seed = {s: g for s, g in prods.groupby("seed_id")}
    dn: dict[str, dict] = {}
    for mid, sids in masked.items():
        acc: dict[str, list[int]] = {}
        for s in sids:
            g = by_seed.get(s)
            if g is None:
                continue
            for k, nr in zip(g["ik14"], g["n_rules"]):
                a_ = acc.setdefault(k, [0, 0])
                a_[0] += 1
                a_[1] += int(nr)
        dn[mid] = acc
    ds = np.zeros(len(W), np.int64)
    dp = np.zeros(len(W), np.int64)
    for i, (mid, k) in enumerate(zip(W["molecule_id"].to_numpy(), W["ik14"].to_numpy())):
        a_ = dn.get(mid, {}).get(k)
        if a_:
            ds[i], dp[i] = a_
    return ds, dp


def stage_windows(a: argparse.Namespace) -> int:
    """One row per (molecule, compact-tier row within WIN_PPM of the simulated query mass)
    plus one virtual truth row per molecule (its C3h / C3e seed counts), with the E1 encoder
    scores (con, fpcos, bern; tta). Writes windows.parquet and molecules.parquet."""
    import torch

    import make_va_insert as vi
    from casmi import chem, va
    from casmi import encoder as E

    log = _log()
    cfg = Config()
    t0 = time.time()
    m, _ = vi.c3h_frame()
    masks = _masks(m)
    prods = vi.masked_products(m, masks["c3h"], a.n_jobs)
    truths = {w: _truth(m, masks[w]) for w in ("c3h", "c3e")}
    # E1's simulated query mass (same rng draw as make_va_insert.windows)
    tims = m[m["set"] == "NP-TIMS"]
    err = ((tims["query_mass"] - tims["mono_mass"]) / tims["mono_mass"] * 1e6).to_numpy()
    rng = np.random.default_rng(int(cfg.seed))
    e = np.where(m["set"] == "NP-TIMS", (m["query_mass"] - m["mono_mass"]) / m["mono_mass"] * 1e6,
                 rng.choice(err, len(m)))
    m = m.assign(e_sim=e, q_sim=m["mono_mass"] * (1 + e * 1e-6))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    seeds = tier.seeds()
    rate = tier.rule_np_rate()
    W = tier.windows((m["q_sim"] / (1 + WIN_PPM * 1e-6)).to_numpy(), (m["q_sim"] / (1 - WIN_PPM * 1e-6)).to_numpy())
    q = W["_q"].to_numpy()
    W["molecule_id"] = m["molecule_id"].to_numpy()[q]
    W["ppm"] = (m["q_sim"].to_numpy()[q] - W["mono_mass"]) / W["mono_mass"] * 1e6
    W["virtual"] = False
    for w in ("c3h", "c3e"):
        ds, dp = _delta_counts(W, masks[w], prods)
        W[f"n_seeds_{w}"] = W["n_seeds"].to_numpy() - ds
        W[f"n_pairs_{w}"] = W["n_pairs"].to_numpy() - dp
    keys = {r.molecule_id: set(r.keys.split(";")) for r in truths["c3h"].itertuples(index=False)}
    W["is_truth"] = [k in keys[mid] for mid, k in zip(W["molecule_id"], W["ik14"])]
    log.info("window rows %d (%.0f s)", len(W), time.time() - t0)
    # virtual truth rows: the truth structure with its masked-world counts
    tr = pd.concat([pd.read_parquet(paths.PROCESSED / "validation" / f"truth_{s}.parquet",
                                    columns=["molecule_id", "smiles"]) for s in ("np_tims", "np_other")])
    smi = dict(zip(tr["molecule_id"].astype(str), tr["smiles"].astype(str)))
    th, te = truths["c3h"].set_index("molecule_id"), truths["c3e"].set_index("molecule_id")
    V = pd.DataFrame({"molecule_id": m["molecule_id"].astype(str).to_numpy()})
    V["ik14"] = m["ik14"].astype(str).to_numpy()
    V["smiles"] = [smi[x] for x in V["molecule_id"]]
    V["mono_mass"] = m["mono_mass"].to_numpy()
    V["ppm"] = m["e_sim"].to_numpy()
    V["virtual"] = True
    V["is_truth"] = True
    V["n_seeds"] = 0
    V["n_pairs"] = 0
    for w, t in (("c3h", th), ("c3e", te)):
        V[f"n_seeds_{w}"] = t.loc[V["molecule_id"], "v_seeds"].to_numpy()
        V[f"n_pairs_{w}"] = t.loc[V["molecule_id"], "v_pairs"].to_numpy()
        V[f"seed_{w}"] = t.loc[V["molecule_id"], "v_seed"].to_numpy()
        V[f"rule_{w}"] = t.loc[V["molecule_id"], "v_rule"].to_numpy()
    W["seed_c3h"] = W["seed_c3e"] = W["seed_id"].astype(np.int64)
    W["rule_c3h"] = W["rule_c3e"] = W["rule"].astype(np.int64)
    cols = ["molecule_id", "ik14", "smiles", "mono_mass", "ppm", "virtual", "is_truth", "n_seeds", "n_pairs",
            "n_seeds_c3h", "n_pairs_c3h", "n_seeds_c3e", "n_pairs_c3e", "seed_c3h", "seed_c3e", "rule_c3h", "rule_c3e"]
    A = pd.concat([W[cols], V[cols]], ignore_index=True)
    pub = seeds["pubmed_count"].astype(np.float64)
    for w in ("c3h", "c3e"):
        sid, rl = A[f"seed_{w}"].to_numpy(np.int64), A[f"rule_{w}"].to_numpy(np.int64)
        A[f"tb_{w}"] = np.where(sid >= 0, np.log1p(np.maximum(pub[np.clip(sid, 0, len(pub) - 1)], 0.0)), 0.0)
        A[f"rate_{w}"] = np.where(rl >= 0, rate[np.clip(rl, 0, len(rate) - 1)], np.nan)
    A = A.sort_values(["molecule_id", "virtual", "ik14"], kind="mergesort").reset_index(drop=True)
    log.info("rows with the virtual truths: %d; distinct smiles %d", len(A), A["smiles"].nunique())
    # fingerprints (the encoder's convention: chem.morgan_fps, standardised fp_mol)
    usmi = np.sort(A["smiles"].astype(str).unique())
    fp, ok = chem.morgan_fps(list(usmi), cfg, n_jobs=a.n_jobs)
    log.info("fingerprints: %d (%d failed) in %.0f s", len(usmi), int((~ok).sum()), time.time() - t0)
    fi = np.searchsorted(usmi, A["smiles"].astype(str).to_numpy())
    # encoder scores per molecule
    torch.set_num_threads(a.threads)
    model = E.EncoderModel.load(ENC_PATH, "cpu")
    enc = np.load(OUT / "enc_c3h_tta.npz", allow_pickle=False)
    erow = {str(k): i for i, k in enumerate(enc["molecule_id"])}
    proba = 1.0 / (1.0 + np.exp(-enc["logits"].astype(np.float64)))
    sc = {k: np.full(len(A), np.nan) for k in ("con", "fpcos", "bern")}
    mids = A["molecule_id"].to_numpy()
    bounds = np.flatnonzero(np.r_[True, mids[1:] != mids[:-1], True])
    for b0, b1 in zip(bounds[:-1], bounds[1:]):
        i = erow.get(str(mids[b0]))
        if i is None:
            continue
        pk = fp[fi[b0:b1]]
        s = model.score(enc["z"][i], proba[i], pk, cfg)
        good = ok[fi[b0:b1]]
        for k in sc:
            v = np.asarray(s[k], np.float64)
            sc[k][b0:b1] = np.where(good, v, np.nan)
    for k, v in sc.items():
        A[f"enc_{k}"] = v.astype(np.float32)
    A["fp_ok"] = ok[fi]
    A = A.drop(columns=["smiles"])
    A.to_parquet(OUT / "windows.parquet", index=False)
    m.to_parquet(OUT / "molecules.parquet", index=False)
    log.info("wrote %s (%d rows) in %.0f s", OUT / "windows.parquet", len(A), time.time() - t0)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=["encode", "windows", "fit", "calib", "e4"])
    p.add_argument("--threads", type=int, default=3)
    p.add_argument("--chunk", type=int, default=250)
    p.add_argument("--n-jobs", type=int, default=3)
    a = p.parse_args(argv)
    from casmi.log import log_run
    log_run(_log(), a)
    return {"encode": stage_encode, "windows": stage_windows}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
