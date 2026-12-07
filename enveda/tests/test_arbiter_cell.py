"""scripts/arbiter_cell.py: gate, scope, fail-closed and commit behaviour on a synthetic /kaggle/working."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("arbiter_cell_t", ROOT / "scripts" / "arbiter_cell.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

L = ["CCO", "CCN", "CCC", "CCCl"]          # rank 1, rank 2, ...
FITTED = {"ARB_FITTED": True, "ARB_K": 5, "ARB_LIB_CEIL": 0.5, "ARB_CAP": 15}


def _sc(n_up: int, ice: bool = True) -> dict:
    """Per scorer {smi: score}: rank 2 above rank 1 in the first n_up scorers."""
    out = {}
    for j, nm in enumerate(("ice", "gl", "v10", "v9", "cp", "v11")):
        if nm in ("ice", "gl") and not ice:
            continue
        d = {"CCO": 0.5, "CCN": 0.9 if j < n_up else 0.1, "CCC": 0.2, "CCCl": 0.3}
        out[nm] = d
    return out


def _work(tmp: Path, spec_: dict, lm: dict, swapped: tuple = ()) -> tuple[Path, dict]:
    rows = [{"molecule_id": m, "smiles": ";".join(L)} for m in spec_]
    pd.DataFrame(rows).to_csv(tmp / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": list(lm), "library_max": list(lm.values())}).to_parquet(
        tmp / "frozen_candidate_evidence.parquet", index=False)
    state = {A._ARB_STATE_KEYS[nm]: {} for nm in A._ARB_STATE_KEYS}
    for m, sc in spec_.items():
        for nm, d in sc.items():
            state[A._ARB_STATE_KEYS[nm]][m] = d
    if swapped:
        (tmp / "c2a_real_audit.json").write_text(json.dumps({"written": len(swapped), "fired": [{"mid": m} for m in swapped]}))
    return tmp, state


def _lists(p: Path) -> dict:
    d = pd.read_csv(p, dtype=str, keep_default_na=False)
    return dict(zip(d.molecule_id, d.smiles))


def test_gate_scope_and_rewrite(tmp_path):
    spec_ = {"f6": _sc(6), "f5": _sc(5), "f4": _sc(4), "blind": _sc(6, ice=False), "lib": _sc(6), "mid": _sc(6),
             "sw": _sc(6)}
    lm = {"f6": 0.1, "f5": 0.2, "f4": 0.1, "blind": 0.1, "lib": 0.9, "mid": 0.6, "sw": 0.1}
    w, state = _work(tmp_path, spec_, lm, swapped=("sw",))
    before = (w / "submission.csv").read_bytes()
    st = A._arb_run(FITTED, work=str(w), is_rerun=True, state=state)
    assert st["status"] == "applied" and st["fired"] == 2
    out = _lists(w / "submission.csv")
    assert out["f6"] == out["f5"] == "CCN;CCO;CCC;CCCl"
    assert all(out[m] == ";".join(L) for m in ("f4", "blind", "lib", "mid", "sw"))
    assert (w / "submission_pre_arb.csv").read_bytes() == before
    assert st["scope_skipped"] == 2 and st["lib_skipped"] == 2       # blind (ICE-blind) + sw (swapped); lib + mid
    # k = 4 and the 0.65 ceiling: f4 and mid too
    (w / "submission.csv").write_bytes(before)
    st = A._arb_run(dict(FITTED, ARB_K=4, ARB_LIB_CEIL=0.65), work=str(w), is_rerun=True, state=state)
    assert st["fired"] == 4
    # scope 'not_swapped': the ICE-blind list needs 4 of 4 (it has 4 of 4)
    (w / "submission.csv").write_bytes(before)
    st = A._arb_run(dict(FITTED, ARB_SCOPE="not_swapped", ARB_K=6), work=str(w), is_rerun=True, state=state)
    assert {e["mid"] for e in st["picks"]} == {"f6", "blind"}


def test_cap_orders_by_margin(tmp_path):
    w, state = _work(tmp_path, {"a": _sc(5), "b": _sc(6)}, {"a": 0.1, "b": 0.1})
    st = A._arb_run(dict(FITTED, ARB_CAP=1), work=str(w), is_rerun=True, state=state)
    assert [e["mid"] for e in st["picks"]] == ["b"] and st["eligible"] == 2


def test_not_fitted_is_dry_run(tmp_path):
    w, state = _work(tmp_path, {"f6": _sc(6)}, {"f6": 0.1})
    before = (w / "submission.csv").read_bytes()
    st = A._arb_run({}, work=str(w), is_rerun=True, state=state)
    assert st["status"].startswith("dry run") and st["fired"] == 1
    assert (w / "submission.csv").read_bytes() == before
    assert _lists(w / "arb_dryrun.csv")["f6"] == "CCN;CCO;CCC;CCCl"


def test_commit_exercise_lifts_library_gate_and_keeps_file(tmp_path):
    w, state = _work(tmp_path, {"f6": _sc(6)}, {"f6": 0.99})
    before = (w / "submission.csv").read_bytes()
    st = A._arb_run(FITTED, work=str(w), is_rerun=False, state=state)
    assert st["exercise"] and st["fired"] == 1 and st["status"].startswith("dry run")
    assert (w / "submission.csv").read_bytes() == before


@pytest.mark.parametrize("break_", ["no_scores", "no_evidence", "session"])
def test_fail_closed(tmp_path, break_):
    w, state = _work(tmp_path, {"f6": _sc(6)}, {"f6": 0.1})
    before = (w / "submission.csv").read_bytes()
    kw = {"state": state}
    if break_ == "no_scores":
        kw["state"] = None
    if break_ == "no_evidence":
        (w / "frozen_candidate_evidence.parquet").unlink()
    if break_ == "session":
        kw["nb_t0"] = 0.0
    st = A._arb_run(FITTED, work=str(w), is_rerun=True, **kw)
    assert st["status"].startswith("kept") and (w / "submission.csv").read_bytes() == before
    if break_ != "session":
        with pytest.raises(RuntimeError):
            A._arb_run(FITTED, work=str(w), is_rerun=False, **kw)
        assert (w / "submission.csv").read_bytes() == before


def test_w4_files_fallback(tmp_path):
    w, state = _work(tmp_path, {"f6": _sc(6)}, {"f6": 0.1})
    inv = {v: k for k, v in A._ARB_STATE_KEYS.items()}
    (w / "w4_scores.json").write_text(json.dumps({inv[k]: v for k, v in state.items() if inv[k] in ("v10", "v9", "cp", "v11")}))
    (w / "w4_icegl.json").write_text(json.dumps({inv[k]: v for k, v in state.items() if inv[k] in ("ice", "gl")}))
    st = A._arb_run(FITTED, work=str(w), is_rerun=True, state=None)
    assert st["status"] == "applied" and st["fired"] == 1


def test_notebook_build():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    fork = ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"
    if not fork.is_file():
        pytest.skip("fork notebook not cached")
    import make_arbiter as ma
    import make_swap as ms
    nb = ma.build({"ARB_K": 5})
    assert [c.get("id") for c in nb["cells"][-3:]] == ["nlc-rerank", ms.SWAP_CELL_ID, ma.CELL_ID]
    src = nb["cells"][-1]["source"]
    assert "ARB_K = 5" in src and "ARB_FITTED = False" in src and "_C2_E160_STATE" in src
