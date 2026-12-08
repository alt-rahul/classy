"""W20: GLACIER-ft drop-in sign replay on bank-np, and kernel-vs-replay parity (docs/W20_DROPIN_PARITY.md).

Local CPU only. Nothing here runs third-party code: the e160 step 6 replay is make_iceft's own implementation, NLC is
our port (scripts/nlc_cell.py), the swap is eval_arbiter_bank.sanpier_arm (our static reimplementation; the verbatim
cell path eval_bank_all.step_swap is NOT used), the DreaMS fusion is scripts/hj_cell.py (ours).

Task 1 (drop-in): the bank-np kernel's tail after e160 (step 6 -> STRAT -> NLC -> swap arm a) is replayed with three
GLACIER columns in step 6 and in the swap's _gl_out: the kernel's own stock scores (REF-K), the CPU stock pass
(REF-C) and the honest GLACIER-ft column (FT: glacier_timstof.pt on identity fold 0, glacier_timstof_fold1.pt on
fold 1), each restricted to the candidates the kernel's stock GLACIER scored (drop-in = same inputs and coverage).
Task 2 (parity): the same chain with REF-K against the kernel's files; the DreaMS replay on the 12 smoke lists of
casmi26-0527-swap-dreams v1 against the kernel's hj outputs.

Usage::

    python scripts/w20_dropin_parity.py [--boot 5000] [--json OUT.json]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import eval_bank_all as eb  # noqa: E402
import eval_bank_hj as eh  # noqa: E402
import eval_bank_np as enp  # noqa: E402
import eval_stack_hj as es  # noqa: E402
import eval_w4_bank as ew  # noqa: E402
import make_iceft as mi  # noqa: E402

OUT = ROOT / "dist" / "kaggle" / "output"
BANKNP = OUT / "casmi26-0527-bank-np_v1"
SMOKE = OUT / "casmi26-0527-swap-dreams_v1"
GLFT = ROOT / "data" / "processed" / "glft" / "banknp" / "bank_gl_scores.parquet"
HONEST = ROOT / "data" / "processed" / "bank_np" / "honest95" / "bank_truth.parquet"


def _fin(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# --- task 1: the drop-in chain -------------------------------------------------------------------------------------

class Chain:
    """The bank-np kernel's tail after the e160 cell, replayed for any GLACIER column."""

    def __init__(self, d: Path = BANKNP):
        enp._use(enp.RUN_DIR)
        self.B = eb.load_bank(d, "np")
        self.st = json.loads((d / "bank_e160_state.json").read_text())
        self.pre = ew.read_lists(d / "submission_pre_e160.csv")
        self.post = ew.read_lists(d / "submission_pre_strat.csv")
        self.weak = set(json.loads((d / "bank_dump.json").read_text())["weak"]["weak_group"])
        self.form: dict = {}
        self.inp = mi.e160_input(self.st, self.post, self.form)
        self.gl_k = {m: {s: v for s, v in (dd or {}).items() if _fin(v)} for m, dd in self.st["scorers"]["gl"].items()}
        self.keys = {(m, s) for m, dd in self.gl_k.items() for s in dd}

    def column(self, df: dict, pick: dict[str, str]) -> dict:
        """{mid: {smiles: score}} from df ({mid: {smiles: {column: score}}}): per molecule the column pick[mid]
        ('kernel' = the kernel's own stock scores; a leading '-' flips the sign),
        restricted to the (mid, smiles) keys the kernel's stock GLACIER scored."""
        out = {}
        for m in self.gl_k:
            col = pick.get(m, "kernel")
            if col == "kernel":
                out[m] = dict(self.gl_k[m])
                continue
            g = df.get(m) or {}
            sign, col = (-1.0, col[1:]) if col.startswith("-") else (1.0, col)   # '-gl_stock': the sign-flip bound
            out[m] = {s: sign * float(g[s][col]) for s in self.gl_k[m] if s in g and _fin(g[s][col])}
            assert len(out[m]) == len(self.gl_k[m]), (m, col)
        return out

    def run(self, gl: dict) -> dict:
        st = dict(self.st, scorers=dict(self.st["scorers"], gl=gl))
        rep = mi.e160_replay(st, self.st["scorers"]["ice"], self.inp, self.form)
        e160 = {m: rep[m] + self.post[m][25:] for m in self.post}
        fork = {m: (self.pre[m] if m in self.weak else e160[m]) for m in self.post}
        nlc = eb.step_nlc(self.B, fork, {})
        B2 = dataclasses.replace(self.B, scores=dict(self.B.scores, gl=gl))
        final, fired, _ = es.swap_lists(B2, nlc, es.SWAPS["swap_a15"])
        return {"e160": e160, "fork": fork, "nlc": nlc, "final": final, "fired": sorted(fired)}


def compare(B, arm: dict, ref: dict, mids, n_boot: int) -> dict:
    mids = [m for m in B.mids if m in set(mids)]
    a = np.array([eb.rr(B, arm[m], m) for m in mids])
    r = np.array([eb.rr(B, ref[m], m) for m in mids])
    d = a - r
    lo, hi = eb.boot_ci(d, n_boot)
    return {"n": len(mids), "arm_mrr": round(float(a.mean()), 5), "ref_mrr": round(float(r.mean()), 5),
            "delta": round(float(d.mean()), 5), "ci90": [round(lo, 5), round(hi, 5)],
            "gained": int(((a == 1.0) & (r < 1.0)).sum()), "lost": int(((r == 1.0) & (a < 1.0)).sum()),
            "lists_changed": int(sum(arm[m] != ref[m] for m in mids)),
            "r1_changed": int(sum(arm[m][0] != ref[m][0] for m in mids)),
            "truth_moved": int((np.abs(d) > 1e-12).sum()), "improved": int((d > 1e-12).sum()),
            "worsened": int((d < -1e-12).sum())}


def exposure(C: Chain, mids) -> dict:
    """Truths the drop-in could move at all: in a non-weak (STRAT keeps e160), GLACIER-scored list, at step 6 input
    rank 2-25, in a same-formula group of >= 2 members within ranks 2-25."""
    B, fm = C.B, mi._formula_fn(C.form)
    c = {"n": 0, "truth_in_top25": 0, "truth_rank1": 0, "truth_rank2plus_in_group": 0, "exposed": 0, "mids": []}
    for m in sorted(mids):
        c["n"] += 1
        L = C.inp[m]
        ks = [B.key.get(s) for s in L]
        if B.tkey[m] not in ks:
            continue
        c["truth_in_top25"] += 1
        i = ks.index(B.tkey[m])
        if i == 0:
            c["truth_rank1"] += 1
            continue
        if sum(fm(L[j]) == fm(L[i]) for j in range(1, len(L))) < 2:
            continue
        c["truth_rank2plus_in_group"] += 1
        if m not in C.weak and C.gl_k.get(m):
            c["exposed"] += 1
            c["mids"].append(m)
    return c


def dropin(n_boot: int = 5000) -> dict:
    C = Chain()
    B = C.B
    raw = pd.read_parquet(GLFT)
    df: dict = {}
    for row in raw[["molecule_id", "smiles", "gl_stock", "gl_ft0", "gl_ft"]].itertuples(index=False):
        df.setdefault(str(row.molecule_id), {})[row.smiles] = {"gl_stock": row.gl_stock, "gl_ft0": row.gl_ft0,
                                                                "gl_ft": row.gl_ft}
    t = pd.read_parquet(HONEST)
    fold = dict(zip(t.molecule_id.astype(str), t.fold.astype(int)))
    honest = sorted(fold)
    assert len(honest) == enp.N_HONEST and set(honest) <= set(B.mids)
    hasH = raw.groupby("molecule_id").adducts.first().map(lambda a: "[M+H]+" in str(a).split(";")).to_dict()
    noH = sorted(m for m in C.gl_k if C.gl_k[m] and not hasH.get(m, False))
    allm = list(C.gl_k)
    cols = {
        "REF-K": {},
        "REF-C": {m: "gl_stock" for m in allm},
        "FT": {m: ("gl_ft0" if fold.get(m) == 0 else "gl_ft" if fold.get(m) == 1 else "gl_stock") for m in allm},
        "FT-noH-on-REF-C": {m: ("gl_ft0" if fold.get(m) == 0 and m not in noH else
                                "gl_ft" if fold.get(m) == 1 and m not in noH else "gl_stock") for m in allm},
        "FT0-all": {m: "gl_ft0" for m in allm},
        "FT1-all": {m: "gl_ft" for m in allm},
        "BOUND-flip": {m: "-gl_stock" for m in allm},   # added after the result: the largest GLACIER change possible
    }
    R = {k: C.run(C.column(df, v)) for k, v in cols.items()}
    kern = {"e160": C.post, "fork": B.lists, "nlc": B.layers["bank_lists_nlc.csv"],
            "final": B.layers["bank_lists_final.csv"]}
    parity = {st: sum(R["REF-K"][st][m] == kern[st][m] for m in B.mids) for st in kern}
    parity["swap_fired"] = R["REF-K"]["fired"]
    f0 = [m for m in honest if fold[m] == 0]
    f1 = [m for m in honest if fold[m] == 1]
    glh = [m for m in honest if C.gl_k.get(m)]
    nonweak_gl = [m for m in honest if C.gl_k.get(m) and m not in C.weak]
    res = {
        "facts": {"n_run": len(B.mids), "n_honest": len(honest), "weak": len(C.weak),
                  "honest_weak": sum(m in C.weak for m in honest), "honest_gl_scored": len(glh),
                  "honest_nonweak_gl_scored": len(nonweak_gl), "gl_scored_no_MH": len(noH),
                  "honest_gl_scored_no_MH": sum(m in set(noH) for m in honest),
                  "kernel_gl_keys": len(C.keys)},
        "parity_REF-K_vs_kernel": parity,
        "primary_honest_FT_vs_REF-C_final": compare(B, R["FT"]["final"], R["REF-C"]["final"], honest, n_boot),
        "secondary_honest_FT_vs_REF-K_final": compare(B, R["FT"]["final"], R["REF-K"]["final"], honest, n_boot),
        "info": {
            "replay_error_REF-C_vs_REF-K_final_all": compare(B, R["REF-C"]["final"], R["REF-K"]["final"], B.mids, n_boot),
            "replay_error_REF-C_vs_REF-K_final_honest": compare(B, R["REF-C"]["final"], R["REF-K"]["final"], honest, n_boot),
            "honest_fold0_FT_vs_REF-C": compare(B, R["FT"]["final"], R["REF-C"]["final"], f0, n_boot),
            "honest_fold1_FT_vs_REF-C": compare(B, R["FT"]["final"], R["REF-C"]["final"], f1, n_boot),
            "honest_nonweak_gl_FT_vs_REF-C": compare(B, R["FT"]["final"], R["REF-C"]["final"], nonweak_gl, n_boot),
            "honest_e160_stage_FT_vs_REF-C": compare(B, R["FT"]["e160"], R["REF-C"]["e160"], honest, n_boot),
            "honest_sensitivity_noMH_on_REF-C": compare(B, R["FT-noH-on-REF-C"]["final"], R["REF-C"]["final"], honest,
                                                        n_boot),
            "all222_FT0_vs_REF-C": compare(B, R["FT0-all"]["final"], R["REF-C"]["final"], B.mids, n_boot),
            "all222_FT1_vs_REF-C": compare(B, R["FT1-all"]["final"], R["REF-C"]["final"], B.mids, n_boot),
            "all222_FT0_vs_REF-K": compare(B, R["FT0-all"]["final"], R["REF-K"]["final"], B.mids, n_boot),
            "all222_FT1_vs_REF-K": compare(B, R["FT1-all"]["final"], R["REF-K"]["final"], B.mids, n_boot),
            "all222_e160_stage_FT0_vs_REF-C": compare(B, R["FT0-all"]["e160"], R["REF-C"]["e160"], B.mids, n_boot),
            "bound_honest_flip_vs_REF-C_final": compare(B, R["BOUND-flip"]["final"], R["REF-C"]["final"], honest, n_boot),
            "bound_all222_flip_vs_REF-C_final": compare(B, R["BOUND-flip"]["final"], R["REF-C"]["final"], B.mids, n_boot),
            "bound_all222_flip_vs_REF-C_e160": compare(B, R["BOUND-flip"]["e160"], R["REF-C"]["e160"], B.mids, n_boot),
            "exposed_truths": exposure(C, honest),
            "swap_fired": {k: v["fired"] for k, v in R.items()},
        },
    }
    p = res["primary_honest_FT_vs_REF-C_final"]
    ride = p["delta"] >= 0 and p["lost"] <= p["gained"]
    s = res["secondary_honest_FT_vs_REF-K_final"]
    res["verdict"] = {"rule": "ride iff primary honest delta >= 0 and rank-1 lost <= gained",
                      "primary_delta": p["delta"], "gained": p["gained"], "lost": p["lost"],
                      "verdict": "RIDE" if ride else "VETO",
                      "secondary_same_sign": (p["delta"] >= 0) == (s["delta"] >= 0)}
    return res


# --- task 2: parity of the swap-dreams replay -----------------------------------------------------------------------

def smoke_parity(d: Path = SMOKE) -> dict:
    """The DreaMS cell (W 0.5, K 10, DreaMS family only) replayed from the kernel's own input and GPU scores on the 12
    real lists of the commit run (library guard lifted by HJ_COMMIT_EXERCISE: every real list eligible)."""
    hj = json.loads((d / "hj_scores.json").read_text())
    aud = json.loads((d / "hj_audit.json").read_text())
    S = {nm: {m: dict(v, **{"#key": {}}) for m, v in per.items()} for nm, per in hj.items()}
    inp = ew.read_lists(d / "submission_pre_hj.csv")
    kern = {k: ew.read_lists(d / f"submission_hj_{k}.csv") for k in ("free", "agree", "mlock")}
    sub = ew.read_lists(d / "submission.csv")
    real = sorted(set(hj["dg0"]) | set(hj["dg1"]))
    elig = {m for m in real if 2 <= len(inp[m]) <= 25}
    W = float(aud["W"]["dreams"])
    fz = eh.fuse_all(inp, elig, S, {}, fams=(eh.FAMS[0],), w=(W,), k=float(aud["K"]))
    out = {"real_lists": len(real), "eligible": len(elig), "W": W, "K": aud["K"]}
    for i, k in enumerate(("free", "agree")):
        out[k] = {"lists_equal": sum(fz[m][i] == kern[k][m] for m in elig),
                  "rank1_equal": sum(fz[m][i][0] == kern[k][m][0] for m in elig),
                  "r1_changed_replay": sum(fz[m][i][0] != inp[m][0] for m in elig),
                  "r1_changed_kernel_audit": aud["r1_changed"][k]}
    ml = kern["mlock"]
    as_free = {m for m in elig if ml[m] == fz[m][0]}
    as_lock = {m for m in elig if ml[m] == fz[m][2]}
    neither = sorted(m for m in elig if m not in as_free | as_lock)
    locked_strict = sorted(m for m in as_lock - as_free)       # rank 1 kept where free would have moved it
    out["mlock"] = {"equals_free_or_lock": len(elig) - len(neither), "neither": neither,
                    "kept_rank1_where_free_moves_it": locked_strict,
                    "ambiguous_free_eq_lock": sum(fz[m][0] == fz[m][2] for m in elig),
                    "r1_changed_kernel": sum(ml[m][0] != inp[m][0] for m in elig),
                    "r1_changed_kernel_audit": aud["r1_changed"]["mlock"], "locked_kernel_audit": aud["mlock"]["locked"],
                    "thr": aud["mlock"]["thr"]}
    out["submission_equals_mlock"] = sum(sub[m] == ml[m] for m in sub) == len(sub)
    out["untouched_outside_real"] = sum(sub[m] == inp[m] for m in sub if m not in elig) == len(sub) - len(elig)
    # swap (commit dry run): the one ICE- and GLACIER-blind list is the negative-only one; arm a needs a same-formula
    # challenger to the leader
    te = pd.read_parquet(ROOT / "data" / "raw" / "test.parquet", columns=["molecule_id", "ionization_mode"])
    neg = te[te.molecule_id.isin(real)].groupby("molecule_id").ionization_mode.agg(
        lambda s: set(map(str.lower, s)) == {"negative"})
    form: dict = {}
    fm = mi._formula_fn(form)
    out["swap_dry_run"] = {m: {"negative_only": True,
                               "same_formula_challengers": sum(fm(s) == fm(inp[m][0]) for s in inp[m][1:])}
                           for m in neg[neg].index}
    return out


def banknp_dreams_order(n_boot: int = 5000) -> dict:
    """What the W15 offline swap-dreams replay ran on (fork lists, no NLC, as the board arm) against the kernel's own
    swap (on the post-NLC lists): fired set and rank 1."""
    C = Chain()
    B = C.B
    fork = {m: B.lists[m] for m in B.mids}
    X, fired, _ = es.swap_lists(B, fork, es.SWAPS["swap_a15"])
    fin = B.layers["bank_lists_final.csv"]
    nlc = B.layers["bank_lists_nlc.csv"]
    kfired = sorted(m for m in B.mids if fin[m][0] != nlc[m][0])
    return {"offline_swap_on_fork_fired": sorted(fired), "kernel_swap_fired": kfired,
            "rank1_equal_offline_vs_kernel_final": sum(X[m][0] == fin[m][0] for m in B.mids),
            "lists_equal_offline_vs_kernel_final": sum(X[m] == fin[m] for m in B.mids),
            "kernel_nlc_changed": sum(nlc[m] != fork[m] for m in B.mids)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--only", choices=("dropin", "parity"), default=None)
    a = ap.parse_args(argv)
    res = {}
    if a.only in (None, "parity"):
        res["smoke_parity"] = smoke_parity()
        res["banknp_swap_order"] = banknp_dreams_order(a.boot)
    if a.only in (None, "dropin"):
        res["dropin"] = dropin(a.boot)
    s = json.dumps(res, indent=1, default=str)
    print(s)
    if a.json:
        a.json.write_text(s + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
