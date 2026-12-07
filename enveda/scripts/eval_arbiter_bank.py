"""Leader-arbiter evaluation on the labelled bank (offline): when should rank 2 (or a same-formula challenger) take
rank 1?

Reads the fetched bank kernel output (scripts/make_rrf_bank.py fetch -> dist/kaggle/output/casmi26-0527-bank*_<tag>:
the fork's final lists, the six scorers' per-candidate scores w4_scores.json / w4_icegl.json, library_max from
frozen_candidate_evidence.parquet and neural_candidate_features.parquet, the e160 audit, the layer files) and the bank
truth, and reports three things, separately for the weak group (cell 37's _weak_group), the non-weak non-library
lists, and all lists:

1. sanpier's 0.531 neural rank-1 swap (re-implemented here from a static read of their cell 41; their code is never
   run): arm a (ICE-blind lists: a same-formula challenger with another metric key that V10, V9, CP and V11 all score
   above the leader; best by the agreed margin min_k z_k(c) - z_k(leader)), arm b (ICE-covered lists, the same rule,
   ranked by the e160 fused margin, fused > 0) and arm c (the VT x analog agreement merge changed the leader: would
   the pre-layer leader be right). Lists capped as on the board: ``--cap`` 15 of 400, scaled to the bank size, plus
   uncapped. Precision = P(the challenger is the answer | leader or challenger is the answer).
2. our k-of-n leader arbiter (scopes: all lists; the lists arm a leaves alone; the ICE-covered lists): swap ranks 1 and 2 when at least min(k, n) of the n scorers that scored both prefer
   rank 2 (n >= ``--min-active``, so 4 of 4 in negative mode), the list's library_max is below the ceiling and,
   optionally, in both scorer families (fwd = v10, v9, ice, gl; x = v11, cp) at least half the active
   members prefer rank 2. Swept over k in {4, 5, 6},
   ceilings {0.50, 0.65, 0.825}, family support off / on; on all lists and on the lists arm a leaves alone (the
   extension candidate).
3. the kill rule and the board gate: KILL when every gate that fires on >= 5% of lists has precision < 0.65; a gate
   is board-eligible when its measured precision is >= 0.80 (raised from 0.75; judged on bank v1 - on bank np it is
   only an upper bound: the scorers saw the np-examples in training).

Per gate and group: lists, fired, firing rate, truth at rank 1 (demoted), truth promoted, precision with a Wilson 95%
interval, and the net MRR change (exact: the list is rewritten and its reciprocal rank recomputed).

The base lists are the fork's final lists (``--base fork``) or the lists after our NLC cell, applied offline as in
scripts/eval_w4_bank.py (``--base nlc``, the order on the nlc-swap arm).

Usage::

    python scripts/eval_arbiter_bank.py dist/kaggle/output/casmi26-0527-bank-v1_v1 [--base nlc]      # bank v1 (default truth)
    python scripts/eval_arbiter_bank.py dist/kaggle/output/casmi26-0527-bank-np_v1 \
        --truth data/processed/bank_np/bank_truth.parquet --test data/processed/bank_np/bank_test.parquet

Also scores swap-b (arm a cap 15 + arm b 6-of-6 cap 10, caps scaled by N/400) and its kill line (arm b precision
< 0.65): "swap_b_kill" in the report.

Writes DIR/arbiter_bank_eval.json and prints the tables.
"""

from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import eval_w4_bank as ew  # noqa: E402

BANK = ROOT / "data" / "processed" / "bank"        # v1: the honest judge (bank_np: NP-specific gates only)
B6_CAP, B6_KILL_PREC = 10, 0.65                   # swap-b (docs/FABLE_GOLD_1207.md lever 1): arm b cap, kill line
SCORERS = ("v10", "v9", "cp", "v11", "ice", "gl")
NEURAL = ("v10", "v9", "cp", "v11")
FAMILIES = (("fwd", ("v10", "v9", "ice", "gl")), ("x", ("v11", "cp")))
LIB_GUARD = 0.825
LAMS_A = (0.48, 0.22, 0.16, 0.14)                    # e160 weights without ICE / GL: V10, V9, CP, V11
LAMS_6 = (0.25, 0.25, 0.22, 0.10, 0.10, 0.08)        # ICE, GL, V10, V9, CP, V11
LAMS_5 = (0.34, 0.26, 0.14, 0.14, 0.12)              # ICE or GL, V10, V9, CP, V11
BAD = frozenset(("", "C", "CC", "CCC"))
KILL_PREC, KILL_RATE, BOARD_PREC = 0.65, 0.05, 0.80   # board bar raised from 0.75 after W4-a (#11) lost 0.004


# --- helpers -------------------------------------------------------------------------------------------------------

def fnum(v) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return math.nan
    return v if math.isfinite(v) else math.nan


def zmap(L: list[str], d: dict | None) -> dict[str, float]:
    """z over the list (ddof 0, finite scores only; a SMILES without a finite score -> nan), as sanpier's _c2_z."""
    a = [fnum(d.get(s)) if d else math.nan for s in L]
    ok = [x for x in a if math.isfinite(x)]
    if len(ok) < 2:
        return {s: math.nan for s in L}
    mu = sum(ok) / len(ok)
    sd = math.sqrt(sum((x - mu) ** 2 for x in ok) / len(ok))
    if sd < 1e-9:
        return {s: (0.0 if math.isfinite(x) else math.nan) for s, x in zip(L, a)}
    return {s: ((x - mu) / sd if math.isfinite(x) else math.nan) for s, x in zip(L, a)}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0.0, c - h), 3), round(min(1.0, c + h), 3))


def rr(keys: list, tkey) -> float:
    return ew.rr_of(keys, tkey)


def formulas(smiles: list[str]) -> dict[str, str | None]:
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")
    out = {}
    for s in smiles:
        try:
            m = Chem.MolFromSmiles(s) if s else None
            out[s] = rdMolDescriptors.CalcMolFormula(m) if m is not None else None
        except Exception:
            out[s] = None
    return out


def lib_max(d: Path) -> dict[str, float]:
    """The e160 cell's _lm: frozen_candidate_evidence library_max, max with LIB_MAX (neural_candidate_features)."""
    lm = ew.library_max(d)
    p = d / "neural_candidate_features.parquet"
    if p.is_file():
        try:
            nf = pd.read_parquet(p, columns=["molecule_id", "library_max"])
            for m, v in nf.groupby("molecule_id").library_max.max().items():
                lm[str(m)] = max(lm.get(str(m), 0.0), float(v))
        except (KeyError, ValueError):
            pass
    return lm


# --- sanpier arms (re-implemented) ---------------------------------------------------------------------------------

def sanpier_arm(arm: str, lists: dict, S: dict, lm: dict, form: dict, key: dict, guard=LIB_GUARD, agree6: bool = False):
    """Eligible lists of arm a / b, sorted by their margin: [{mid, lead, chal, metric, second}], stats.
    ``agree6`` (arm b of swap-b): ICE and GL both present and both above the leader too (6 of 6)."""
    N = [S.get(n) or {} for n in NEURAL]
    ice, gl = S.get("ice") or {}, S.get("gl") or {}
    st, out = collections.Counter(), []
    for mid, L0 in lists.items():
        L = list(dict.fromkeys(L0[:25]))
        if len(L) < 2 or L[0] in BAD:
            continue
        di, dg = ice.get(mid) or {}, gl.get(mid) or {}
        has_i = any(v is not None for v in di.values())
        has_g = any(v is not None for v in dg.values())
        if (arm == "a") == (has_i or has_g):
            continue
        st["lists"] += 1
        if guard is not None and lm.get(mid, 0.0) >= guard:
            st["lib_guarded"] += 1
            continue
        N4 = [d.get(mid) or {} for d in N]
        if not all(N4):
            st["neural_missing"] += 1
            continue
        lead = L[0]
        fl = form.get(lead)
        same = [s for s in L[1:] if s not in BAD and fl and form.get(s) == fl]
        if not same:
            st["no_isomer"] += 1
            continue
        if arm == "a":
            M, lams = N4, LAMS_A
        elif has_i and has_g:
            M, lams = [di, dg] + N4, LAMS_6
        else:
            M, lams = [di if has_i else dg] + N4, LAMS_5
        Z = [zmap(L, d) for d in M]
        Zn = Z[len(M) - 4:]
        rl = [fnum(d.get(lead)) for d in N4]
        if not all(math.isfinite(x) for x in rl):
            st["leader_unscored"] += 1
            continue
        cands = []
        for c in same:
            rc = [fnum(d.get(c)) for d in N4]
            if not all(math.isfinite(x) for x in rc) or not all(x > y for x, y in zip(rc, rl)):
                continue
            if agree6 and arm == "b" and not (has_i and has_g and fnum(di.get(c)) > fnum(di.get(lead))
                                              and fnum(dg.get(c)) > fnum(dg.get(lead))):
                continue
            agreed = min(z[c] - z[lead] for z in Zn)
            fused = sum(lam * ((z[c] if math.isfinite(z[c]) else 0.0) - (z[lead] if math.isfinite(z[lead]) else 0.0))
                        for lam, z in zip(lams, Z))
            if not (math.isfinite(agreed) and math.isfinite(fused)):
                continue
            if arm == "b" and not fused > 0:
                continue
            cands.append(((agreed, fused) if arm == "a" else (fused, agreed), c))
        if not cands:
            st["no_agreement"] += 1
            continue
        kl = key.get(lead)
        if kl is None:
            continue
        cands.sort(key=lambda t: (-t[0][0], -t[0][1], L.index(t[1])))
        pick = next(((m, c) for m, c in cands if key.get(c) is not None and key.get(c) != kl), None)
        if pick is None:
            st["same_key_only"] += 1
            continue
        (m1, m2), c = pick
        out.append(dict(mid=mid, lead=lead, chal=c, rank=L.index(c) + 1, metric=m1, second=m2))
    out.sort(key=lambda e: (-e["metric"], -e["second"], e["mid"]))
    st["eligible"] = len(out)
    return out, dict(st)


def sanpier_arm_c(lists: dict, d: Path, key: dict) -> list[dict]:
    """Arm c (audit only): the agreement merge changed the leader and the final leader is not the pre-layer one."""
    pre = ew.read_lists(d / "submission_before_agree.csv") if (d / "submission_before_agree.csv").is_file() else {}
    post = ew.read_lists(d / "submission_pre_overlay.csv") if (d / "submission_pre_overlay.csv").is_file() else {}
    out = []
    for mid, L in lists.items():
        p, q = pre.get(mid), post.get(mid)
        if not p or not q or not L or p[0] == q[0]:
            continue
        kp, kq, kf = key.get(p[0]), key.get(q[0]), key.get(L[0])
        if kp is None or kq is None or kp == kq or kf is None or kf == kp or p[0] in BAD or L[0] in BAD:
            continue
        out.append(dict(mid=mid, lead=L[0], chal=p[0], rank=(L.index(p[0]) + 1) if p[0] in L else 0))
    return out


def swap_to_front(L: list[str], lead: str, chal: str) -> list[str]:
    """sanpier's write: [challenger, leader] + the rest in order."""
    assert L and L[0] == lead and chal in L[1:]
    return [chal, lead] + [t for t in L[1:] if t != chal]


# --- our k-of-n arbiter ------------------------------------------------------------------------------------------

def votes(mid: str, r1: str, r2: str, S: dict) -> tuple[int, int, dict]:
    """(scorers that scored both, scorers preferring rank 2, per-family (active, prefer-2))."""
    n = v = 0
    fam = {f: [0, 0] for f, _ in FAMILIES}
    for nm in SCORERS:
        dm = (S.get(nm) or {}).get(mid) or {}
        a, b = fnum(dm.get(r1)), fnum(dm.get(r2))
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        n += 1
        v += b > a
        for f, mem in FAMILIES:
            if nm in mem:
                fam[f][0] += 1
                fam[f][1] += b > a
    return n, v, fam


def arbiter_fires(mid: str, L: list[str], S: dict, lm: dict, k: int, ceiling: float, fam_req: bool,
                  min_active: int = 4) -> bool:
    if len(L) < 2 or L[0] in BAD or L[1] in BAD or not lm.get(mid, 0.0) < ceiling:
        return False
    n, v, fam = votes(mid, L[0], L[1], S)
    if n < min_active or v < min(k, n):
        return False
    if fam_req and not all(2 * p >= a for a, p in fam.values() if a > 0):
        return False
    return True


# --- evaluation ------------------------------------------------------------------------------------------------------

def score_moves(moves: dict[str, list[str]], base: dict[str, list[str]], groups: dict[str, str], key: dict,
                tkey: dict, lead_of: dict[str, tuple[str, str]]) -> dict:
    """Per group (weak / nonweak / all): fired, demoted (truth was the leader), promoted (truth = the challenger),
    precision + Wilson CI, net MRR change over the group's lists."""
    out = {}
    for g in ("weak", "nonweak", "all"):
        mids = [m for m in base if g == "all" or groups[m] == g]
        fired = [m for m in moves if m in mids]
        dem = sum(key.get(lead_of[m][0]) == tkey[m] for m in fired)
        pro = sum(key.get(lead_of[m][1]) == tkey[m] for m in fired)
        delta = sum(rr([key.get(s) for s in moves[m]], tkey[m]) - rr([key.get(s) for s in base[m]], tkey[m])
                    for m in fired)
        n = len(mids)
        out[g] = {"lists": n, "fired": len(fired), "rate": round(len(fired) / max(1, n), 4), "demoted": dem,
                  "promoted": pro, "precision": round(pro / (pro + dem), 3) if pro + dem else None,
                  "precision_ci95": wilson(pro, pro + dem), "net_rr": round(delta, 3),
                  "d_mrr": round(delta / max(1, n), 4)}
    return out


def load(d: Path, truth_p: Path, test_p: Path, base: str, n_jobs: int, keep_ext_ref: bool = False):
    from casmi.metric import mkeys
    pre = d / "submission_pre_rrf.csv"
    final = ew.read_lists(pre if pre.is_file() else d / "submission.csv")
    final_raw = ew.read_first(pre if pre.is_file() else d / "submission.csv")
    lm = lib_max(d)
    weak = ew.weak_group(d, test_p, lm, final_raw, LIB_GUARD)
    S = ew.load_scores(d, [])
    truth_df = pd.read_parquet(truth_p)
    if "ext_knowledge_ext_ref" in truth_df.columns and not keep_ext_ref:
        # NP bank: these answers are train structures with external reference spectra that the frozen pipeline links
        # to train SIDs (its external reference cache), so their library match leaks; a test answer never has one
        truth_df = truth_df[~truth_df["ext_knowledge_ext_ref"].fillna(False).astype(bool)]
    truth = dict(zip(truth_df.molecule_id.astype(str), truth_df.smiles))
    missing = sorted(set(truth) - set(final))
    assert not missing, f"{len(missing)} truth ids missing from the lists"
    lists = {m: final[m] for m in sorted(truth)}
    if base == "nlc":
        lists = apply_nlc(lists, lm, test_p)
    smi = sorted({s for v in lists.values() for s in v} | set(truth.values()))
    key = dict(zip(smi, mkeys(smi, n_jobs=n_jobs)))
    ik = dict(zip(truth_df.molecule_id.astype(str), truth_df.ik14))
    tkey = {m: key.get(s) or ik.get(m) for m, s in truth.items()}
    groups = {m: ("lib" if lm.get(m, 0.0) >= LIB_GUARD else ("weak" if m in weak else "nonweak")) for m in lists}
    e160 = {}
    for p in d.glob("e160_*_audit.json"):
        e160 = json.loads(p.read_text())
    return lists, S, lm, groups, key, tkey, formulas(smi), e160


def apply_nlc(lists: dict, lm: dict, test_p: Path) -> dict:
    spec = importlib.util.spec_from_file_location("nlc_cell_arb", ROOT / "scripts" / "nlc_cell.py")
    N = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(N)
    raw = N._nlc_raw_views(pd.read_parquet(test_p))
    cap, lam = float(N.NLC_DEFAULTS["NLC_LM_CAP"]), float(N.NLC_DEFAULTS["NLC_LAMBDA"])
    out, fc = {}, {}
    for m, L in lists.items():
        if lm.get(m) is None or not lm[m] < cap or len(L) < 2:
            out[m] = L
            continue
        views, _, _ = N._nlc_build_positive_views(raw.get(m, []), allow_proxy=True)
        sc = [N._nlc_score_candidate(s, views) for s in L]
        forms = [N._nlc_formula(s, fc) for s in L]
        out[m], _ = N._nlc_rerank_full_groups(L, forms, sc, lam=lam)
    return out


def evaluate(lists, S, lm, groups, key, tkey, form, e160, d: Path, a) -> dict:
    n = len(lists)
    cap = max(1, round(a.cap * n / 400.0))
    rep: dict = {"n": n, "groups": dict(collections.Counter(groups.values())), "base": a.base,
                 "e160_status": e160.get("status"), "cap_scaled": cap,
                 "caveat": ("upper bound: the fork's scorers were trained with the np-examples in the data"
                            if "bank_np" in str(a.truth) else "bank v1: out of train and of the fork's libraries")}
    base_rr = {m: rr([key.get(s) for s in lists[m]], tkey[m]) for m in lists}
    rep["base_mrr"] = {g: round(sum(base_rr[m] for m in lists if g == "all" or groups[m] == g)
                                / max(1, sum(g == "all" or groups[m] == g for m in lists)), 4)
                       for g in ("lib", "weak", "nonweak", "all")}
    # 1. sanpier
    neural_ok = (e160.get("status") in (None, "applied")) and all(S.get(x) for x in NEURAL)
    rep["sanpier"] = {}
    fired_a: set[str] = set()
    after_a = dict(lists)
    cap_b6 = max(1, round(B6_CAP * n / 400.0))
    b6_sel: list = []
    for arm in ("a", "b", "b6"):
        if not neural_ok:
            rep["sanpier"][arm] = {"error": f"e160 status {e160.get('status')!r} or neural scores missing"}
            continue
        elig, st = sanpier_arm(arm[0], lists, S, lm, form, key, agree6=arm == "b6")
        c_arm = cap_b6 if arm == "b6" else cap
        if arm == "b6":
            b6_sel = elig[:c_arm]
        for tag, sel in (("uncapped", elig), (f"cap{c_arm}", elig[:c_arm])):
            moves = {e["mid"]: swap_to_front(lists[e["mid"]], e["lead"], e["chal"]) for e in sel}
            res = score_moves(moves, lists, groups, key, tkey, {e["mid"]: (e["lead"], e["chal"]) for e in sel})
            res["challenger_ranks"] = dict(collections.Counter(e["rank"] for e in sel))
            rep["sanpier"][f"{arm}_{tag}"] = res
            if arm == "a" and tag == "uncapped":
                fired_a = {e["mid"] for e in sel}
            if arm == "a" and tag != "uncapped":
                after_a.update(moves)
        rep["sanpier"][f"{arm}_stats"] = st
    if neural_ok:   # swap-b as deployed: arm a (cap 15 scaled) + arm b 6-of-6 (cap 10 scaled); kill on arm b's precision
        sb = {**{m: v for m, v in after_a.items() if v != lists[m]},
              **{e["mid"]: swap_to_front(lists[e["mid"]], e["lead"], e["chal"]) for e in b6_sel}}
        pairs = {m: (lists[m][0], sb[m][0]) for m in sb}
        rep["sanpier"]["swap_b"] = score_moves(sb, lists, groups, key, tkey, pairs)
        pb = rep["sanpier"][f"b6_cap{cap_b6}"]["all"]["precision"]
        rep["swap_b_kill"] = {"b6_fired": len(b6_sel), "b6_precision": pb,
                              "kill": None if pb is None else bool(pb < B6_KILL_PREC), "line": B6_KILL_PREC}
    elig_c = sanpier_arm_c(lists, d, key)
    moves_c = {e["mid"]: [e["chal"]] + [t for t in lists[e["mid"]] if t != e["chal"]] for e in elig_c if e["rank"]}
    rep["sanpier"]["c_audit"] = score_moves(moves_c, lists, groups, key, tkey,
                                            {e["mid"]: (e["lead"], e["chal"]) for e in elig_c if e["rank"]})
    # 2. our arbiter: all lists; the lists arm a (uncapped) leaves alone and the ICE-covered lists (arm a's domain is the
    #    ICE-blind lists), both on top of arm a (capped)
    ice, gl = S.get("ice") or {}, S.get("gl") or {}
    blind = {m for m in lists if not any(v is not None for v in (ice.get(m) or {}).values())
             and not any(v is not None for v in (gl.get(m) or {}).values())}
    rep["ice_blind_lists"] = len(blind)
    gates = {}
    for k in a.ks:
        for c in a.ceilings:
            for fam in (False, True):
                name = f"k{k}_lm{c:g}" + ("_fam" if fam else "")
                res = {}
                for scope in ("all", "outside_a", "ice_covered"):
                    pool = lists if scope == "all" else after_a
                    skip = fired_a if scope == "outside_a" else (blind if scope == "ice_covered" else set())
                    fired = [m for m in pool if m not in skip
                             and arbiter_fires(m, pool[m], S, lm, k, c, fam, a.min_active)]
                    moves = {m: [pool[m][1], pool[m][0]] + pool[m][2:] for m in fired}
                    res[scope] = score_moves(moves, pool, groups, key, tkey, {m: (pool[m][0], pool[m][1]) for m in fired})
                gates[name] = res
    rep["arbiter"] = gates
    # 3. kill rule / board gate (scope 'all', group 'all')
    big = {g: r["all"]["all"] for g, r in gates.items() if r["all"]["all"]["rate"] >= KILL_RATE}
    rep["kill"] = bool(not big or all((r["precision"] or 0.0) < KILL_PREC for r in big.values()))
    rep["board_eligible"] = sorted(g for g, r in gates.items()
                                   if (r["all"]["all"]["precision"] or 0.0) >= BOARD_PREC and r["all"]["all"]["fired"] >= 3)
    return rep


def show(rep: dict) -> None:
    print(f"lists {rep['n']} {rep['groups']} | base {rep['base']} | base MRR {rep['base_mrr']} | e160 {rep['e160_status']}")
    fmt = lambda r: (f"fired {r['fired']:3d} ({r['rate']:.1%}) dem {r['demoted']:2d} pro {r['promoted']:2d} "  # noqa: E731
                     f"prec {r['precision'] if r['precision'] is not None else '-'} {r['precision_ci95']} dMRR {r['d_mrr']:+.4f}")
    for arm, r in rep["sanpier"].items():
        if arm.endswith("_stats") or "error" in r:
            print(f"sanpier {arm}: {r}")
            continue
        for g in ("weak", "nonweak", "all"):
            print(f"sanpier {arm:12s} {g:8s} {fmt(r[g])}")
    for name, res in rep["arbiter"].items():
        for scope in ("all", "outside_a", "ice_covered"):
            for g in ("weak", "nonweak", "all"):
                print(f"arbiter {name:16s} {scope:11s} {g:8s} {fmt(res[scope][g])}")
    if "swap_b_kill" in rep:
        print(f"swap-b arm b (6 of 6): {rep['swap_b_kill']}")
    print(f"KILL {rep['kill']} | board-eligible gates (precision >= {BOARD_PREC}): {rep['board_eligible']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dir", type=Path)
    ap.add_argument("--truth", type=Path, default=BANK / "bank_truth.parquet")
    ap.add_argument("--test", type=Path, default=BANK / "bank_test.parquet")
    ap.add_argument("--base", choices=("fork", "nlc"), default="fork")
    ap.add_argument("--ks", default="4,5,6")
    ap.add_argument("--ceilings", default="0.5,0.65,0.825")
    ap.add_argument("--min-active", type=int, default=4)
    ap.add_argument("--cap", type=float, default=15.0, help="sanpier cap per 400 lists (scaled to the bank)")
    ap.add_argument("--n-jobs", type=int, default=4)
    ap.add_argument("--keep-ext-ref", action="store_true", help="NP bank: keep the answers with linked external spectra")
    a = ap.parse_args(argv)
    a.ks = [int(x) for x in a.ks.split(",")]
    a.ceilings = [float(x) for x in a.ceilings.split(",")]
    lists, S, lm, groups, key, tkey, form, e160 = load(a.dir, a.truth, a.test, a.base, a.n_jobs, a.keep_ext_ref)
    rep = evaluate(lists, S, lm, groups, key, tkey, form, e160, a.dir, a)
    show(rep)
    (a.dir / f"arbiter_bank_eval_{a.base}.json").write_text(json.dumps(rep, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
