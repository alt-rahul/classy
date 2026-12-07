"""W13 DREAMS-RESCUE measurement: can DreaMS-GINE rescue truths that the 0.527 fork loses?

Inputs (all local, data only; no third-party code runs here):
- a fetched bank run of the fork (scripts/make_rrf_bank.py fetch -> dist/kaggle/output/casmi26-0527-bank-v1_<tag>),
  read with scripts/eval_bank_all.load_bank (lists of every stage, metric keys, groups); optional pre-cut pool files
  of the same run (scripts/make_dreams_rescue.py fetch-extra -> <bank dir>/w13extra: e004_candidate_inputs.json,
  pc_lists.json, eng_lists.json, vt_lists.json, outsider_*.parquet);
- the window scores of scripts/make_dreams_rescue.py (w13_window_scores.parquet: every structure-database candidate
  within the fork's ppm window, DreaMS-GINE fold 0 / fold 1 / mean scores);
- the bank truth (data/processed/bank or bank_np).

Per molecule: truth in the final top 25 (bank_lists_final.csv = fork + NLC + swap; also the fork's own
submission_pre_rrf.csv), in the pre-cut pool (every list of every stage, the scorers' top 25 + FC + AN2, the frozen
evidence, the extra pool files), in the DB window (pool / PubChem rows |ppm_c| <= 10, LOTUS / NPAtlas rows
|ppm_c| <= 15; ppm_c = ppm against the corrected target); the DreaMS rank of the truth among the window's distinct
metric keys. Kill statistic (docs/W9_ISDB.md): truth not in the final top 25 AND DreaMS top 10 (also top 3, top 1),
as a share of all molecules; bar 3 %.

Tail fill: the last j (1, 2, 3, 5) slots of the final list replaced by the DreaMS top-j window candidates that are not
listed (rescues into ranks 21-25; pushes out truths ranked there). Gated insert: the DreaMS top 1 of the window, when not in the final list, inserted at rank k (2, 3, 5) when its margin
is high: margin A = z(top 1) - z(top 2), margin B = z(top 1) - max z of the listed candidates (z over the window).
Counts fires, truth hits, truths pushed down / out, and the MRR@25 delta (paired bootstrap 90 %).

Strata: np_like / drug-like (bank truth np_like), negative mode (any negative spectrum; negative only), the fork's
groups (lib / weak / nonweak).

    python scripts/eval_dreams_rescue.py bank --bank-dir DIR --window W.parquet [--md out.md] [--json out.json]
    python scripts/eval_dreams_rescue.py window --window W.parquet --truth data/processed/bank_np/bank_truth.parquet
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

PPM = 10.0
PPM_NP = 15.0
TOPN_KEYED = 60          # window rows per molecule (by DreaMS score) that get a metric key
KS = (2, 3, 5)
MARGINS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)


def _mkeys(smiles: list[str], n_jobs: int = 3) -> dict[str, str | None]:
    from casmi.metric import mkeys
    smi = sorted({s for s in smiles if isinstance(s, str) and s})
    return dict(zip(smi, mkeys(smi, n_jobs=n_jobs))) if smi else {}


# ---------------------------------------------------------------- window
def load_window(path: Path, fork_exact: bool = False) -> pd.DataFrame:
    """Window rows inside the fork's DB window, ranked per molecule by DreaMS (mean of the two folds)."""
    w = pd.read_parquet(path)
    w["molecule_id"] = w.molecule_id.astype(str)
    src = w.src.astype(int)
    if fork_exact:
        keep = ((src & 29) > 0) & (w.ppm_u.abs() <= PPM) | (((src & 29) == 0) & (w.ppm_u.abs() <= PPM_NP))
    else:
        keep = ((src & 29) > 0) & (w.ppm_c.abs() <= PPM) | (((src & 29) == 0) & (w.ppm_c.abs() <= PPM_NP))
    w = w[keep].copy()
    for c in ("score_f0", "score_f1", "score_mean"):
        w[c] = w[c].astype(np.float64)
    w["s"] = w.score_mean.fillna(-np.inf)
    w = w.sort_values(["molecule_id", "s", "mkey"], ascending=[True, False, True], kind="mergesort")
    w["wrank"] = w.groupby("molecule_id").cumcount() + 1
    g = w.groupby("molecule_id").score_mean
    mu, sd = g.transform("mean"), g.transform("std").replace(0, np.nan)
    w["z"] = (w.score_mean - mu) / sd
    for f in ("score_f0", "score_f1"):
        w[f"r_{f[-2:]}"] = w.groupby("molecule_id")[f].rank(ascending=False, method="first")
    return w


def key_top(w: pd.DataFrame, n: int = TOPN_KEYED) -> dict[str, str | None]:
    top = w[w.wrank <= n]
    return _mkeys(list(top.smiles.astype(str)))


def truth_window_stats(w: pd.DataFrame, tdf: pd.DataFrame, kmap: dict) -> pd.DataFrame:
    """Per molecule: n window, truth in window, DreaMS rank of the truth over distinct metric keys (exact within the
    keyed top, else row rank of the database-key match), fold ranks, top-1 margin."""
    rows = []
    tk = {str(m): {k for k in (a, b) if isinstance(k, str)} for m, a, b in
          zip(tdf.molecule_id, tdf.ik14, tdf.get("ik14_plain", tdf.ik14))}
    tmk = {str(m): a for m, a in zip(tdf.molecule_id, tdf.ik14)}
    for m, g in w.groupby("molecule_id", sort=True):
        if m not in tk:
            continue
        keys = tk[m]
        n = len(g)
        rank, rank_f0, rank_f1, seen = None, None, None, []
        top = g[g.wrank <= TOPN_KEYED]
        for smi, dbk, rf0, rf1 in zip(top.smiles, top.mkey, top.r_f0, top.r_f1):
            mk = kmap.get(smi) or dbk
            if mk not in seen:
                seen.append(mk)
            if mk == tmk[m] or dbk in keys:
                rank = seen.index(mk) + 1
                rank_f0, rank_f1 = rf0, rf1
                break
        hit = g[g.mkey.isin(keys)]
        if rank is None and len(hit):
            rank = int(hit.wrank.min())
            rank_f0, rank_f1 = float(hit.r_f0.min()), float(hit.r_f1.min())
        in_win = rank is not None
        sc = g.score_mean.to_numpy()
        sc = sc[np.isfinite(sc)]
        sd = float(np.std(sc)) if len(sc) > 1 else float("nan")
        mA = float((sc[0] - sc[1]) / sd) if len(sc) > 1 and sd > 0 else float("nan")
        rows.append(dict(molecule_id=m, n_window=n, n_scored=int(np.isfinite(g.score_mean).sum()), truth_in_window=in_win,
                         dreams_rank=rank, dreams_rank_f0=rank_f0, dreams_rank_f1=rank_f1, top1_margin_z=mA,
                         top1_is_truth=bool(in_win and rank == 1)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- fork side
def fork_pool_keys(B, extra: Path | None) -> tuple[dict[str, set], dict]:
    """metric keys per molecule of every candidate the fork considered (pre-cut pool)."""
    pool = {m: set(v) for m, v in B.pool.items()}
    smi_by = {}

    def add_s(m, s):
        if isinstance(s, str) and s:
            smi_by.setdefault(str(m), set()).add(s)

    def add_k(m, k):
        if isinstance(k, str) and len(k) == 14:
            pool.setdefault(str(m), set()).add(k)
    src_n = {}
    for nm, lay in B.layers.items():
        for m, L in lay.items():
            for s in L:
                add_s(m, s)
    for m, L in B.lists.items():
        for s in L:
            add_s(m, s)
    wl = B.d / "w4_lists.json"
    if wl.is_file():
        d = json.loads(wl.read_text())
        for part in ("top25", "fc"):
            for m, L in (d.get(part) or {}).items():
                for s in (L or []):
                    add_s(m, s if isinstance(s, str) else (s[0] if isinstance(s, (list, tuple)) and s else None))
        for m, L in (d.get("an2") or {}).items():
            for s in (L or []):
                add_s(m, s if isinstance(s, str) else None)
    if extra is not None and extra.is_dir():
        p = extra / "e004_candidate_inputs.json"
        if p.is_file():
            d = json.loads(p.read_text())
            for part, v in d.items():
                if not isinstance(v, dict):
                    continue
                for m, x in v.items():
                    if isinstance(x, list):
                        for s in x:
                            add_s(m, s)
                    elif isinstance(x, dict):
                        for s in (x.get("smiles") or x.get("pc") or []):
                            add_s(m, s)
                        for k in (x.get("keys") or x.get("pc_keys") or []):
                            add_k(m, k)
                src_n[f"e004:{part}"] = len(v)
        for name, sk, kk in (("pc_lists.json", "pc", "pc_keys"), ("eng_lists.json", "smiles", "keys"),
                             ("vt_lists.json", "smiles", "keys")):
            p = extra / name
            if p.is_file():
                d = json.loads(p.read_text())
                for m, x in d.items():
                    if isinstance(x, dict):
                        for s in (x.get(sk) or []):
                            add_s(m, s)
                        for k in (x.get(kk) or []):
                            add_k(m, k)
                src_n[name] = len(d)
        for name in ("outsider_ours.parquet", "outsider_public.parquet"):
            p = extra / name
            if p.is_file():
                o = pd.read_parquet(p)
                for m, s, k in zip(o.molecule_id.astype(str), o.smiles, o.get("metric_key", o.smiles)):
                    add_s(m, s)
                    add_k(m, k)
                src_n[name] = int(o.molecule_id.nunique())
    allsmi = sorted({s for v in smi_by.values() for s in v} - set(B.key))
    km = dict(B.key)
    km.update(_mkeys(allsmi))
    for m, ss in smi_by.items():
        for s in ss:
            k = km.get(s)
            if k:
                pool.setdefault(m, set()).add(k)
    return pool, {"sources": src_n, "smiles": len({s for v in smi_by.values() for s in v})}


def list_keys(B, L: list[str]) -> list[str | None]:
    return [B.key.get(s) for s in L]


def truth_rank(B, L: list[str], m: str) -> int | None:
    tk = B.tkey.get(m)
    for i, k in enumerate(list_keys(B, L), 1):
        if k is not None and k == tk:
            return i
    return None


def boot(d: np.ndarray, n: int = 4000, seed: int = 0) -> tuple[float, float]:
    if len(d) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    return float(np.percentile(bs, 5)), float(np.percentile(bs, 95))


def strata(B, tdf: pd.DataFrame) -> dict[str, set]:
    t = pd.read_parquet(B.test_path, columns=["molecule_id", "ionization_mode"])
    neg = t.assign(n=t.ionization_mode.astype(str).str.lower().str.startswith("neg")).groupby("molecule_id").n
    neg_any = {str(m) for m, v in neg.any().items() if v}
    neg_only = {str(m) for m, v in neg.all().items() if v}
    mids = set(B.mids)
    npl = {str(m) for m, v in zip(tdf.molecule_id, tdf.get("np_like", pd.Series(False, index=tdf.index))) if bool(v)}
    out = {"all": mids, "np_like": mids & npl, "drug": mids - npl, "neg_any": mids & neg_any,
           "neg_only": mids & neg_only, "pos_only": mids - neg_any}
    if "np_score" in tdf.columns and len(tdf):   # npq: top quarter by NP_Score (eval_bank_hj.np_strata, coordinator 12-07)
        q = float(tdf.np_score.quantile(0.75))
        out["npq"] = mids & set(tdf.molecule_id[tdf.np_score >= q].astype(str))
    if "in_np" in tdf.columns:
        out["in_np"] = mids & set(tdf.molecule_id[tdf.in_np.astype(bool)].astype(str))
    for gname in ("lib", "weak", "nonweak"):
        out[gname] = {m for m in mids if B.group(m) == gname}
    return out


def bank_eval(a: argparse.Namespace) -> dict:
    import eval_bank_all as eb
    B = eb.load_bank(Path(a.bank_dir))
    tdf = pd.read_parquet(B.truth_path)
    tdf = tdf[tdf.molecule_id.astype(str).isin(B.mids)]
    final_name = a.final if a.final in B.layers else None
    final = B.layers[final_name] if final_name else B.lists
    fork = B.lists
    extra = Path(a.extra) if a.extra else Path(a.bank_dir) / "w13extra"
    pool, pinfo = fork_pool_keys(B, extra)
    w = load_window(Path(a.window), fork_exact=a.fork_exact)
    done = set(w.molecule_id)
    kmap = key_top(w)
    ts = truth_window_stats(w, tdf, kmap).set_index("molecule_id")
    S = strata(B, tdf)
    per = []
    for m in B.mids:
        r_final = truth_rank(B, final[m], m)
        r_fork = truth_rank(B, fork[m], m)
        tk = B.tkey.get(m)
        in_pool = tk in pool.get(m, set()) or r_final is not None
        x = ts.loc[m] if m in ts.index else None
        per.append(dict(molecule_id=m, scored=m in done, r_final=r_final, r_fork=r_fork, in_pool=bool(in_pool),
                        in_window=bool(x is not None and x.truth_in_window),
                        dreams_rank=(None if x is None or pd.isna(x.dreams_rank) else int(x.dreams_rank)),
                        n_window=(None if x is None else int(x.n_window))))
    P = pd.DataFrame(per).set_index("molecule_id")
    P["lost"] = P.r_final.isna()
    # DreaMS rank among window keys NOT in the final list (an insert can only bring a non-listed candidate)
    nl_rank, nl_keys = {}, {}
    ins_rows = []
    for m, g in w.groupby("molecule_id", sort=True):
        if m not in P.index:
            continue
        L = final[m]
        lk = set(k for k in list_keys(B, L) if k)
        top = g[g.wrank <= TOPN_KEYED]
        seen, cand, zk = [], [], []
        for smi, dbk, z in zip(top.smiles, top.mkey, top.z):
            mk = kmap.get(smi) or dbk
            if mk in seen:
                continue
            seen.append(mk)
            zk.append(z)
            if mk not in lk:
                cand.append((mk, smi, z))
        tk = B.tkey.get(m)
        nl = [c[0] for c in cand]
        nl_keys[m] = nl
        nl_rank[m] = nl.index(tk) + 1 if tk in nl else None
        if not seen:
            continue
        d1k = seen[0]
        z1 = zk[0]                                   # z of the best and second-best DISTINCT metric keys
        z2 = zk[1] if len(zk) > 1 else float("nan")
        lz = [z for smi, dbk, z in zip(g.smiles, g.mkey, g.z) if (kmap.get(smi) or dbk) in lk]
        ins_rows.append(dict(molecule_id=m, d1_key=d1k, d1_listed=d1k in lk, d1_truth=d1k == tk,
                             marginA=float(z1 - z2), marginB=float(z1 - max(lz)) if lz else float(z1 - (z2 if np.isfinite(z2) else 0)),
                             r_final=P.loc[m, "r_final"]))
    P["dreams_rank_nonlisted"] = pd.Series(nl_rank)
    I = pd.DataFrame(ins_rows).set_index("molecule_id")
    base_rr = P.r_final.map(lambda r: 0.0 if r is None or pd.isna(r) else 1.0 / r).fillna(0.0)
    out = {"bank_dir": str(a.bank_dir), "window": str(a.window), "final_file": final_name or B.base_file,
           "fork_file": B.base_file, "n": len(P), "n_scored": int(P.scored.sum()), "pool_info": pinfo,
           "fork_exact_window": bool(a.fork_exact), "mrr_final": float(base_rr.mean()),
           "mrr_fork": float(P.r_fork.map(lambda r: 0.0 if r is None or pd.isna(r) else 1.0 / r).fillna(0).mean()),
           "strata": {}, "insert": {}}
    for sn, mids in S.items():
        sub = P[P.index.isin(mids) & P.scored]
        n = len(sub)
        if n == 0:
            continue
        lost = sub[sub.lost]
        d = dict(n=n, final_top1=int((sub.r_final == 1).sum()), final_top25=int(sub.r_final.notna().sum()),
                 pool=int(sub.in_pool.sum()), window=int(sub.in_window.sum()),
                 window_or_list=int((sub.in_window | sub.r_final.notna()).sum()),
                 lost=len(lost), lost_in_pool=int(lost.in_pool.sum()),
                 lost_window_not_pool=int((lost.in_window & ~lost.in_pool).sum()),
                 lost_not_window=int((~lost.in_window).sum()),
                 dreams_top1_all=int((sub.dreams_rank == 1).sum()), dreams_top10_all=int((sub.dreams_rank <= 10).sum()),
                 mrr_final=float(base_rr[sub.index].mean()))
        for k in (1, 3, 10, 25):
            d[f"rescue_top{k}"] = int((lost.dreams_rank <= k).sum())
            d[f"rescue_top{k}_nonlisted"] = int((lost.dreams_rank_nonlisted <= k).sum())
            d[f"rescue_top{k}_in_pool"] = int(((lost.dreams_rank <= k) & lost.in_pool).sum())
            d[f"rescue_top{k}_window_only"] = int(((lost.dreams_rank <= k) & ~lost.in_pool).sum())
        d["share_rescue_top10"] = round(d["rescue_top10"] / n, 4)
        d["share_rescue_top3"] = round(d["rescue_top3"] / n, 4)
        for k in (1, 10, 25):
            d[f"lost_share_rescue_top{k}"] = round(d[f"rescue_top{k}"] / max(1, len(lost)), 4)
            d[f"lost_share_rescue_top{k}_nonlisted"] = round(d[f"rescue_top{k}_nonlisted"] / max(1, len(lost)), 4)
        out["strata"][sn] = d
    # gated insert simulation
    for mname in ("marginA", "marginB"):
        for thr in MARGINS:
            for k in KS:
                res = {}
                for sn, mids in S.items():
                    sub = I[I.index.isin(mids)]
                    fire = sub[(~sub.d1_listed) & (sub[mname] >= thr)]
                    dd = pd.Series(0.0, index=P.index[P.index.isin(mids) & P.scored])
                    pushed = out_ = 0
                    for m, x in fire.iterrows():
                        r = P.loc[m, "r_final"]
                        r = None if r is None or pd.isna(r) else int(r)
                        old = 1.0 / r if r else 0.0
                        if x.d1_truth:
                            new = 1.0 / k
                        elif r is not None and r >= k:
                            new = 1.0 / (r + 1) if r + 1 <= 25 else 0.0
                            pushed += 1
                            out_ += int(r + 1 > 25)
                        else:
                            new = old
                        dd[m] = new - old
                    lo, hi = boot(dd.to_numpy())
                    res[sn] = dict(fires=len(fire), truth=int(fire.d1_truth.sum()), pushed_down=pushed, pushed_out=out_,
                                   dmrr=round(float(dd.mean()), 4) if len(dd) else None, ci90=[round(lo, 4), round(hi, 4)])
                out["insert"][f"{mname}>={thr}@k{k}"] = res
    # tail fill: the last j slots of the final list replaced by the DreaMS top-j NOT-listed candidates (every molecule)
    out["tail"] = {}
    for j in (1, 2, 3, 5):
        res = {}
        for sn, mids in S.items():
            idx = P.index[P.index.isin(mids) & P.scored]
            dd, gained, lost_ = [], 0, 0
            for m in idx:
                r = P.loc[m, "r_final"]
                r = None if r is None or pd.isna(r) else int(r)
                old = 1.0 / r if r else 0.0
                if r is not None and r <= 25 - j:
                    new = old
                else:
                    add = (nl_keys.get(m) or [])[:j]
                    tk = B.tkey.get(m)
                    new = 1.0 / (25 - j + 1 + add.index(tk)) if tk in add else 0.0
                    gained += int(new > 0 and old == 0)
                    lost_ += int(old > 0 and new == 0)
                dd.append(new - old)
            dd = np.asarray(dd)
            lo, hi = boot(dd)
            res[sn] = dict(n=len(idx), rescued=gained, pushed_out=lost_, dmrr=round(float(dd.mean()), 5) if len(dd) else None,
                           ci90=[round(lo, 5), round(hi, 5)])
        out["tail"][f"last{j}"] = res
    # precision of the DreaMS top 1 (any, listed or not) by margin, for reference
    prec = {}
    for thr in MARGINS:
        sub = I[I.marginA >= thr]
        prec[str(thr)] = dict(n=len(sub), truth=int(sub.d1_truth.sum()), not_listed=int((~sub.d1_listed).sum()),
                              not_listed_truth=int((~sub.d1_listed & sub.d1_truth).sum()))
    out["top1_precision_by_marginA"] = prec
    if a.per_molecule:
        P.join(I, rsuffix="_i").to_parquet(a.per_molecule)
    return out


def window_eval(a: argparse.Namespace) -> dict:
    tdf = pd.read_parquet(a.truth)
    w = load_window(Path(a.window), fork_exact=a.fork_exact)
    kmap = key_top(w)
    ts = truth_window_stats(w, tdf, kmap)
    test = Path(a.truth).parent / "bank_test.parquet"
    t = pd.read_parquet(test, columns=["molecule_id", "ionization_mode"])
    neg = t.assign(n=t.ionization_mode.astype(str).str.lower().str.startswith("neg")).groupby("molecule_id").n.any()
    ts["neg_any"] = ts.molecule_id.map(lambda m: bool(neg.get(m, False)))
    out = {"window": str(a.window), "truth": str(a.truth), "strata": {}}
    for sn, sub in (("all", ts), ("neg_any", ts[ts.neg_any]), ("pos_only", ts[~ts.neg_any])):
        r = sub.dreams_rank
        out["strata"][sn] = dict(n=len(sub), window_median=float(sub.n_window.median()) if len(sub) else None,
                                 in_window=int(sub.truth_in_window.sum()), top1=int((r == 1).sum()),
                                 top3=int((r <= 3).sum()), top10=int((r <= 10).sum()), top25=int((r <= 25).sum()),
                                 mrr25=float(r.map(lambda x: 1.0 / x if x and x <= 25 else 0.0).fillna(0).sum() / max(1, len(sub))),
                                 top1_f0=int((sub.dreams_rank_f0 == 1).sum()), top1_f1=int((sub.dreams_rank_f1 == 1).sum()))
    prec = {}
    for thr in MARGINS:
        s2 = ts[ts.top1_margin_z >= thr]
        prec[str(thr)] = dict(n=len(s2), truth=int(s2.top1_is_truth.sum()))
    out["top1_precision_by_marginA"] = prec
    if a.per_molecule:
        ts.to_parquet(a.per_molecule)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("bank", "window"))
    p.add_argument("--bank-dir")
    p.add_argument("--window", required=True)
    p.add_argument("--truth")
    p.add_argument("--extra", default=None)
    p.add_argument("--final", default="bank_lists_final.csv")
    p.add_argument("--fork-exact", action="store_true", help="window on the uncorrected target (the fork's own)")
    p.add_argument("--json", default=None)
    p.add_argument("--per-molecule", default=None)
    a = p.parse_args(argv)
    out = bank_eval(a) if a.cmd == "bank" else window_eval(a)
    txt = json.dumps(out, indent=1, default=lambda o: None if (isinstance(o, float) and math.isnan(o)) else str(o))
    if a.json:
        Path(a.json).write_text(txt)
    print(txt[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
