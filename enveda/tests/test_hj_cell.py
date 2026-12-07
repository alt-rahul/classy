"""W2 HJ-RRF cell (scripts/hj_cell.py, inlined verbatim into the notebook by scripts/make_hjrrf.py).

Only the fusion and the fail-closed driver are tested here; the hukumjailer scorers (third-party code) run only
inside the Kaggle kernel, so ``_hj_score`` is replaced by a stub.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load("hj_cell_under_test", SCRIPTS / "hj_cell.py")
FAMS = H.HJ_DEFAULTS["HJ_FAMILIES"]


def test_family_ranks_mean_z_and_median_for_missing():
    cands = ["a", "b", "c", "d"]
    r = H._hj_family_ranks(cands, [{"a": 0.0, "b": 2.0, "c": 1.0}, {"a": 5.0, "b": 0.0}])
    assert r == [3.0, 1.0, 2.0, 2.0]
    assert H._hj_family_ranks(cands, [{"a": 1.0}, None]) is None


def test_fuse_formula_and_weights():
    s = H._hj_fuse(3, [[2.0, 1.0, 3.0], None], [0.5, 1.0], 10.0, 2.0)
    assert s[0] == pytest.approx(2 / 11 + 0.5 / 12)
    assert s[1] == pytest.approx(2 / 12 + 0.5 / 11)


def _ranks(top, n):
    order = [top] + [i for i in range(n) if i != top]
    r = [0.0] * n
    for k, i in enumerate(order, 1):
        r[i] = float(k)
    return r


def test_orders_free_vs_agree():
    n = 6
    # both families put base rank 2 first: free and agree both promote it
    free, agree = H._hj_orders(n, [_ranks(1, n), _ranks(1, n)], [1.0, 1.0], 10.0, 1.0)
    assert free[0] == 1 and agree[0] == 1
    # families disagree: free may still move the leader (here no), agree keeps it
    free, agree = H._hj_orders(n, [_ranks(1, n), _ranks(2, n)], [1.0, 1.0], 10.0, 1.0)
    assert agree[0] == 0
    # one family inactive: agree never moves rank 1
    free, agree = H._hj_orders(n, [_ranks(1, n), None], [5.0, 1.0], 10.0, 1.0)
    assert free[0] == 1 and agree[0] == 0
    for o in (free, agree):
        assert sorted(o) == list(range(n))


def test_k10_leader_needs_both_families_when_base_leader_is_second():
    # base leader at rank 2 in both families, challenger at base 3 first in both: s(c) = 1/13 + 2/11 > 1/11 + 2/12
    n = 5
    fam = [[2.0, 3.0, 1.0, 4.0, 5.0], [2.0, 3.0, 1.0, 4.0, 5.0]]
    free, agree = H._hj_orders(n, fam, [1.0, 1.0], 10.0, 1.0)
    assert free[0] == 2 and agree[0] == 2
    # only one family prefers it: the leader stays
    fam2 = [[2.0, 3.0, 1.0, 4.0, 5.0], [1.0, 3.0, 2.0, 4.0, 5.0]]
    free, agree = H._hj_orders(n, fam2, [1.0, 1.0], 10.0, 1.0)
    assert free[0] == 0 and agree[0] == 0


# --- driver ---------------------------------------------------------------------------------------------------

def _setup(tmp_path, lists, libmax):
    sub = pd.DataFrame({"molecule_id": list(lists), "smiles": [";".join(v) for v in lists.values()]})
    sub.to_csv(tmp_path / "submission.csv", index=False)
    rows = [{"molecule_id": m, "library_max": libmax.get(m, 0.1)} for m in lists]
    pd.DataFrame(rows).to_parquet(tmp_path / "frozen_candidate_evidence.parquet", index=False)
    (tmp_path / "test.parquet").write_bytes(b"stub")
    return sub


def _stub_scores(lists, top):
    """dg* and fw* both score candidate ``top[mid]`` highest, the rest by base order."""
    out = {}
    for key in ("dg0", "dg1", "fw0", "fw1"):
        out[key] = {}
        for m, c in lists.items():
            out[key][m] = {s: (10.0 if i == top.get(m, -1) else -float(i)) for i, s in enumerate(c)}
    return out


@pytest.fixture
def stubbed(monkeypatch):
    holder = {}

    def fake_score(lists, test_path, cfg, deadline, work, st):
        st["scored_lists"] = {k: len(lists) for k in ("dg0", "dg1", "fw0", "fw1")}
        return holder["fn"](lists)

    monkeypatch.setattr(H, "_hj_score", fake_score)
    return holder


def _lists():
    return {"m1": [f"C{'C' * i}O" for i in range(5)], "m2": [f"N{'C' * i}" for i in range(4)],
            "m3": [f"O{'C' * i}" for i in range(3)], "m4": ["CCCC"]}


def test_driver_free_and_agree_with_library_guard(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 2, "m2": 1, "m3": 2})
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert st["status"] == "applied", st
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    assert out.smiles[0].split(";")[0] == lists["m1"][2]          # both families agree on base 3: free promotes
    assert out.smiles[2] == sub.smiles[2]                            # library list untouched
    assert out.smiles[3] == sub.smiles[3]                            # single candidate untouched
    for a, b in zip(sub.smiles, out.smiles):
        assert sorted(a.split(";")) == sorted(b.split(";"))
    agree = pd.read_csv(tmp_path / "submission_hj_agree.csv", dtype=str, keep_default_na=False)
    assert agree.smiles[0].split(";")[0] == lists["m1"][2]
    assert (tmp_path / "submission_pre_hj.csv").read_bytes() == sub.to_csv(index=False).encode()
    aud = json.loads((tmp_path / "hj_audit.json").read_text())
    assert aud["r1_changed"]["free"] >= 1 and aud["n_lib"] == 1


def test_driver_fails_closed_on_scorer_error(tmp_path, stubbed):
    lists = _lists()
    _setup(tmp_path, lists, {})
    before = (tmp_path / "submission.csv").read_bytes()

    def boom(ls):
        raise RuntimeError("model load failed")

    stubbed["fn"] = boom
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert st["status"].startswith("kept: RuntimeError")
    assert (tmp_path / "submission.csv").read_bytes() == before
    with pytest.raises(RuntimeError):
        H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=False, test_path=str(tmp_path / "test.parquet"))
    assert (tmp_path / "submission.csv").read_bytes() == before


def test_driver_fails_closed_on_low_family_cover(tmp_path, stubbed):
    lists = _lists()
    _setup(tmp_path, lists, {})
    before = (tmp_path / "submission.csv").read_bytes()
    stubbed["fn"] = lambda ls: {k: v for k, v in _stub_scores(ls, {"m1": 3}).items() if k.startswith("dg")}
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert st["status"].startswith("kept: _HJFail: family fwd")
    assert (tmp_path / "submission.csv").read_bytes() == before


def test_driver_session_guard_and_off(tmp_path, stubbed):
    lists = _lists()
    _setup(tmp_path, lists, {})
    before = (tmp_path / "submission.csv").read_bytes()
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 3})
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=True, nb_t0=0.0,
                   test_path=str(tmp_path / "test.parquet"))
    assert st["status"] == "kept: _HJFail: session guard"
    st = H._hj_run({"HJ_MODE": "off"}, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert st["status"] == "off"
    assert (tmp_path / "submission.csv").read_bytes() == before


def test_commit_exercise_lifts_library_guard(tmp_path, stubbed):
    lists = {"m1": [f"C{'C' * i}O" for i in range(5)]}
    _setup(tmp_path, lists, {"m1": 0.95})
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 1})
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=False, test_path=str(tmp_path / "test.parquet"))
    assert st["exercise"] is True and st["n_eligible"] == 1 and st["status"] == "applied"


def test_driver_margin_lock(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 2, "m2": 1})
    # fork scorers: m1 has a large top-1 margin (locked), m2 a tie between ranks 1 and 2 (free)
    fork = {"_v10_out": {"m1": {s: (10.0 if i == 0 else -float(i)) for i, s in enumerate(lists["m1"])},
                         "m2": {s: (1.0 if i < 2 else -float(i)) for i, s in enumerate(lists["m2"])}},
            "_gl_out": {}}
    st = H._hj_run({"HJ_MODE": "mlock", "HJ_MLOCK_THR": 1.0}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["status"] == "applied", st
    assert st["fork_scorers"] == ["v10"] and st["mlock"]["thr"] == 1.0 and st["mlock"]["locked"] == 1
    assert st["mlock"]["q"] is None
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    m1 = out.smiles[0].split(";")
    assert m1[0] == lists["m1"][0] and m1[1] == lists["m1"][2]      # rank 1 kept, the challenger second
    assert out.smiles[1].split(";")[0] == lists["m2"][1]             # m2 free: the challenger leads
    free = pd.read_csv(tmp_path / "submission_hj_free.csv", dtype=str, keep_default_na=False)
    assert free.smiles[0].split(";")[0] == lists["m1"][2]
    for a, b in zip(sub.smiles, out.smiles):
        assert sorted(a.split(";")) == sorted(b.split(";"))
    # mlock without the export fails closed
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run({"HJ_MODE": "mlock", "HJ_MLOCK_THR": 1.0}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=None)
    assert st["status"].startswith("kept") and (tmp_path / "submission.csv").read_bytes() == sub.to_csv(index=False).encode()


def test_driver_dreams_only_half_weight(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    stubbed["fn"] = lambda ls: {k: v for k, v in _stub_scores(ls, {"m1": 1, "m2": 3}).items() if k.startswith("dg")}
    st = H._hj_run({"HJ_MODE": "free", "HJ_W": {"dreams": 0.5}, "HJ_FAMILIES": (("dreams", ("dg0", "dg1")),)},
                   work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert st["status"] == "applied", st
    assert "cover_fwd" not in st and st["cover_dreams"] == 1.0
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    # W 0.5, K 10: challenger at base 2, first for dreams: 1/12 + 0.5/11 = 0.1288 < leader (dreams 2nd)
    # 1/11 + 0.5/12 = 0.1326, so the leader stays
    assert out.smiles[0].split(";")[0] == lists["m1"][0]
    # challenger at base 4: 1/14 + 0.5/11 = 0.1169 < 0.1326: the leader stays here too
    assert out.smiles[1].split(";")[0] == lists["m2"][0]
    for a, b in zip(sub.smiles, out.smiles):
        assert sorted(a.split(";")) == sorted(b.split(";"))


def test_quantile_helper_matches_numpy():
    import numpy as np
    v = [0.3, -1.0, 2.5, 0.0, 1.1, None, float("nan")]
    ok = [x for x in v if x is not None and x == x]
    for q in (0.0, 0.25, 0.5, 0.75, 1.0):
        assert abs(H._hj_quantile(v, q) - float(np.quantile(ok, q))) < 1e-12
    assert H._hj_quantile([], 0.5) is None


def test_driver_margin_lock_quantile_mode(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 2, "m2": 1})
    fork = {"_v10_out": {"m1": {s: (10.0 if i == 0 else -float(i)) for i, s in enumerate(lists["m1"])},
                         "m2": {s: (1.0 if i < 2 else -float(i)) for i, s in enumerate(lists["m2"])}}}
    # q 0.5 over this run's two eligible lists (margins 2.16 and 0): threshold = their mean, m1 locked
    st = H._hj_run({"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.5, "HJ_MLOCK_THR": 99.0}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["status"] == "applied", st
    assert st["mlock"]["q"] == 0.5 and 1.0 < st["mlock"]["thr"] < 1.2 and st["mlock"]["locked"] == 1
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    assert out.smiles[0].split(";")[0] == lists["m1"][0] and out.smiles[1].split(";")[0] == lists["m2"][1]
    # q 0: every eligible list locked; a bad q fails closed
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run({"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.0}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["mlock"]["locked"] == 2 and st["r1_changed"]["mlock"] == 0
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run({"HJ_MODE": "mlock", "HJ_MLOCK_Q": 1.5}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["status"].startswith("kept") and (tmp_path / "submission.csv").read_bytes() == sub.to_csv(index=False).encode()


def test_needed_modules_follow_the_families():
    assert H._hj_needed_modules({"dg0": "a", "dg1": "b"}) == ["gine_encoder", "dreams_backbone", "dreams_gine_model"]
    assert H._hj_needed_modules({"fw0": "a"}) == ["gine_encoder", "forward_ms2_model"]
    assert H._hj_needed_modules({"dg0": "a", "fw1": "b"}) == ["gine_encoder", "dreams_backbone", "dreams_gine_model",
                                                              "forward_ms2_model"]
    assert set(n + ".py" for n in H._hj_needed_modules({"dg0": 1, "fw0": 1})) == set(H._HJ_CODE_PINS)


GLFT_FAMS = (("dreams", ("dg0", "dg1")), ("glft", ("gf0", "gf1")))


def _test_parquet(tmp_path):
    pd.DataFrame({"molecule_id": ["m1"], "mz": [[1.0]]}).to_parquet(tmp_path / "test.parquet", index=False)
    return str(tmp_path / "test.parquet")


def _glft_scorer(calls, lists, top, raise_exc=None):
    """W1's _w1_glft_score interface: (cands_by_mid, test_df, root, budget_s, device, nb_t0, is_rerun, which)."""
    def fn(cands_by_mid, test_df, root="/kaggle/working", budget_s=900.0, device="cuda", nb_t0=None, is_rerun=False,
           which=("gl_ft0", "gl_ft")):
        calls.append({"mids": sorted(cands_by_mid), "n_test": len(test_df), "root": root, "budget_s": budget_s,
                      "device": device, "is_rerun": is_rerun, "which": tuple(which)})
        if raise_exc is not None:
            raise raise_exc
        out = {t: {m: {s: (5.0 if i == top[m] else -float(i)) for i, s in enumerate(c)} if m in top
                   else {s: None for s in c} for m, c in cands_by_mid.items()} for t in which}
        out["meta"] = {"ckpts": {t: "ok" for t in which}}
        return out
    return fn


def test_driver_glft_family_promotes_and_unscored_lists_fall_back(tmp_path, stubbed):
    lists = _lists()
    _setup(tmp_path, lists, {"m3": 0.9})
    tp = _test_parquet(tmp_path)
    stubbed["fn"] = lambda ls: {k: v for k, v in _stub_scores(ls, {"m1": 2, "m2": 1}).items() if k.startswith("dg")}
    calls = []
    cfg = {"HJ_MODE": "free", "HJ_W": {"dreams": 1.0, "glft": 1.0}, "HJ_FAMILIES": GLFT_FAMS, "HJ_DEVICE": "cpu"}
    st = H._hj_run(cfg, work=str(tmp_path), is_rerun=True, test_path=tp,
                   ext_scorers={"glft": _glft_scorer(calls, lists, {"m1": 2})})
    assert st["status"] == "applied", st
    assert len(calls) == 1 and calls[0]["which"] == ("gl_ft0", "gl_ft") and calls[0]["mids"] == ["m1", "m2"]
    assert calls[0]["device"] == "cpu" and calls[0]["root"] == str(tmp_path) and calls[0]["is_rerun"]
    assert 500.0 < calls[0]["budget_s"] <= 570.0                    # min(1500, 1800 - 660) / 2 checkpoints
    assert st["ext"]["glft"]["status"] == "ok" and st["ext"]["glft"]["scored_lists"] == {"gf0": 1, "gf1": 1}
    assert st["cover_glft"] == 0.5 and st["cover_dreams"] == 1.0
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    # m1: base 3 first in both families: 1/13 + 1/11 + 1/11 = 0.2587 > leader 1/11 + 1/12 + 1/12 = 0.2576
    assert out.smiles[0].split(";")[0] == lists["m1"][2]
    # m2: no GLACIER-ft score -> DreaMS only: challenger 1/12 + 1/11 ties the leader 1/11 + 1/12, base order wins
    assert out.smiles[1].split(";")[0] == lists["m2"][0]
    # the same run without GLACIER-ft keeps m1's leader (1/13 + 1/11 = 0.168 < 0.174)
    _setup(tmp_path, lists, {"m3": 0.9})
    _test_parquet(tmp_path)
    st0 = H._hj_run(dict(cfg, HJ_FAMILIES=GLFT_FAMS[:1]), work=str(tmp_path), is_rerun=True, test_path=tp,
                    ext_scorers={"glft": _glft_scorer(calls, lists, {"m1": 2})})
    assert len(calls) == 1 and "ext" not in st0 and st0["r1_changed"]["free"] == 0


def test_driver_glft_failure_drops_the_family_in_the_rerun_and_raises_in_the_commit_run(tmp_path, stubbed):
    import time as _t
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    tp = _test_parquet(tmp_path)
    stubbed["fn"] = lambda ls: {k: v for k, v in _stub_scores(ls, {"m1": 4, "m2": 3}).items() if k.startswith("dg")}
    cfg = {"HJ_MODE": "free", "HJ_W": {"dreams": 1.0, "glft": 1.0}, "HJ_FAMILIES": GLFT_FAMS, "HJ_DEVICE": "cpu"}
    ref = H._hj_run(dict(cfg, HJ_FAMILIES=GLFT_FAMS[:1]), work=str(tmp_path), is_rerun=True, test_path=tp)
    ref_bytes = (tmp_path / "submission.csv").read_bytes()
    assert ref["status"] == "applied"
    for ext, want in (({"glft": _glft_scorer([], lists, {}, RuntimeError("CUDA boom"))}, "failed: RuntimeError"),
                      (None, "skipped: no scorer"), ({"glft": lambda *a, **k: ["bad"]}, "failed: TypeError")):
        _setup(tmp_path, lists, {"m3": 0.9})
        _test_parquet(tmp_path)
        st = H._hj_run(cfg, work=str(tmp_path), is_rerun=True, test_path=tp, ext_scorers=ext)
        assert st["status"] == "applied" and st["ext"]["glft"]["status"].startswith(want), st
        assert st["cover_glft"] == 0.0 and (tmp_path / "submission.csv").read_bytes() == ref_bytes
    # its own deadline: 100 s before the session end there is no time for two checkpoints; the scorer is not called
    calls = []
    _setup(tmp_path, lists, {"m3": 0.9})
    _test_parquet(tmp_path)
    st = H._hj_run(cfg, work=str(tmp_path), is_rerun=True, test_path=tp,
                   nb_t0=_t.time() - H.HJ_DEFAULTS["HJ_SESSION_END_S"] + 100.0,
                   ext_scorers={"glft": _glft_scorer(calls, lists, {"m1": 2})})
    assert st["status"] == "applied" and st["ext"]["glft"]["status"] == "skipped: no time left" and not calls
    # commit run (exercise): a failing GLACIER-ft raises, submission.csv byte for byte
    _setup(tmp_path, lists, {"m3": 0.9})
    _test_parquet(tmp_path)
    with pytest.raises(RuntimeError):
        H._hj_run(cfg, work=str(tmp_path), is_rerun=False, test_path=tp,
                  ext_scorers={"glft": _glft_scorer([], lists, {}, RuntimeError("no ckpt"))})
    assert (tmp_path / "submission.csv").read_bytes() == sub.to_csv(index=False).encode()


def test_lib_tail_reorders_ranks_2_to_n_of_library_lists_with_rank_1_kept(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    seen = []

    def fn(ls):
        seen.append(sorted(ls))
        return _stub_scores(ls, {"m1": 2, "m2": 1, "m3": 2})

    stubbed["fn"] = fn
    st = H._hj_run({"HJ_MODE": "free"}, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"))
    assert "lib_tail" not in st and seen[-1] == ["m1", "m2"]                 # default off: library list untouched
    assert pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False).smiles[2] == sub.smiles[2]
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run({"HJ_MODE": "free", "HJ_LIB_TAIL": True}, work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"))
    assert st["status"] == "applied" and st["lib_tail"] == {"lists": 1, "reordered": 1}, st
    assert seen[-1] == ["m1", "m2", "m3"] and st["n_eligible"] == 2 and st["cover_dreams"] == 1.0
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    assert out.smiles[2].split(";") == [lists["m3"][0], lists["m3"][2], lists["m3"][1]]   # rank 1 kept even if free
    assert out.smiles[0].split(";")[0] == lists["m1"][2] and out.smiles[3] == sub.smiles[3]
    assert st["r1_changed"]["free"] == 2                                     # m1, m2; never the library list
    # the commit's exercise already covers library lists: no separate tail
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run({"HJ_MODE": "free", "HJ_LIB_TAIL": True}, work=str(tmp_path), is_rerun=False,
                   test_path=str(tmp_path / "test.parquet"))
    assert st["exercise"] and "lib_tail" not in st and st["n_eligible"] == 3


def test_v109_agree_helper():
    c = ["A", "B", "C"]
    f = {"v10": {"m": {"A": 1.0, "B": 1.0, "C": 0.0}}, "v9": {"m": {"A": 2.0, "B": 1.0}}}
    assert H._hj_v109_agree(c, "m", f)                                       # v10 tie: the earlier position
    assert not H._hj_v109_agree(["B", "A", "C"], "m", f)                     # v9 prefers A
    assert not H._hj_v109_agree(c, "m", {"v10": f["v10"]})                   # v9 missing: no agreement
    assert not H._hj_v109_agree(c, "m", {"v10": f["v10"], "v9": {"m": {"A": 2.0}}})   # < 2 scored
    assert not H._hj_v109_agree(c, "m", None)


def test_driver_union_lock_adds_v10_v9_agreement_to_the_quantile_lock(tmp_path, stubbed):
    lists = _lists()
    sub = _setup(tmp_path, lists, {"m3": 0.9})
    stubbed["fn"] = lambda ls: _stub_scores(ls, {"m1": 2, "m2": 1})
    # m1: large fork margin (quantile-locked); m2: small margin (free under q 0.5) but v10 (tie, earlier wins) and v9
    # both score its rank 1 highest -> locked by the union only
    fork = {"_v10_out": {"m1": {s: (10.0 if i == 0 else -float(i)) for i, s in enumerate(lists["m1"])},
                         "m2": {s: (1.0 if i < 2 else -10.0 * i) for i, s in enumerate(lists["m2"])}},
            "_v9_out": {"m1": {s: (10.0 if i == 0 else -float(i)) for i, s in enumerate(lists["m1"])},
                        "m2": {s: (1.01 if i == 0 else 1.0 if i == 1 else -10.0 * i) for i, s in enumerate(lists["m2"])}}}
    cfg = {"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.5}
    st = H._hj_run(cfg, work=str(tmp_path), is_rerun=True, test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["mlock"]["locked"] == 1 and "v109_only" not in st["mlock"]
    assert pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False).smiles[1].split(";")[0] == lists["m2"][1]
    _setup(tmp_path, lists, {"m3": 0.9})
    st = H._hj_run(dict(cfg, HJ_MLOCK_V109=True), work=str(tmp_path), is_rerun=True,
                   test_path=str(tmp_path / "test.parquet"), fork_state=fork)
    assert st["status"] == "applied" and st["mlock"]["locked"] == 2 and st["mlock"]["v109_only"] == 1, st
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    assert out.smiles[1].split(";")[0] == lists["m2"][0] and out.smiles[0].split(";")[0] == lists["m1"][0]
    assert st["r1_changed"]["mlock"] == 0 and st["r1_changed"]["free"] == 2
    for a, b in zip(sub.smiles, out.smiles):
        assert sorted(a.split(";")) == sorted(b.split(";"))
