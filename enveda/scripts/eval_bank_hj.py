"""Bank verdict for the HJ RRF arm (scripts/hj_cell.py, the "Need luck." recipe) on a labelled bank run.

Base = the fork's final lists of the bank run (scripts/eval_bank_all.py load_bank: submission_pre_rrf.csv first).
Scores = hj_bank_scores.parquet written by ``python scripts/make_hjrrf.py push --arm bank --wait --fetch``
(molecule_id, smiles, mkey, dg0, dg1, fw0, fw1: the four hukumjailer fold models, raw scores per candidate).

Every arm replays the cell's own fusion (hj_cell._hj_list: family = mean within-list z of its fold models, rank,
unscored at the median rank, s = 1/(K + pos) + W_dreams/(K + r_dreams) + W_fwd/(K + r_fwd)) on the lists the cell
touches (library_max < 0.825, 2-25 entries), then judges against the base with eval_bank_all.judge (MRR@25 delta,
paired bootstrap 90% CI over molecules, rank-1 truths gained / lost) per split.

Arms:
    hj_free           the recipe (rank 1 free); the arm casmi26-0527-swap-hjrrf
    hj_agree          rank 1 changes only when the fused leader is first in both families; casmi26-0527-swap-hjrrf-c
    hj_lock           rank 1 always kept, ranks 2-25 by the fused score
    hj_mlock_qNN      quantile mode (the cell's HJ_MLOCK_Q = 0.NN): rank 1 kept where the fork top-1 margin is at or
                      above the 0.NN-quantile of the margins of this run's eligible lists (q 0.25 locks 75 %), free
                      elsewhere. Margin = hj_cell._hj_fork_margin: mean over the fork's six e160 scorers (v10, v9, cp,
                      v11, ice, gl; B.scores) of z(rank 1) - z(rank 2) within the list; 0 where none scores both.
    hj_mlock_x50      absolute mode (HJ_MLOCK_THR), cross-fitted: each half of the molecules gets the median margin of
                      the other half as its fixed threshold (how a threshold fitted elsewhere transfers)
    hj_lmlock50       rank 1 kept where library_max >= 0.50, free elsewhere
    hj_dreams / hj_fwd one family only (rank 1 free); _agree, _mlock50, _w05 (W 0.5), _w05_mlock50 variants
    hj_free_w05       both families at W 0.5
    hj_fwd0.5 / 0.25  DreaMS W 1, forward-MS2 W 0.5 / 0.25 (rank 1 free; _mlock50 variants)
Pre-registered primaries (step 1 on hukumjailer's OOF pool, docs/W2_HJ_RRF.md; accepted by the coordinator 12-07):
hj_free (the recipe), hj_dreams_w05, hj_dreams_mlock50, and (added 12-07, before any bank data) hj_dreams_glft_w05_mlock50 = DreaMS W 0.5 + W1's
GLACIER-ft W 0.5 (--ext glft=PATH; or, as the board arm casmi26-0527-swap-dreams-glft scores it, both fold
checkpoints --ext gf0=glbank_gl_ft0.parquet --ext gf1=glbank_gl_ft.parquet, family = mean within-list z), quantile lock q 0.5, lists without >= 2 GLACIER-ft scores DreaMS-only; its free
version hj_dreams_glft_w05 is reported; everything else is exploratory. Board rule (fixed before the
bank landed): delta >= +0.005 against the fork's final lists, paired 90% CI lower bound > 0, and NP-stratum 90% CI
lower bound >= -0.005, NP = 'npq' (top quarter by NP_Score; the bank truth's np_like (n 15) and in_np (n 9) are
reported as information only). Amended 12-07 21:30 for DreaMS arms, before the bank numbers existed (the bank
flatters v10 / v9, so it is a HARM FILTER): delta >= 0 with 90% CI lower >= -0.005, npq delta >= -0.005 with npq CI
lower >= -0.010 (notes.decision_harm; both verdicts are reported). Tiebreak: primary 4 beats DreaMS-only only if it
passes and its npq MRR is not below the same arm without GLACIER-ft by more than 0.005 (notes.tiebreak). Extra
REDUNDANT-VOTE CONTROL (12-07, before the bank numbers): --ext glst=glbank_gl_stock.parquet (W1, stock GLACIER);
each DreaMS arm minus the same arm with stock GLACIER in DreaMS's place (identical W, K, q, lock), paired; pass =
diff >= +0.005, CI lower > 0, npq paired CI lower >= -0.010 (notes.decision_ctl); primary 4 minus DreaMS + stock
GLACIER. Extra splits v109_both / v109_one / v109_none: whether v10 and v9 rank the fork's rank 1 first (where DreaMS's changes
land relative to the fork's confident scorers).
    stack / stack+hj_* the bank run's own final lists (bank_lists_final.csv: fork, NLC, sanpier's swap; replayed in
                      the kernel, so no third-party code runs here) and the HJ arms after them; judged against the fork

Usage::

    python scripts/eval_bank_hj.py BANK_DIR HJ_SCORES [--ext glft=PATH | --ext gf0=PATH --ext gf1=PATH] [--bank v1] [--boot 5000] [--md out.md]
                                  [--out out.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_bank_all as eb  # noqa: E402

HERE = Path(__file__).resolve().parent
LIB_TAU = 0.825
K = 10.0
FAMS = (("dreams", ("dg0", "dg1")), ("fwd", ("fw0", "fw1")))
MODELS = ("dg0", "dg1", "fw0", "fw1")


def load_cell():
    spec = importlib.util.spec_from_file_location("hj_cell_eval", HERE / "hj_cell.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = load_cell()


def load_scores(path: Path, keyfn=None) -> dict[str, dict[str, dict[str, float]]]:
    """hj_bank_scores.parquet -> model -> molecule_id -> {smiles: score}; also {mkey: score} under the key '#key'
    of each molecule dict, for list SMILES spelled differently from the scored ones."""
    import pandas as pd
    df = pd.read_parquet(path)
    if "mkey" not in df.columns:
        from casmi.metric import mkeys
        smi = sorted(set(df.smiles.astype(str)))
        km = dict(zip(smi, keyfn(smi) if keyfn else mkeys(smi, n_jobs=4)))
        df["mkey"] = [km.get(s) for s in df.smiles.astype(str)]
    out: dict[str, dict[str, dict]] = {}
    for nm in MODELS:
        if nm not in df.columns:
            continue
        d = out.setdefault(nm, {})
        for m, s, k, v in zip(df.molecule_id.astype(str), df.smiles.astype(str), df.mkey, df[nm]):
            x = H._hj_num(v)
            if x is None:
                continue
            dm = d.setdefault(m, {"#key": {}})
            dm[s] = x
            if isinstance(k, str) and k:
                dm["#key"][k[:14]] = max(dm["#key"].get(k[:14], -math.inf), x)
    return out


def list_scores(S: dict, m: str, L: list[str], key: dict) -> dict[str, dict[str, dict[str, float]]]:
    """The scores of one list's candidates, by SMILES, falling back to the metric key."""
    out = {}
    for nm, d in S.items():
        dm = d.get(m) or {}
        kd = dm.get("#key", {})
        sc = {}
        for s in L:
            v = dm.get(s)
            if v is None:
                v = kd.get((key.get(s) or "")[:14])
            if v is not None:
                sc[s] = v
        out[nm] = {m: sc}
    return out


def fork_margin(L: list[str], m: str, scores: dict) -> float:
    """The cell's own margin (hj_cell._hj_fork_margin): mean over the fork's scorers of z(rank 1) - z(rank 2)."""
    return H._hj_fork_margin(L, m, scores)


def fuse_all(lists: dict, eligible: set, S: dict, key: dict, fams=FAMS, w=(1.0, 1.0), k: float = K) -> dict:
    """molecule_id -> (free, agree, lock) lists for the eligible molecules."""
    out = {}
    for m in eligible:
        L = lists[m]
        sc = list_scores(S, m, L, key)
        free, agree, info = H._hj_list(L, m, sc, fams, list(w), k, 1.0)
        info["fams"] = [f for f, names in fams
                        if H._hj_family_ranks(L, [(sc.get(nm) or {}).get(m) for nm in names]) is not None]
        lock = [L[0]] + [s for s in free if s != L[0]]
        out[m] = (free, agree, lock, info)
    return out


def arm_lists(lists: dict, fused: dict, pick) -> dict:
    """pick(m, (free, agree, lock)) -> the list to use; others unchanged."""
    out = dict(lists)
    for m, v in fused.items():
        out[m] = pick(m, v)
        assert sorted(out[m]) == sorted(lists[m]), m
    return out


PRIMARIES = ("hj_free", "hj_dreams_w05", "hj_dreams_mlock50", "hj_dreams_glft_w05_mlock50")
GLFT = ("glft", ("glft",))   # W1's GLACIER-ft, an external parquet (--ext glft=PATH): one model, one family
GLFT_FOLDS = ("glft", ("gf0", "gf1"))   # as the board arm: --ext gf0=glbank_gl_ft0 --ext gf1=glbank_gl_ft (mean z)


GLST = ("glst", ("glst",))   # stock GLACIER (W1's glbank_gl_stock.parquet, --ext glst=PATH): the redundant-vote control
# Redundant-vote control (coordinator 12-07, before the bank numbers; W5: any extra RRF vote gains on this bank, stock
# GLACIER as an extra vote +0.023 at W 0.5): each arm is judged PAIRED against the same arm with stock GLACIER in
# DreaMS's place (identical W, K, quantile lock); primary 4 against DreaMS + stock GLACIER.
CONTROLS = {"hj_dreams_w05": "ctl_glst_w05", "hj_dreams_w05_mlock50": "ctl_glst_w05_mlock50",
            "hj_dreams_mlock50": "ctl_glst_mlock50", "hj_dreams_glft_w05_mlock50": "ctl_dreams_glst_w05_mlock50",
            "hj_dreams_glft_w05": "ctl_dreams_glst_w05"}
RULE_CTL = {"delta_min": 0.005, "ci_lo_min": 0.0, "np_ci_lo_min": -0.010}


def paired_vs(B, arm: dict, ctl: dict, sets: dict, n_boot: int) -> dict:
    """arm minus control, per molecule (reciprocal rank), paired bootstrap 90% CI; on all molecules and each set."""
    import numpy as np
    out = {}
    for name, ms in (("all", set(B.mids)),) + tuple(sets.items()):
        ms = [m for m in B.mids if m in ms]
        if not ms:
            out[name] = {"n": 0}
            continue
        a = np.array([eb.rr(B, arm.get(m, B.lists[m]), m) for m in ms])
        c = np.array([eb.rr(B, ctl.get(m, B.lists[m]), m) for m in ms])
        d = a - c
        r1a = [eb._k1(B, arm.get(m, B.lists[m])) for m in ms]
        r1c = [eb._k1(B, ctl.get(m, B.lists[m])) for m in ms]
        out[name] = {"n": len(ms), "arm_mrr": round(float(a.mean()), 5), "ctl_mrr": round(float(c.mean()), 5),
                     "diff": round(float(d.mean()), 5), "ci90": [round(x, 5) for x in eb.boot_ci(d, n_boot)],
                     "r1_differs": int(sum(x != y for x, y in zip(r1a, r1c))),
                     "arm_only_top1": int(((a == 1.0) & (c < 1.0)).sum()), "ctl_only_top1": int(((c == 1.0) & (a < 1.0)).sum())}
    return out


def decide_ctl(p: dict) -> dict:
    a, n = p.get("all") or {}, p.get(NP_CLAUSE) or {}
    ok_d = a.get("diff", -1) >= RULE_CTL["delta_min"]
    ok_ci = (a.get("ci90") or [-1, -1])[0] > RULE_CTL["ci_lo_min"]
    ok_np = n.get("n", 0) > 0 and (n.get("ci90") or [-1, -1])[0] >= RULE_CTL["np_ci_lo_min"]
    return {"diff": a.get("diff"), "ci90": a.get("ci90"), "np_n": n.get("n"), "np_diff": n.get("diff"),
            "np_ci90": n.get("ci90"), "pass_diff": ok_d, "pass_ci": ok_ci, "pass_np": ok_np,
            "board": bool(ok_d and ok_ci and ok_np)}


def glft_family(S: dict):
    """The GLACIER-ft family on this run: the fold models gf0 / gf1 (the board arm's family, mean within-list z of
    the available folds) when either was given, else the single model glft, else None."""
    folds = tuple(n for n in GLFT_FOLDS[1] if n in S)
    if folds:
        return ("glft", folds)
    return GLFT if "glft" in S else None
RULE = {"delta_min": 0.005, "ci_lo_min": 0.0, "np_ci_lo_min": -0.005}   # coordinator's bank v1 rule, fixed 12-07
NP_CLAUSE = "npq"   # coordinator 12-07: the NP clause is carried by npq (top quarter by NP_Score), not np (n 15)


def np_strata(B) -> dict[str, set]:
    """NP strata of the bank from its truth table: 'npq' = the top quarter by NP_Score (carries the rule's NP clause;
    about 100 molecules on v1); 'np' = np_like and 'in_np' = in LOTUS / NPAtlas (information only; 15 and 9 on v1)."""
    import pandas as pd
    try:
        t = pd.read_parquet(B.truth_path)
    except Exception:  # noqa: BLE001
        return {}
    t = t[t.molecule_id.astype(str).isin(set(B.mids))]
    out = {}
    if "np_like" in t.columns:
        out["np"] = set(t.molecule_id[t.np_like.astype(bool)].astype(str))
    if "in_np" in t.columns:
        out["in_np"] = set(t.molecule_id[t.in_np.astype(bool)].astype(str))
    if "np_score" in t.columns and len(t):
        q = float(t.np_score.quantile(0.75))
        out["npq"] = set(t.molecule_id[t.np_score >= q].astype(str))
    return out


def judge_subsets(B, new: dict, sets: dict, n_boot: int) -> dict:
    """The judge's numbers on extra molecule sets (MRR delta, paired bootstrap 90% CI, rank-1 gained / lost)."""
    import numpy as np
    out = {}
    for name, ms in sets.items():
        ms = [m for m in B.mids if m in ms]
        if not ms:
            out[name] = {"n": 0}
            continue
        b = np.array([eb.rr(B, B.lists[m], m) for m in ms])
        a = np.array([eb.rr(B, new.get(m, B.lists[m]), m) for m in ms])
        d = a - b
        out[name] = {"n": len(ms), "base_mrr": round(float(b.mean()), 5), "mrr": round(float(a.mean()), 5),
                     "delta": round(float(d.mean()), 5), "ci90": [round(x, 5) for x in eb.boot_ci(d, n_boot)],
                     "changed": int(sum(new.get(m, B.lists[m]) != B.lists[m] for m in ms)),
                     "r1_changed": int(sum(eb._k1(B, new.get(m, B.lists[m])) != eb._k1(B, B.lists[m]) for m in ms)),
                     "gained": int(((a == 1.0) & (b < 1.0)).sum()), "lost": int(((b == 1.0) & (a < 1.0)).sum())}
    return out


def v109_strata(B) -> dict[str, set]:
    """Where the fork's own strongest scorers are confident: per molecule, does v10 / v9 (the e160 scores in the bank
    dump) rank the fork's rank 1 first among the list's candidates? 'v109_both' / 'v109_one' / 'v109_none' (a scorer
    without >= 2 scored candidates counts as not agreeing). W5 (12-07): the bank flatters v10 / v9 (drug-like domain)."""
    out = {"v109_both": set(), "v109_one": set(), "v109_none": set()}
    for m in B.mids:
        L = B.lists.get(m) or []
        if not L:
            continue
        agree = 0
        for sc in ("v10", "v9"):
            d = (B.scores.get(sc) or {}).get(m) or {}
            v = [(float(d[c]), -i, c) for i, c in enumerate(L) if isinstance(d.get(c), (int, float))
                 and math.isfinite(float(d[c]))]
            agree += len(v) >= 2 and max(v)[2] == L[0]
        out[("v109_none", "v109_one", "v109_both")[agree]].add(m)
    return out


# Amended rule for a DreaMS arm (coordinator 12-07 21:30, before the bank numbers existed): the bank is a HARM FILTER
# (it flatters v10 / v9, so a gain gate is biased against an outside scorer); the OOF-pool evidence stands.
RULE_HARM = {"delta_min": 0.0, "ci_lo_min": -0.005, "np_delta_min": -0.005, "np_ci_lo_min": -0.010}
REPORT_ARMS = PRIMARIES + ("hj_dreams_w05_mlock50", "hj_dreams_glft_w05")


def decide_harm(r: dict) -> dict:
    """The amended harm-filter rule: delta >= 0 with 90% CI lower >= -0.005; npq delta >= -0.005 with npq CI lower
    >= -0.010."""
    a, n = r.get("all") or {}, r.get(NP_CLAUSE) or {}
    ok_d = a.get("delta", -1) >= RULE_HARM["delta_min"] and (a.get("ci90") or [-1, -1])[0] >= RULE_HARM["ci_lo_min"]
    ok_np = (n.get("n", 0) > 0 and n.get("delta", -1) >= RULE_HARM["np_delta_min"]
             and (n.get("ci90") or [-1, -1])[0] >= RULE_HARM["np_ci_lo_min"])
    return {"delta": a.get("delta"), "ci90": a.get("ci90"), "np_stratum": NP_CLAUSE, "np_n": n.get("n"),
            "np_delta": n.get("delta"), "np_ci90": n.get("ci90"), "pass_all": bool(ok_d), "pass_np": bool(ok_np),
            "board": bool(ok_d and ok_np)}


def decide(r: dict) -> dict:
    """The fixed bank v1 rule: delta >= +0.005, CI lower bound > 0, NP-stratum (npq) CI lower bound >= -0.005."""
    a, n = r.get("all") or {}, r.get(NP_CLAUSE) or {}
    ok_d = a.get("delta", -1) >= RULE["delta_min"]
    ok_ci = (a.get("ci90") or [-1, -1])[0] > RULE["ci_lo_min"]
    ok_np = n.get("n", 0) > 0 and (n.get("ci90") or [-1, -1])[0] >= RULE["np_ci_lo_min"]
    return {"delta": a.get("delta"), "ci90": a.get("ci90"), "np_stratum": NP_CLAUSE, "np_n": n.get("n"),
            "np_ci90": n.get("ci90"),
            "pass_delta": ok_d, "pass_ci": ok_ci, "pass_np": ok_np, "board": bool(ok_d and ok_ci and ok_np)}


# Tiebreak (coordinator 12-07 20:05, after W1's NP same-formula gate: GLACIER-ft +0.021, se 0.039): primary 4 beats
# DreaMS-only only if it passes the rule AND its npq MRR is not below DreaMS-only's by more than 0.005. Comparator =
# the same arm without GLACIER-ft (first entry; W12's DreaMS-only arm for the locked one); the others are reported.
TIEBREAK = {"hj_dreams_glft_w05_mlock50": ("hj_dreams_w05_mlock50", "hj_dreams_mlock50"),
            "hj_dreams_glft_w05": ("hj_dreams_w05",)}
TIEBREAK_NPQ_MIN = -0.005


def tiebreak(res: dict) -> dict:
    out = {}
    for arm, comps in TIEBREAK.items():
        if arm not in res:
            out[arm] = {"status": "pending"}
            continue
        n4 = res[arm].get(NP_CLAUSE) or {}
        rows = {}
        for c in comps:
            nc = (res.get(c) or {}).get(NP_CLAUSE) or {}
            if not nc.get("n") or not n4.get("n"):
                continue
            d_np = round(float(n4["mrr"]) - float(nc["mrr"]), 4)
            rows[c] = {"npq_mrr_diff": d_np, "all_mrr_diff": round(float(res[arm]["all"]["mrr"])
                                                                    - float(res[c]["all"]["mrr"]), 4),
                       "npq_ok": d_np >= TIEBREAK_NPQ_MIN}
        passes, harm = bool(decide(res[arm])["board"]), bool(decide_harm(res[arm])["board"])
        first = rows.get(comps[0])
        npq_ok = first is not None and first["npq_ok"]
        out[arm] = {"passes_rule": passes, "passes_harm_rule": harm, "vs": rows, "comparator": comps[0],
                    "beats_dreams_only": bool(passes and npq_ok), "beats_dreams_only_harm": bool(harm and npq_ok)}
    return out


def add_ext(S: dict, name: str, path: Path) -> int:
    """An external scorer parquet (eval_bank_all.load_ext: molecule_id, mkey / ik14 / smiles, score) as model
    ``name`` of S, looked up by metric key (list_scores' fallback). Returns the molecules covered."""
    E = eb.load_ext(Path(path))
    S[name] = {m: {"#key": dict(d)} for m, d in E.items()}
    return len(E)


def run(bank_dir: Path, scores_path: Path, bank: str = "auto", n_boot: int = 5000,
        ext: dict | None = None) -> dict:
    B = eb.load_bank(bank_dir, bank)
    S = load_scores(scores_path)
    ext_notes = {}
    for name, path in (ext or {}).items():
        if Path(path).is_file():
            ext_notes[name] = {"path": str(path), "molecules": add_ext(S, name, path)}
        else:
            ext_notes[name] = {"path": str(path), "missing": True}
    base = {m: B.lists[m] for m in B.mids if m in B.lists}
    res, notes = {}, {}

    def eligible_of(lists):
        return {m for m, L in lists.items() if B.lm.get(m, 0.0) < LIB_TAU and 2 <= len(L) <= 25}

    def margins_of(lists, elig):
        return {m: fork_margin(lists[m], m, B.scores) for m in elig}

    def lock_by(fz, lists, mg, thr):
        return arm_lists(lists, fz, lambda m, v: v[2] if mg[m] >= thr else v[0])

    def crossfit(fz, lists, mg, q):
        """Absolute-threshold mode, honestly: each half of the molecules gets the q-quantile of the OTHER half's
        margins (a threshold fitted elsewhere, as an absolute HJ_MLOCK_THR would be)."""
        ms = sorted(mg)
        half = {m: i % 2 for i, m in enumerate(ms)}
        thr = {h: H._hj_quantile([mg[m] for m in ms if half[m] != h], q) for h in (0, 1)}
        thr = {h: (math.inf if t is None else t) for h, t in thr.items()}
        return arm_lists(lists, fz, lambda m, v: v[2] if mg[m] >= thr[half[m]] else v[0]), thr

    def family_of(prefix, lists):
        elig = eligible_of(lists)
        fz = fuse_all(lists, elig, S, B.key)
        mg = margins_of(lists, elig)
        notes[prefix + "eligible"] = len(elig)
        notes[prefix + "family_cover"] = {f: sum(1 for m in elig if f in fz[m][3]["fams"]) for f, _ in FAMS}
        qt = {q: H._hj_quantile(mg.values(), q) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}
        notes[prefix + "margin_quantiles"] = {str(q): (None if t is None else round(t, 4)) for q, t in qt.items()}
        t50 = math.inf if qt[0.5] is None else qt[0.5]
        arms = {
            "hj_free": arm_lists(lists, fz, lambda m, v: v[0]),
            "hj_agree": arm_lists(lists, fz, lambda m, v: v[1]),
            "hj_lock": arm_lists(lists, fz, lambda m, v: v[2]),
            "hj_lmlock50": arm_lists(lists, fz, lambda m, v: v[2] if B.lm.get(m, 0.0) >= 0.50 else v[0]),
        }
        # quantile mode (HJ_MLOCK_Q = q: lock where margin >= the q-quantile of this run's eligible lists)
        for q in (0.25, 0.5, 0.75):
            t = math.inf if qt[q] is None else qt[q]
            arms[f"hj_mlock_q{int(q * 100)}"] = lock_by(fz, lists, mg, t)
        arms["hj_mlock_x50"], tx = crossfit(fz, lists, mg, 0.5)
        notes[prefix + "x50_thresholds"] = {str(h): round(t, 4) for h, t in tx.items() if math.isfinite(t)}
        for f, names in FAMS:
            one = fuse_all(lists, elig, S, B.key, fams=((f, names),), w=(1.0,))
            arms[f"hj_{f}"] = arm_lists(lists, one, lambda m, v: v[0])
            arms[f"hj_{f}_agree"] = arm_lists(lists, one, lambda m, v: v[1])
            arms[f"hj_{f}_mlock50"] = lock_by(one, lists, mg, t50)          # = quantile mode q 0.5 (a primary for dreams)
            for q in (0.25, 0.75):
                t = math.inf if qt[q] is None else qt[q]
                arms[f"hj_{f}_mlock_q{int(q * 100)}"] = lock_by(one, lists, mg, t)
            arms[f"hj_{f}_mlock_x50"], _ = crossfit(one, lists, mg, 0.5)
            one5 = fuse_all(lists, elig, S, B.key, fams=((f, names),), w=(0.5,))
            arms[f"hj_{f}_w05"] = arm_lists(lists, one5, lambda m, v: v[0])
            arms[f"hj_{f}_w05_mlock50"] = lock_by(one5, lists, mg, t50)
        gfam = glft_family(S)
        if gfam is not None:   # primary 4: DreaMS W 0.5 + GLACIER-ft W 0.5 (lists GLACIER-ft does not cover: DreaMS only)
            notes[prefix + "glft_models"] = list(gfam[1])
            dg = (FAMS[0], gfam)
            fg = fuse_all(lists, elig, S, B.key, fams=dg, w=(0.5, 0.5))
            notes[prefix + "glft_active_lists"] = sum(1 for m in elig if "glft" in fg[m][3]["fams"])
            arms["hj_dreams_glft_w05"] = arm_lists(lists, fg, lambda m, v: v[0])
            arms["hj_dreams_glft_w05_mlock50"] = lock_by(fg, lists, mg, t50)
            arms["hj_dreams_glft_w05_mlock_x50"], _ = crossfit(fg, lists, mg, 0.5)
            g1 = fuse_all(lists, elig, S, B.key, fams=dg, w=(1.0, 1.0))
            arms["hj_dreams_glft"] = arm_lists(lists, g1, lambda m, v: v[0])
            arms["hj_dreams_glft_mlock50"] = lock_by(g1, lists, mg, t50)
            go = fuse_all(lists, elig, S, B.key, fams=(gfam,), w=(0.5,))
            arms["hj_glft_w05"] = arm_lists(lists, go, lambda m, v: v[0])
        if "glst" in S:   # redundant-vote control (12-07): stock GLACIER in DreaMS's place, same W, K, q and lock
            notes[prefix + "glst_active_lists"] = sum(
                1 for m, v in fuse_all(lists, elig, S, B.key, fams=(GLST,), w=(0.5,)).items() if "glst" in v[3]["fams"])
            c5 = fuse_all(lists, elig, S, B.key, fams=(GLST,), w=(0.5,))
            arms["ctl_glst_w05"] = arm_lists(lists, c5, lambda m, v: v[0])
            arms["ctl_glst_w05_mlock50"] = lock_by(c5, lists, mg, t50)
            c1 = fuse_all(lists, elig, S, B.key, fams=(GLST,), w=(1.0,))
            arms["ctl_glst_mlock50"] = lock_by(c1, lists, mg, t50)
            cd = fuse_all(lists, elig, S, B.key, fams=(FAMS[0], GLST), w=(0.5, 0.5))
            arms["ctl_dreams_glst_w05"] = arm_lists(lists, cd, lambda m, v: v[0])
            arms["ctl_dreams_glst_w05_mlock50"] = lock_by(cd, lists, mg, t50)
        half = fuse_all(lists, elig, S, B.key, w=(0.5, 0.5))
        arms["hj_free_w05"] = arm_lists(lists, half, lambda m, v: v[0])
        for wf in (0.5, 0.25):
            dw = fuse_all(lists, elig, S, B.key, w=(1.0, wf))
            arms[f"hj_fwd{wf:g}"] = arm_lists(lists, dw, lambda m, v: v[0])
            arms[f"hj_fwd{wf:g}_mlock50"] = lock_by(dw, lists, mg, t50)
        return {prefix + n: L for n, L in arms.items()}

    arms = family_of("", base)
    fin = Path(bank_dir) / "bank_lists_final.csv"
    if fin.is_file():   # the bank run's own final lists (fork, NLC, swap): the HJ arms after the deployed stack
        F = eb.ew.read_lists(fin)
        stack = {m: (F[m] if m in F and sorted(F[m]) == sorted(base[m]) else base[m]) for m in base}
        notes["stack_lists_differing"] = sum(stack[m] != base[m] for m in base)
        arms["stack"] = stack
        for n, L in family_of("stack+", stack).items():
            if n in ("stack+hj_free", "stack+hj_agree", "stack+hj_lock", "stack+hj_mlock_q50", "stack+hj_dreams_w05",
                     "stack+hj_dreams_mlock50", "stack+hj_dreams_w05_mlock50", "stack+hj_dreams_mlock_x50"):
                arms[n] = L
    np_sets = np_strata(B)
    notes["np_strata"] = {k: len(v) for k, v in np_sets.items()}
    vs = v109_strata(B)
    notes["v109_strata"] = {k: len(v) for k, v in vs.items()}
    np_sets = dict(np_sets, **vs)
    for n, L in arms.items():
        res[n] = eb.judge(B, L, n_boot)
        res[n].update(judge_subsets(B, L, np_sets, n_boot))
    ctl_sets = {k: v for k, v in np_sets.items() if k in (NP_CLAUSE, "np", "v109_both", "v109_one", "v109_none")}
    notes["vs_control"] = {n: paired_vs(B, arms[n], arms[c], ctl_sets, n_boot)
                           for n, c in CONTROLS.items() if n in arms and c in arms}
    notes["decision_ctl"] = {n: (dict(decide_ctl(notes["vs_control"][n]), control=c) if n in notes["vs_control"] else
                                 {"board": "pending", "control": c, "why": "arm or control missing (--ext glst / glft?)"})
                             for n, c in CONTROLS.items()}
    notes["ext"] = ext_notes
    notes["decision"] = {n: (decide(res[n]) if n in res else {"board": "pending", "why": "no scores for this arm "
                             "(an --ext file missing?)"}) for n in PRIMARIES}
    notes["decision_harm"] = {n: (decide_harm(res[n]) if n in res else {"board": "pending", "why": "no scores for "
                                  "this arm (an --ext file missing?)"}) for n in REPORT_ARMS}
    notes["decision_gain_extra"] = {n: decide(res[n]) for n in REPORT_ARMS if n in res and n not in PRIMARIES}
    notes["tiebreak"] = tiebreak(res)
    # rank-1 changes by base position of the new leader, free arm, all molecules
    pos = {}
    for m in B.mids:
        L0, L1 = base.get(m), arms["hj_free"].get(m)
        if L0 and L1 and L1[0] != L0[0]:
            p = L0.index(L1[0]) + 1
            hit = eb.rr(B, L1, m) == 1.0
            lost = eb.rr(B, L0, m) == 1.0
            r = pos.setdefault(p, [0, 0, 0])
            r[0] += 1
            r[1] += hit
            r[2] += lost
    notes["free_r1_by_from_pos"] = {str(p): {"changed": v[0], "gained": v[1], "lost": v[2]} for p, v in sorted(pos.items())}
    notes["n_molecules"] = len(B.mids)
    notes["base_file"] = B.base_file
    notes["scored_molecules"] = {nm: len(d) for nm, d in S.items()}
    return {"bank_dir": str(bank_dir), "scores": str(scores_path), "notes": notes, "arms": res}


def markdown(rep: dict, splits=("all", "npq", "np", "in_np", "v109_both", "v109_one", "v109_none", "nonweak", "weak",
                                 "lib")) -> str:
    out = ["| arm | split | n | base MRR | arm MRR | delta | 90% CI | r1 changed | gained | lost | verdict |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rep["arms"].items():
        for s in splits:
            x = r.get(s) or {}
            if not x.get("n"):
                continue
            lo, hi = x["ci90"]
            v = eb.verdict(x) if "precision" in x else "-"
            out.append(f"| {n} | {s} | {x['n']} | {x['base_mrr']:.4f} | {x['mrr']:.4f} | {x['delta']:+.4f} | "
                       f"[{lo:+.4f}, {hi:+.4f}] | {x['r1_changed']} | {x['gained']} | {x['lost']} | {v} |")
    dec = (rep.get("notes") or {}).get("decision") or {}
    if dec:
        out += ["", f"Decision rule (delta >= +0.005, 90% CI lower > 0, {NP_CLAUSE} 90% CI lower >= -0.005):", "",
                f"| primary | delta | 90% CI | {NP_CLAUSE} n | {NP_CLAUSE} 90% CI | board |", "|---|---|---|---|---|---|"]
        for n, d in dec.items():
            if d.get("board") == "pending":
                out.append(f"| {n} | pending | | | | pending ({d.get('why')}) |")
                continue
            out.append(f"| {n} | {d['delta']} | {d['ci90']} | {d['np_n']} | {d['np_ci90']} | "
                       f"{'YES' if d['board'] else 'no'} |")
    dh = (rep.get("notes") or {}).get("decision_harm") or {}
    if dh:
        out += ["", (f"Amended rule, harm filter (12-07 21:30: delta >= 0 and 90% CI lower >= -0.005; {NP_CLAUSE} "
                     f"delta >= -0.005 and {NP_CLAUSE} 90% CI lower >= -0.010):"), "",
                f"| arm | delta | 90% CI | {NP_CLAUSE} n | {NP_CLAUSE} delta | {NP_CLAUSE} 90% CI | pass |",
                "|---|---|---|---|---|---|---|"]
        for n, d in dh.items():
            if d.get("board") == "pending":
                out.append(f"| {n} | pending | | | | | pending |")
                continue
            out.append(f"| {n} | {d['delta']} | {d['ci90']} | {d['np_n']} | {d['np_delta']} | {d['np_ci90']} | "
                       f"{'YES' if d['board'] else 'no'} |")
    dc = (rep.get("notes") or {}).get("decision_ctl") or {}
    if dc:
        out += ["", (f"Redundant-vote control (12-07): arm minus the same arm with stock GLACIER in DreaMS's place, paired; "
                     f"pass = diff >= +0.005, 90% CI lower > 0, {NP_CLAUSE} paired CI lower >= -0.010:"), "",
                f"| arm | control | diff | 90% CI | {NP_CLAUSE} n | {NP_CLAUSE} diff | {NP_CLAUSE} 90% CI | pass |",
                "|---|---|---|---|---|---|---|---|"]
        for n, d in dc.items():
            if d.get("board") == "pending":
                out.append(f"| {n} | {d.get('control')} | pending | | | | | pending |")
                continue
            out.append(f"| {n} | {d['control']} | {d['diff']} | {d['ci90']} | {d['np_n']} | {d['np_diff']} | "
                       f"{d['np_ci90']} | {'YES' if d['board'] else 'no'} |")
        vc = (rep.get("notes") or {}).get("vs_control") or {}
        if vc:
            out += ["", ("Paired arm minus control by split (n, diff, 90% CI, rank 1 differs, arm-only / control-only "
                         "top 1):"), ""]
            for n, sp in vc.items():
                out.append(f"- {n}: " + "; ".join(
                    f"{k} n {v['n']} {v['diff']:+.4f} [{v['ci90'][0]:+.4f}, {v['ci90'][1]:+.4f}] r1 {v['r1_differs']} "
                    f"+{v['arm_only_top1']}/-{v['ctl_only_top1']}" for k, v in sp.items() if v.get("n")))
    tb = (rep.get("notes") or {}).get("tiebreak") or {}
    if tb:
        out += ["", (f"Tiebreak (primary 4 beats DreaMS-only only if it passes the rule and its {NP_CLAUSE} MRR is "
                     f"not below DreaMS-only's by more than {-TIEBREAK_NPQ_MIN}):"), "",
                (f"| arm | passes gain rule / harm rule | vs | {NP_CLAUSE} MRR diff | all MRR diff | beats DreaMS-only "
                 f"(gain / harm) |"), "|---|---|---|---|---|---|"]
        for n, t in tb.items():
            if t.get("status") == "pending":
                out.append(f"| {n} | pending | | | | pending |")
                continue
            for c, r in t["vs"].items():
                win = f"{t['beats_dreams_only']} / {t['beats_dreams_only_harm']}" if c == t["comparator"] else "-"
                out.append(f"| {n} | {t['passes_rule']} / {t['passes_harm_rule']} | {c} | {r['npq_mrr_diff']:+.4f} | "
                           f"{r['all_mrr_diff']:+.4f} | {win} |")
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
                    help="NAME=PATH: an external scorer parquet (molecule_id, mkey / ik14 / smiles, score); glft = W1's "
                         "GLACIER-ft for primary 4, or gf0 / gf1 = its fold-0 / fold-1 checkpoints (the board arm's "
                         "family); a missing file leaves its rows 'pending'")
    a = ap.parse_args(argv)
    ext = {}
    for e in a.ext:
        n, _, pth = e.partition("=")
        if not n or not pth:
            ap.error(f"--ext {e!r}: NAME=PATH")
        ext[n] = Path(pth)
    rep = run(a.bank_dir, a.scores, a.bank, a.boot, ext)
    out = a.out or (a.bank_dir / "bank_hj_eval.json")
    out.write_text(json.dumps(rep, indent=1))
    md = markdown(rep)
    if a.md:
        a.md.write_text(md)
    print(json.dumps(rep["notes"], indent=1))
    print(md)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
