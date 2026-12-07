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


def dreams_lists(B, S: dict, lists: dict, w: float = DREAMS_W, q: float = DREAMS_Q, union: bool = False,
                 lib_tail: bool = False, fams=None, tail_fams=None) -> tuple[dict, dict]:
    """The DreaMS cell on ``lists`` (its final input): eligible = library_max < 0.825 and 2-25 entries; fused with
    ``fams`` (default DreaMS) at W ``w`` each; rank 1 kept where the fork margin on THESE lists >= their q-quantile,
    or (``union``, HJ_MLOCK_V109) where v10 and v9 both score rank 1 highest (hj_cell._hj_v109_agree). ``lib_tail``
    (HJ_LIB_TAIL): library lists of 2-25 entries keep rank 1 and get ranks 2..n by the fusion (``tail_fams``, default
    ``fams``: a control family can be swapped in there)."""
    fams = tuple(fams or (eh.FAMS[0],))
    elig = {m for m, L in lists.items() if B.lm.get(m, 0.0) < eh.LIB_TAU and 2 <= len(L) <= 25}
    fz = eh.fuse_all(lists, elig, S, B.key, fams=fams, w=(w,) * len(fams))
    mg = {m: eh.fork_margin(lists[m], m, B.scores) for m in elig}
    thr = eh.H._hj_quantile(mg.values(), q)
    thr = float("inf") if thr is None else thr
    lock = {m for m in elig if mg[m] >= thr}
    v109 = {m for m in elig if union and m not in lock and eh.H._hj_v109_agree(lists[m], m, B.scores)}
    out = eh.arm_lists(lists, fz, lambda m, v: v[2] if m in lock or m in v109 else v[0])
    tail = set()
    if lib_tail:
        tail = {m for m, L in lists.items() if B.lm.get(m, 0.0) >= eh.LIB_TAU and 2 <= len(L) <= 25}
        tf = tuple(tail_fams or fams)
        for m, v in eh.fuse_all(lists, tail, S, B.key, fams=tf, w=(w,) * len(tf)).items():
            out[m] = v[2]
        assert all(out[m][0] == lists[m][0] for m in tail)
    return out, {"thr": thr, "locked": lock | v109, "v109_only": v109, "eligible": elig, "margins": mg, "tail": tail}


POST = {"b6": (("b", 10, True),),                              # the swap-b arm-b gate alone, cap 10
        "ab6": (("a", 15, False), ("b", 10, True)),             # the swap-b cell as built (arm a re-run + b6 cap 10)
        "ab6_cap15": (("a", 15, False), ("b", 15, True))}       # dose check: b6 cap 15


def _kinds(B, pre: dict, mid_lists: dict, post: dict, fired: dict) -> dict:
    """Post-pass fires by what they do to the RRF's leader: 'revert' (back to the pre-RRF leader), 're-swap' (the
    RRF had changed the leader, the pass picks another), 'new' (the RRF kept the leader)."""
    c = {"revert": 0, "re-swap": 0, "new": 0}
    for m in fired:
        if B.key.get(post[m][0]) == B.key.get(pre[m][0]):
            c["revert"] += 1
        elif B.key.get(mid_lists[m][0]) != B.key.get(pre[m][0]):
            c["re-swap"] += 1
        else:
            c["new"] += 1
    return c


def variants(B, S: dict, sets: dict, n_boot: int, fams=None) -> dict:
    """The 12-09 / 12-10 candidates against swap-dreams (swap a15, then the RRF cell; ``fams`` = its families):
    the built order (swap-b, then RRF), SWAP-LAST (swap a15, RRF, then a post pass: b6 alone, the swap-b cell, or
    b6 at cap 15), LIB-TAIL, the union lock at W 0.5 / 0.25 and the low-dose final-2 stack."""
    fork = {m: B.lists[m] for m in B.mids}
    A0, _, _ = swap_lists(B, fork, SWAPS["swap_a15"])
    ref, _ = dreams_lists(B, S, A0, fams=fams)
    rows = {}

    def add(name, L, fired=None, kinds=None, info=None):
        j = eb.judge(B, L, n_boot)["all"]
        r = {"vs_ref": eh.paired_vs(B, L, ref, sets, n_boot),
             "vs_fork": {k: j[k] for k in ("delta", "ci90", "gained", "lost", "r1_changed")}}
        if fired is not None:
            r["post_fired"] = len(fired)
            r["post_kinds"] = kinds
        if info is not None:
            r["locked"], r["v109_only"], r["tail"] = len(info["locked"]), len(info["v109_only"]), len(info["tail"])
        rows[name] = r

    Xb, _, _ = swap_lists(B, fork, SWAPS["swap_b6"])
    add("built order: swap-b, then RRF (swapb-dreams)", dreams_lists(B, S, Xb, fams=fams)[0])
    for k, spec in POST.items():
        P, f, _ = swap_lists(B, ref, spec)
        add(f"swap-last {k}", P, f, _kinds(B, A0, ref, P, f))
    Dt, it = dreams_lists(B, S, A0, lib_tail=True, fams=fams)
    add("lib-tail", Dt, info=it)
    if "glst" in S:
        Dc, ic = dreams_lists(B, S, A0, lib_tail=True, fams=fams, tail_fams=(eh.GLST,))
        add("lib-tail control (stock GL in the tail)", Dc, info=ic)
    P, f, _ = swap_lists(B, Dt, POST["ab6"])
    add("swap-last ab6 + lib-tail (dreams-swapb-last)", P, f, _kinds(B, A0, Dt, P, f))
    for w in (0.5, 0.25):
        Du, iu = dreams_lists(B, S, A0, w=w, union=True, fams=fams)
        add(f"W {w} union lock", Du, info=iu)
    Dl, il = dreams_lists(B, S, A0, w=0.25, union=True, lib_tail=True, fams=fams)
    add("W 0.25 union + lib-tail", Dl, info=il)
    P, f, _ = swap_lists(B, Dl, POST["ab6"])
    add("lo: W 0.25 union + lib-tail + swap-last ab6 (dreams-swapb-last-lo)", P, f, _kinds(B, A0, Dl, P, f))
    repro = {}
    for w in (0.5, 0.25):   # on the fork's own lists (no swap) against the fork, as docs/FABLE_NEXT_1207.md 4a
        Du, iu = dreams_lists(B, S, fork, w=w, union=True, fams=fams)
        j = eb.judge(B, Du, n_boot)["all"]
        repro[f"W {w} union, fork lists, vs fork"] = {k: j[k] for k in ("delta", "ci90", "gained", "lost")}
        repro[f"W {w} union, fork lists, vs fork"]["locked"] = len(iu["locked"])
    return {"ref": "swap_a15 + RRF (swap-dreams)", "fams": [f for f, _ in (fams or (eh.FAMS[0],))], "rows": rows,
            "repro_fork_lists": repro}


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


def run(bank_dir: Path, scores_path: Path, bank: str = "auto", n_boot: int = 5000, ext: dict | None = None) -> dict:
    B = eb.load_bank(bank_dir, bank)
    S = eh.load_scores(scores_path)
    for name, path in (ext or {}).items():
        eh.add_ext(S, name, Path(path))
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
    notes["variants"] = variants(B, S, sets, n_boot)
    gf = eh.glft_family(S)
    if gf is not None:   # primary 4's families (--ext gf0 / gf1): the same candidates on its lists
        notes["variants_glft"] = variants(B, S, sets, n_boot, fams=(eh.FAMS[0], gf))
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
    for key in ("variants", "variants_glft"):
        V = N.get(key)
        if not V:
            continue
        out += ["", f"Candidates vs {V['ref']} (families {', '.join(V['fams'])}):", "",
                ("| arm | vs swap-dreams (90% CI) | rank 1 +/- | npq | vs fork | post-pass fires (revert / re-swap / "
                 "new) | locked (v109 only), tail |"), "|---|---|---|---|---|---|---|"]
        for n_, r in V["rows"].items():
            a, q, f = r["vs_ref"]["all"], r["vs_ref"].get("npq") or {}, r["vs_fork"]
            pf = (f"{r['post_fired']} ({r['post_kinds']['revert']} / {r['post_kinds']['re-swap']} / "
                  f"{r['post_kinds']['new']})") if "post_fired" in r else "-"
            lk = f"{r['locked']} ({r['v109_only']}), {r['tail']}" if "locked" in r else "-"
            out.append(f"| {n_} | {_ci(a, 'diff')} | +{a['arm_only_top1']} / -{a['ctl_only_top1']} | "
                       f"{_ci(q, 'diff')} | {f['delta']:+.4f} (+{f['gained']} / -{f['lost']}) | {pf} | {lk} |")
        for n_, r in V["repro_fork_lists"].items():
            out.append(f"- {n_}: {r['delta']:+.4f} [{r['ci90'][0]:+.4f}, {r['ci90'][1]:+.4f}], +{r['gained']} / "
                       f"-{r['lost']}, locked {r['locked']}")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bank_dir", type=Path)
    ap.add_argument("scores", type=Path)
    ap.add_argument("--bank", choices=("auto", "v1", "np"), default="auto")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--md", type=Path, default=None)
    ap.add_argument("--ext", action="append", default=[],
                    help="NAME=PATH (eval_bank_hj --ext): glst = stock GLACIER (the LIB-TAIL control), gf0 / gf1 = "
                         "GLACIER-ft folds (adds the primary-4 versions of the variants)")
    a = ap.parse_args(argv)
    ext = {}
    for e in a.ext:
        k, _, v = e.partition("=")
        if not k or not v:
            ap.error(f"--ext {e!r}: NAME=PATH")
        ext[k] = v
    rep = run(a.bank_dir, a.scores, a.bank, a.boot, ext)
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
