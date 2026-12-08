"""G9: the stock GLACIER + ICEBERG open vote: provenance subsets, board calibration, pre-registered read
(docs/G9_GLICE_VOTE.md).

Local CPU only. Nothing third-party runs:
- the vote is G5's control (scripts/g5_own_scorer.py ``zsum_lists`` over the kernel's own stock GLACIER / ICEBERG
  scores, then the hj_cell RRF fusion with the q 0.5 margin lock through ``eval_stack_hj.dreams_lists``);
- NLC is the kernel's own ``bank_lists_nlc.csv`` (or our port ``eval_bank_all.step_nlc`` where its input differs);
- the swap is ``eval_arbiter_bank.sanpier_arm`` (our static reimplementation, never the verbatim cell);
- W4-a is ``scripts/rrf_cell.py`` (ours); the W10 dedup is a metric-key dedup written here.
No pc_src_mask / src_mask, no NIST data.

Subcommands::

    python scripts/g9_glice_vote.py msg-table PARQUET [PARQUET ...]   # MassSpecGym keys -> splits/g9_msg_ik14.csv.gz
    python scripts/g9_glice_vote.py subsets                           # -> splits/g9_glice_subsets.csv
    python scripts/g9_glice_vote.py parity                            # G5 / G4 published numbers, reproduced
    python scripts/g9_glice_vote.py calib [--json OUT]                # section 4: board levers on every subset
    python scripts/g9_glice_vote.py read [--json OUT]                 # section 3: the pre-registered reads
    python scripts/g9_glice_vote.py g8 --bank-dir DIR [--truth T --test X] [--json OUT]   # G8's honest bank

The MassSpecGym key table is built from the two public TSVs (huggingface.co/datasets/roman-bushuiev/MassSpecGym,
data/MassSpecGym.tsv and data/MassSpecGym1.5.tsv, MIT), streamed and reduced to (InChIKey14, fold) by the scratchpad
reader ``msg_keys.py``; only the reduced table is kept.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = ROOT / "dist" / "kaggle" / "output"
BANKS = {"np": OUT / "casmi26-0527-bank-np_v1", "v1": OUT / "casmi26-0527-bank-v1_v1"}
TRUTHS = {"np": ROOT / "data" / "processed" / "bank_np" / "run222",
          "v1": ROOT / "data" / "processed" / "bank"}
HONEST95 = ROOT / "data" / "processed" / "bank_np" / "honest95" / "bank_truth.parquet"
DREAMS = {"np": OUT / "w2-hjbank-np-cpu_latest" / "hj_bank_scores.parquet",
          "v1": OUT / "w2-hjbank-cpu_v1" / "hj_bank_scores.parquet"}
MSG_TABLE = ROOT / "splits" / "g9_msg_ik14.csv.gz"
SUBSETS = ROOT / "splits" / "g9_glice_subsets.csv"
FOLD_ORDER = ("train", "val", "test")          # most exposed first

# ---- the frozen arm (docs/G9_GLICE_VOTE.md section 3.1; G5's round-2 control, unchanged) -------------------------
VOTE = {"scorers": ("gl", "ice"), "list_top": 25, "k": 10.0, "w_base": 1.0, "w": 0.5, "q": 0.5, "lib_tau": 0.825}
FAM = (("glice", ("glice",)),)
A15 = (("a", 15, False),)                      # final 2's swap cell: arm a, cap 15 per 400 lists
AB15 = (("a", 15, False), ("b", 15, True))     # G4's b15 swap-b cell: arm a 15 + arm b 6-of-6 cap 15
# ---- the pass bar (section 3.4) -------------------------------------------------------------------------------
BAR = {"ci_lo_min": 0.0, "net_r1_min": 2, "lost_per_100_max": 1.0}
N_BOOT = 5000

# ---- calibration levers (section 4): name -> (board reference, board delta, description) -------------------------
BOARD = {
    "L1 swap (#12 - #7)": (+0.004, "fork -> swap arm a cap 15, vs the fork"),
    "L2 swap-fix (#13 - #12)": (0.000, "fix bundle; only fix 3 (metric-key dedup) replays on a bank"),
    "L3 swap-b (#14 - #12)": (0.000, "arm a 15 + arm b 6-of-6 cap 10, vs arm a 15"),
    "L4 W4-a (#11 - #7)": (-0.004, "list-wide RRF of the fork's scorers, non-weak non-library, gated, vs the fork"),
    "L5 banany338 4-of-4 (v26 - v24)": (0.000, "arm a 15 + arm b 4-of-4 cap 15, vs arm a 15 (their base)"),
    "L6 DreaMS mlock (#15 - #12)": (-0.022, "swap a15, then DreaMS RRF W 0.5 q 0.5, vs swap a15"),
    "L7 swap-last + lib-tail (#16 - #15)": (+0.004, "swap-dreams + LIB-TAIL + swap-b last, vs swap-dreams"),
}


def say(*a) -> None:
    print(*a, flush=True)


def _f(v) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return x if math.isfinite(x) else float("nan")


# --- provenance: MassSpecGym membership -----------------------------------------------------------------------------

def msg_table(parquets: list[Path]) -> pd.DataFrame:
    """One row per MassSpecGym InChIKey14: the most exposed fold (train > val > test), all folds, spectra, the
    metric key of its v1.5 SMILES, and which versions hold it."""
    from casmi.metric import mkeys
    per = []
    smi = {}
    for p in parquets:
        k = pd.read_parquet(p)
        ver = "v15" if "15" in Path(p).stem else "v10"
        s = k[k.fold != "_smiles"].copy()
        s["n"] = s["n"].astype(int)
        per.append(s.assign(ver=ver))
        sm = k[k.fold == "_smiles"]
        if ver == "v15" or not smi:
            smi.update(dict(zip(sm.ik14, sm.smiles)))
    a = pd.concat(per, ignore_index=True)
    g = a.groupby("ik14")
    folds = g.fold.agg(lambda x: ",".join(f for f in FOLD_ORDER if f in set(x)))
    out = pd.DataFrame({"ik14": folds.index, "folds": folds.values})
    out["fold"] = out.folds.str.split(",").str[0]
    out["n_spectra_v15"] = out.ik14.map(a[a.ver == "v15"].groupby("ik14").n.sum()).fillna(0).astype(int)
    out["in_v10"] = out.ik14.isin(set(a[a.ver == "v10"].ik14))
    out["in_v15"] = out.ik14.isin(set(a[a.ver == "v15"].ik14))
    out["smiles"] = out.ik14.map(smi)
    ks = mkeys(out.smiles.fillna("").tolist(), n_jobs=3)
    out["mkey"] = [k if isinstance(k, str) else "" for k in ks]
    return out.sort_values("ik14").reset_index(drop=True)


def load_msg() -> pd.DataFrame:
    return pd.read_csv(MSG_TABLE, dtype=str, keep_default_na=False)


def msg_fold_of(truth: pd.DataFrame, msg: pd.DataFrame) -> pd.DataFrame:
    """Per truth: the most exposed MassSpecGym fold over its InChIKey14, plain InChIKey14 and metric key matches
    ('none' when absent), and which key matched."""
    from casmi.metric import mkeys
    by_ik = dict(zip(msg.ik14, msg.fold))
    by_mk: dict = {}
    for k, f in zip(msg.mkey, msg.fold):
        if k:
            cur = by_mk.get(k)
            by_mk[k] = f if cur is None or FOLD_ORDER.index(f) < FOLD_ORDER.index(cur) else cur
    tk = mkeys(truth.smiles.tolist(), n_jobs=2)
    rows = []
    for (m, ik, ikp), k in zip(truth[["molecule_id", "ik14", "ik14_plain"]].itertuples(index=False), tk):
        hits = [(by_ik.get(ik), "ik14"), (by_ik.get(ikp), "ik14_plain"), (by_mk.get(k), "mkey")]
        hits = [(f, how) for f, how in hits if f]
        f = min((f for f, _ in hits), key=FOLD_ORDER.index) if hits else "none"
        rows.append({"molecule_id": str(m), "ik14": ik, "mkey": k or "", "msg_fold": f,
                     "msg_match": "+".join(sorted({how for _, how in hits})) or "none"})
    return pd.DataFrame(rows)


def build_subsets() -> pd.DataFrame:
    msg = load_msg()
    h95 = set(pd.read_parquet(HONEST95).molecule_id.astype(str))
    parts = []
    for bank, d in TRUTHS.items():
        t = pd.read_parquet(d / "bank_truth.parquet")
        if "ik14_plain" not in t.columns:
            t = t.assign(ik14_plain=t.ik14)
        r = msg_fold_of(t, msg).assign(bank=bank)
        r["honest95"] = r.molecule_id.isin(h95) if bank == "np" else False
        parts.append(r)
    s = pd.concat(parts, ignore_index=True)
    s["glice_honest"] = s.msg_fold == "none"
    s["glice_relaxed"] = s.msg_fold.isin(("none", "test"))
    return s[["bank", "molecule_id", "ik14", "mkey", "msg_fold", "msg_match", "honest95", "glice_honest",
              "glice_relaxed"]].sort_values(["bank", "molecule_id"]).reset_index(drop=True)


def load_subsets() -> pd.DataFrame:
    s = pd.read_csv(SUBSETS, dtype={"molecule_id": str})
    for c in ("honest95", "glice_honest", "glice_relaxed"):
        s[c] = s[c].astype(str).str.lower() == "true"
    return s


# --- the bank ---------------------------------------------------------------------------------------------------

_B: dict = {}


def bank(name: str, d: Path | None = None, truth: Path | None = None, test: Path | None = None):
    """eval_bank_all.load_bank as G4 / G5 load it (ext-ref truths kept: the kernels mask them)."""
    import eval_bank_all as eb
    import eval_bank_np as enp
    key = (name, str(d), str(truth))
    if key not in _B:
        enp._use(enp.RUN_DIR)
        if name in TRUTHS and d is None:
            d = BANKS[name]
            truth = TRUTHS[name] / "bank_truth.parquet"
            test = TRUTHS[name] / "bank_test.parquet"
        _B[key] = eb.load_bank(Path(d), name if name in TRUTHS else "auto", truth=truth, test=test,
                               keep_ext_ref=True)
    return _B[key]


# --- the arm (frozen) -------------------------------------------------------------------------------------------

def glice_scores(B, lists: dict) -> dict:
    """G5's control vote (g5_own_scorer.zsum_lists over B.scores 'gl' and 'ice'): per list (its top 25), the sum
    of each scorer's within-list z (population sd; scorers with fewer than 2 finite scores left out; sd <= 1e-12
    divides by 1); candidates a scorer did not score get z 0."""
    out = {}
    for m, L0 in lists.items():
        L = list(L0)[:VOTE["list_top"]]
        tot = np.zeros(len(L))
        for nm in VOTE["scorers"]:
            dm = (B.scores.get(nm) or {}).get(m) or {}
            v = np.array([_f(dm.get(s)) for s in L], float)
            if np.isfinite(v).sum() < 2:
                continue
            sd = np.nanstd(v)
            tot += np.nan_to_num((v - np.nanmean(v)) / (sd if sd > 1e-12 else 1.0))
        out[m] = dict(zip(L, tot))
    return out


def vote(B, lists: dict) -> tuple[dict, dict]:
    """The GL+ICE open vote on ``lists`` (the cell's input = submission.csv at its position): eligible = library_max
    < 0.825 and 2-25 entries; s = 1/(10 + pos) + 0.5/(10 + r_vote) (r_vote: rank of the z-sum, ties by base order);
    rank 1 kept where the fork's six-scorer margin >= the q 0.5 quantile of the eligible lists' margins."""
    import eval_stack_hj as es
    S = {"glice": glice_scores(B, lists)}
    return es.dreams_lists(B, S, lists, w=VOTE["w"], q=VOTE["q"], fams=FAM)


def swap(B, lists: dict, spec) -> dict:
    import eval_stack_hj as es
    return es.swap_lists(B, lists, spec)[0]


def nlc_lists(B) -> dict:
    """The kernel's (or the assembled bank's) NLC lists; our NLC port on the fork lists when the file is absent."""
    import eval_bank_all as eb
    import eval_w4_bank as ew
    p = B.d / "bank_lists_nlc.csv"
    if p.is_file():
        return ew.read_lists(p)
    return eb.step_nlc(B, {m: B.lists[m] for m in B.lists}, {})


def chains(B) -> dict:
    """Final 2 (fork -> NLC -> swap a15) and the arms, from the kernel's own fork and NLC lists."""
    import eval_bank_all as eb
    fork = {m: B.lists[m] for m in B.lists}
    nlc = nlc_lists(B)
    V, info = vote(B, nlc)
    out = {"fork": fork, "nlc": nlc, "F2": swap(B, nlc, A15), "F2b15": swap(B, nlc, AB15),
           "F2+V": swap(B, V, A15), "F2b15+V": swap(B, V, AB15), "_vote_info": info}
    # information: G5's position (the vote before NLC, as G5 read it)
    Vg5, _ = vote(B, fork)
    out["G5pos F2+V"] = swap(B, eb.step_nlc(B, Vg5, {}), A15)
    out["G5pos F2"] = swap(B, eb.step_nlc(B, fork, {}), A15)
    return out


# --- comparison and the bar -------------------------------------------------------------------------------------

def compare(B, arm: dict, ref: dict, mids, n_boot: int = N_BOOT) -> dict:
    import w20_dropin_parity as w20
    mids = [m for m in B.mids if m in set(mids)]
    if not mids:
        return {"n": 0}
    return w20.compare(B, arm, ref, mids, n_boot)


def bar(r: dict) -> dict:
    """The section 3.4 bar on one deciding set."""
    if not r.get("n"):
        return {"pass": False, "why": "empty set"}
    net = r["gained"] - r["lost"]
    ok_ci = r["ci90"][0] >= BAR["ci_lo_min"]
    ok_net = net >= BAR["net_r1_min"]
    ok_lost = r["lost"] <= BAR["lost_per_100_max"] * r["n"] / 100.0
    why = [w for w, ok in (("CI lower < 0", ok_ci), (f"rank-1 net {net:+d} < +2", ok_net),
                           (f"lost {r['lost']} > {r['n'] / 100.0:.2f}", ok_lost)) if not ok]
    return {"pass": ok_ci and ok_net and ok_lost, "net_r1": net, "why": "; ".join(why) or "all three hold"}


def sets_for(B, bank_name: str, sub: pd.DataFrame | None = None) -> dict:
    s = load_subsets() if sub is None else sub
    s = s[s.bank == bank_name]
    allm = set(B.mids)
    out = {"all": allm,
           "glice_honest": set(s[s.glice_honest].molecule_id) & allm,
           "glice_relaxed": set(s[s.glice_relaxed].molecule_id) & allm,
           "msg_present": set(s[~s.glice_honest].molecule_id) & allm}
    if bank_name == "np":
        out["honest95"] = set(s[s.honest95].molecule_id) & allm
        out["honest95_glice"] = set(s[s.honest95 & s.glice_honest].molecule_id) & allm
    if bank_name in ("np", "g8") and CV178.is_file():
        cv = set(pd.read_parquet(CV178).molecule_id.astype(str))
        out["cv178"] = cv & allm
        out["cv178_glice"] = cv & out["glice_honest"]
    out["weak"] = set(B.weak) & allm
    out["nonweak"] = allm - set(B.weak)
    out["glice_honest_nonlib"] = {m for m in out["glice_honest"] if B.lm.get(m, 0.0) < VOTE["lib_tau"]}
    return out


def exposure(B, C: dict, mids) -> dict:
    """Where the vote can act: non-library lists of 2-25 entries with an active GL/ICE family, truth listed."""
    info = C["_vote_info"]
    el = set(info["eligible"]) & set(mids)
    sc = glice_scores(B, C["nlc"])
    act = {m for m in el if np.nanstd(np.array(list(sc[m].values()) or [0.0])) > 1e-9}
    return {"n": len(set(mids)), "eligible": len(el), "vote_active": len(act),
            "locked_q05": len(set(info["locked"]) & act),
            "r1_moved_by_vote": sum(C["F2+V"][m][0] != C["F2"][m][0] for m in mids if m in C["F2"])}


def inlist(B, lists: dict, mids) -> dict:
    """G5's gate-A instrument for the vote alone (information): non-library lists whose top 25 holds the truth and
    whose z-sum is not constant; the truth's rank when the list is sorted by the z-sum (ties: list order, metric
    keys collapsed). Also the list's own top-1 rate on the same lists."""
    sc = glice_scores(B, lists)
    rows = []
    for m in sorted(set(mids) & set(B.mids)):
        if B.lm.get(m, 0.0) >= VOTE["lib_tau"]:
            continue
        L = list(lists[m])[:VOTE["list_top"]]
        ks = [B.key.get(s) for s in L]
        if B.tkey[m] not in ks:
            continue
        v = [sc[m].get(s, 0.0) for s in L]
        if np.std(v) <= 1e-9:
            continue
        seen = []
        for i in sorted(range(len(L)), key=lambda i: (-v[i], i)):
            if ks[i] not in seen:
                seen.append(ks[i])
        r = seen.index(B.tkey[m]) + 1
        rows.append((r, ks.index(B.tkey[m]) + 1))
    if not rows:
        return {"n": 0}
    r = np.array([x for x, _ in rows])
    f = np.array([y for _, y in rows])
    return {"n": len(rows), "top1": round(float((r == 1).mean()), 3), "mrr": round(float((1 / r).mean()), 3),
            "top3": round(float((r <= 3).mean()), 3), "list_top1": round(float((f == 1).mean()), 3)}


# --- reads ------------------------------------------------------------------------------------------------------

DECIDING = ("A1 F2+V vs F2", "A2 F2b15+V vs F2b15")
CV178 = ROOT / "data" / "processed" / "bank_np" / "cv178" / "bank_truth.parquet"


def reads(B, bank_name: str, sub: pd.DataFrame | None = None, n_boot: int = N_BOOT) -> dict:
    C = chains(B)
    S = sets_for(B, bank_name, sub)
    pairs = {"A1 F2+V vs F2": ("F2+V", "F2"), "A2 F2b15+V vs F2b15": ("F2b15+V", "F2b15"),
             "info F2b15+V vs F2": ("F2b15+V", "F2"), "info b15: F2b15 vs F2": ("F2b15", "F2"),
             "info G5 position: V before NLC": ("G5pos F2+V", "G5pos F2")}
    res = {"bank": bank_name, "n": len(B.mids), "sets": {k: len(v) for k, v in S.items()},
           "parity_F2_vs_kernel_final": None, "exposure": {}, "reads": {}}
    fin = B.layers.get("bank_lists_final.csv")
    if fin:
        res["parity_F2_vs_kernel_final"] = f"{sum(C['F2'][m] == fin[m] for m in B.mids)} / {len(B.mids)}"
    for sn in ("all", "glice_honest", "glice_relaxed", "msg_present"):
        res["exposure"][sn] = exposure(B, C, S[sn])
    sub_ = load_subsets() if sub is None else sub
    sub_ = sub_[sub_.bank == bank_name]
    res["inlist_vote"] = {f: inlist(B, C["nlc"], set(sub_[sub_.msg_fold == f].molecule_id))
                          for f in ("train", "val", "test", "none")}
    res["inlist_vote"]["all"] = inlist(B, C["nlc"], B.mids)
    for pn, (a, r) in pairs.items():
        res["reads"][pn] = {}
        for sn, mids in S.items():
            x = compare(B, C[a], C[r], mids, n_boot)
            if x.get("n"):
                x["bar"] = bar(x)
            res["reads"][pn][sn] = x
    return res


# --- calibration (section 4) --------------------------------------------------------------------------------------

def dedup(B, lists: dict) -> dict:
    """W10 fix 3 as a bank replay: keep the first of each metric key (unkeyed entries kept)."""
    out = {}
    for m, L in lists.items():
        seen, keep = set(), []
        for s in L:
            k = B.key.get(s)
            if k is not None and k in seen:
                continue
            if k is not None:
                seen.add(k)
            keep.append(s)
        out[m] = keep
    return out


def dreams_scores(bank_name: str) -> dict | None:
    import eval_bank_hj as eh
    p = DREAMS.get(bank_name)
    if p is None or not p.is_file():
        return None
    return eh.load_scores(p)


def lever_lists(B, bank_name: str) -> dict:
    import eval_bank_all as eb
    import eval_stack_hj as es
    fork = {m: B.lists[m] for m in B.lists}
    sA = swap(B, fork, A15)
    out = {"L1 swap (#12 - #7)": (sA, fork),
           "L2 swap-fix (#13 - #12)": (dedup(B, sA), sA),
           "L3 swap-b (#14 - #12)": (swap(B, fork, es.SWAPS["swap_b6"]), sA),
           "L4 W4-a (#11 - #7)": (eb.step_rrf(B, fork, {}, mode="w4a"), fork),
           "L5 banany338 4-of-4 (v26 - v24)": (swap(B, fork, es.SWAPS["swap_ab"]), sA)}
    S = dreams_scores(bank_name)
    if S is not None:
        D, _ = es.dreams_lists(B, S, sA)
        out["L6 DreaMS mlock (#15 - #12)"] = (D, sA)
        Dt, _ = es.dreams_lists(B, S, sA, lib_tail=True)
        out["L7 swap-last + lib-tail (#16 - #15)"] = (swap(B, Dt, es.POST["ab6"]), D)
    return out


def calib(n_boot: int = N_BOOT) -> dict:
    res = {}
    for bank_name in ("np", "v1"):
        B = bank(bank_name)
        S = sets_for(B, bank_name)
        L = lever_lists(B, bank_name)
        res[bank_name] = {}
        for nm, (arm, ref) in L.items():
            res[bank_name][nm] = {sn: compare(B, arm, ref, S[sn], n_boot) for sn in S}
    return res


def predicts(res: dict) -> dict:
    """Descriptive fit of each bank subset to the board (section 4.1): sign hits on the levers the board moved,
    'flat' hits (|pred| <= 0.004) on the levers the board read 0.000, and the mean absolute error."""
    out = {}
    for bank_name, levers in res.items():
        names = sorted({sn for v in levers.values() for sn in v})
        for sn in names:
            hits = flat = n_mv = n_fl = 0
            err = []
            for nm, (bd, _) in BOARD.items():
                x = (levers.get(nm) or {}).get(sn)
                if not x or not x.get("n"):
                    continue
                p = x["delta"]
                err.append(abs(p - bd))
                if bd == 0.0:
                    n_fl += 1
                    flat += abs(p) <= 0.004
                else:
                    n_mv += 1
                    hits += (p > 0) == (bd > 0) and p != 0.0
            out[f"{bank_name}:{sn}"] = {"sign_hits": f"{hits}/{n_mv}", "flat_hits": f"{flat}/{n_fl}",
                                        "mae": round(float(np.mean(err)), 4) if err else None}
    return out


# --- parity with published numbers ----------------------------------------------------------------------------------

def parity(n_boot: int = N_BOOT) -> dict:
    """G5 3.4 control open-mlock (+0.0135 [-0.0013, +0.0285], +10 / -4, vs G5's replayed chain) and G4 4 (final 2 +
    b15 +0.0137 [+0.0041, +0.0255], +5 / -0): published numbers, reproduced before any new read."""
    import g5_own_scorer as g5
    B = bank("np")
    clean = {k: {m: {s: float(v) for s, v in (d or {}).items() if v is not None and math.isfinite(float(v))}
                 for m, d in B.scores[k].items()} for k in ("gl", "ice")}
    ctrl_g5 = g5.zsum_lists([clean["gl"], clean["ice"]])
    ours = glice_scores(B, {m: B.lists[m] for m in B.mids})
    same = all(np.allclose([ctrl_g5[m][s] for s in ours[m]], list(ours[m].values())) for m in ours)
    j = g5.judge("control", n_boot, own=ctrl_g5, arms_only=("open-mlock",), strata=False)
    C = chains(B)
    return {"vote_scores_equal_g5": bool(same),
            "g5_control_open_mlock": {k: j["open-mlock"]["all"][k] for k in ("delta", "ci90", "gained", "lost")},
            "g4_F2b15_vs_F2": {k: v for k, v in compare(B, C["F2b15"], C["F2"], B.mids, n_boot).items()
                               if k in ("delta", "ci90", "gained", "lost")},
            "F2_vs_kernel_final": sum(C["F2"][m] == B.layers["bank_lists_final.csv"][m] for m in B.mids)}


# --- the two built arms (section 7; main's request after the KILL) -----------------------------------------------------

G8_DIR = OUT / "casmi26-0527-bank-npcv_v1"
ARM_PAIRS = (("vote-swap vs final 2", "F2+V", "F2"),
             ("vote-noswap vs final 2", "NLC+V", "F2"),
             ("vote-noswap vs final 2 noswap", "NLC+V", "nlc"),
             ("info: final 2 noswap vs final 2", "nlc", "F2"),
             ("info: vote-swap vs vote-noswap", "F2+V", "NLC+V"))


def arms_replay(n_boot: int = N_BOOT) -> dict:
    """Both built arms (fork -> NLC -> V -> swap a15, and fork -> NLC -> V) against final 2 and its no-swap twin, on
    bank-np (leaky scorers) and G8's honest bank (Stage-1 CV scorers; stock GL / ICE), all 222 lists replayed as the
    kernel runs them, read on all / cv178, split by MassSpecGym fold (train vs off-train = val, test, absent)."""
    sub = load_subsets()
    s = sub[sub.bank == "np"].set_index("molecule_id")
    cv = set(pd.read_parquet(CV178).molecule_id.astype(str)) if CV178.is_file() else set()
    banks = [("np (leaky)", bank("np"))]
    if (G8_DIR / "bank_e160_state.json").is_file():
        banks.append(("g8 (honest)", bank("g8", G8_DIR, TRUTHS["np"] / "bank_truth.parquet",
                                          TRUTHS["np"] / "bank_test.parquet")))
    res = {}
    for bn, B in banks:
        C = chains(B)
        C["NLC+V"] = vote(B, C["nlc"])[0]
        mids = list(B.mids)
        fold = {m: s.loc[m, "msg_fold"] for m in mids}
        sets = {"all": mids, "all msg_train": [m for m in mids if fold[m] == "train"],
                "all off_train": [m for m in mids if fold[m] != "train"]}
        if cv:
            sets.update({"cv178": [m for m in mids if m in cv],
                         "cv178 msg_train": [m for m in mids if m in cv and fold[m] == "train"],
                         "cv178 off_train": [m for m in mids if m in cv and fold[m] != "train"]})
        res[bn] = {pn: {sn: compare(B, C[a], C[r], ms, n_boot) for sn, ms in sets.items()} for pn, a, r in ARM_PAIRS}
        res[bn]["_mrr"] = {k: {sn: round(float(np.mean([eb_rr(B, C[k][m], m) for m in ms])), 4)
                               for sn, ms in sets.items()} for k in ("F2", "F2+V", "nlc", "NLC+V")}
    return res


def eb_rr(B, L, m) -> float:
    import eval_bank_all as eb
    return eb.rr(B, L, m)


# --- G8's honest bank ------------------------------------------------------------------------------------------------

def g8(bank_dir: Path, truth: Path | None, test: Path | None, n_boot: int = N_BOOT) -> dict:
    """The section 3 reads on G8's honest bank: every molecule, and its GL/ICE-honest (MassSpecGym-absent) part."""
    B = bank("g8", bank_dir, truth, test)
    t = pd.read_parquet(B.truth_path)
    if "ik14_plain" not in t.columns:
        t = t.assign(ik14_plain=t.ik14)
    t = t[t.molecule_id.astype(str).isin(set(B.mids))]
    r = msg_fold_of(t, load_msg()).assign(bank="g8", honest95=False)
    r["glice_honest"] = r.msg_fold == "none"
    r["glice_relaxed"] = r.msg_fold.isin(("none", "test"))
    res = reads(B, "g8", sub=r, n_boot=n_boot)
    res["msg_folds"] = r.msg_fold.value_counts().to_dict()
    return res


# --- output ------------------------------------------------------------------------------------------------------

def _fmt(x: dict) -> str:
    if not x or not x.get("n"):
        return "n 0"
    return (f"n {x['n']} {x['delta']:+.4f} [{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] +{x['gained']}/-{x['lost']}"
            f" r1chg {x['r1_changed']} moved {x['truth_moved']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["msg-table", "subsets", "parity", "calib", "read", "g8", "arms"])
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--boot", type=int, default=N_BOOT)
    ap.add_argument("--bank-dir", type=Path)
    ap.add_argument("--truth", type=Path)
    ap.add_argument("--test", type=Path)
    a = ap.parse_args(argv)
    res: dict = {}
    if a.cmd == "msg-table":
        t = msg_table(a.paths)
        MSG_TABLE.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(MSG_TABLE, "wt", encoding="utf-8") as fh:
            t[["ik14", "mkey", "fold", "folds", "n_spectra_v15", "in_v10", "in_v15"]].to_csv(fh, index=False)
        say(f"{MSG_TABLE}: {len(t)} ik14, folds {t.fold.value_counts().to_dict()}, "
            f"v10 {int(t.in_v10.sum())}, v15 {int(t.in_v15.sum())}, mkeys {int((t.mkey != '').sum())}")
        return 0
    if a.cmd == "subsets":
        s = build_subsets()
        s.to_csv(SUBSETS, index=False)
        for b, g in s.groupby("bank"):
            say(b, len(g), g.msg_fold.value_counts().to_dict(), "match", g.msg_match.value_counts().to_dict(),
                "glice_honest", int(g.glice_honest.sum()), "relaxed", int(g.glice_relaxed.sum()),
                "honest95 & glice", int((g.honest95 & g.glice_honest).sum()))
        return 0
    if a.cmd == "parity":
        res = parity(a.boot)
        say(json.dumps(res, indent=1))
    elif a.cmd == "calib":
        res = calib(a.boot)
        res["_predicts"] = predicts({k: v for k, v in res.items() if not k.startswith("_")})
        for bank_name in ("np", "v1"):
            for nm, v in res[bank_name].items():
                say(f"[{bank_name}] {nm} (board {BOARD[nm][0]:+.3f})")
                for sn, x in v.items():
                    say(f"    {sn:22s} {_fmt(x)}")
        say(json.dumps(res["_predicts"], indent=1))
    elif a.cmd == "arms":
        res = arms_replay(a.boot)
        for bn, r in res.items():
            say(f"== {bn}: MRR {r['_mrr']}")
            for pn, v in r.items():
                if pn.startswith("_"):
                    continue
                say(f"  {pn}")
                for sn, x in v.items():
                    say(f"    {sn:18s} {_fmt(x)}")
    elif a.cmd in ("read", "g8"):
        if a.cmd == "read":
            res = {b: reads(bank(b), b, n_boot=a.boot) for b in ("np", "v1")}
        else:
            res = {"g8": g8(a.bank_dir, a.truth, a.test, a.boot)}
        for b, r in res.items():
            say(f"== bank {b}: n {r['n']}, sets {r['sets']}, F2 parity {r['parity_F2_vs_kernel_final']}")
            say(f"   exposure {r['exposure']}")
            say(f"   in-list (vote alone, by MassSpecGym fold) {r['inlist_vote']}")
            for pn, v in r["reads"].items():
                say(f"  {pn}")
                for sn, x in v.items():
                    b_ = x.get("bar", {})
                    say(f"    {sn:22s} {_fmt(x)}" + (f"  bar {'PASS' if b_.get('pass') else 'fail'} ({b_.get('why')})"
                                                      if pn in DECIDING else ""))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(res, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
