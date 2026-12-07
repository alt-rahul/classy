"""WTR weak-tail reorder cell (scripts/wtr_cell.py, inlined verbatim by scripts/make_wtr.py)."""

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


W = _load("wtr_cell_under_test", SCRIPTS / "wtr_cell.py")
FAMS = W.WTR_DEFAULTS["WTR_FAMILIES"]
K = 10.0


def _scores(mid: str, by: dict[str, dict[str, float]]) -> dict:
    """by: scorer -> {smiles: score}; every scorer of both families."""
    return {nm: {mid: dict(d)} for nm, d in by.items()}


def _all(mid, d):
    return _scores(mid, {nm: d for nm in ("v10", "v9", "ice", "gl", "v11", "cp")})


# --- pure functions ---------------------------------------------------------------------------------------------

def test_rank1_locked_even_when_its_block_prefers_another():
    cands = ["a", "b", "c", "d"]
    forms = ["F", "F", "F", "G"]
    out, info = W._wtr_list(cands, forms, "m", _all("m", {"a": 0.0, "b": 1.0, "c": 9.0, "d": 0.0}), FAMS, K, 1.0)
    assert out[0] == "a"
    assert out == ["a", "c", "b", "d"]          # c beats b inside block F; d alone in G stays
    assert info == {"blocks": 1, "active_blocks": 1, "changed_blocks": 1}


def test_candidates_never_leave_their_formula_positions():
    cands = ["a", "x1", "y1", "x2", "y2", "x3"]
    forms = ["A", "X", "Y", "X", "Y", "X"]
    sc = _all("m", {"x1": 0.0, "x2": 1.0, "x3": 5.0, "y1": 0.0, "y2": 3.0})
    out, _ = W._wtr_list(cands, forms, "m", sc, FAMS, K, 1.0)
    assert [forms[cands.index(c)] for c in out] == forms
    assert out == ["a", "x3", "y2", "x2", "y1", "x1"]


def test_no_scores_or_unparsable_keep_order():
    cands = ["a", "b", "c", "d"]
    out, info = W._wtr_list(cands, ["F"] * 4, "m", {}, FAMS, K, 1.0)
    assert out == cands and info["active_blocks"] == 0
    out, _ = W._wtr_list(cands, [None, None, "F", None], "m", _all("m", {"c": 1.0}), FAMS, K, 1.0)
    assert out == cands


def test_base_order_wins_when_families_disagree():
    # b ahead of c; fwd prefers c, x prefers b: s(b) > s(c) because b's base rank is better
    cands = ["a", "b", "c"]
    sc = _scores("m", {"v10": {"b": 0.0, "c": 1.0}, "v9": {"b": 0.0, "c": 1.0},
                       "v11": {"b": 1.0, "c": 0.0}, "cp": {"b": 1.0, "c": 0.0}})
    out, _ = W._wtr_list(cands, ["F"] * 3, "m", sc, FAMS, K, 1.0)
    assert out == cands


def test_one_family_moves_only_with_enough_weight():
    cands = ["a", "b", "c"]
    sc = _scores("m", {"v10": {"b": 0.0, "c": 1.0}})     # only fwd active, c first
    # W = 1: c gets 1/12 + 1/11, b gets 1/11 + 1/12: an exact tie, the base order stays
    assert W._wtr_list(cands, ["F"] * 3, "m", sc, FAMS, K, 1.0)[0] == cands
    assert W._wtr_list(cands, ["F"] * 3, "m", sc, FAMS, K, 1.5)[0] == ["a", "c", "b"]
    assert W._wtr_list(cands, ["F"] * 3, "m", sc, FAMS, K, 0.5)[0] == cands


# --- driver -----------------------------------------------------------------------------------------------------

SMI = {  # real SMILES: C2H6O pair, C3H8O triple, C4H10O
    "eth": "CCO", "dme": "COC", "pr1": "CCCO", "pr2": "CC(C)O", "mep": "CCOC", "but": "CCCCO",
}


def _work(tmp_path: Path, lists: dict[str, list[str]], lm: dict[str, float], scores: dict | None = None,
          icegl: bool = True) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"molecule_id": list(lists), "smiles": [";".join(v) for v in lists.values()]}).to_csv(
        tmp_path / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": list(lm), "library_max": list(lm.values())}).to_parquet(
        tmp_path / "frozen_candidate_evidence.parquet")
    scores = scores or {}
    base = {nm: scores.get(nm, {}) for nm in ("v10", "v9", "cp", "v11")}
    for nm in ("v10", "v9", "cp", "v11"):
        base[nm].setdefault("zz", {"x": 1.0})     # non-empty dicts (required)
    (tmp_path / "w4_scores.json").write_text(json.dumps(base))
    if icegl:
        (tmp_path / "w4_icegl.json").write_text(json.dumps({nm: scores.get(nm, {}) for nm in ("ice", "gl")}))
    return tmp_path


def _fixture(tmp_path, **kw):
    s = SMI
    lists = {"w1": [s["but"], s["pr1"], s["eth"], s["pr2"], s["dme"], s["mep"]],   # weak
             "n1": [s["but"], s["pr1"], s["eth"], s["pr2"], s["dme"], s["mep"]],   # non-weak
             "l1": [s["but"], s["pr1"], s["eth"], s["pr2"], s["dme"], s["mep"]]}   # library
    lm = {"w1": 0.3, "n1": 0.3, "l1": 0.95}
    prefer = {s["dme"]: 5.0, s["eth"]: 0.0, s["mep"]: 5.0, s["pr1"]: 0.0, s["pr2"]: 1.0}
    sc = {nm: {m: dict(prefer) for m in lists} for nm in ("v10", "v9", "cp", "v11", "ice", "gl")}
    return _work(tmp_path, lists, lm, sc, **kw), lists


def _read(work):
    return dict(pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False).values)


def test_driver_weak_only_rank1_locked_blocks_kept(tmp_path):
    work, lists = _fixture(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = W._wtr_run({}, work=str(work), is_rerun=True, weak_fn=lambda: {"w1", "l1"})
    assert st["status"] == "applied", st
    out = _read(work)
    s = SMI
    # w1: rank 1 (butanol) kept; C2H6O block (pos 3, 5) -> dme first; C3H8O block (pos 2, 4, 6) -> mep, pr2, pr1
    assert out["w1"].split(";") == [s["but"], s["mep"], s["dme"], s["pr2"], s["eth"], s["pr1"]]
    assert out["n1"] == ";".join(lists["n1"]) and out["l1"] == ";".join(lists["l1"])   # non-weak, library untouched
    assert (work / "submission_pre_wtr.csv").read_bytes() == before
    assert st["counts"]["skipped_lib"] == 1 and st["counts"]["changed"] == 1
    assert json.loads((work / "wtr_report.json").read_text())["status"] == "applied"


def test_driver_off_and_nothing_to_do(tmp_path):
    work, _ = _fixture(tmp_path / "a")
    before = (work / "submission.csv").read_bytes()
    st = W._wtr_run({"WTR_ON": False}, work=str(work), weak_fn=lambda: {"w1"})
    assert st["status"].startswith("off") and (work / "submission.csv").read_bytes() == before
    st = W._wtr_run({}, work=str(work), weak_fn=lambda: set())
    assert st["status"].startswith("applied: nothing") and (work / "submission.csv").read_bytes() == before


@pytest.mark.parametrize("case", ["no_icegl", "no_weak_fn", "weak_raises", "no_evidence", "budget", "session"])
def test_fail_closed(tmp_path, case):
    work, _ = _fixture(tmp_path, icegl=(case != "no_icegl"))
    if case == "no_evidence":
        (work / "frozen_candidate_evidence.parquet").unlink()
    before = (work / "submission.csv").read_bytes()
    weak_fn = {"no_weak_fn": None, "weak_raises": lambda: 1 / 0}.get(case, lambda: {"w1"})
    cfg = {"WTR_BUDGET_S": -1.0} if case == "budget" else {}
    nb_t0 = 0.0 if case == "session" else None
    st = W._wtr_run(cfg, work=str(work), is_rerun=True, weak_fn=weak_fn, nb_t0=nb_t0)
    assert st["status"].startswith("kept"), st
    assert (work / "submission.csv").read_bytes() == before
    assert not (work / "submission.csv.wtr_tmp").exists()


def test_commit_exercises_every_list_and_raises_on_failure(tmp_path):
    work, lists = _fixture(tmp_path / "a")
    st = W._wtr_run({}, work=str(work), is_rerun=False, weak_fn=lambda: set())
    assert st["exercise"] and st["counts"]["eligible"] == 3 and st["counts"]["changed"] == 3
    assert all(v.split(";")[0] == SMI["but"] for v in _read(work).values())
    work2, _ = _fixture(tmp_path / "b", icegl=False)
    before = (work2 / "submission.csv").read_bytes()
    with pytest.raises(RuntimeError, match="commit run failed"):
        W._wtr_run({}, work=str(work2), is_rerun=False, weak_fn=lambda: set())
    assert (work2 / "submission.csv").read_bytes() == before


def test_bad_formula_function_is_caught(tmp_path):
    work, _ = _fixture(tmp_path)
    before = (work / "submission.csv").read_bytes()
    calls = {"n": 0}

    def flaky(cands, cache):      # different formulas on the post-check: a block violation must be refused
        calls["n"] += 1
        return [f"F{calls['n']}"] * len(cands)
    st = W._wtr_run({}, work=str(work), is_rerun=True, weak_fn=lambda: {"w1"}, formula_fn=flaky)
    assert st["status"].startswith("kept: AssertionError")
    assert (work / "submission.csv").read_bytes() == before


# --- notebook ---------------------------------------------------------------------------------------------------

def test_cell_inlines_the_file_and_runs(tmp_path):
    mw = _load("make_wtr_under_test", SCRIPTS / "make_wtr.py")
    src = mw.cell_source({"WTR_W": 0.5})
    assert (SCRIPTS / "wtr_cell.py").read_text(encoding="utf-8").rstrip("\n") in src
    assert "WTR_W = 0.5" in src
    work, _ = _fixture(tmp_path)
    g = {"_weak_group": lambda: {"w1"}, "ROOT": str(work), "IS_RERUN": True}
    exec(compile(src, "wtr_cell", "exec"), g)
    assert g["WTR_STATE"]["status"] == "applied" and g["WTR_STATE"]["W"] == 0.5


def test_build_places_wtr_after_nlc_and_changes_only_cell36():
    mw = _load("make_wtr_under_test2", SCRIPTS / "make_wtr.py")
    nb, _ = mw.mr.fork_notebook()
    out = mw.build()
    n = len(nb["cells"])
    assert len(out["cells"]) == n + 2
    assert out["cells"][n]["id"] == mw.mn.CELL_ID and out["cells"][n + 1]["id"] == mw.CELL_ID
    changed = [i for i in range(n) if mw.mr._src(out["cells"][i]) != mw.mr._src(nb["cells"][i])]
    assert changed == [mw.mr.E160_INDEX]
