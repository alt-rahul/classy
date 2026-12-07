"""W4 RRF cell (scripts/rrf_cell.py, inlined verbatim into the notebook by scripts/make_rrf.py)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = _load("rrf_cell_under_test", SCRIPTS / "rrf_cell.py")
FAMS = R.RRF_DEFAULTS["RRF_FAMILIES"]


# --- core functions -------------------------------------------------------------------------------------------

def test_zscores_missing_and_degenerate():
    z = R._rrf_zscores(["a", "b", "c", "d"], {"a": 1.0, "b": 3.0, "c": None, "d": float("nan")})
    assert z[0] == pytest.approx(-1.0) and z[1] == pytest.approx(1.0) and z[2] is None and z[3] is None
    assert R._rrf_zscores(["a", "b"], {"a": 1.0}) == [None, None]           # one finite score: unusable
    assert R._rrf_zscores(["a", "b"], {"a": 2.0, "b": 2.0}) == [None, None]  # sd 0: unusable
    assert R._rrf_zscores(["a", "b"], None) == [None, None]


def test_family_ranks_mean_z_and_median_for_missing():
    cands = ["a", "b", "c", "d"]
    d1 = {"a": 0.0, "b": 2.0, "c": 1.0}           # z: a -1.22, b 1.22, c 0
    d2 = {"a": 5.0, "b": 0.0}                      # z: a 1, b -1 (c, d missing)
    r = R._rrf_family_ranks(cands, [d1, d2])
    # means: a (-1.22 + 1) / 2 = -0.11, b (1.22 - 1) / 2 = 0.11, c 0 (d1 only), d none
    assert r == [3.0, 1.0, 2.0, 2.0]               # d gets the median rank (3 + 1) / 2
    assert R._rrf_family_ranks(cands, [{"a": 1.0}, {}]) is None   # fewer than 2 scored: inactive


def test_family_ranks_ties_by_base_order():
    assert R._rrf_family_ranks(["a", "b", "c"], [{"a": 1.0, "b": 2.0, "c": 2.0}]) == [3.0, 1.0, 2.0]


def test_scores_formula():
    s = R._rrf_scores(3, [[2.0, 1.0, 3.0], None, [1.0, 3.0, 2.0]], 10.0, 0.5)
    assert s[0] == pytest.approx(1 / 11 + 0.5 * (1 / 12 + 1 / 11))
    assert s[1] == pytest.approx(1 / 12 + 0.5 * (1 / 11 + 1 / 13))


def _two_fams(top_fwd, top_x, n=5):
    """Family ranks with the given 0-based candidate first; the others keep base order."""
    def ranks(top):
        order = [top] + [i for i in range(n) if i != top]
        r = [0.0] * n
        for k, i in enumerate(order, 1):
            r[i] = float(k)
        return r
    return [ranks(top_fwd), ranks(top_x)]


def test_free_promotes_candidate_first_in_both_families():
    order, fired = R._rrf_order(5, _two_fams(1, 1), 10.0, 1.0, "free")
    assert order[:2] == [1, 0] and not fired
    order, _ = R._rrf_order(5, _two_fams(2, 2), 10.0, 1.0, "free")    # base rank 3: 1/13 + 2/11 > 1/11 + 2/12
    assert order[0] == 2
    order, _ = R._rrf_order(5, _two_fams(3, 3), 10.0, 1.0, "free")    # base rank 4: 1/14 + 2/11 < 1/11 + 2/12
    assert order[:2] == [0, 3]


def test_free_keeps_order_when_scorers_agree_with_base():
    assert R._rrf_order(4, _two_fams(0, 0, 4), 10.0, 1.0, "free") == ([0, 1, 2, 3], False)


def test_lock_keeps_leader():
    order, fired = R._rrf_order(5, _two_fams(2, 2), 10.0, 1.0, "lock")
    assert order[0] == 0 and order[1] == 2 and not fired


@pytest.mark.parametrize("top,expect_fire", [(1, True), (2, True), (3, False), (4, False)])
def test_gate_fires_only_at_base_rank_2_or_3(top, expect_fire):
    order, fired = R._rrf_order(5, _two_fams(top, top), 10.0, 1.0, "gate")
    assert fired is expect_fire
    assert order[0] == (top if expect_fire else 0)
    assert sorted(order) == list(range(5))


def test_gate_needs_the_same_top_in_both_families():
    order, fired = R._rrf_order(5, _two_fams(1, 2), 10.0, 1.0, "gate")
    assert not fired and order[0] == 0
    order, fired = R._rrf_order(5, [_two_fams(1, 1)[0], None], 10.0, 1.0, "gate")   # one family inactive
    assert not fired and order[0] == 0


def test_gate_rest_sorted_like_free():
    fr = _two_fams(1, 1)
    gate, _ = R._rrf_order(5, fr, 10.0, 1.0, "gate")
    free, _ = R._rrf_order(5, fr, 10.0, 1.0, "free")
    assert gate == free


def test_list_uses_score_dicts_by_molecule():
    cands = ["A", "B", "C"]
    sc = {"v10": {"m": {"A": 0.1, "B": 0.9, "C": 0.5}}, "v9": {"m": {"A": 0.0, "B": 1.0, "C": 0.2}},
          "v11": {"m": {"A": -1.0, "B": 2.0, "C": 0.0}}, "cp": {"m": {"A": 0.0, "B": 3.0}}}
    out, info = R._rrf_list(cands, "m", sc, FAMS, 10.0, 1.0, "gate")
    assert out == ["B", "A", "C"] and info == {"active": 2, "gate": True}
    out, info = R._rrf_list(cands, "other", sc, FAMS, 10.0, 1.0, "free")    # no scores: unchanged
    assert out == cands and info["active"] == 0


# --- the driver on a stand-in /kaggle/working ----------------------------------------------------------------

LISTS = {
    "m_lib": ["L1", "L2", "L3"],                  # library_max 0.9: guarded
    "m_weak": ["W1", "W2", "W3"],
    "m_nw": ["N1", "N2", "N3", "N4"],
    "m_neg": ["G1", "G2"],                        # no scores at all
    "m_one": ["S1"],
}
WEAK = {"m_weak"}


def _scores_for(lst, top):
    return {s: (5.0 if s == top else float(-i)) for i, s in enumerate(lst)}


def _work(tmp_path: Path, icegl: bool = True, drop: str | None = None) -> Path:
    w = tmp_path / "work"
    w.mkdir(parents=True)
    pd.DataFrame({"molecule_id": list(LISTS), "smiles": [";".join(v) for v in LISTS.values()]}).to_csv(
        w / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m_lib", "m_lib", "m_weak", "m_nw"], "library_max": [0.2, 0.9, 0.5, 0.1]}).to_parquet(
        w / "frozen_candidate_evidence.parquet")
    tops = {"m_lib": "L2", "m_weak": "W2", "m_nw": "N3"}     # every scorer puts this candidate first
    per = {m: _scores_for(LISTS[m], t) for m, t in tops.items()}
    sc = {nm: per for nm in ("v10", "v9", "cp", "v11")}
    if drop:
        sc[drop] = {}
    (w / "w4_scores.json").write_text(json.dumps(sc))
    if icegl:
        (w / "w4_icegl.json").write_text(json.dumps({"ice": per, "gl": {}}))
    return w


def _lists(w: Path) -> dict:
    df = pd.read_csv(w / "submission.csv", dtype=str, keep_default_na=False)
    return {m: s.split(";") for m, s in zip(df.molecule_id, df.smiles)}


def _run(w, mode, rerun=True, **cfg):
    return R._rrf_run(dict(cfg, RRF_MODE=mode), work=str(w), is_rerun=rerun, weak_fn=lambda: WEAK)


def test_off_leaves_file_byte_identical(tmp_path):
    w = _work(tmp_path)
    before = (w / "submission.csv").read_bytes()
    st = _run(w, "off")
    assert st["status"] == "off" and (w / "submission.csv").read_bytes() == before
    assert (w / "submission_pre_rrf.csv").read_bytes() == before
    assert json.loads((w / "rrf_audit.json").read_text())["status"] == "off"


def test_w4a_gate_on_nonweak_only(tmp_path):
    w = _work(tmp_path)
    st = _run(w, "w4a")
    got = _lists(w)
    assert got["m_nw"][0] == "N3"                 # first in both families at base rank 3: gate fires
    assert got["m_lib"] == LISTS["m_lib"] and got["m_weak"] == LISTS["m_weak"]
    assert got["m_neg"] == LISTS["m_neg"] and got["m_one"] == LISTS["m_one"]
    assert st["status"] == "applied" and st["leaders_changed"] == 1 and st["counts"]["gate_fired_nonweak"] == 1
    assert (w / "submission_pre_rrf.csv").read_text().count("N1;N2;N3;N4") == 1


def _set_nw_scores(w, fwd, x):
    sc = json.loads((w / "w4_scores.json").read_text())
    for nm in ("v10", "v9"):
        sc[nm]["m_nw"] = fwd
    for nm in ("cp", "v11"):
        sc[nm]["m_nw"] = x
    (w / "w4_scores.json").write_text(json.dumps(sc))
    (w / "w4_icegl.json").write_text(json.dumps({"ice": {}, "gl": {}}))


def test_w4a_locks_leader_beyond_rank_3(tmp_path):
    w = _work(tmp_path)
    s4 = _scores_for(LISTS["m_nw"], "N4")
    _set_nw_scores(w, s4, s4)
    _run(w, "w4a")
    assert _lists(w)["m_nw"] == ["N1", "N4", "N2", "N3"]


def test_split_vote_moves_leader_only_ungated(tmp_path):
    fwd = {"N2": 4.0, "N1": 3.0, "N3": 2.0, "N4": 1.0}       # fwd ranks N2 1, N1 2, N3 3, N4 4
    x = {"N3": 4.0, "N2": 3.0, "N1": 2.0, "N4": 1.0}         # x ranks N3 1, N2 2, N1 3, N4 4
    w = _work(tmp_path / "a")
    _set_nw_scores(w, fwd, x)
    _run(w, "w4a")                                            # families disagree on the top: rank 1 locked
    assert _lists(w)["m_nw"] == ["N1", "N2", "N3", "N4"]
    w2 = _work(tmp_path / "b")
    _set_nw_scores(w2, fwd, x)
    st = _run(w2, "nonweak")                                  # N2: 1/12 + 1/11 + 1/12 > N1: 1/11 + 1/12 + 1/13
    assert _lists(w2)["m_nw"] == ["N2", "N1", "N3", "N4"] and st["leaders_changed"] == 1


def test_all_includes_weak_but_never_library(tmp_path):
    w = _work(tmp_path)
    st = _run(w, "all")
    got = _lists(w)
    assert got["m_weak"][0] == "W2" and got["m_nw"][0] == "N3" and got["m_lib"] == LISTS["m_lib"]
    assert st["counts"]["n_lib"] == 1 and st["counts"]["n_weak"] == 1


def test_w4c_weak_rank1_locked(tmp_path):
    w = _work(tmp_path)
    _run(w, "w4c")
    got = _lists(w)
    assert got["m_weak"][0] == "W1" and got["m_weak"][1] == "W2"


@pytest.mark.parametrize("case", ["no_icegl", "drop_v11", "no_evidence", "no_weak", "weak_raises", "budget"])
def test_fail_closed(tmp_path, case):
    w = _work(tmp_path, icegl=case != "no_icegl", drop="v11" if case == "drop_v11" else None)
    if case == "no_evidence":
        (w / "frozen_candidate_evidence.parquet").unlink()
    before = (w / "submission.csv").read_bytes()
    weak_fn = {"no_weak": None, "weak_raises": lambda: 1 / 0}.get(case, lambda: WEAK)
    cfg = {"RRF_MODE": "nonweak"}
    if case == "budget":
        cfg["RRF_BUDGET_S"] = -1.0
    st = R._rrf_run(cfg, work=str(w), is_rerun=True, weak_fn=weak_fn)
    assert st["status"].startswith("kept:") and (w / "submission.csv").read_bytes() == before
    assert not (w / "submission.csv.rrf_tmp").exists()


def test_session_guard(tmp_path):
    import time
    w = _work(tmp_path)
    before = (w / "submission.csv").read_bytes()
    st = R._rrf_run({"RRF_MODE": "nonweak"}, work=str(w), is_rerun=True, weak_fn=lambda: WEAK,
                    nb_t0=time.time() - 9 * 3600)
    assert "session guard" in st["status"] and (w / "submission.csv").read_bytes() == before


def test_commit_run_raises_on_failure_but_keeps_file(tmp_path):
    w = _work(tmp_path, icegl=False)
    before = (w / "submission.csv").read_bytes()
    with pytest.raises(RuntimeError):
        R._rrf_run({"RRF_MODE": "w4a"}, work=str(w), is_rerun=False, weak_fn=lambda: WEAK)
    assert (w / "submission.csv").read_bytes() == before


def test_commit_exercise_lifts_library_guard_only_in_commit(tmp_path):
    w = _work(tmp_path)
    st = _run(w, "w4a", rerun=False)
    assert st["exercise"] and _lists(w)["m_lib"][0] == "L2"     # library list follows the nonweak policy
    w2 = _work(tmp_path / "b")
    st2 = _run(w2, "w4a", rerun=True)
    assert not st2["exercise"] and _lists(w2)["m_lib"] == LISTS["m_lib"]


# --- the notebook cell is this file ---------------------------------------------------------------------------

def _make_rrf():
    sys.path.insert(0, str(SCRIPTS))
    try:
        return _load("make_rrf_under_test", SCRIPTS / "make_rrf.py")
    finally:
        sys.path.remove(str(SCRIPTS))


def test_cell_inlines_this_file_and_runs(tmp_path, monkeypatch):
    mk = _make_rrf()
    src = mk.cell_source({"RRF_MODE": "w4a", "RRF_W": 1.0})
    body = (SCRIPTS / "rrf_cell.py").read_text(encoding="utf-8").rstrip("\n")
    assert body in src and "—" not in src
    w = _work(tmp_path)
    monkeypatch.setenv("RRF_WORK_DIR", str(w))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": True, "_weak_group": lambda: WEAK}
    exec(compile(src, "w4_rrf_cell", "exec"), g)  # noqa: S102 - our own generated cell
    assert g["RRF_STATE"]["status"] == "applied" and g["RRF_STATE"]["mode"] == "w4a"
    assert _lists(w)["m_nw"][0] == "N3"


def test_e160_patch_only_inserts_two_blocks():
    mk = _make_rrf()
    fake = ("def _run_e143():\n    try:\n        _v11_out = {}\n" + mk.DUMP_ANCHOR_1 + "        x = 1\n\n"
            + mk.DUMP_ANCHOR_2 + "\n        y = 2\n    except Exception:\n        pass\n")
    out = mk.patch_e160_source(fake)
    assert out.replace(mk.DUMP_BLOCK_1, "").replace(mk.DUMP_BLOCK_2, "") == fake
    assert out.index("w4_scores.json") > out.index(mk.DUMP_ANCHOR_1) and out.index("w4_icegl.json") < out.index(
        mk.DUMP_ANCHOR_2)


def test_build_changes_only_cell_36_when_fork_cached():
    mk = _make_rrf()
    nb_p = mk.OUT_DIR / "fork.ipynb"
    if not nb_p.is_file():
        pytest.skip("fork notebook not cached (python scripts/make_rrf.py pull-fork)")
    nb = json.loads(nb_p.read_text(encoding="utf-8"))
    out = mk.build({"RRF_MODE": "off"}, nb)
    assert len(out["cells"]) == len(nb["cells"]) + 1 and out["cells"][39]["id"] == "w4-rrf"
    blob, patched = mk.unpack_e160(out["cells"][36]["source"])
    _, orig = mk.unpack_e160(nb["cells"][36]["source"])
    assert patched.replace(mk.DUMP_BLOCK_1, "").replace(mk.DUMP_BLOCK_2, "") == orig
