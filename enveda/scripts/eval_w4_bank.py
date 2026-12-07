"""W4 bank evaluation (offline): scorer strength and RRF gain on the labelled bank.

Reads the output of the bank kernel (scripts/make_rrf_bank.py fetch -> dist/kaggle/output/casmi26-0527-bank_<tag>)
and the bank truth (data/processed/bank/bank_truth.parquet), and reports:

1. the fork's own MRR@25 on the bank (submission_pre_rrf.csv = the fork's final lists, RRF_MODE='off'), recall@25,
   per group (lib = library_max >= 0.825, weak = cell 37's _weak_group, nonweak = the rest);
2. in-list MRR and top-1 of every scorer (v10, v9, cp, v11, ice, gl, plus any --extra-scores) and of the two W4
   families, on the molecules whose answer is in the final list and where the scorer / family is active, next to
   the base order's MRR and top-1 on the same molecules (a scorer's list order = the RRF cell's own family rank
   with that scorer alone: z of the score, missing candidates at the median rank, ties by base order);
3. the MRR gain of W4-a (non-weak non-library lists, gated leader) and of ungated RRF (non-weak, rank 1 free),
   plus the 'all' mode for reference, at K = 10 and W in {0.3, 0.5, 1}, with leader moves won / lost, molecules
   improved / worsened and a paired bootstrap 95% interval of the delta. The reranking is the RRF cell's own code
   (scripts/rrf_cell.py _rrf_list), as the scoring rerun runs it (no commit exercise: library lists untouched).

CAVEAT: 392 of the 400 bank molecules are drug-like Enveda-180 structures, so these numbers are an upper bound on
the scorers' strength for natural products.

Usage::

    python scripts/eval_w4_bank.py dist/kaggle/output/casmi26-0527-bank_v1
    python scripts/eval_w4_bank.py DIR --extra-scores DIR/w4_glft.json --families "fwd=v10,v9,ice,gl,glft;x=v11,cp"

Writes DIR/w4_bank_eval.json and prints the tables.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi.metric import mkeys  # noqa: E402

BANK = ROOT / "data" / "processed" / "bank"
SCORE_FILES = ("w4_scores.json", "w4_icegl.json")
GROUPS = ("lib", "weak", "nonweak")
# mode -> group -> rank-1 policy, as rrf_cell._RRF_POLICY in the scoring rerun
MODES = {"w4a": {"nonweak": "gate"}, "nonweak": {"nonweak": "free"}, "all": {"nonweak": "free", "weak": "free"}}


def load_rrf():
    spec = importlib.util.spec_from_file_location("rrf_cell_eval", ROOT / "scripts" / "rrf_cell.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_lists(path: Path) -> dict[str, list[str]]:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(s).split(";") if t] for m, s in zip(df.iloc[:, 0], df.iloc[:, 1])}


def read_first(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return dict(zip(df.iloc[:, 0].astype(str), df.iloc[:, 1]))


def library_max(d: Path) -> dict[str, float]:
    ev = pd.read_parquet(d / "frozen_candidate_evidence.parquet", columns=["molecule_id", "library_max"])
    return {str(m): float(v) for m, v in ev.groupby("molecule_id").library_max.max().items()}


def weak_group(d: Path, test_path: Path, lm: dict[str, float], final: dict[str, str], tau: float) -> set[str]:
    """Cell 37's _weak_group on the fetched files (submission.csv there = the final lists = submission_pre_rrf)."""
    test = pd.read_parquet(test_path, columns=["molecule_id", "ionization_mode"])
    pos = (test.assign(p=test.ionization_mode.astype(str).str.lower().str.startswith("pos"))
           .groupby("molecule_id").p.all().to_dict())
    pr, cur = read_first(d / "submission_pre_apex_extlib.csv"), read_first(d / "submission_pre_uniq.csv")
    ref = read_first(d / "submission_before_vt.csv")
    r1 = lambda s: s.split(";")[0]  # noqa: E731
    weak = set()
    for m, x in final.items():
        x0 = ref.get(m, x)
        if not lm.get(m, 0.0) >= tau and r1(pr.get(m, x0)) == r1(cur.get(m, x0)) and bool(pos.get(m, False)):
            weak.add(m)
    return weak


def load_scores(d: Path, extra: list[str]) -> dict[str, dict[str, dict]]:
    scores: dict[str, dict[str, dict]] = {}
    for p in [d / f for f in SCORE_FILES] + [Path(e) for e in extra]:
        with open(p, encoding="utf-8") as fh:
            for nm, v in json.load(fh).items():
                scores[str(nm)] = {str(m): x for m, x in v.items() if isinstance(x, dict)}
    return scores


def parse_families(s: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    out = []
    for part in s.split(";"):
        name, members = part.split("=")
        out.append((name.strip(), tuple(x.strip() for x in members.split(",") if x.strip())))
    return tuple(out)


def truth_index(keys: list[str | None], tkey: str | None) -> list[int]:
    return [i for i, k in enumerate(keys) if tkey is not None and k == tkey]


def rr_of(keys: list[str | None], tkey: str | None) -> float:
    hit = truth_index(keys[:25], tkey)
    return 1.0 / (hit[0] + 1) if hit else 0.0


def boot_ci(diffs: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float]:
    if not diffs:
        return (0.0, 0.0)
    rng = random.Random(seed)
    k = len(diffs)
    ms = sorted(sum(diffs[rng.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dir", type=Path, help="fetched bank kernel output")
    ap.add_argument("--truth", type=Path, default=BANK / "bank_truth.parquet")
    ap.add_argument("--test", type=Path, default=BANK / "bank_test.parquet")
    ap.add_argument("--extra-scores", action="append", default=[], help="extra score json {name: {mid: {smi: x}}}")
    ap.add_argument("--families", default=None, help='e.g. "fwd=v10,v9,ice,gl;x=v11,cp" (default: the cell\'s)')
    ap.add_argument("--k", type=float, default=10.0)
    ap.add_argument("--ws", default="0.3,0.5,1")
    ap.add_argument("--n-jobs", type=int, default=4)
    ap.add_argument("--wtr-ws", default="0.5,1,1.5", help="WTR weights for the weak-tail section")
    ap.add_argument("--no-weak-tail", action="store_true")
    a = ap.parse_args(argv)

    R = load_rrf()
    d = a.dir
    tau = float(R.RRF_DEFAULTS["RRF_LIB_TAU"])
    gate_pos = tuple(R.RRF_DEFAULTS["RRF_GATE_POS"])
    fams = parse_families(a.families) if a.families else tuple(R.RRF_DEFAULTS["RRF_FAMILIES"])
    final = read_lists(d / "submission_pre_rrf.csv")
    final_raw = read_first(d / "submission_pre_rrf.csv")
    lm = library_max(d)
    weak = weak_group(d, a.test, lm, final_raw, tau)
    scores = load_scores(d, a.extra_scores)
    truth_df = pd.read_parquet(a.truth)
    truth = dict(zip(truth_df.molecule_id.astype(str), truth_df.smiles))
    missing_ids = sorted(set(truth) - set(final))
    assert not missing_ids, f"{len(missing_ids)} truth ids missing from the lists"

    top25 = {}
    if (d / "w4_lists.json").is_file():
        top25 = {str(m): list(v) for m, v in json.loads((d / "w4_lists.json").read_text())["top25"].items()}
    smi = sorted({s for v in final.values() for s in v} | {s for v in top25.values() for s in v}
                 | set(truth.values()))
    key = dict(zip(smi, mkeys(smi, n_jobs=a.n_jobs)))
    ik_col = dict(zip(truth_df.molecule_id.astype(str), truth_df.ik14))
    tkey = {m: key.get(s) or ik_col.get(m) for m, s in truth.items()}
    grp = {m: ("lib" if lm.get(m, 0.0) >= tau else ("weak" if m in weak else "nonweak")) for m in truth}
    mids = sorted(truth)
    keys_of = {m: [key.get(s) for s in final[m]] for m in mids}
    base_rr = {m: rr_of(keys_of[m], tkey[m]) for m in mids}

    rep: dict = {"dir": str(d), "n": len(mids), "k": a.k, "families": [[f, list(x)] for f, x in fams],
                 "caveat": "392 of 400 bank molecules are drug-like Enveda-180: an upper bound for NPs"}
    # 1. the fork on the bank
    fork = {}
    for g in ("all",) + GROUPS:
        ms = [m for m in mids if g == "all" or grp[m] == g]
        fork[g] = {"n": len(ms), "mrr": sum(base_rr[m] for m in ms) / max(1, len(ms)),
                   "top1": sum(base_rr[m] == 1.0 for m in ms) / max(1, len(ms)),
                   "recall25": sum(base_rr[m] > 0 for m in ms) / max(1, len(ms))}
        if top25:
            fork[g]["recall_top25_seen"] = sum(bool(truth_index([key.get(s) for s in top25.get(m, [])][:25], tkey[m]))
                                               for m in ms) / max(1, len(ms))
    rep["fork"] = fork

    # 2. scorers and families, in-list
    units = [(nm, (nm,)) for nm in sorted(scores)] + [(f"FAM:{f}", tuple(x)) for f, x in fams]
    inlist = [m for m in mids if base_rr[m] > 0]
    sc_rep = {}
    for name, members in units:
        row = {}
        for g in ("all",) + GROUPS:
            ms = [m for m in inlist if g == "all" or grp[m] == g]
            n_act, rr_s, rr_b, t1_s, t1_b = 0, 0.0, 0.0, 0, 0
            for m in ms:
                ranks = R._rrf_family_ranks(final[m], [(scores.get(nm) or {}).get(m) for nm in members])
                if ranks is None:
                    continue
                n_act += 1
                hits = truth_index(keys_of[m], tkey[m])
                r = min(ranks[i] for i in hits)
                rr_s += 1.0 / r
                t1_s += r == 1.0
                rr_b += base_rr[m]
                t1_b += base_rr[m] == 1.0
            row[g] = {"n_inlist": len(ms), "n_active": n_act,
                      "mrr": rr_s / n_act if n_act else None, "top1": t1_s / n_act if n_act else None,
                      "base_mrr": rr_b / n_act if n_act else None, "base_top1": t1_b / n_act if n_act else None}
        sc_rep[name] = row
    rep["scorers_inlist"] = sc_rep

    # 3. RRF arms
    arms = {}
    for mode, pol in MODES.items():
        for w in [float(x) for x in a.ws.split(",")]:
            new_rr, cnt = {}, {"reordered": 0, "leader_changed": 0, "leader_won": 0, "leader_lost": 0, "gate": 0}
            for m in mids:
                p, cands = pol.get(grp[m]), final[m]
                if p is None or len(cands) < 2 or len(cands) > 25:
                    new_rr[m] = base_rr[m]
                    continue
                out, info = R._rrf_list(cands, m, scores, fams, a.k, w, p, gate_pos)
                new_rr[m] = rr_of([key.get(s) for s in out], tkey[m])
                cnt["reordered"] += out != cands
                cnt["gate"] += bool(info["gate"])
                if out[0] != cands[0]:
                    cnt["leader_changed"] += 1
                    cnt["leader_won"] += new_rr[m] == 1.0
                    cnt["leader_lost"] += base_rr[m] == 1.0
            diffs = [new_rr[m] - base_rr[m] for m in mids]
            ng = [m for m in mids if grp[m] == "nonweak"]
            wk = [m for m in mids if grp[m] == "weak"]
            arms[f"{mode}@w{w:g}"] = {
                "mrr": sum(new_rr.values()) / len(mids), "delta": sum(diffs) / len(mids),
                "delta_ci95": boot_ci(diffs), "improved": sum(x > 1e-12 for x in diffs),
                "worsened": sum(x < -1e-12 for x in diffs),
                "delta_nonweak": sum(new_rr[m] - base_rr[m] for m in ng) / max(1, len(ng)),
                "delta_weak": sum(new_rr[m] - base_rr[m] for m in wk) / max(1, len(wk)),
                **cnt}
    rep["rrf"] = arms

    # 4. weak tail (docs/FABLE_LEVERS_1207C.md 10.3): WTR alone, NLC alone, NLC then WTR, on the weak lists
    if not a.no_weak_tail:
        rep["weak_tail"] = weak_tail(a, d, mids, grp, final, lm, scores, fams, key, tkey, base_rr)

    out = d / "w4_bank_eval.json"
    out.write_text(json.dumps(rep, indent=1, default=float) + "\n")
    f = lambda x: "  -  " if x is None else f"{x:.4f}"  # noqa: E731
    print(f"bank eval: {d}  n={len(mids)}  groups " + ", ".join(f"{g}={fork[g]['n']}" for g in GROUPS))
    print("fork:   " + "  ".join(f"{g}: MRR {fork[g]['mrr']:.4f} top1 {fork[g]['top1']:.3f} rec25 "
                                 f"{fork[g]['recall25']:.3f}" for g in ("all",) + GROUPS))
    print(f"{'scorer':12s} {'group':8s} {'n_act':>6s} {'MRR':>7s} {'top1':>7s} {'baseMRR':>8s} {'baseT1':>7s}")
    for name, row in sc_rep.items():
        for g in ("all", "nonweak"):
            r = row[g]
            print(f"{name:12s} {g:8s} {r['n_active']:6d} {f(r['mrr']):>7s} {f(r['top1']):>7s} "
                  f"{f(r['base_mrr']):>8s} {f(r['base_top1']):>7s}")
    print(f"{'arm':14s} {'MRR':>7s} {'delta':>8s} {'ci95':>19s} {'dNW':>8s} {'+/-':>7s} {'reord':>5s} "
          f"{'lead':>4s} {'won':>3s} {'lost':>4s} {'gate':>4s}")
    for name, r in arms.items():
        ci = f"[{r['delta_ci95'][0]:+.4f},{r['delta_ci95'][1]:+.4f}]"
        print(f"{name:14s} {r['mrr']:7.4f} {r['delta']:+8.4f} {ci:>19s} {r['delta_nonweak']:+8.4f} "
              f"{r['improved']:3d}/{r['worsened']:<3d} {r['reordered']:5d} {r['leader_changed']:4d} "
              f"{r['leader_won']:3d} {r['leader_lost']:4d} {r['gate']:4d}")
    for name, r in (rep.get("weak_tail") or {}).items():
        if name == "coverage":
            print("weak-list score coverage:", r)
            continue
        ci = f"[{r['delta_ci95'][0]:+.4f},{r['delta_ci95'][1]:+.4f}]"
        print(f"{name:16s} weak n={r['n']:3d} MRR {r['mrr']:.4f} delta {r['delta']:+.4f} {ci} "
              f"+/- {r['improved']}/{r['worsened']} changed {r['changed']} rank1 changed {r['rank1_changed']}")
    print(f"wrote {out}")
    return 0


def weak_tail(a, d, mids, grp, final, lm, scores, fams, key, tkey, base_rr) -> dict:
    """WTR (scripts/wtr_cell.py) alone, NLC (scripts/nlc_cell.py, its own library_max < 0.50 gate) alone, and NLC
    then WTR, as the cells run in the scoring rerun; MRR over the weak group (the lists WTR may touch)."""
    W = _load_cell("wtr_cell_eval", "wtr_cell.py")
    N = _load_cell("nlc_cell_eval", "nlc_cell.py")
    weak = [m for m in mids if grp[m] == "weak"]
    fcache: dict = {}
    # coverage: the share of weak-list candidates each scorer scored (cell 36 scores the post-overlay top 25)
    cov = {}
    for nm in sorted(scores):
        tot = hit = 0
        for m in weak:
            dm = scores[nm].get(m) or {}
            tot += len(final[m])
            hit += sum(_finite(dm.get(s_)) for s_ in final[m])
        cov[nm] = round(hit / max(1, tot), 3)
    # NLC on every list its own gate admits (as the cell: library_max < NLC_LM_CAP, >= 2 candidates)
    test_df = pd.read_parquet(a.test)
    raw = N._nlc_raw_views(test_df)
    cap, lam = float(N.NLC_DEFAULTS["NLC_LM_CAP"]), float(N.NLC_DEFAULTS["NLC_LAMBDA"])
    after_nlc = {}
    for m in mids:
        L = final[m]
        if lm.get(m) is None or not lm[m] < cap or len(L) < 2:
            after_nlc[m] = L
            continue
        views, _, _ = N._nlc_build_positive_views(raw.get(m, []), allow_proxy=True)
        sc = [N._nlc_score_candidate(s_, views) for s_ in L]
        forms = [N._nlc_formula(s_, fcache) for s_ in L]
        after_nlc[m], _ = N._nlc_rerank_full_groups(L, forms, sc, lam=lam)
    forms_of = lambda L: W._wtr_formulas(L, fcache)  # noqa: E731

    def arm(lists_in, use_wtr, w):
        rr, changed, r1 = {}, 0, 0
        for m in weak:
            L0 = final[m]
            L = lists_in[m]
            if use_wtr and 3 <= len(L) <= 25:
                L, _ = W._wtr_list(L, forms_of(L), m, scores, fams, a.k, w)
            rr[m] = rr_of([key.get(s_) for s_ in L], tkey[m])
            changed += L != L0
            r1 += bool(L0) and L[0] != L0[0]
        diffs = [rr[m] - base_rr[m] for m in weak]
        return {"n": len(weak), "mrr": sum(rr.values()) / max(1, len(weak)),
                "delta": sum(diffs) / max(1, len(weak)), "delta_ci95": boot_ci(diffs),
                "improved": sum(x > 1e-12 for x in diffs), "worsened": sum(x < -1e-12 for x in diffs),
                "changed": changed, "rank1_changed": r1}

    out = {"coverage": cov, "NLC": arm(after_nlc, False, 0.0)}
    for w in [float(x) for x in a.wtr_ws.split(",")]:
        out[f"WTR@w{w:g}"] = arm(final, True, w)
        out[f"NLC+WTR@w{w:g}"] = arm(after_nlc, True, w)
    return out


def _load_cell(name: str, fn: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _finite(x) -> bool:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return False
    return v == v and v not in (float("inf"), float("-inf"))


if __name__ == "__main__":
    raise SystemExit(main())
