"""G5: own NP-competent candidate scorer, feasibility read and judge on bank-np (docs/G5_OWN_SCORER.md).

Local CPU only. Every model scored here is ours (src/casmi: encoder, fwdmodel, fragments); nothing third-party runs.
No pc_src_mask / src_mask, no NIST data.

Subcommands::

    python scripts/g5_own_scorer.py score-encoder      # R4 / E2 encoders -> data/processed/g5/enc_<model>.parquet
    python scripts/g5_own_scorer.py score-fwd          # X3 forward model  -> data/processed/g5/fwd.parquet
    python scripts/g5_own_scorer.py score-frag         # MetFrag-lite      -> data/processed/g5/frag.parquet
    python scripts/g5_own_scorer.py inlist [--out logs/g5/inlist.json]   # gate A table (section 1.3)
    python scripts/g5_own_scorer.py judge --scorer NAME [--out ...]       # gate B arms (section 1.4)

Score files: one row per (molecule_id, smiles) of the bank-np fork lists (top 25 of the base file), one float column
per score variant. Lists = `eval_bank_all.load_bank(casmi26-0527-bank-np_v1, 'np', run222, keep_ext_ref=True)`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BANKNP = ROOT / "dist" / "kaggle" / "output" / "casmi26-0527-bank-np_v1"
RUN = ROOT / "data" / "processed" / "bank_np" / "run222"
HONEST = ROOT / "data" / "processed" / "bank_np" / "honest95" / "bank_truth.parquet"
HOLDOUT = ROOT / "splits" / "holdout_v1.csv"
EXCL = ROOT / "data" / "processed" / "bank_np" / "bank_exclude_ik14.txt"
OUT = ROOT / "data" / "processed" / "g5"
DREAMS = ROOT / "dist" / "kaggle" / "output" / "w2-hjbank-np-cpu_latest" / "hj_bank_scores.parquet"
GLFT = ROOT / "data" / "processed" / "glft" / "banknp" / "bank_gl_scores.parquet"
LIB_TAU = 0.825
ENCODERS = {
    "e1fc": ROOT / "models" / "encoder" / "v1" / "encoder_e1_focal_con.pt",
    "e2id": ROOT / "data" / "processed" / "encoder" / "kaggle_runs" / "casmi-encoder-e2" / "encoder" / "fc_instdrop"
    / "encoder_fc_instdrop.pt",
    "e2np": ROOT / "data" / "processed" / "encoder" / "kaggle_runs" / "casmi-encoder-e2" / "encoder"
    / "fc_instdrop_np" / "encoder_fc_instdrop_np.pt",
}
FWD = ROOT / "models" / "fwd" / "v1" / "fwd_model.npz"

_BANK = None


def bank():
    global _BANK
    if _BANK is None:
        import eval_bank_all as eb
        _BANK = eb.load_bank(BANKNP, bank="np", truth=RUN / "bank_truth.parquet", test=RUN / "bank_test.parquet",
                             keep_ext_ref=True)
    return _BANK


def honesty_check() -> dict:
    """Our models' bundle excluded every holdout_v1 ik14; the bank-np keys must all be in it."""
    h = pd.read_csv(HOLDOUT)
    hk = set(h["ik14"]) | set(h["mkey"])
    ex = [x.strip() for x in EXCL.read_text().splitlines() if x.strip()]
    tr = pd.read_parquet(RUN / "bank_truth.parquet")
    return {"exclude_keys": len(ex), "exclude_in_holdout": sum(k in hk for k in ex),
            "run_truths": len(tr), "run_truths_in_holdout": int(tr.ik14.isin(hk).sum())}


def cand_frame() -> pd.DataFrame:
    B = bank()
    rows = [(m, s) for m in B.mids for s in B.lists[m][:25]]
    return pd.DataFrame(rows, columns=["molecule_id", "smiles"]).drop_duplicates().reset_index(drop=True)


# --- scoring -----------------------------------------------------------------------------------------------------

def score_encoder(models=None) -> None:
    from casmi.chem import morgan_fps
    from casmi.config import Config
    from casmi.encoder import EncoderModel

    cfg = Config()
    test = pd.read_parquet(RUN / "bank_test.parquet")
    cf = cand_frame()
    smis = sorted(set(cf.smiles))
    fps, ok = morgan_fps(smis, cfg, n_jobs=3)
    fpd = dict(zip(smis, fps))
    OUT.mkdir(parents=True, exist_ok=True)
    for nm in (models or list(ENCODERS)):
        t = time.time()
        M = EncoderModel.load(ENCODERS[nm])
        enc = M.encode_frame(test, cfg)
        row = {m: i for i, m in enumerate(enc["molecule_id"])}
        # controls (information): 'prior' = leave-one-out mean of the other molecules' fingerprint probabilities and
        # embeddings (no spectrum of this molecule); 'swap' = the molecule of the nearest neutral mass (another
        # spectrum of a similar-size NP). If a control matches the real score, the signal is a structure prior.
        P, Z = np.asarray(enc["proba"], np.float64), np.asarray(enc["z"], np.float64)
        n = len(P)
        from casmi.io import mass_tables
        mol = mass_tables(test, cfg)[0].set_index("molecule_id")["M"]
        mass = np.array([float(mol[m]) for m in enc["molecule_id"]])
        parts = []
        for m, x in cf.groupby("molecule_id", sort=True):
            i = row[m]
            pk = np.stack([fpd[s] for s in x.smiles])
            sc = M.score(enc["z"][i], enc["proba"][i], pk, cfg)
            d = x.copy()
            for k, v in sc.items():
                d[k] = np.asarray(v, np.float64)
            p_loo = (P.sum(0) - P[i]) / (n - 1)
            z_loo = (Z.sum(0) - Z[i]) / (n - 1)
            z_loo /= max(np.linalg.norm(z_loo), 1e-12)
            for k, v in M.score(z_loo.astype(np.float32), p_loo, pk, cfg).items():
                d[f"{k}_prior"] = np.asarray(v, np.float64)
            dm = np.abs(mass - mass[i])
            dm[i] = np.inf
            j = int(np.argmin(dm))
            for k, v in M.score(enc["z"][j], enc["proba"][j], pk, cfg).items():
                d[f"{k}_swap"] = np.asarray(v, np.float64)
            parts.append(d)
        df = pd.concat(parts, ignore_index=True)
        df.to_parquet(OUT / f"enc_{nm}.parquet", index=False)
        print(f"[g5] encoder {nm}: {len(df)} rows, {time.time() - t:.0f} s", flush=True)


def score_fwd() -> None:
    from casmi import fwdmodel as fm
    from casmi.config import Config

    cfg = Config()
    test = pd.read_parquet(RUN / "bank_test.parquet")
    cf = cand_frame()
    model = fm.FwdModel.load(FWD, device="cpu")
    df = cf.copy()
    for inst in ("measured", "qtof", "orbitrap"):
        cfg.fwd_inst = inst
        sc = fm.score_lists(cf, test, model, cfg, time_budget_s=0, sigmas=(0.005, 0.01), n_jobs=1)
        df[f"fwd_{inst}_5mda"] = sc[:, 0]
        df[f"fwd_{inst}_10mda"] = sc[:, 1]
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "fwd.parquet", index=False)
    print(f"[g5] fwd: {len(df)} rows", flush=True)


def score_frag() -> None:
    from casmi import fragments as fr
    from casmi.config import Config

    cfg = Config()
    test = pd.read_parquet(RUN / "bank_test.parquet")
    cf = cand_frame()
    feats, _ = fr.score_pool(cf, test, cfg, rows=np.ones(len(cf), bool), n_jobs=2)
    df = pd.concat([cf, feats[["frag_score", "frag_expl_lin", "frag_expl_sqrt", "frag_n_expl"]]], axis=1)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "frag.parquet", index=False)
    print(f"[g5] frag: {len(df)} rows", flush=True)


# --- gate A: in-list read ----------------------------------------------------------------------------------------

def score_dicts(path: Path, col: str, by: str = "smiles") -> dict:
    df = pd.read_parquet(path)
    return {str(m): dict(zip(x[by], x[col].astype(float))) for m, x in df.groupby("molecule_id")}


def zsum(*ds: dict) -> dict:
    out = {}
    for m in ds[0]:
        if not all(m in d for d in ds):
            continue
        ks = list(ds[0][m])
        tot = np.zeros(len(ks))
        for d in ds:
            v = np.array([d[m].get(k, np.nan) for k in ks], float)
            mu, sd = np.nanmean(v), np.nanstd(v)
            tot += np.nan_to_num((v - mu) / (sd if sd > 1e-12 else 1.0))
        out[m] = dict(zip(ks, tot))
    return out


def truth_rank(m: str, sc: dict, by: str = "smiles") -> tuple[int, int, int]:
    """(fork rank, scorer rank, n scored) of the truth in the base top 25; 0 = not listed. Ties: list order."""
    B = bank()
    L = B.lists[m][:25]
    ks = [B.key.get(s) for s in L]
    vals = []
    for s, k in zip(L, ks):
        v = sc.get(s if by == "smiles" else k)
        vals.append(-math.inf if v is None or not math.isfinite(float(v)) else float(v))
    t = B.tkey[m]
    if t not in ks:
        return 0, 0, sum(math.isfinite(v) for v in vals)
    seen = []
    for i in sorted(range(len(ks)), key=lambda i: (-vals[i], i)):
        if ks[i] not in seen:
            seen.append(ks[i])
    return ks.index(t) + 1, seen.index(t) + 1, sum(math.isfinite(v) for v in vals)


def inlist(sc: dict, by: str = "smiles", subset=None, min_cov: int = 2) -> dict:
    B = bank()
    rows = []
    for m in B.mids:
        if B.lm.get(m, 0.0) >= LIB_TAU or (subset is not None and m not in subset) or not sc.get(m):
            continue
        fr, r, cov = truth_rank(m, sc[m], by)
        if cov < min_cov or fr == 0:
            continue
        rows.append((m, fr, r))
    if not rows:
        return {"n": 0}
    q = pd.DataFrame(rows, columns=["m", "fr", "r"])
    w, ri = q[q.fr > 1], q[q.fr == 1]
    return {"n": len(q), "top1": round(float((q.r == 1).mean()), 3), "mrr": round(float((1 / q.r).mean()), 3),
            "top3": round(float((q.r <= 3).mean()), 3), "fork_top1": round(float((q.fr == 1).mean()), 3),
            "fork_wrong_n": len(w), "fork_wrong_truth_first": round(float((w.r == 1).mean()), 3) if len(w) else None,
            "fork_wrong_truth_above_leader": None,
            "fork_right_truth_ge3": round(float((ri.r >= 3).mean()), 3) if len(ri) else None}


def sources() -> dict:
    """name -> (score dict, key kind). Only files that exist."""
    out = {}
    if DREAMS.is_file():
        out["ref:dreams"] = (score_dicts(DREAMS, "dreams", "mkey"), "mkey")
    B = bank()
    for nm, v in B.scores.items():
        out[f"ref:{nm}"] = (v, "smiles")
    for p in sorted(OUT.glob("enc_*.parquet")):
        nm = p.stem[4:]
        cols = [c for c in pd.read_parquet(p).columns if c not in ("molecule_id", "smiles")]
        for c in cols:
            out[f"own:enc_{nm}_{c}"] = (score_dicts(p, c), "smiles")
        if "con" in cols and "fpcos" in cols:
            out[f"own:enc_{nm}_zsum"] = (zsum(out[f"own:enc_{nm}_con"][0], out[f"own:enc_{nm}_fpcos"][0]), "smiles")
    for fn in ("fwd.parquet", "frag.parquet"):
        p = OUT / fn
        if p.is_file():
            for c in pd.read_parquet(p).columns:
                if c not in ("molecule_id", "smiles"):
                    out[f"own:{c}"] = (score_dicts(p, c), "smiles")
    return out


def cmd_inlist(out_path: Path | None) -> dict:
    hon = set(pd.read_parquet(HONEST).molecule_id)
    res = {"honesty": honesty_check(), "rows": {}}
    for nm, (sc, by) in sources().items():
        res["rows"][nm] = {"all": inlist(sc, by), "honest95": inlist(sc, by, hon)}
    rng = np.random.default_rng(0)
    B = bank()
    rnd = {m: {s: float(rng.random()) for s in B.lists[m][:25]} for m in B.mids}
    res["rows"]["ref:random"] = {"all": inlist(rnd), "honest95": inlist(rnd, subset=hon)}
    tab = pd.DataFrame({k: v["all"] for k, v in res["rows"].items()}).T
    print(tab.to_string())
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, indent=1, default=str))
    return res


# --- gate B: the judge (pre-registered arms, docs/G5_OWN_SCORER.md 1.4) ---------------------------------------------

RIDER_LAM = 0.15
TAIL_W = 0.5
OPEN_W, OPEN_Q = 0.5, 0.5


def e160_replay_plus(state: dict, ice: dict, inputs: dict, form: dict, own: dict, lam: float) -> dict:
    """make_iceft.e160_replay with our scorer as a seventh z-scored term (weight ``lam``) in every branch."""
    import make_iceft as mi
    fm = mi._formula_fn(form)
    sc = state["scorers"]
    out = {}
    for mid, top in inputs.items():
        if top is None:
            continue
        top = list(top)[:25]
        if not state["ice_cands_by_mid"].get(mid) or len(top) < 3:
            out[mid] = top
            continue
        i_d, g_d = ice.get(mid) or {}, sc["gl"].get(mid) or {}
        rest4 = [sc[k].get(mid) or {} for k in ("v10", "v9", "cp", "v11")]
        has_i = any(mi._num(v) is not None for v in i_d.values())
        has_g = any(mi._num(v) is not None for v in g_d.values())
        if has_i and has_g:
            dicts, lams = [i_d, g_d] + rest4, [0.25, 0.25, 0.22, 0.10, 0.10, 0.08]
        elif has_i or has_g:
            dicts, lams = [i_d if has_i else g_d] + rest4, [0.34, 0.26, 0.14, 0.14, 0.12]
        else:
            dicts, lams = rest4, [0.48, 0.22, 0.16, 0.14]
        dicts, lams = dicts + [own.get(mid) or {}], lams + [lam]
        rest = top[1:]
        o = mi._rerank_groups(rest, [fm(x) for x in rest], dicts, lams)
        out[mid] = [top[0]] + [rest[i] for i in o]
    return out


def load_own(scorer: str) -> dict:
    """'own:enc_<model>_<column>' -> {mid: {smiles: score}} (only that file is read); else from sources()."""
    if scorer.startswith("own:enc_"):
        model, col = scorer[len("own:enc_"):].split("_", 1)
        return score_dicts(OUT / f"enc_{model}.parquet", col)
    sc, by = sources()[scorer]
    assert by == "smiles", scorer
    return sc


_CHAIN: dict = {}


def power(base: str = "own:enc_e1fc_bern", alphas=(0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0), n_boot: int = 2000) -> list:
    """Information only (never a verdict): how strong must a scorer be to pass gate B on bank-np? The judged
    scorer's within-list z plus alpha x [candidate is the truth] (an oracle injection) is read through the same three
    arms; plus the fork's own scorers as if they were outside votes."""
    B = bank()
    base_sc = load_own(base)
    rows = []

    def z_of(d):
        ks = list(d)
        v = np.array([d[k] for k in ks], float)
        sd = np.nanstd(v)
        return dict(zip(ks, np.nan_to_num((v - np.nanmean(v)) / (sd if sd > 1e-12 else 1.0))))

    cands = {f"alpha {a}": {m: {s: z + a * float(B.key.get(s) == B.tkey[m]) for s, z in z_of(d).items()}
                            for m, d in base_sc.items()} for a in alphas}
    for nm in ("v9", "v10", "gl", "ice"):
        cands[f"fork scorer {nm}"] = {m: {s: v for s, v in d.items() if v is not None and math.isfinite(float(v))}
                                      for m, d in B.scores[nm].items()}
    for nm, sc in cands.items():
        a = inlist(sc)
        j = judge(nm, n_boot, own=sc, strata=False)
        row = {"scorer": nm, "top1": a.get("top1"), "mrr": a.get("mrr")}
        for arm in ("rider-e160", "tail-rrf", "open-mlock"):
            r = j[arm]["all"]
            row[arm] = f"{r['delta']:+.4f} [{r['ci90'][0]:+.4f}, {r['ci90'][1]:+.4f}] +{r['gained']}/-{r['lost']} {j[arm]['verdict']}"
        rows.append(row)
        print(row, flush=True)
    return rows


def judge(scorer: str, n_boot: int = 5000, own: dict | None = None, strata: bool = True,
          arms_only=("rider-e160", "tail-rrf", "open-mlock"), keep_lists: bool = False) -> dict:
    import dataclasses

    import eval_bank_all as eb
    import eval_stack_hj as es
    import w20_dropin_parity as w20

    own = load_own(scorer) if own is None else own
    C = _CHAIN.get("c") or _CHAIN.setdefault("c", w20.Chain())
    B = C.B
    ref = C.run(C.gl_k)
    B2 = dataclasses.replace(B, scores=dict(B.scores, gl=C.gl_k))

    def tail(fork: dict) -> dict:
        nlc = eb.step_nlc(B, fork, {})
        final, fired, _ = es.swap_lists(B2, nlc, es.SWAPS["swap_a15"])
        return final

    arms = {}
    # 1. rider-e160
    if "rider-e160" in arms_only:
        st = dict(C.st)
        rep = e160_replay_plus(st, C.st["scorers"]["ice"], C.inp, C.form, own, RIDER_LAM)
        e160 = {m: rep[m] + C.post[m][25:] for m in C.post}
        fork1 = {m: (C.pre[m] if m in C.weak else e160[m]) for m in C.post}
        arms["rider-e160"] = tail(fork1)
    # 2. tail-rrf and 3. open-mlock, post-STRAT on the fork lists
    S = {"own": {m: dict(v) for m, v in own.items()}}
    fams = (("own", ("own",)),)
    tl, _ = es.dreams_lists(B, S, ref["fork"], w=TAIL_W, q=0.0, fams=fams)
    arms["tail-rrf"] = tail(tl)
    op, info = es.dreams_lists(B, S, ref["fork"], w=OPEN_W, q=OPEN_Q, fams=fams)
    arms["open-mlock"] = tail(op)
    hon = set(pd.read_parquet(HONEST).molecule_id)
    weak = C.weak
    pos_only = {m for m in B.mids if B.all_pos.get(m)}
    res = {"scorer": scorer, "ref": "final lists of the replayed chain (e160 -> STRAT -> NLC -> swap a15)"}
    for nm, L in arms.items():
        res[nm] = {"all": w20.compare(B, L, ref["final"], B.mids, n_boot)}
        if strata:
            res[nm].update({"honest95": w20.compare(B, L, ref["final"], hon, n_boot),
                            "weak": w20.compare(B, L, ref["final"], weak, n_boot),
                            "nonweak": w20.compare(B, L, ref["final"], set(B.mids) - weak, n_boot),
                            "pos_only": w20.compare(B, L, ref["final"], pos_only, n_boot)})
        r = res[nm]["all"]
        lo, hi = r["ci90"]
        res[nm]["verdict"] = ("PASS" if r["delta"] > 0 and lo > 0 and r["lost"] <= r["gained"]
                              else "HARM" if hi < 0 or (r["lost"] >= 3 and r["lost"] > 2 * r["gained"]) else "NEUTRAL")
    # sanity: tail-rrf keeps rank 1 of the fork lists on every list it touches
    res["tail_rank1_kept"] = all(tl[m][0] == ref["fork"][m][0] for m in B.mids)
    if keep_lists:
        res["lists"] = arms
    return res


# --- round 2 (docs/G5_OWN_SCORER.md 1.5): encoder + stock forward pair, against the forward pair alone --------------

def zsum_lists(parts: list[dict], weights=None) -> dict:
    """Per list (base top 25): sum of within-list z of each scorer (fewer than 2 scored candidates: left out; unscored
    candidates z 0)."""
    B = bank()
    weights = weights or [1.0] * len(parts)
    out = {}
    for m in B.mids:
        L = B.lists[m][:25]
        tot = np.zeros(len(L))
        for d, w in zip(parts, weights):
            dm = d.get(m) or {}
            v = np.array([dm.get(s, np.nan) for s in L], float)
            v[~np.isfinite(v)] = np.nan
            if np.isfinite(v).sum() < 2:
                continue
            sd = np.nanstd(v)
            tot += w * np.nan_to_num((v - np.nanmean(v)) / (sd if sd > 1e-12 else 1.0))
        out[m] = dict(zip(L, tot))
    return out


def round2(n_boot: int = 5000) -> dict:
    import w20_dropin_parity as w20
    B = bank()
    clean = {k: {m: {s: float(v) for s, v in (d or {}).items() if v is not None and math.isfinite(float(v))}
                 for m, d in B.scores[k].items()} for k in ("gl", "ice")}
    enc = load_own("own:enc_e1fc_bern")
    combo = zsum_lists([enc, clean["gl"], clean["ice"]])
    ctrl = zsum_lists([clean["gl"], clean["ice"]])
    res = {"inlist": {"combo": inlist(combo), "control": inlist(ctrl), "enc": inlist(enc)}}
    jc = judge("combo", n_boot, own=combo, arms_only=("tail-rrf", "open-mlock"), keep_lists=True)
    jr = judge("control", n_boot, own=ctrl, arms_only=("tail-rrf", "open-mlock"), keep_lists=True)
    for arm in ("tail-rrf", "open-mlock"):
        vs_ctrl = w20.compare(B, jc["lists"][arm], jr["lists"][arm], B.mids, n_boot)
        lo = vs_ctrl["ci90"][0]
        ok2 = vs_ctrl["delta"] > 0 and lo > 0 and vs_ctrl["lost"] <= vs_ctrl["gained"]
        res[arm] = {"combo_vs_fork": jc[arm], "control_vs_fork": jr[arm], "combo_vs_control": vs_ctrl,
                    "verdict": "PASS" if (jc[arm]["verdict"] == "PASS" and ok2) else "FAIL"}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["score-encoder", "score-fwd", "score-frag", "inlist", "judge", "power", "round2"])
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--scorer")
    a = ap.parse_args(argv)
    if a.cmd == "score-encoder":
        score_encoder(a.models)
    elif a.cmd == "score-fwd":
        score_fwd()
    elif a.cmd == "score-frag":
        score_frag()
    elif a.cmd == "inlist":
        cmd_inlist(a.out)
    elif a.cmd == "round2":
        res = round2()
        print(json.dumps(res["inlist"]))
        for arm in ("tail-rrf", "open-mlock"):
            r = res[arm]
            print(arm, r["verdict"], "| combo-fork", {x: r["combo_vs_fork"]["all"][x] for x in ("delta", "ci90", "gained", "lost")},
                  r["combo_vs_fork"]["verdict"], "| control-fork", {x: r["control_vs_fork"]["all"][x] for x in ("delta", "ci90", "gained", "lost")},
                  "| combo-control", {x: r["combo_vs_control"][x] for x in ("delta", "ci90", "gained", "lost", "truth_moved")})
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(res, indent=1, default=str))
    elif a.cmd == "power":
        rows = power()
        print(pd.DataFrame(rows).to_string())
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(rows, indent=1))
    elif a.cmd == "judge":
        res = judge(a.scorer)
        for nm in ("rider-e160", "tail-rrf", "open-mlock"):
            r = res[nm]
            print(nm, r["verdict"], {k: {x: r[k][x] for x in ("n", "delta", "ci90", "gained", "lost",
                                                             "lists_changed", "truth_moved")} for k in
                                     ("all", "honest95", "weak", "nonweak", "pos_only")})
        print("tail rank 1 kept:", res["tail_rank1_kept"])
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
