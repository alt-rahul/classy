"""scripts/eval_bank_hj.py: the HJ arms replayed on a synthetic bank (no Kaggle, no models)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import eval_bank_all as eb  # noqa: E402
import eval_bank_hj as eh  # noqa: E402


def _bank(tmp_path: Path) -> eb.Bank:
    lists = {m: [f"{m}_{i}" for i in range(5)] for m in ("m1", "m2", "m3")}
    key = {s: s.upper().ljust(14, "X")[:14] for L in lists.values() for s in L}
    tkey = {"m1": key["m1_2"], "m2": key["m2_0"], "m3": key["m3_4"]}
    fork = {"v10": {m: {s: 5.0 - i for i, s in enumerate(L)} for m, L in lists.items()}}
    fork["v10"]["m2"] = {s: (10.0 if i == 0 else 1.0 - 0.1 * i) for i, s in enumerate(lists["m2"])}
    truth = tmp_path / "bank_truth.parquet"
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "np_like": [True, False, False],
                  "np_score": [1.0, -2.0, -1.0]}).to_parquet(truth, index=False)
    return eb.Bank(d=tmp_path, bank="v1", truth_path=truth, test_path=tmp_path, base_file="submission_pre_rrf.csv",
                   lists=lists, raw={}, mids=sorted(lists), truth={}, tkey=tkey, key=key, form={}, scores=fork,
                   lm={"m1": 0.1, "m2": 0.2, "m3": 0.9}, lm_frozen={}, weak=set(), blind=set(), all_pos={},
                   e160={}, layers={}, top25={}, pool={})


def _scores(tmp_path: Path, B: eb.Bank) -> Path:
    rows = []
    for m, L in B.lists.items():
        for i, s in enumerate(L):
            # m1: the truth (base 3) first for every model; m2: base 2 first for every model (rank 1 is the truth)
            top = {"m1": 2, "m2": 1, "m3": 4}[m]
            v = 1.0 if i == top else -0.1 * i
            rows.append({"molecule_id": m, "smiles": s + "_alt" if m == "m1" and i == 4 else s,
                         "mkey": B.key[s], "dg0": v, "dg1": v, "fw0": v, "fw1": v})
    p = tmp_path / "hj_bank_scores.parquet"
    pd.DataFrame(rows).to_parquet(p, index=False)
    return p


def test_arms_on_a_synthetic_bank(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    rep = eh.run(tmp_path, _scores(tmp_path, B), n_boot=200)
    a = rep["arms"]
    assert rep["notes"]["eligible"] == 2                       # m3 is a library list
    assert rep["notes"]["family_cover"] == {"dreams": 2, "fwd": 2}
    free = a["hj_free"]["all"]
    assert (free["gained"], free["lost"], free["r1_changed"]) == (1, 1, 2)
    lock = a["hj_lock"]["all"]
    assert (lock["gained"], lock["lost"], lock["r1_changed"]) == (0, 0, 0)
    # m2 has the larger fork margin: the top half locked keeps its truth at rank 1, m1 still gains
    ml = a["hj_mlock_q50"]["all"]
    assert (ml["gained"], ml["lost"]) == (1, 0)
    assert a["hj_agree"]["all"]["gained"] == 1 and a["hj_agree"]["all"]["lost"] == 1
    # NP stratum = m1 (np_like): the free arm gains there
    assert a["hj_free"]["np"]["n"] == 1 and a["hj_free"]["np"]["gained"] == 1 and a["hj_free"]["np"]["delta"] > 0
    assert rep["notes"]["np_strata"] == {"np": 1, "npq": 1}
    d = rep["notes"]["decision"]
    assert set(d) == set(eh.PRIMARIES)
    # m1 +2/3, m2 -1/2, m3 0: delta +0.056 passes, the CI (3 molecules) does not
    assert d["hj_free"]["pass_np"] and d["hj_free"]["pass_delta"] and not d["hj_free"]["pass_ci"]
    assert not d["hj_free"]["board"]
    assert "Decision rule" in eh.markdown(rep) and d["hj_free"]["np_stratum"] == "npq"
    # cross-fit absolute mode: each half takes the other's median (one list each): m1 (0.71) < m2's 2.46 -> free,
    # m2 (2.46) >= m1's 0.71 -> locked
    x = a["hj_mlock_x50"]["all"]
    assert (x["gained"], x["lost"]) == (1, 0)
    assert a["hj_dreams_mlock50"]["all"]["lost"] == 0


def test_fork_margin_and_key_fallback():
    L = ["a", "b", "c"]
    assert eh.fork_margin(L, "m", {"x": {"m": {"a": 3.0, "b": 1.0, "c": 2.0}}}) > 0
    assert eh.fork_margin(L, "m", {"x": {"m": {"a": 1.0}}}) == 0.0
    S = {"dg0": {"m": {"#key": {"KKKKKKKKKKKKKK": 2.0}, "a": 1.0}}}
    sc = eh.list_scores(S, "m", ["a", "b"], {"b": "KKKKKKKKKKKKKK-XYZ"})
    assert sc["dg0"]["m"] == {"a": 1.0, "b": 2.0}


def test_glft_external_primary_and_pending(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    sc = _scores(tmp_path, B)
    rep = eh.run(tmp_path, sc, n_boot=100, ext={"glft": tmp_path / "missing.parquet"})
    d = rep["notes"]["decision"]["hj_dreams_glft_w05_mlock50"]
    assert d["board"] == "pending" and rep["notes"]["ext"]["glft"]["missing"]
    assert "pending" in eh.markdown(rep)
    # GLACIER-ft (by metric key) puts m1's truth first; m2 uncovered -> DreaMS only there
    rows = [{"molecule_id": "m1", "mkey": B.key[s], "score": (5.0 if i == 2 else -float(i))}
            for i, s in enumerate(B.lists["m1"])]
    pd.DataFrame(rows).to_parquet(tmp_path / "glft.parquet", index=False)
    rep = eh.run(tmp_path, sc, n_boot=100, ext={"glft": tmp_path / "glft.parquet"})
    assert rep["notes"]["glft_active_lists"] == 1 and rep["notes"]["ext"]["glft"]["molecules"] == 1
    a = rep["arms"]
    assert a["hj_dreams_glft"]["all"]["gained"] == 1          # W 1 / 1: the truth at base 3 first in both -> rank 1
    assert a["hj_dreams_glft_w05"]["all"]["r1_changed"] == 0  # W 0.5 / 0.5 is not enough to pass a leader ranked 2nd
    assert rep["notes"]["decision"]["hj_dreams_glft_w05_mlock50"]["board"] in (True, False)


def test_glft_fold_models_form_one_family(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    sc = _scores(tmp_path, B)
    for name, top in (("gf0", 2), ("gf1", 2)):
        rows = [{"molecule_id": "m1", "mkey": B.key[s], "score": (5.0 if i == top else -float(i))}
                for i, s in enumerate(B.lists["m1"])]
        pd.DataFrame(rows).to_parquet(tmp_path / f"{name}.parquet", index=False)
    rep = eh.run(tmp_path, sc, n_boot=100, ext={"gf0": tmp_path / "gf0.parquet", "gf1": tmp_path / "gf1.parquet"})
    assert rep["notes"]["glft_models"] == ["gf0", "gf1"] and rep["notes"]["glft_active_lists"] == 1
    assert rep["arms"]["hj_dreams_glft"]["all"]["gained"] == 1
    assert rep["notes"]["decision"]["hj_dreams_glft_w05_mlock50"]["board"] in (True, False)
    tb = rep["notes"]["tiebreak"]["hj_dreams_glft_w05_mlock50"]
    assert tb["comparator"] == "hj_dreams_w05_mlock50" and "npq_mrr_diff" in tb["vs"]["hj_dreams_w05_mlock50"]
    assert tb["beats_dreams_only"] is False                    # 3 molecules: the rule's CI cannot pass
    assert "Tiebreak" in eh.markdown(rep)
    # one fold only: the family is that fold
    rep = eh.run(tmp_path, sc, n_boot=100, ext={"gf1": tmp_path / "gf1.parquet"})
    assert rep["notes"]["glft_models"] == ["gf1"]


def test_harm_rule_and_v109_strata(tmp_path, monkeypatch):
    ok = {"all": {"n": 400, "delta": 0.001, "ci90": [-0.004, 0.006]},
          "npq": {"n": 100, "delta": -0.004, "ci90": [-0.009, 0.002]}}
    assert eh.decide_harm(ok)["board"] and not eh.decide(ok)["board"]
    assert not eh.decide_harm(dict(ok, all={"n": 400, "delta": -0.0001, "ci90": [-0.004, 0.003]}))["board"]
    assert not eh.decide_harm(dict(ok, all={"n": 400, "delta": 0.002, "ci90": [-0.006, 0.01]}))["board"]
    assert not eh.decide_harm(dict(ok, npq={"n": 100, "delta": -0.006, "ci90": [-0.009, 0.0]}))["board"]
    assert not eh.decide_harm(dict(ok, npq={"n": 100, "delta": 0.0, "ci90": [-0.011, 0.01]}))["board"]
    B = _bank(tmp_path)
    B.scores["v9"] = {"m1": {s: float(i) for i, s in enumerate(B.lists["m1"])},          # v9 disagrees on m1
                      "m2": {s: 5.0 - i for i, s in enumerate(B.lists["m2"])}}          # and agrees on m2
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    rep = eh.run(tmp_path, _scores(tmp_path, B), n_boot=100)
    assert rep["notes"]["v109_strata"] == {"v109_both": 1, "v109_one": 2, "v109_none": 0}
    assert set(rep["notes"]["decision_harm"]) == set(eh.REPORT_ARMS)
    assert rep["notes"]["decision_harm"]["hj_dreams_glft_w05_mlock50"]["board"] == "pending"
    assert rep["arms"]["hj_free"]["v109_both"]["n"] == 1 and "Amended rule" in eh.markdown(rep)


def test_redundant_vote_control(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    sc = _scores(tmp_path, B)
    rep = eh.run(tmp_path, sc, n_boot=100)
    assert all(d["board"] == "pending" for d in rep["notes"]["decision_ctl"].values())
    # stock GLACIER: the base order (a redundant vote) -> its arms equal the fork's lists; DreaMS (m1: truth first)
    rows = [{"molecule_id": m, "mkey": B.key[s], "score": -float(i)} for m, L in B.lists.items() for i, s in enumerate(L)]
    pd.DataFrame(rows).to_parquet(tmp_path / "glst.parquet", index=False)
    rep = eh.run(tmp_path, sc, n_boot=100, ext={"glst": tmp_path / "glst.parquet"})
    a = rep["arms"]
    assert a["ctl_glst_w05"]["all"]["r1_changed"] == 0 and a["ctl_glst_mlock50"]["all"]["r1_changed"] == 0
    vc = rep["notes"]["vs_control"]["hj_dreams_mlock50"]
    assert vc["all"]["n"] == 3 and abs(vc["all"]["diff"] - a["hj_dreams_mlock50"]["all"]["delta"]) < 1e-4
    d = rep["notes"]["decision_ctl"]
    assert d["hj_dreams_mlock50"]["control"] == "ctl_glst_mlock50" and d["hj_dreams_mlock50"]["board"] in (True, False)
    assert d["hj_dreams_glft_w05_mlock50"]["board"] == "pending"      # no GLACIER-ft file
    assert "Redundant-vote control" in eh.markdown(rep)
