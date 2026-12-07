"""W12: bank-day judge of the DreaMS-GINE list-wide RRF (fold ensemble, robust setting, primaries, runtime).

Inputs (both fetched when bank v1 lands; nothing third-party runs here):
    BANK_DIR    dist/kaggle/output/casmi26-0527-bank-v1_<tag> (the fork run on the bank: every stage's lists, the
                six e160 scorer dicts, bank_stage_times.json)
    HJ_SCORES   dist/kaggle/output/w2-hjbank-cpu_<tag>/hj_bank_scores.parquet (W2's CPU bank-scoring kernel:
                molecule_id, smiles, mkey, dg0, dg1, fw0, fw1 raw scores; ``scripts/make_hjrrf.py push --arm bank``)

The fusion is W2's own (scripts/eval_bank_hj.py fuse_all -> scripts/hj_cell.py _hj_list, imported, not copied):
s = 1/(K + pos) + W/(K + r_family), K = 10, on the lists the cell touches (library_max < 0.825, 2-25 entries).
Margin lock = hj_cell._hj_fork_margin (mean over the fork's six e160 scorers of z(rank 1) - z(rank 2)); a lock share
s keeps rank 1 on the s of eligible lists with the largest margin (threshold = eval_bank_hj's quantile rule, printed
as the HJ_MLOCK_THR to build with).

Sections:
    folds    DreaMS-GINE fold 0 / fold 1 / mean of both (bank v1 is outside both training folds): standalone order
             and RRF (W of the robust setting), paired differences ensemble - single fold
    arms     the robust setting (W12, docs/W12_DREAMS.md) and W2's three pre-registered primaries, judged by
             eval_bank_all.judge against the fork's final lists, split all / NP / drug / negative / positive /
             library / non-library; the same after the bank run's deployed stack (bank_lists_final.csv: fork, NLC,
             swap) judged against that stack. Decision rule (main): delta >= +0.005, 90% CI above 0, and the 90% CI
             lower bound >= -0.005 on 'npq' (the top quarter of the bank by NP_Score, about 100 molecules; the bank
             has only 15 np_like molecules, so 'np' is reported but not ruled on)
    lock     is the e160 margin informative here: fork top-1 rate by margin quintile; rank-1 gains / losses of the
             free robust weight in the high / low margin half
    runtime  per-cell wall times of the bank run (bank_stage_times.json): elapsed at the swap cell, room left before
             the HJ cell's 8.6 h start guard; W2's CPU scoring times (hj_bank_audit.json) when present

Usage::

    python scripts/eval_dreams_bank.py BANK_DIR HJ_SCORES [--bank v1] [--boot 5000] [--md out.md] [--out out.json]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_bank_all as eb  # noqa: E402
import eval_bank_hj as ebh  # noqa: E402  (W2's; imported read-only)

LIB_TAU = 0.825
DREAMS = (("dreams", ("dg0", "dg1")),)
BOTH = ebh.FAMS
# name -> (families, weights, lock share); W12's robust setting first, then W2's pre-registered primaries
ROBUST = "w12_dreams_w05_mlock50"
ARMS = {
    ROBUST: (DREAMS, (0.5,), 0.50),
    "w12_dreams_w05_free": (DREAMS, (0.5,), 0.0),          # the robust setting's fallback (no lock)
    "hj_free": (BOTH, (1.0, 1.0), 0.0),                     # primary 1: the recipe
    "hj_dreams_w05": (DREAMS, (0.5,), 0.0),                 # primary 2 (same as the fallback, W2's name)
    "hj_dreams_mlock50": (DREAMS, (1.0,), 0.50),            # primary 3
}
FOLD_SETS = {"dg0": (("dreams", ("dg0",)),), "dg1": (("dreams", ("dg1",)),), "dg01": DREAMS}
SPLITS = ("all", "npq", "np", "drug", "neg", "pos", "lib", "nonlib")
RULE = {"delta": 0.005, "npq_lo": -0.005, "npq_share": 0.25}


# --- helpers ----------------------------------------------------------------------------------------------------

def qthr(vals, share: float) -> float:
    """eval_bank_hj's quantile rule: the (1 - share) quantile of the eligible lists' margins (inf for share 0)."""
    v = sorted(vals)
    if not v or share <= 0:
        return math.inf
    i = max(0, min(len(v) - 1, int(math.floor((1.0 - share) * len(v)))))
    return v[i]


def eligible(B, lists: dict) -> set[str]:
    return {m for m, L in lists.items() if B.lm.get(m, 0.0) < LIB_TAU and 2 <= len(L) <= 25}


def np_ids(B) -> set[str]:
    """NP molecules of the bank: np_like, in an NP database, or a natural-product class tag (bank v1: 8 + 15 + 9)."""
    import pandas as pd
    t = pd.read_parquet(B.truth_path)
    m = t.molecule_id.astype(str)
    flag = np.zeros(len(t), dtype=bool)
    for c in ("np_like", "in_np"):
        if c in t.columns:
            flag |= t[c].fillna(False).astype(bool).to_numpy()
    if "class_tag" in t.columns:
        flag |= t.class_tag.astype(str).str.contains("natural").to_numpy()
    if B.bank == "np":
        flag[:] = True
    return set(m[flag])


def npq_ids(B, share: float = RULE["npq_share"]) -> set[str]:
    """The top ``share`` of the bank's molecules by NP_Score (np_score of the truth table; ties by molecule id)."""
    import pandas as pd
    t = pd.read_parquet(B.truth_path)
    if "np_score" not in t.columns:
        return set()
    t = t.assign(molecule_id=t.molecule_id.astype(str))
    t = t[t.molecule_id.isin(set(B.mids))].sort_values(["np_score", "molecule_id"], ascending=[False, True],
                                                        kind="mergesort")
    k = int(round(share * len(t)))
    return set(t.molecule_id.head(k))


def split_ids(B) -> dict[str, list[str]]:
    npm = np_ids(B)
    npq = npq_ids(B)
    out = {"all": list(B.mids)}
    out["npq"] = [m for m in B.mids if m in npq]
    out["np"] = [m for m in B.mids if m in npm]
    out["drug"] = [m for m in B.mids if m not in npm]
    out["neg"] = [m for m in B.mids if not B.all_pos.get(m, True)]
    out["pos"] = [m for m in B.mids if B.all_pos.get(m, True)]
    out["lib"] = [m for m in B.mids if B.lm.get(m, 0.0) >= LIB_TAU]
    out["nonlib"] = [m for m in B.mids if B.lm.get(m, 0.0) < LIB_TAU]
    return out


def judge_splits(B, new: dict, splits: dict, n_boot: int) -> dict:
    """eval_bank_all.judge per split (the bank restricted to the split's molecules; same base, same bootstrap)."""
    B.cache.setdefault("base_rr", {m: eb.rr(B, B.lists[m], m) for m in B.mids})
    out = {}
    for s, ms in splits.items():
        if not ms:
            out[s] = {"n": 0}
            continue
        sub = dataclasses.replace(B, mids=list(ms), cache=B.cache)
        out[s] = eb.judge(sub, new, n_boot)["all"]
    return out


def rule(r: dict) -> str:
    """main's decision rule: delta >= +0.005, 90% CI above 0, npq 90% CI lower bound >= -0.005."""
    a, n = r.get("all") or {}, r.get("npq") or {}
    if not a.get("n"):
        return "-"
    ok = a["delta"] >= RULE["delta"] and a["ci90"][0] > 0 and bool(n.get("n")) and n["ci90"][0] >= RULE["npq_lo"]
    return "BOARD" if ok else "no"


def arm(B, S, lists: dict, fams, w, share: float, margins: dict) -> tuple[dict, dict]:
    elig = eligible(B, lists)
    fz = ebh.fuse_all(lists, elig, S, B.key, fams=fams, w=w)
    t = qthr([margins[m] for m in elig], share)
    out = ebh.arm_lists(lists, fz, lambda m, v: v[2] if margins[m] >= t else v[0])
    info = {"eligible": len(elig), "thr": (round(t, 4) if math.isfinite(t) else None),
            "locked": int(sum(margins[m] >= t for m in elig))}
    return out, info


def standalone(B, S, lists: dict, fams) -> dict:
    """Each eligible list fully reordered by the family score (ties and unscored: base order)."""
    out = dict(lists)
    for m in eligible(B, lists):
        L = lists[m]
        sc = ebh.list_scores(S, m, L, B.key)
        r = ebh.H._hj_family_ranks(L, [(sc.get(nm) or {}).get(m) for nm in fams[0][1]])
        if r is not None:
            out[m] = [L[i] for i in sorted(range(len(L)), key=lambda i: (r[i], i))]
    return out


def paired(B, a: dict, b: dict, ms: list[str], n_boot: int) -> dict:
    d = np.array([eb.rr(B, a[m], m) - eb.rr(B, b[m], m) for m in ms])
    lo, hi = eb.boot_ci(d, n_boot)
    return {"n": len(ms), "delta": round(float(d.mean()), 5), "ci90": [round(lo, 5), round(hi, 5)]}


def fold_agreement(B, S, lists: dict) -> dict:
    """Within-list agreement of fold 0 and fold 1: mean Spearman of their ranks, top-1 agreement."""
    rho, top = [], []
    for m in sorted(eligible(B, lists)):
        L = lists[m]
        sc = ebh.list_scores(S, m, L, B.key)
        r0 = ebh.H._hj_family_ranks(L, [(sc.get("dg0") or {}).get(m)])
        r1 = ebh.H._hj_family_ranks(L, [(sc.get("dg1") or {}).get(m)])
        if r0 is None or r1 is None:
            continue
        a, b = np.array(r0), np.array(r1)
        if a.std() > 0 and b.std() > 0:
            rho.append(float(np.corrcoef(a, b)[0, 1]))
        top.append(int(np.argmin(a)) == int(np.argmin(b)))
    return {"lists": len(top), "spearman_mean": round(float(np.mean(rho)), 3) if rho else None,
            "top1_agree": round(float(np.mean(top)), 3) if top else None}


def lock_diag(B, S, lists: dict, margins: dict, w: float) -> dict:
    elig = sorted(eligible(B, lists))
    ms = [m for m in elig if m in B.tkey]
    if not ms:
        return {}
    mg = np.array([margins[m] for m in ms])
    top1 = np.array([eb.rr(B, lists[m], m) == 1.0 for m in ms])
    qs = np.quantile(mg, [0.2, 0.4, 0.6, 0.8])
    b = np.digitize(mg, qs)
    out = {"fork_top1_by_margin_quintile": [round(float(top1[b == i].mean()), 3) if (b == i).any() else None
                                            for i in range(5)],
           "margin_quantiles": [round(float(x), 4) for x in np.quantile(mg, [0.1, 0.25, 0.5, 0.75, 0.9])]}
    fz = ebh.fuse_all(lists, set(ms), S, B.key, fams=DREAMS, w=(w,))
    t = qthr(mg.tolist(), 0.5)
    for half, sel in (("high", mg >= t), ("low", mg < t)):
        g = l_ = ch = 0
        for m, s in zip(ms, sel):
            if not s:
                continue
            free = fz[m][0]
            if free[0] != lists[m][0]:
                ch += 1
                g += eb.rr(B, free, m) == 1.0
                l_ += eb.rr(B, lists[m], m) == 1.0
        out[f"free_w{w:g}_{half}_margin_half"] = {"r1_changed": ch, "gained": int(g), "lost": int(l_)}
    return out


def runtime(bank_dir: Path, scores_path: Path | None) -> dict:
    out: dict = {}
    p = bank_dir / "bank_stage_times.json"
    if p.is_file():
        T = [e for e in json.loads(p.read_text()) if isinstance(e, dict) and e.get("t0")]
        if T:
            t_start = min(float(e["t0"]) for e in T)
            rows = []
            for e in T:
                rows.append({"n": e.get("n"), "label": str(e.get("label", ""))[:90], "s": float(e.get("s") or 0.0),
                             "end_h": round((float(e.get("t1") or e["t0"]) - t_start) / 3600.0, 3)})
            out["total_h"] = round(max(r["end_h"] for r in rows), 3)
            swap = [r for r in rows if "NEURAL RANK-1" in r["label"].upper()]
            if swap:
                out["swap_end_h"] = swap[-1]["end_h"]
                out["room_before_hj_start_guard_h"] = round(8.6 - swap[-1]["end_h"], 3)
            out["slowest_cells"] = sorted(rows, key=lambda r: -r["s"])[:12]
            out["note"] = ("end_h counts from the first timed cell (the setup cell runs before the timer, NB_T0 is "
                           "set in cell 2): add the kernel start-up of about a minute")
    else:
        out["stage_times"] = eb.stage_times(bank_dir)
    if scores_path is not None:
        a = scores_path.parent / "hj_bank_audit.json"
        if a.is_file():
            au = json.loads(a.read_text())
            out["hj_cpu"] = {k: au.get(k) for k in ("device", "n_smiles", "n_smiles_ok", "featurize_s", "model_seconds",
                                                    "model_errors", "n_lists_with_spectra", "scored_lists")}
    return out


# --- main -------------------------------------------------------------------------------------------------------

def run(bank_dir: Path, scores_path: Path, bank: str = "auto", n_boot: int = 5000) -> dict:
    B = eb.load_bank(bank_dir, bank)
    S = ebh.load_scores(scores_path)
    base = {m: B.lists[m] for m in B.mids}
    sp = split_ids(B)
    rep: dict = {"bank_dir": str(bank_dir), "scores": str(scores_path), "base_file": B.base_file,
                 "n": {s: len(v) for s, v in sp.items()}, "rule": RULE, "scored": {k: len(v) for k, v in S.items()}}
    margins = {m: ebh.fork_margin(L, m, B.scores) for m, L in base.items()}
    elig = eligible(B, base)
    rep["eligible"] = len(elig)
    w_rob = ARMS[ROBUST][1][0]
    # folds
    folds: dict = {"agreement": fold_agreement(B, S, base)}
    L_rrf, L_one = {}, {}
    for k, fams in FOLD_SETS.items():
        L_one[k] = standalone(B, S, base, fams)
        L_rrf[k], info = arm(B, S, base, fams, (w_rob,), 0.0, margins)
        folds[f"standalone_{k}"] = judge_splits(B, L_one[k], {"all": sp["all"], "npq": sp["npq"]}, n_boot)
        folds[f"rrf_w{w_rob:g}_{k}"] = judge_splits(B, L_rrf[k], {"all": sp["all"], "npq": sp["npq"]}, n_boot)
    for a_, b_ in (("dg01", "dg0"), ("dg01", "dg1"), ("dg0", "dg1")):
        folds[f"standalone_{a_}_minus_{b_}"] = paired(B, L_one[a_], L_one[b_], sp["all"], n_boot)
        folds[f"rrf_{a_}_minus_{b_}"] = paired(B, L_rrf[a_], L_rrf[b_], sp["all"], n_boot)
    rep["folds"] = folds
    # arms on the fork's final lists
    arms, infos = {}, {}
    for name, (fams, w, share) in ARMS.items():
        L, info = arm(B, S, base, fams, w, share, margins)
        infos[name] = info
        arms[name] = judge_splits(B, L, sp, n_boot)
        arms[name]["rule"] = rule(arms[name])
    rep["arms"], rep["arm_info"] = arms, infos
    rep["lock"] = lock_diag(B, S, base, margins, w_rob)
    # after the deployed stack (fork -> NLC -> swap), judged against that stack
    fin = Path(bank_dir) / "bank_lists_final.csv"
    if fin.is_file():
        F = eb.ew.read_lists(fin)
        stack = {m: (F[m] if m in F and sorted(F[m]) == sorted(base[m]) else base[m]) for m in base}
        BS = dataclasses.replace(B, lists=dict(B.lists, **stack), cache={})
        ms_ = {m: ebh.fork_margin(L, m, B.scores) for m, L in stack.items()}
        st_arms = {}
        for name, (fams, w, share) in ARMS.items():
            L, info = arm(BS, S, stack, fams, w, share, ms_)
            st_arms[name] = judge_splits(BS, L, sp, n_boot)
            st_arms[name]["rule"] = rule(st_arms[name])
            st_arms[name]["info"] = info
        rep["stack_arms"] = st_arms
        rep["stack_vs_fork"] = judge_splits(B, stack, {"all": sp["all"], "npq": sp["npq"]}, n_boot)
    rep["runtime"] = runtime(Path(bank_dir), scores_path)
    return rep


def markdown(rep: dict) -> str:
    def row(name, s, x, extra=""):
        lo, hi = x["ci90"]
        return (f"| {name} | {s} | {x['n']} | {x['base_mrr']:.4f} | {x['mrr']:.4f} | {x['delta']:+.4f} | "
                f"[{lo:+.4f}, {hi:+.4f}] | {x['r1_changed']} | {x['gained']} | {x['lost']} | {extra} |")
    out = [f"Bank: {rep['bank_dir']} (base {rep['base_file']}); molecules per split {rep['n']}; eligible lists "
           f"{rep['eligible']}; scored lists {rep['scored']}", "",
           "| arm | split | n | base MRR | arm MRR | delta | 90% CI | r1 changed | gained | lost | rule |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in ("arms", "stack_arms"):
        for name, r in (rep.get(key) or {}).items():
            for s in SPLITS:
                x = r.get(s) or {}
                if x.get("n"):
                    out.append(row(("stack+" if key == "stack_arms" else "") + name, s, x,
                                   r["rule"] if s == "all" else ""))
    out += ["", "Arm info (eligible, lock threshold = HJ_MLOCK_THR, locked): "
            + json.dumps(rep.get("arm_info")), "", "Folds: " + json.dumps(
                {k: (v if "minus" in k or k == "agreement" else {s: {kk: v[s].get(kk) for kk in ("n", "delta", "ci90")}
                                                                   for s in v}) for k, v in rep["folds"].items()}),
            "", "Lock diagnostics: " + json.dumps(rep.get("lock")), "",
            "Runtime: " + json.dumps({k: v for k, v in (rep.get("runtime") or {}).items() if k != "slowest_cells"})]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bank_dir", type=Path)
    ap.add_argument("scores", type=Path)
    ap.add_argument("--bank", choices=("auto", "v1", "np"), default="auto")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--md", type=Path, default=None)
    a = ap.parse_args(argv)
    rep = run(a.bank_dir, a.scores, a.bank, a.boot)
    out = a.out or (a.bank_dir / "w12_dreams_bank.json")
    out.write_text(json.dumps(rep, indent=1, default=str))
    md = markdown(rep)
    if a.md:
        a.md.write_text(md)
    print(md)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
