"""scripts/eval_arbiter_bank.py on a synthetic bank dump in the real format (no Kaggle, no third-party code)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import eval_arbiter_bank as ea  # noqa: E402

# isomer sets (same formula inside a set) and one off-formula decoy
C7H8O = ["Cc1ccccc1O", "Cc1cccc(O)c1", "Cc1ccc(O)cc1", "COc1ccccc1", "OCc1ccccc1"]
C6H12O = ["CCCCCC=O", "CCCCC(C)=O", "CCCC(=O)CC", "OC1CCCCC1", "CC(C)CCC=O"]
DECOY = "c1ccccc1"


def _scores(L, pref, n_up=4, ice=False, gl=False):
    """Per scorer {smi: score}: the leader L[0] gets 0.5; ``pref`` gets 0.9 in the first n_up neural scorers, 0.1
    in the rest; others 0.2. ICE / GL get the same pattern when on."""
    out = {}
    for j, nm in enumerate(ea.SCORERS):
        if nm == "ice" and not ice or nm == "gl" and not gl:
            continue
        d = {s: 0.2 for s in L}
        d[L[0]] = 0.5
        if pref is not None:
            up = (j < n_up) if nm in ea.NEURAL else True
            d[pref] = 0.9 if up else 0.1
        out[nm] = d
    return out


def test_zmap_matches_definition():
    z = ea.zmap(["a", "b", "c"], {"a": 1.0, "b": 2.0, "c": None})
    assert z["a"] == pytest.approx(-1.0) and z["b"] == pytest.approx(1.0) and math.isnan(z["c"])
    assert all(math.isnan(v) for v in ea.zmap(["a", "b"], {"a": 1.0}).values())
    assert ea.zmap(["a", "b"], {"a": 1.0, "b": 1.0}) == {"a": 0.0, "b": 0.0}


def _S(per_mid):
    S = {nm: {} for nm in ea.SCORERS}
    for mid, d in per_mid.items():
        for nm, v in d.items():
            S[nm][mid] = v
    return S


def _ctx(lists):
    smi = {s for L in lists.values() for s in L}
    form = ea.formulas(sorted(smi))
    key = {s: s for s in smi}
    return form, key


def test_sanpier_arm_a_rules():
    L = [C7H8O[0], DECOY, C7H8O[3], C7H8O[1]]
    lists = {"m1": L, "m2": L, "m3": L, "m4": L, "m5": L}
    S = _S({"m1": _scores(L, C7H8O[3]),                 # all four agree, ICE-blind -> eligible
            "m2": _scores(L, C7H8O[3], n_up=3),         # one scorer disagrees -> not
            "m3": _scores(L, DECOY),                    # challenger off-formula -> not
            "m4": _scores(L, C7H8O[3], ice=True),       # ICE-covered -> arm b, not a
            "m5": _scores(L, C7H8O[1])})                # library guarded
    form, key = _ctx(lists)
    lm = {"m5": 0.9}
    elig, st = ea.sanpier_arm("a", lists, S, lm, form, key)
    assert [e["mid"] for e in elig] == ["m1"] and elig[0]["chal"] == C7H8O[3] and elig[0]["rank"] == 3
    assert st["lib_guarded"] == 1 and st["lists"] == 4
    eb, _ = ea.sanpier_arm("b", lists, S, lm, form, key)
    assert [e["mid"] for e in eb] == ["m4"]
    # swap-b (6 of 6): m4 has ICE only -> out; with GL too and both agreeing -> in; GL against -> out
    S6 = _S({"m4": _scores(L, C7H8O[3], ice=True), "m6": _scores(L, C7H8O[3], ice=True, gl=True),
             "m7": dict(_scores(L, C7H8O[3], ice=True, gl=True), gl={s: (0.1 if s == C7H8O[3] else 0.5) for s in L})})
    l6 = {"m4": L, "m6": L, "m7": L}
    assert [e["mid"] for e in ea.sanpier_arm("b", l6, S6, {}, form, key, agree6=True)[0]] == ["m6"]
    assert {e["mid"] for e in ea.sanpier_arm("b", l6, S6, {}, form, key)[0]} == {"m4", "m6", "m7"}
    # the same metric key is never a challenger
    key2 = dict(key, **{C7H8O[3]: key[C7H8O[0]]})
    assert ea.sanpier_arm("a", {"m1": L}, S, lm, form, key2)[0] == []
    assert ea.swap_to_front(L, L[0], C7H8O[3]) == [C7H8O[3], C7H8O[0], DECOY, C7H8O[1]]


def test_arbiter_votes_and_gates():
    L = C6H12O[:4]
    full = _scores(L, L[1], ice=True, gl=True)                   # 6 of 6 prefer rank 2
    five = dict(full, v11={**full["v11"], L[1]: 0.1})            # 5 of 6
    four = dict(five, cp={**five["cp"], L[1]: 0.1})              # 4 of 6
    neg4 = {k: v for k, v in full.items() if k in ea.NEURAL}     # negative mode: 4 of 4
    neg3 = dict(neg4, v9={**neg4["v9"], L[1]: 0.1})              # 3 of 4
    three = {k: full[k] for k in ("v10", "v9", "cp")}            # only 3 scorers active
    S = _S({"f6": full, "f5": five, "f4": four, "n4": neg4, "n3": neg3, "t3": three})
    lm: dict = {}
    fires = lambda m, k, c=0.825, fam=False: ea.arbiter_fires(m, L, S, lm, k, c, fam)  # noqa: E731
    assert fires("f6", 6) and fires("f5", 5) and not fires("f5", 6) and fires("f4", 4) and not fires("f4", 5)
    assert fires("n4", 6) and fires("n4", 4) and not fires("n3", 4) and not fires("t3", 4)
    lm["f6"] = 0.6
    assert fires("f6", 5, 0.65) and not fires("f6", 5, 0.5)
    # family support: x family (v11, cp) both against rank 2 in f4
    assert fires("f4", 4) and not fires("f4", 4, fam=True) and fires("f5", 5, fam=True)


def _dump(tmp: Path):
    """A bank output dir + truth + test: 8 lists. ICE-blind isomer lists with the truth at rank 2 or 3 and an agreed
    challenger (arm a right 3x, wrong 1x), ICE-covered lists where 5 of 6 prefer rank 2 (right 2x, wrong 1x), one
    library list."""
    d = tmp / "out"
    d.mkdir()
    rows, truth, S_mid, lm, test = [], [], {}, {}, []
    spec = [  # mid, list, truth, preferred (challenger / rank 2), ice?, library_max, mode
        ("a1", [C7H8O[0], C7H8O[1], C7H8O[2]], C7H8O[1], C7H8O[1], False, 0.1, "negative"),
        ("a2", [C7H8O[0], DECOY, C7H8O[2]], C7H8O[2], C7H8O[2], False, 0.2, "negative"),
        ("a3", [C7H8O[3], C7H8O[4], C7H8O[0]], C7H8O[4], C7H8O[4], False, 0.3, "negative"),
        ("a4", [C7H8O[4], C7H8O[2], C7H8O[3]], C7H8O[4], C7H8O[2], False, 0.3, "negative"),   # wrong swap
        ("b1", [C6H12O[0], C6H12O[1], C6H12O[2]], C6H12O[1], C6H12O[1], True, 0.4, "positive"),
        ("b2", [C6H12O[2], C6H12O[3], C6H12O[4]], C6H12O[3], C6H12O[3], True, 0.6, "positive"),
        ("b3", [C6H12O[4], C6H12O[0], C6H12O[1]], C6H12O[4], C6H12O[0], True, 0.4, "positive"),  # wrong swap
        ("l1", [C6H12O[1], C6H12O[0], C6H12O[2]], C6H12O[1], C6H12O[0], True, 0.95, "positive"),
    ]
    for mid, L, t, pref, ice, lmax, mode in spec:
        rows.append({"molecule_id": mid, "smiles": ";".join(L)})
        truth.append({"molecule_id": mid, "smiles": t, "ik14": t})
        sc = _scores(L, pref, ice=ice, gl=ice)
        if ice:   # make it 5 of 6: v11 against
            sc["v11"] = {**sc["v11"], pref: 0.1}
        S_mid[mid] = sc
        lm[mid] = lmax
        test.append({"molecule_id": mid, "spectrum_id": "s_" + mid, "ionization_mode": mode})
    pd.DataFrame(rows).to_csv(d / "submission_pre_rrf.csv", index=False)
    S = _S(S_mid)
    (d / "w4_scores.json").write_text(json.dumps({k: S[k] for k in ("v10", "v9", "cp", "v11")}))
    (d / "w4_icegl.json").write_text(json.dumps({k: S[k] for k in ("ice", "gl")}))
    pd.DataFrame({"molecule_id": list(lm), "library_max": list(lm.values())}).to_parquet(
        d / "frozen_candidate_evidence.parquet", index=False)
    (d / "e160_x_audit.json").write_text(json.dumps({"status": "applied"}))
    pd.DataFrame(truth).to_parquet(tmp / "truth.parquet", index=False)
    pd.DataFrame(test).to_parquet(tmp / "test.parquet", index=False)
    return d


def test_end_to_end_synthetic(tmp_path, monkeypatch):
    import casmi.metric as cm
    monkeypatch.setattr(cm, "mkeys", lambda smi, n_jobs=None: list(smi))
    d = _dump(tmp_path)
    rc = ea.main([str(d), "--truth", str(tmp_path / "truth.parquet"), "--test", str(tmp_path / "test.parquet"),
                  "--cap", "400"])
    assert rc == 0
    rep = json.loads((d / "arbiter_bank_eval_fork.json").read_text())
    a = rep["sanpier"]["a_uncapped"]["all"]
    assert (a["fired"], a["promoted"], a["demoted"]) == (4, 3, 1) and a["precision"] == 0.75
    # a1: 0.5 -> 1, a2: 1/3 -> 1, a3: 0.5 -> 1, a4: 1 -> 0.5
    assert a["net_rr"] == pytest.approx(0.5 + 2 / 3 + 0.5 - 0.5, abs=1e-3)
    # the 5-of-6 gate on the ICE-covered lists: b1, b3 at lm 0.4; b2 at 0.6 only from the 0.65 ceiling; l1 never
    g = rep["arbiter"]["k5_lm0.5"]["outside_a"]["all"]
    assert (g["fired"], g["promoted"], g["demoted"]) == (2, 1, 1)
    g = rep["arbiter"]["k5_lm0.65"]["outside_a"]["all"]
    assert (g["fired"], g["promoted"], g["demoted"]) == (3, 2, 1)
    assert rep["arbiter"]["k6_lm0.825"]["outside_a"]["all"]["fired"] == 0
    # weak = positive-only, no library match: the b lists
    assert rep["groups"] == {"nonweak": 4, "weak": 3, "lib": 1}
    assert rep["arbiter"]["k5_lm0.65"]["outside_a"]["weak"]["fired"] == 3
    assert rep["arbiter"]["k5_lm0.65"]["ice_covered"]["all"]["fired"] == 3 and rep["ice_blind_lists"] == 4
    assert isinstance(rep["kill"], bool)
    assert rep["swap_b_kill"]["b6_fired"] == 0 and rep["swap_b_kill"]["kill"] is None   # v11 dissents on every b list
    assert rep["sanpier"]["swap_b"]["all"]["fired"] == 4                                  # arm a's four (cap 400)


def test_wilson():
    lo, hi = ea.wilson(15, 20)
    assert 0.5 < lo < 0.75 < hi < 0.95
    assert ea.wilson(0, 0) == (0.0, 0.0)
