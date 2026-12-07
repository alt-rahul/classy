"""W12: optimism check of the DreaMS-GINE list-wide RRF on hukumjailer's regenerated 2-fold OOF pool (nested CV).

Input: the directory holding ``oof_pool.parquet`` and ``q_meta.json`` (dumped by our private CPU kernel w2-hjpool-cpu,
docs/W2_HJ_RRF.md 1.2). Data only: no third-party code runs here.

Base proxies, rebuilt exactly as W2's eval_pool.py does (OOF LightGBM lambdarank, 5 folds by query, seed 0):
    B1  every non-channel feature (priors, MS-AGG library neighbours, MAGMa / MS2Analyzer physics, mass, context)
    B3  B1 + stock GLACIER (gl_pre_sim)
List = base top 25 of the 40-pool. DreaMS channel = pool position (the pool order IS the DreaMS-GINE ranking score).
Fusion = the cell's (scripts/hj_cell.py): s = 1/(K + pos) + W/(K + r_dreams), K = 10, ties by base order.

Settings (the grid of the brief):
    W         0.25, 0.5, 0.75, 1
    lock      share of lists whose rank 1 is kept (the lists with the largest margin): 0, 25, 50, 75 %;
              the threshold is the (1 - share) quantile of the margins of the queries the setting is CHOSEN on, and
              is applied as an absolute threshold to the held-out queries (how a bank-derived HJ_MLOCK_THR transfers)
    strata    fusion on / off per group: 'neg' (negative-mode query), 'np' (positive, truth in LOTUS / NPAtlas),
              'undoc' (positive, truth not documented). The truth-based np / undoc split is NOT observable at test
              time; the deployable variant 'dep' splits the positive queries by whether the base top 1 is in
              LOTUS / NPAtlas instead.
Margins (lock):
    raw   base score gap rank 1 - rank 2 (W2's pool definition; no fork analogue)
    z     the same gap in within-list z units of the base score
    sc    mean over the base's own component scorers of z(rank 1) - z(rank 2) within the list: the analogue of
          hj_cell._hj_fork_margin (the fork's six e160 scorers); components = gl_pre_sim (B3 only),
          magma_sqrt_int_cov, ms2a_net_score, subformula_int_cov, msagg_c_anchor_max

Nested CV: R repeats of 5 query-grouped folds; on each 4/5 the setting with the best mean delta is chosen (ties:
the simplest), then scored on the held-out 1/5. Reported: nested delta (mean over repeats; 90 % CI = bootstrap over
queries of the per-query held-out delta averaged over repeats) against the in-sample best of the same family.

Usage::

    python scripts/eval_dreams_pool.py POOL_DIR [--repeats 20] [--boot 2000] [--out out.json]
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = 10.0
WS = (0.25, 0.5, 0.75, 1.0)
LOCKS = (0.0, 0.25, 0.5, 0.75)
GROUPS = ("neg", "np", "undoc")
SC_COLS = ("gl_pre_sim", "magma_sqrt_int_cov", "ms2a_net_score", "subformula_int_cov", "msagg_c_anchor_max")


# --- data -------------------------------------------------------------------------------------------------------

def load(pool_dir: Path) -> tuple[pd.DataFrame, dict]:
    df = pd.read_parquet(pool_dir / "oof_pool.parquet")
    meta = json.loads((pool_dir / "q_meta.json").read_text())
    df["pool_pos"] = df.groupby("query_id").cumcount()
    strata = {int(k): v for k, v in meta["strata"].items()}
    return df, strata


def oof_rank(df: pd.DataFrame, feats: list[str], seed: int = 0, n_splits: int = 5, n_jobs: int = 2) -> np.ndarray:
    """W2's eval_pool.oof_rank, verbatim settings."""
    import lightgbm as lgb
    q = df.query_id.to_numpy()
    uq = np.unique(q)
    rng = np.random.RandomState(seed)
    fold_of = dict(zip(uq, rng.permutation(len(uq)) % n_splits))
    f = np.array([fold_of[x] for x in q])
    pred = np.zeros(len(df))
    X = df[feats].astype(float).to_numpy()
    y = df.label.to_numpy()
    for k in range(n_splits):
        tr, te = f != k, f == k
        g_tr = df[tr].groupby("query_id", sort=False).size().to_numpy()
        m = lgb.LGBMRanker(objective="lambdarank", n_estimators=300, learning_rate=0.05, num_leaves=31,
                           min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                           lambdarank_truncation_level=25, random_state=seed, verbose=-1, n_jobs=n_jobs)
        m.fit(X[tr], y[tr], group=g_tr)
        pred[te] = m.predict(X[te])
    return pred


def base_features(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    excl = {c for c in df.columns if c.startswith(("dreams_", "gl_", "fwd_", "tanimoto_"))} | {
        "magma_glacier_rank_delta", "query_id", "mol_key", "cand_key", "fold_scaffold", "label", "pool_pos"}
    f1 = [c for c in df.columns if c not in excl]
    return f1, f1 + ["gl_pre_sim"]


# --- per-query tables -------------------------------------------------------------------------------------------

def fam_rank(vals: np.ndarray) -> np.ndarray | None:
    """Ranks 1..m by value desc (ties: base order), NaN at the median rank; None if < 2 finite or constant."""
    v = np.asarray(vals, dtype=float)
    ok = np.isfinite(v)
    m = int(ok.sum())
    if m < 2 or np.nanstd(v[ok]) < 1e-12:
        return None
    r = np.full(len(v), (m + 1) / 2.0)
    idx = sorted(np.where(ok)[0], key=lambda i: (-v[i], i))
    for k, i in enumerate(idx, 1):
        r[i] = k
    return r


def _z(v: np.ndarray) -> np.ndarray | None:
    v = np.asarray(v, dtype=float)
    ok = np.isfinite(v)
    if ok.sum() < 2:
        return None
    sd = v[ok].std()
    if sd < 1e-9:
        return None
    return (v - v[ok].mean()) / sd


def rr_of(order: list[int], lab: np.ndarray) -> float:
    for i, o in enumerate(order):
        if lab[o] == 1:
            return 1.0 / (i + 1)
    return 0.0


def query_table(df: pd.DataFrame, strata: dict, base: str, sc_cols: tuple[str, ...]) -> dict:
    """Per query (sorted ids): rr_base, rr_free[W], rr_lock[W], rank-1 win / loss flags, margins, groups."""
    qs, rr0, top_np = [], [], []
    rf = {w: [] for w in WS}
    rl = {w: [] for w in WS}
    r1 = {w: [] for w in WS}            # (changed, gained, lost) of the free order
    mg = {"raw": [], "z": [], "sc": []}
    for q, g in df.groupby("query_id", sort=True):
        g = g.sort_values([base, "pool_pos"], ascending=[False, True], kind="mergesort").head(25)
        lab = g.label.to_numpy()
        n = len(g)
        qs.append(int(q))
        base_order = list(range(n))
        rr0.append(rr_of(base_order, lab))
        top_np.append(bool(g.in_lotus.iloc[0] + g.in_npatlas.iloc[0] > 0))
        r = fam_rank(-g.pool_pos.to_numpy().astype(float))
        for w in WS:
            if r is None or n < 2:
                fr = base_order
            else:
                s = 1.0 / (K + np.arange(1, n + 1)) + w / (K + r)
                fr = sorted(range(n), key=lambda i: (-s[i], i))
            lk = [0] + [i for i in fr if i != 0]
            rf[w].append(rr_of(fr, lab))
            rl[w].append(rr_of(lk, lab))
            ch = fr[0] != 0
            r1[w].append((ch, ch and lab[fr[0]] == 1, ch and lab[0] == 1))
        bs = g[base].to_numpy()
        if n < 2:
            mg["raw"].append(np.inf)
            mg["z"].append(np.inf)
            mg["sc"].append(np.inf)
            continue
        mg["raw"].append(float(bs[0] - bs[1]))
        zb = _z(bs)
        mg["z"].append(float(zb[0] - zb[1]) if zb is not None else 0.0)
        gaps = []
        for c in sc_cols:
            zc = _z(g[c].to_numpy())
            if zc is not None and np.isfinite(zc[0]) and np.isfinite(zc[1]):
                gaps.append(zc[0] - zc[1])
        mg["sc"].append(float(np.mean(gaps)) if gaps else 0.0)
    is_neg = np.array([bool(strata[q]["is_neg"]) for q in qs])
    is_np = np.array([bool(strata[q]["is_np"]) for q in qs])
    grp = np.where(is_neg, 0, np.where(is_np, 1, 2))                # 0 neg, 1 np (pos), 2 undoc (pos)
    grp_dep = np.where(is_neg, 0, np.where(np.array(top_np), 1, 2))  # deployable: base top 1 in LOTUS / NPAtlas
    return {"q": np.array(qs), "rr0": np.array(rr0), "rf": {w: np.array(v) for w, v in rf.items()},
            "rl": {w: np.array(v) for w, v in rl.items()}, "r1": {w: np.array(v) for w, v in r1.items()},
            "mg": {k: np.array(v) for k, v in mg.items()}, "is_neg": is_neg, "is_np": is_np, "grp": grp,
            "grp_dep": grp_dep}


# --- settings ---------------------------------------------------------------------------------------------------

def settings(family: str) -> list[tuple]:
    """(W, lock share, switches (neg, np, undoc), group key, margin key). Ordered simplest first (the tie-break)."""
    out = []
    if family == "W":
        return [(w, 0.0, (1, 1, 1), "grp", "z") for w in WS]
    sw_all = [(1, 1, 1)]
    if family.startswith("WxLxS"):
        sw_all = sorted(itertools.product((0, 1), repeat=3), key=lambda s: (-sum(s), s[::-1]))
    gk = "grp_dep" if family.endswith("dep") else "grp"
    mk = family.split(":")[1] if ":" in family else "z"
    for sw in sw_all:
        for lk in LOCKS:
            for w in WS:
                out.append((w, lk, sw, gk, mk))
    return out


def thr_of(margins: np.ndarray, share: float) -> float:
    if share <= 0:
        return np.inf
    v = np.sort(margins[np.isfinite(margins)])
    if not len(v):
        return np.inf
    return float(v[int(np.floor((1.0 - share) * (len(v) - 1)))])


def apply(T: dict, st: tuple, idx: np.ndarray, thr: float) -> np.ndarray:
    """Per-query reciprocal rank of setting st on the queries idx, with an absolute lock threshold thr."""
    w, lk, sw, gk, mk = st
    on = np.array(sw)[T[gk][idx]].astype(bool)
    locked = T["mg"][mk][idx] >= thr
    fused = np.where(locked, T["rl"][w][idx], T["rf"][w][idx])
    return np.where(on, fused, T["rr0"][idx])


def full_delta(T: dict, st: tuple) -> tuple[np.ndarray, float]:
    idx = np.arange(len(T["q"]))
    t = thr_of(T["mg"][st[4]], st[1])
    return apply(T, st, idx, t) - T["rr0"], t


def boot(d: np.ndarray, n: int, seed: int = 7) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    m = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    return float(np.percentile(m, 5)), float(np.percentile(m, 95))


def nested(T: dict, family: str, repeats: int, n_boot: int) -> dict:
    S = settings(family)
    n = len(T["q"])
    per_q = np.zeros((repeats, n))
    chosen, lock_share = [], []
    for rep in range(repeats):
        rng = np.random.RandomState(1000 + rep)
        fold = rng.permutation(n) % 5
        for k in range(5):
            tr, te = np.where(fold != k)[0], np.where(fold == k)[0]
            best, best_v, best_t = None, -np.inf, None
            for st in S:
                t = thr_of(T["mg"][st[4]][tr], st[1])
                v = float((apply(T, st, tr, t) - T["rr0"][tr]).mean())
                if v > best_v + 1e-12:
                    best, best_v, best_t = st, v, t
            per_q[rep, te] = apply(T, best, te, best_t) - T["rr0"][te]
            chosen.append(best)
            if best[1] > 0:
                lock_share.append(float((T["mg"][best[4]][te] >= best_t).mean()) - best[1])
    dq = per_q.mean(axis=0)
    reps = per_q.mean(axis=1)
    ins = [(float(full_delta(T, st)[0].mean()), st) for st in S]
    ins_best, ins_st = max(ins, key=lambda x: x[0])
    cnt = {}
    for st in chosen:
        key = f"W{st[0]:g}/L{int(st[1] * 100)}/S{''.join(map(str, st[2]))}"
        cnt[key] = cnt.get(key, 0) + 1
    out = {"family": family, "n_settings": len(S), "nested": float(reps.mean()), "nested_sd_rep": float(reps.std()),
           "nested_ci90": boot(dq, n_boot), "insample_best": ins_best,
           "insample_setting": f"W{ins_st[0]:g}/L{int(ins_st[1] * 100)}/S{''.join(map(str, ins_st[2]))}",
           "optimism": ins_best - float(reps.mean()), "chosen_top": sorted(cnt.items(), key=lambda x: -x[1])[:5],
           "lock_share_err_mean": float(np.mean(lock_share)) if lock_share else None,
           "lock_share_err_sd": float(np.std(lock_share)) if lock_share else None}
    for nm, sel in (("np", T["is_np"]), ("undoc", ~T["is_np"]), ("neg", T["is_neg"]),
                    ("pos_np", T["is_np"] & ~T["is_neg"])):
        out[f"nested_{nm}"] = float(dq[sel].mean())
        out[f"nested_{nm}_ci90"] = boot(dq[sel], n_boot)
    return out


def describe(T: dict, st: tuple, n_boot: int) -> dict:
    d, t = full_delta(T, st)
    w, lk, sw, gk, mk = st
    on = np.array(sw)[T[gk]].astype(bool)
    locked = (T["mg"][mk] >= t) & on
    r1 = T["r1"][w]
    act = on & ~locked
    out = {"setting": f"W{w:g}/L{int(lk * 100)}/S{''.join(map(str, sw))}/{mk}", "delta": float(d.mean()),
           "ci90": boot(d, n_boot), "r1_changed": int(r1[act, 0].sum()), "r1_gained": int(r1[act, 1].sum()),
           "r1_lost": int(r1[act, 2].sum())}
    for nm, sel in (("np", T["is_np"]), ("undoc", ~T["is_np"]), ("neg", T["is_neg"]),
                    ("pos_np", T["is_np"] & ~T["is_neg"])):
        out[nm] = float(d[sel].mean())
        out[f"{nm}_ci90"] = boot(d[sel], n_boot)
    return out


def transfer(T: dict, n_boot: int) -> dict:
    """How a lock threshold set on one population transfers to another: thresholds from the undocumented (drug-like
    analogue of bank v1) queries at share s, applied to the documented-NP queries (the NP-heavy test analogue)."""
    out = {}
    src, dst = ~T["is_np"], T["is_np"]
    for mk in ("raw", "z", "sc"):
        for w in (0.5, 1.0):
            for s in (0.25, 0.5, 0.75):
                t_src = thr_of(T["mg"][mk][src], s)
                t_dst = thr_of(T["mg"][mk][dst], s)
                idx = np.where(dst)[0]
                st = (w, s, (1, 1, 1), "grp", mk)
                d_abs = apply(T, st, idx, t_src) - T["rr0"][idx]
                d_own = apply(T, st, idx, t_dst) - T["rr0"][idx]
                d_free = T["rf"][w][idx] - T["rr0"][idx]
                out[f"{mk}/W{w:g}/L{int(s * 100)}"] = {
                    "share_locked_np_with_undoc_thr": float((T["mg"][mk][idx] >= t_src).mean()),
                    "np_delta_undoc_thr": float(d_abs.mean()), "np_delta_own_quantile": float(d_own.mean()),
                    "np_delta_free": float(d_free.mean()),
                    "np_delta_undoc_thr_ci90": boot(d_abs, n_boot)}
    # does the margin say anything? MRR of the base on the locked vs unlocked half, rank-1 precision of the base
    for mk in ("raw", "z", "sc"):
        t = thr_of(T["mg"][mk], 0.5)
        hi = T["mg"][mk] >= t
        out[f"base_top1_rate_{mk}"] = {"high_margin": float((T["rr0"][hi] == 1).mean()),
                                       "low_margin": float((T["rr0"][~hi] == 1).mean())}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pool_dir", type=Path)
    ap.add_argument("--repeats", type=int, default=20)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    df, strata = load(a.pool_dir)
    f1, f3 = base_features(df)
    df["B1"] = oof_rank(df, f1)
    df["B3"] = oof_rank(df, f3)
    rep: dict = {"n_queries": int(df.query_id.nunique()), "rows": int(len(df))}
    families = ("W", "WxL", "WxL:sc", "WxL:raw", "WxLxS", "WxLxSdep")
    for base in ("B1", "B3"):
        sc = tuple(c for c in SC_COLS if base == "B3" or c != "gl_pre_sim")
        T = query_table(df, strata, base, sc)
        r = {"base_mrr": float(T["rr0"].mean()), "nested": {}, "grid": {}}
        print(f"\n=== {base}: MRR {T['rr0'].mean():.4f} (n {len(T['q'])})", flush=True)
        for fam in families:
            res = nested(T, fam, a.repeats, a.boot)
            r["nested"][fam] = res
            print(f"  {fam:9s} ({res['n_settings']:3d}): nested {res['nested']:+.4f} "
                  f"[{res['nested_ci90'][0]:+.4f}, {res['nested_ci90'][1]:+.4f}] in-sample best "
                  f"{res['insample_best']:+.4f} ({res['insample_setting']}) optimism {res['optimism']:+.4f}; "
                  f"np {res['nested_np']:+.4f} undoc {res['nested_undoc']:+.4f} neg {res['nested_neg']:+.4f}; "
                  f"chosen {res['chosen_top'][:3]}", flush=True)
        for mk in ("z", "sc", "raw"):
            for lk in LOCKS:
                for w in WS:
                    if mk != "z" and lk == 0:
                        continue
                    d = describe(T, (w, lk, (1, 1, 1), "grp", mk), a.boot)
                    r["grid"][d["setting"]] = d
        for key in ("W0.25/L0/S111/z", "W0.5/L0/S111/z", "W0.75/L0/S111/z", "W1/L0/S111/z", "W0.5/L25/S111/z",
                    "W0.5/L50/S111/z", "W1/L50/S111/z", "W0.5/L50/S111/sc", "W1/L50/S111/sc", "W0.5/L25/S111/sc"):
            d = r["grid"][key]
            print(f"  {key:18s} d {d['delta']:+.4f} [{d['ci90'][0]:+.4f}, {d['ci90'][1]:+.4f}] r1 "
                  f"{d['r1_changed']} (+{d['r1_gained']}/-{d['r1_lost']}) np {d['np']:+.4f} "
                  f"[{d['np_ci90'][0]:+.4f}, {d['np_ci90'][1]:+.4f}] undoc {d['undoc']:+.4f} neg {d['neg']:+.4f} "
                  f"pos_np {d['pos_np']:+.4f}", flush=True)
        r["transfer"] = transfer(T, a.boot)
        for k, v in r["transfer"].items():
            print(f"  transfer {k}: {json.dumps(v)}", flush=True)
        rep[base] = r
    out = a.out or (a.pool_dir / "w12_nested.json")
    out.write_text(json.dumps(rep, indent=1, default=float))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
