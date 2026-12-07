"""W2: the 12-09 stack arms on a labelled bank run, offline: sanpier's rank-1 swap, then the DreaMS cell.

Swap = our static reimplementation of sanpier's cell (scripts/eval_arbiter_bank.py sanpier_arm + swap_to_front; the
swap cell itself never runs here), on the fork's final lists of the bank run, caps scaled per 400 lists:
    swap_a15   arm a cap 15 (the board arm 'swap', casmi26-0527-swap)
    swap_ab    arms a and b, cap 15 each (eval_bank_all's swap_ab)
    swap_b6    arm a cap 15 + arm b where all six scorers agree (ICE and GL present and above the leader), cap 10
               (make_swap arm 'b6', casmi26-0527-swap-b; the base of casmi26-0527-swapb-dreams)
DreaMS = the cell as the board arms run it (W 0.5, K 10, quantile lock q 0.5; eval_bank_hj.fuse_all on the lists the
cell touches), applied AFTER the swap: the eligible set, the fork margins and the q 0.5 threshold are computed on the
post-swap lists, as the cell computes them on submission.csv at its own run time.

Per base X: X vs the fork, X + DreaMS vs the fork, X + DreaMS minus X (paired: the DreaMS increment on top of the
swap), minus DreaMS alone (the swap increment on top of DreaMS) and minus swap_a15 + DreaMS (the pushed
casmi26-0527-swap-dreams), on all molecules, npq and the v109 strata; and the
overlap of the two levers on the same lists: swap-fired lists that DreaMS alone would also re-lead, swap-fired lists
locked / kept / reverted / re-led by DreaMS after the swap, and lock flips caused by the post-swap quantile.
Check: our reimplementation against the bank kernel's own uncapped eligible picks (bank_swap_all.json, on the
post-NLC lists) when present.

Usage::

    python scripts/eval_stack_hj.py BANK_DIR HJ_SCORES [--bank v1] [--boot 5000] [--out out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_arbiter_bank as ea  # noqa: E402
import eval_bank_all as eb  # noqa: E402
import eval_bank_hj as eh  # noqa: E402

SWAPS = {"swap_a15": (("a", 15, False),),
         "swap_ab": (("a", 15, False), ("b", 15, False)),
         "swap_b6": (("a", 15, False), ("b", 10, True))}
DREAMS_W, DREAMS_Q = 0.5, 0.5   # W12's setting (casmi26-0527-swap-dreams), passed bank v1 vs the stock-GL control
SETS = ("npq", "v109_both", "v109_one", "v109_none")


def swap_lists(B, lists: dict, spec) -> tuple[dict, dict, dict]:
    """(new lists, fired mid -> pick, per-arm stats): each arm's eligible lists sorted by margin, the top cap
    (scaled per 400 lists); the challenger to rank 1, the old leader to rank 2. Arms a and b have disjoint domains."""
    out, fired, st = dict(lists), {}, {}
    for arm, cap, agree6 in spec:
        e, s = ea.sanpier_arm(arm, lists, B.scores, B.lm, B.form, B.key, agree6=agree6)
        capn = eb._scaled(B, cap)
        st[arm + ("6" if agree6 else "")] = dict(s, eligible=len(e), fired=min(len(e), capn), cap=capn)
        for p in e[:capn]:
            assert p["mid"] not in fired, p["mid"]
            fired[p["mid"]] = p
    for m, p in fired.items():
        out[m] = ea.swap_to_front(out[m], p["lead"], p["chal"])
    return out, fired, st


def dreams_lists(B, S: dict, lists: dict, w: float = DREAMS_W, q: float = DREAMS_Q) -> tuple[dict, dict]:
    """The DreaMS cell on ``lists`` (its final input): eligible = library_max < 0.825 and 2-25 entries; fused with
    DreaMS at W ``w``; rank 1 kept where the fork margin on THESE lists >= their q-quantile."""
    elig = {m for m, L in lists.items() if B.lm.get(m, 0.0) < eh.LIB_TAU and 2 <= len(L) <= 25}
    fz = eh.fuse_all(lists, elig, S, B.key, fams=(eh.FAMS[0],), w=(w,))
    mg = {m: eh.fork_margin(lists[m], m, B.scores) for m in elig}
    thr = eh.H._hj_quantile(mg.values(), q)
    thr = float("inf") if thr is None else thr
    out = eh.arm_lists(lists, fz, lambda m, v: v[2] if mg[m] >= thr else v[0])
    return out, {"thr": thr, "locked": {m for m in elig if mg[m] >= thr}, "eligible": elig, "margins": mg}


def _top1(B, L, m) -> bool:
    return eb.rr(B, L, m) == 1.0


def overlap(B, fork: dict, X: dict, D: dict, XD: dict, fired: dict, infD: dict, infXD: dict) -> dict:
    """Where the swap (fork -> X) and DreaMS (fork -> D alone, X -> XD stacked) act on the same lists."""
    r1D = {m for m in B.mids if D[m][0] != fork[m][0]}
    r1XD = {m for m in B.mids if XD[m][0] != X[m][0]}
    F = set(fired)
    both = F & r1D
    rows = {"fired": len(F), "dreams_alone_r1_changes": len(r1D), "fired_and_dreams_alone_r1": len(both),
            "same_new_leader": sum(1 for m in both if D[m][0] == X[m][0]),
            "fired_eligible_for_dreams": len(F & infXD["eligible"]),
            "fired_locked_after_swap": len(F & infXD["locked"]),
            "fired_locked_on_fork_lists": len(F & infD["locked"])}
    kept = reverted = other = 0
    for m in F:
        if XD[m][0] == X[m][0]:
            kept += 1
        elif XD[m][0] == fork[m][0]:
            reverted += 1
        else:
            other += 1
    rows.update(fired_swap_kept=kept, fired_reverted_to_fork_leader=reverted, fired_new_leader_by_dreams=other,
                stacked_r1_changes_on_unfired=len(r1XD - F), dreams_alone_r1_changes_on_unfired=len(r1D - F))
    nf = [m for m in B.mids if m not in F and m in infD["eligible"]]
    rows["lock_flips_unfired"] = sum((m in infD["locked"]) != (m in infXD["locked"]) for m in nf)
    rows["thr_fork_lists"] = round(infD["thr"], 4)
    rows["thr_post_swap"] = round(infXD["thr"], 4)
    rows["unfired_lists_differ_D_vs_XD"] = sum(D[m] != XD[m] for m in B.mids if m not in F)
    t = {k: 0 for k in ("fork", "swap", "dreams", "stack")}
    for m in F:
        t["fork"] += _top1(B, fork[m], m)
        t["swap"] += _top1(B, X[m], m)
        t["dreams"] += _top1(B, D[m], m)
        t["stack"] += _top1(B, XD[m], m)
    rows["fired_top1_truths"] = t
    rows["fired_mids"] = sorted(F)
    return rows


def check_impl(B, d: Path) -> dict:
    """Our sanpier_arm against the bank kernel's own uncapped eligible picks (bank_swap_all.json, post-NLC lists)."""
    p, q = d / "bank_swap_all.json", d / "bank_lists_nlc.csv"
    if not (p.is_file() and q.is_file()):
        return {"skipped": "bank_swap_all.json or bank_lists_nlc.csv missing"}
    allf = json.loads(p.read_text())
    nlc = eb.ew.read_lists(q)
    out = {}
    for arm in ("a", "b"):
        kern = [(str(e.get("mid")), e.get("chal")) for e in allf.get(arm) or []]
        mine, _ = ea.sanpier_arm(arm, nlc, B.scores, B.lm, B.form, B.key)
        mine = [(e["mid"], e["chal"]) for e in mine]
        out[arm] = {"kernel": len(kern), "ours": len(mine), "both": len(set(kern) & set(mine)),
                    "same_order": kern == mine}
    return out


def run(bank_dir: Path, scores_path: Path, bank: str = "auto", n_boot: int = 5000) -> dict:
    B = eb.load_bank(bank_dir, bank)
    S = eh.load_scores(scores_path)
    fork = {m: B.lists[m] for m in B.mids}
    sets = dict(eh.np_strata(B), **eh.v109_strata(B))
    sets = {k: v for k, v in sets.items() if k in SETS}
    D, infD = dreams_lists(B, S, fork)
    res = {"dreams": dict(eb.judge(B, D, n_boot), **eh.judge_subsets(B, D, sets, n_boot))}
    notes = {"base_file": B.base_file, "n": len(B.mids), "impl_check": check_impl(B, Path(bank_dir)),
             "dreams_thr": round(infD["thr"], 4), "dreams_locked": len(infD["locked"]),
             "dreams_eligible": len(infD["eligible"]), "bases": {}}
    stacked = {}
    for name, spec in SWAPS.items():
        X, fired, st = swap_lists(B, fork, spec)
        XD, infXD = dreams_lists(B, S, X)
        res[name] = dict(eb.judge(B, X, n_boot), **eh.judge_subsets(B, X, sets, n_boot))
        res[name + "+dreams"] = dict(eb.judge(B, XD, n_boot), **eh.judge_subsets(B, XD, sets, n_boot))
        notes["bases"][name] = {
            "swap": st,
            "stack_minus_swap": eh.paired_vs(B, XD, X, sets, n_boot),
            "stack_minus_dreams": eh.paired_vs(B, XD, D, sets, n_boot),
            "additivity": {"swap": res[name]["all"]["delta"], "dreams": res["dreams"]["all"]["delta"],
                           "sum": round(res[name]["all"]["delta"] + res["dreams"]["all"]["delta"], 5),
                           "stack": res[name + "+dreams"]["all"]["delta"]},
            "overlap": overlap(B, fork, X, D, XD, fired, infD, infXD)}
        stacked[name] = XD
    for name, XD in stacked.items():   # each stack minus the pushed swap-dreams arm (swap a15 + DreaMS)
        if name != "swap_a15":
            notes["bases"][name]["stack_minus_swap_a15_dreams"] = eh.paired_vs(B, XD, stacked["swap_a15"], sets, n_boot)
    return {"bank_dir": str(bank_dir), "scores": str(scores_path), "notes": notes, "arms": res}


def _ci(r: dict, k: str = "delta") -> str:
    if not r or not r.get("n"):
        return "-"
    lo, hi = r["ci90"]
    return f"{r[k]:+.4f} [{lo:+.4f}, {hi:+.4f}]"


def markdown(rep: dict) -> str:
    A, N = rep["arms"], rep["notes"]
    out = [(f"Bank {N['n']} molecules, base {N['base_file']}; DreaMS W {DREAMS_W} mlock q {DREAMS_Q} "
            f"(thr on fork lists {N['dreams_thr']}, {N['dreams_locked']} of {N['dreams_eligible']} eligible locked); "
            f"impl check {N['impl_check']}"), "",
           "| arm | vs fork, all | npq | gained / lost | r1 changed |", "|---|---|---|---|---|"]
    for n, r in A.items():
        a = r["all"]
        out.append(f"| {n} | {_ci(a)} | {_ci(r.get('npq') or {})} | +{a['gained']} / -{a['lost']} | {a['r1_changed']} |")
    out += ["", ("| base X | X+DreaMS minus X | npq | minus DreaMS alone | npq | v109_none (X+D minus X) | additivity "
                 "(X, D, X+D sum, stacked) |"), "|---|---|---|---|---|---|---|"]
    for n, b in N["bases"].items():
        s, d = b["stack_minus_swap"], b["stack_minus_dreams"]
        ad = b["additivity"]
        out.append(f"| {n} | {_ci(s['all'], 'diff')} | {_ci(s.get('npq') or {}, 'diff')} | {_ci(d['all'], 'diff')} | "
                   f"{_ci(d.get('npq') or {}, 'diff')} | {_ci(s.get('v109_none') or {}, 'diff')} | "
                   f"{ad['swap']:+.4f}, {ad['dreams']:+.4f}, {ad['sum']:+.4f}, {ad['stack']:+.4f} |")
    out += ["", "| stack | minus swap_a15+dreams (the pushed casmi26-0527-swap-dreams) | npq |", "|---|---|---|"]
    for n, b in N["bases"].items():
        if "stack_minus_swap_a15_dreams" in b:
            v = b["stack_minus_swap_a15_dreams"]
            out.append(f"| {n}+dreams | {_ci(v['all'], 'diff')} | {_ci(v.get('npq') or {}, 'diff')} |")
    out += ["", ("| base X | fired | DreaMS alone also re-leads | locked after swap | swap kept / reverted / "
                 "new leader | top-1 truths on fired lists (fork, swap, DreaMS, stack) | lock flips elsewhere | thr fork / "
                 "post-swap |"), "|---|---|---|---|---|---|---|---|"]
    for n, b in N["bases"].items():
        o = b["overlap"]
        t = o["fired_top1_truths"]
        out.append(f"| {n} | {o['fired']} | {o['fired_and_dreams_alone_r1']} (same new leader "
                   f"{o['same_new_leader']}) | {o['fired_locked_after_swap']} of {o['fired_eligible_for_dreams']} | "
                   f"{o['fired_swap_kept']} / {o['fired_reverted_to_fork_leader']} / {o['fired_new_leader_by_dreams']} | "
                   f"{t['fork']}, {t['swap']}, {t['dreams']}, {t['stack']} | {o['lock_flips_unfired']} | "
                   f"{o['thr_fork_lists']} / {o['thr_post_swap']} |")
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
    out = a.out or (a.bank_dir / "bank_stack_hj.json")
    out.write_text(json.dumps(rep, indent=1))
    md = markdown(rep)
    if a.md:
        a.md.write_text(md)
    print(md)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
