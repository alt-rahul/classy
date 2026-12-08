"""W15 NP-JUDGE: the pre-registered read of the bank-np run (docs/W15_NP_JUDGE.md, sections 2 and 3).

The rules were committed in the doc before any bank-np result existed. This file copies them and does not tune them:
- RULE_LABEL: the section 2.2 labels;
- P4R: the section 3 rule (W16's, docs/FABLE_COMPUTE_1208.md 3.1).

Usage::

    python scripts/eval_bank_np.py subsets
    python scripts/eval_bank_np.py run OUT_DIR HJ_SCORES [--glft-dir data/processed/glft/banknp] [--boot 5000]
        [--json OUT.json] [--md OUT.md]

``subsets`` writes the run subset (222 molecules, monoisotopic mass <= 600 Da) and the P4R honest subset (identity
folds 0 and 1 of the run) as bank directories under data/processed/bank_np/.

``run`` evaluates OUT_DIR (the fetched casmi26-0527-bank-np output) with the DreaMS scores HJ_SCORES
(hj_bank_scores.parquet of the w2-hjbank-np-cpu kernel). It uses:
- eval_stack_hj.run for C1-C5;
- a paired swap-base control for C6;
- the stage snapshots for the per-stage table;
- eval_bank_hj.run on the honest subset for P4R, when the GLACIER files are present.

The ext-ref truths are kept (keep_ext_ref=True): the kernel masks them.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_bank_all as eb  # noqa: E402
import eval_bank_hj as eh  # noqa: E402
import eval_stack_hj as es  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NP_DIR = ROOT / "data" / "processed" / "bank_np"
RUN_DIR = NP_DIR / "run222"
HONEST_DIR = NP_DIR / "honest95"
FOLDS = ROOT / "data" / "external" / "dmitriigluzdov_identity_folds" / "structures.parquet"
MAX_MASS = 600.0                       # = scripts/make_bank_np.py MAX_MASS
N_RUN, N_HONEST = 222, 95
GLFT_DIR = ROOT / "data" / "processed" / "glft" / "banknp"
KEEP_EXT_REF = True                    # the kernel masks the ext-ref truths (section 1.3); False only for the v1 replay test

# section 2.2 (committed before results): PASS / HARM / NEUTRAL
RULE_LABEL = {"harm_lost_min": 3, "harm_lost_ratio": 2.0}
# section 3 (W16 3.1, committed before results)
P4R = {"vs_glst_min": 0.010, "vs_glst_ci_lo_gt": 0.0, "vs_d_min": 0.010, "vs_d_ci_lo_ge": -0.002, "lost_frac": 1 / 3}

# stage snapshots in execution order (first writer cell of the bank-np notebook), then the kernel's own tail
STAGES = (("submission_baseline0465.csv", 9), ("submission_control_V2.csv", 11),
          ("submission_before_mass_lead.csv", 15), ("submission_pre_n1c.csv", 16),
          ("submission_pre_n1c_dl1.csv", 17), ("submission_pre_dualsync.csv", 18),
          ("submission_pre_apex_extlib.csv", 19), ("submission_pre_p5tail.csv", 20),
          ("submission_pre_fr325.csv", 21), ("submission_pre_aprior.csv", 22), ("submission_pre_uniq.csv", 23),
          ("submission_pre_npx.csv", 24), ("submission_pre_npf.csv", 25), ("submission_pre_e180x.csv", 26),
          ("submission_before_vt.csv", 35), ("submission_before_agree.csv", 36), ("submission_pre_overlay.csv", 37),
          ("submission_pre_e160.csv", 38), ("submission_pre_strat.csv", 40), ("submission_pre_rrf.csv", 41),
          ("bank_lists_fork.csv", 43), ("submission_pre_nlc.csv", 44), ("bank_lists_nlc.csv", 45),
          ("submission_pre_c2probe.csv", 46), ("bank_lists_final.csv", 46))


def say(msg: str) -> None:
    print(msg, flush=True)


# --- subsets -----------------------------------------------------------------------------------------------------

def subsets() -> dict:
    import pandas as pd
    t = pd.read_parquet(NP_DIR / "bank_truth.parquet")
    te = pd.read_parquet(NP_DIR / "bank_test.parquet")
    S = pd.read_parquet(FOLDS, columns=["inchikey14", "fold_identity"])
    fold = dict(zip(S.inchikey14.astype(str).str[:14], S.fold_identity.astype(int)))
    t = t.assign(fold=[fold.get(str(k), -1) for k in t.ik14])
    run = t[t.mono_mass <= MAX_MASS]
    honest = run[run.fold.isin((0, 1))]
    assert (len(run), len(honest)) == (N_RUN, N_HONEST), (len(run), len(honest))
    out = {}
    for d, tt in ((RUN_DIR, run), (HONEST_DIR, honest)):
        d.mkdir(parents=True, exist_ok=True)
        ids = set(tt.molecule_id.astype(str))
        tt.to_parquet(d / "bank_truth.parquet", index=False)
        te[te.molecule_id.astype(str).isin(ids)].to_parquet(d / "bank_test.parquet", index=False)
        out[d.name] = {"molecules": len(tt), "folds": {str(k): int(v) for k, v in tt.fold.value_counts().items()}}
    say(f"subsets: {out}")
    return out


def _use(d: Path) -> None:
    """Point the eval scripts' 'np' bank at ``d`` and keep the ext-ref truths (masked in the kernel)."""
    eb.BANK_DIRS["np"] = d
    if not getattr(eb.load_bank, "_w15", False):
        orig = eb.load_bank

        def load_bank(d_, bank="auto", *a, **k):
            k.setdefault("keep_ext_ref", KEEP_EXT_REF)
            return orig(d_, bank, *a, **k)
        load_bank._w15 = True
        eb.load_bank = load_bank


# --- labels ------------------------------------------------------------------------------------------------------

def label(diff: float, ci: list, gained: int, lost: int) -> str:
    if diff > 0 and ci[0] > 0 and lost <= gained:
        return "PASS"
    if ci[1] < 0 or (lost >= RULE_LABEL["harm_lost_min"] and lost > RULE_LABEL["harm_lost_ratio"] * gained):
        return "HARM"
    return "NEUTRAL"


def _row(name: str, ref: str, x: dict, info: bool = False) -> dict:
    """Uniform row from a judge() split (delta, gained, lost) or a paired_vs() split (diff, arm/ctl-only top 1)."""
    if "diff" in x:
        d, g, lo = x["diff"], x["arm_only_top1"], x["ctl_only_top1"]
    else:
        d, g, lo = x["delta"], x["gained"], x["lost"]
    return {"comparison": name, "reference": ref, "n": x["n"], "delta": d, "ci90": x["ci90"], "gained": g,
            "lost": lo, "label": ("info: " if info else "") + label(d, x["ci90"], g, lo)}


# --- per-stage table ---------------------------------------------------------------------------------------------

def stage_table(B, offline: dict) -> list[dict]:
    rows, prev, prev_f = [], None, None
    seq = [(f, c, (B.layers.get(f) or (B.lists if f == B.base_file else None))) for f, c in STAGES]
    seq += [(n, "offline", L) for n, L in offline.items()]
    for f, cell, L in seq:
        if not L:
            continue
        ms = [m for m in B.mids if m in L]
        rr = {m: eb.rr(B, L[m], m) for m in ms}
        top25 = {m for m in ms if rr[m] > 0}
        top1 = {m for m in ms if rr[m] == 1.0}
        r = {"stage": f, "cell": cell, "n": len(ms), "top25": len(top25), "top1": len(top1),
             "mrr": round(sum(rr.values()) / max(1, len(ms)), 4)}
        if prev is not None:
            p25, p1 = prev
            r.update(left25=len(p25 - top25), entered25=len(top25 - p25), lost1=len(p1 - top1), gained1=len(top1 - p1),
                     since=prev_f)
        rows.append(r)
        prev, prev_f = (top25, top1), f
    return rows


def never_listed(B) -> dict:
    seen = {m: set() for m in B.mids}
    for L in [B.lists] + list(B.layers.values()):
        for m in B.mids:
            seen[m] |= {B.key.get(s) for s in L.get(m, [])}
    no_list = [m for m in B.mids if B.tkey[m] not in seen[m]]
    return {"never_in_any_list": len(no_list),
            "of_which_in_frozen_pool": sum(1 for m in no_list if B.tkey[m] in B.pool.get(m, set())),
            "frozen_pool_known": sum(1 for m in B.mids if B.pool.get(m))}


def dup_lists(L: dict, B) -> int:
    n = 0
    for c in L.values():
        k = [B.key.get(s) for s in c[:25] if B.key.get(s)]
        n += len(k) != len(set(k))
    return n


def lock_behaviour(B, info: dict) -> dict:
    elig, lock = info["eligible"], info["locked"]
    top1 = lambda ms: round(sum(eb.rr(B, B.lists[m], m) == 1.0 for m in ms) / len(ms), 3) if ms else None
    return {"eligible": len(elig), "locked": len(lock), "fork_top1_locked": top1(sorted(lock)),
            "fork_top1_unlocked": top1(sorted(elig - lock)), "threshold": round(info["thr"], 4)}


# --- P4R ---------------------------------------------------------------------------------------------------------

def honest_glft(glft_dir: Path) -> Path:
    """One GLACIER-ft column: the fold-0 file on identity fold 0, the fold-1 file on fold 1, nothing else."""
    import pandas as pd
    t = pd.read_parquet(HONEST_DIR / "bank_truth.parquet")
    f = dict(zip(t.molecule_id.astype(str), t.fold))
    a = pd.read_parquet(glft_dir / "glbank_gl_ft0.parquet")
    b = pd.read_parquet(glft_dir / "glbank_gl_ft.parquet")
    h = pd.concat([a[a.molecule_id.astype(str).map(f) == 0], b[b.molecule_id.astype(str).map(f) == 1]],
                  ignore_index=True)
    p = glft_dir / "glbank_gl_ft_honest.parquet"
    h.to_parquet(p, index=False)
    say(f"honest GLACIER-ft: {len(h)} rows, {h.molecule_id.nunique()} molecules -> {p}")
    return p


def p4r(out_dir: Path, hj: Path, glft_dir: Path, n_boot: int) -> dict:
    glst = glft_dir / "glbank_gl_stock.parquet"
    res = {}
    for subset, d, ext in (("honest", HONEST_DIR, {"gf0": honest_glft(glft_dir), "glst": glst}),
                           ("all (information)", RUN_DIR, {"gf0": glft_dir / "glbank_gl_ft0.parquet",
                                                           "gf1": glft_dir / "glbank_gl_ft.parquet", "glst": glst})):
        _use(d)
        old = dict(eh.CONTROLS)
        out = {}
        try:
            for ref in ("ctl_dreams_glst_w05_mlock50", "hj_dreams_w05_mlock50"):
                eh.CONTROLS.clear()
                eh.CONTROLS["hj_dreams_glft_w05_mlock50"] = ref
                rep = eh.run(out_dir, hj, "np", n_boot, ext)
                out[ref] = rep["notes"]["vs_control"]["hj_dreams_glft_w05_mlock50"]
                out.setdefault("glft_active_lists", rep["notes"].get("glft_active_lists"))
        finally:
            eh.CONTROLS.clear()
            eh.CONTROLS.update(old)
        g, dd = out["ctl_dreams_glst_w05_mlock50"]["all"], out["hj_dreams_w05_mlock50"]["all"]
        ok1 = g["diff"] >= P4R["vs_glst_min"] and g["ci90"][0] > P4R["vs_glst_ci_lo_gt"]
        ok2 = dd["diff"] >= P4R["vs_d_min"] and dd["ci90"][0] >= P4R["vs_d_ci_lo_ge"]
        ok3 = dd["ctl_only_top1"] <= P4R["lost_frac"] * dd["arm_only_top1"]
        out["rule"] = {"vs_glst": ok1, "vs_d": ok2, "rank1": ok3,
                       "verdict": ("PASS" if ok1 and ok2 and ok3 else "FAIL") if subset == "honest" else "information"}
        res[subset] = out
    return res


# --- run ---------------------------------------------------------------------------------------------------------

def run(out_dir: Path, hj: Path, glft_dir: Path = GLFT_DIR, n_boot: int = 5000) -> dict:
    _use(RUN_DIR)
    glst = glft_dir / "glbank_gl_stock.parquet"
    ext = {"glst": glst} if glst.is_file() else {}
    rep = es.run(out_dir, hj, "np", n_boot, ext)
    a, nb = rep["arms"], rep["notes"]
    v = nb["variants"]["rows"]
    rows = [_row("C1 swap", "fork", a["swap_a15"]["all"]),
            _row("C2 swap-dreams", "swap", nb["bases"]["swap_a15"]["stack_minus_swap"]["all"]),
            _row("C3 SWAP-LAST ab6 + LIB-TAIL", "swap-dreams",
                 v["swap-last ab6 + lib-tail (dreams-swapb-last)"]["vs_ref"]["all"]),
            _row("C4 W 0.5 union lock", "swap-dreams (mlock)", v["W 0.5 union lock"]["vs_ref"]["all"]),
            _row("C5 DreaMS alone", "fork", a["dreams"]["all"], info=True)]
    B = eb.load_bank(out_dir, "np")
    S = eh.load_scores(hj)
    fork = {m: B.lists[m] for m in B.mids}
    X, _, _ = es.swap_lists(B, fork, es.SWAPS["swap_a15"])
    XD, _ = es.dreams_lists(B, S, X)
    Dt, _ = es.dreams_lists(B, S, X, lib_tail=True)
    P, _, _ = es.swap_lists(B, Dt, es.POST["ab6"])
    if ext:
        eh.add_ext(S, "glst", glst)
        XC, _ = es.dreams_lists(B, S, X, fams=(eh.GLST,))
        rows.append(_row("C6 swap-dreams", "stock-GL control (swap base)", eh.paired_vs(B, XD, XC, {}, n_boot)["all"],
                         info=True))
    _, infD = es.dreams_lists(B, S, fork)
    splits = {}
    t = __import__("pandas").read_parquet(B.truth_path)
    t = t[t.molecule_id.astype(str).isin(set(B.mids))]
    neg = set(__import__("pandas").read_parquet(B.test_path).groupby("molecule_id").ionization_mode
              .agg(lambda s: set(s) == {"negative"}).pipe(lambda s: s[s].index.astype(str)))
    sets = {"test mass 246-439": set(t.molecule_id[(t.mono_mass >= 246) & (t.mono_mass <= 439)].astype(str)),
            "negative only": neg & set(B.mids),
            **{name: set(t.molecule_id[t[c].fillna(False).astype(bool)].astype(str))
               for name, c in (("GNPS-full held", "ext_gnps_full"), ("ext-ref held", "ext_knowledge_ext_ref"))
               if c in t.columns}}
    for name, L, ref in (("C1", X, fork), ("C2", XD, X), ("C3", P, XD)):
        splits[name] = {k: {kk: vv for kk, vv in x.items() if kk in ("n", "diff", "ci90", "arm_only_top1",
                                                                       "ctl_only_top1")}
                        for k, x in eh.paired_vs(B, L, ref, sets, n_boot).items()}
    res = {"n": len(B.mids), "base_file": B.base_file, "rows": rows, "splits": splits,
           "stages": stage_table(B, {"offline: swap_a15": X, "offline: swap-dreams": XD,
                                     "offline: + LIB-TAIL": Dt, "offline: + SWAP-LAST ab6": P}),
           "never_listed": never_listed(B), "lock_fork_lists": lock_behaviour(B, infD),
           "fix3_dup_lists": {"fork": dup_lists(fork, B),
                              "final": dup_lists(B.layers.get("bank_lists_final.csv") or {}, B)},
           "stack_report": rep}
    if (glft_dir / "glbank_gl_ft0.parquet").is_file() and (glft_dir / "glbank_gl_ft.parquet").is_file() and ext:
        res["p4r"] = p4r(out_dir, hj, glft_dir, n_boot)
    return res


def markdown(r: dict) -> str:
    out = [f"n {r['n']} (base file {r['base_file']})", "",
           "| comparison | reference | n | delta | 90% CI | rank 1 gained / lost | label |", "|---|---|---|---|---|---|---|"]
    for x in r["rows"]:
        out.append(f"| {x['comparison']} | {x['reference']} | {x['n']} | {x['delta']:+.4f} | "
                   f"[{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] | +{x['gained']} / -{x['lost']} | {x['label']} |")
    out += ["", "Splits (information): " + "; ".join(
        f"{c} {k} n {x['n']} {x.get('diff', 0):+.4f}" + (f" [{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}]"
                                                          f" +{x['arm_only_top1']}/-{x['ctl_only_top1']}" if x.get("n") else "")
        for c, sp in r["splits"].items() for k, x in sp.items() if k != "all"), "",
        "Each row: the snapshot, then the change since the previous snapshot (made by the cells between them).", "",
        "| stage snapshot | cell | n | top 25 | top 1 | MRR | left / entered top 25 | lost / gained rank 1 |",
        "|---|---|---|---|---|---|---|---|"]
    for s in r["stages"]:
        tr = (f"{s['left25']} / {s['entered25']} | {s['lost1']} / {s['gained1']}" if "left25" in s else "- | -")
        out.append(f"| {s['stage']} | {s['cell']} | {s['n']} | {s['top25']} | {s['top1']} | {s['mrr']:.4f} | {tr} |")
    out += ["", f"Never listed: {r['never_listed']}. Lock on the fork lists: {r['lock_fork_lists']}. "
            f"Fix 3, lists with a repeated metric key: {r['fix3_dup_lists']}."]
    if "p4r" in r:
        out += ["", "| P4R subset | comparison | n | diff | 90% CI | rank 1 gained / lost | rule |", "|---|---|---|---|---|---|---|"]
        for sub, o in r["p4r"].items():
            for ref in ("ctl_dreams_glst_w05_mlock50", "hj_dreams_w05_mlock50"):
                x = o[ref]["all"]
                out.append(f"| {sub} | (D + GLft) minus {ref} | {x['n']} | {x['diff']:+.4f} | "
                           f"[{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] | +{x['arm_only_top1']} / -{x['ctl_only_top1']} | "
                           f"{o['rule']} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("subsets")
    r = sub.add_parser("run")
    r.add_argument("out_dir", type=Path)
    r.add_argument("scores", type=Path)
    r.add_argument("--glft-dir", type=Path, default=GLFT_DIR)
    r.add_argument("--boot", type=int, default=5000)
    r.add_argument("--json", type=Path, default=None)
    r.add_argument("--md", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "subsets":
        subsets()
        return 0
    res = run(a.out_dir, a.scores, a.glft_dir, a.boot)
    md = markdown(res)
    print(md)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))
    if a.md:
        a.md.write_text(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
