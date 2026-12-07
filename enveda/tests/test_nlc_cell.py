"""NLC weak-tail rerank cell (scripts/nlc_cell.py, inlined into the notebook by scripts/make_nlc_cell.py), offline
on a synthetic /kaggle layout."""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_nlc_cell as mnc  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("nlc_cell_under_test", SCRIPTS / "nlc_cell.py")
PROTON = 1.007276466621
HEXOSE = 162.0528
# C12H16O6 isomers: B is an O-glycoside (hexose loss cue), X and A are esters without one; C has another formula
X = "OCC(O)C(O)CC(O)C(=O)Oc1ccccc1"
A = "OCC(O)C(O)C(O)CC(=O)Oc1ccccc1"
B = "OC[C@H]1O[C@@H](Oc2ccccc2)[C@H](O)[C@@H](O)[C@@H]1O"
C = "CCCCCCCCO"


def _mass(smi: str) -> float:
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    return float(ExactMolWt(Chem.MolFromSmiles(smi)))


def _layout(tmp: Path) -> tuple[Path, Path]:
    pytest.importorskip("rdkit")
    work, comp = tmp / "working", tmp / "input" / "comp"
    work.mkdir(parents=True)
    comp.mkdir(parents=True)
    prec = _mass(B) + PROTON
    # m1 weak, positive, isomer list; m2 library hit (same list); m3 weak, negative only; m4 weak, one entry
    pd.DataFrame({
        "molecule_id": ["m1", "m1", "m2", "m3", "m4"],
        "spectrum_id": ["s1", "s2", "s3", "s4", "s5"],
        "adduct": ["[M+H]+", "[M-H]-", "[M+H]+", "[M-H]-", "[M+H]+"],
        "ionization_mode": ["positive", "negative", "positive", "negative", "positive"],
        "precursor_mz": [prec, prec - 2 * PROTON, prec, prec - 2 * PROTON, prec],
        "ms2_mzs": [[prec - HEXOSE, 77.04], [100.0], [prec - HEXOSE], [prec - HEXOSE - 2 * PROTON], [prec - HEXOSE]],
        "ms2_normalized_intensities": [[1.0, 0.2], [1.0], [1.0], [1.0], [1.0]],
    }).to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3", "m4"], "smiles": ["CCO"] * 4}).to_csv(
        comp / "sample_submission.csv", index=False)
    lst = ";".join([X, A, C, B])
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3", "m4"], "smiles": [lst, lst, lst, X]}).to_csv(
        work / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m1", "m2", "m3", "m4"], "library_max": [0.2, 0.3, 0.9, 0.1, 0.0]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    return work, comp


def _run(work: Path, comp: Path, monkeypatch, rerun: bool = True, elapsed_h: float | None = None, **cfg) -> dict:
    monkeypatch.setenv("NLC_WORK_DIR", str(work))
    monkeypatch.setenv("NLC_INPUT_DIR", str(comp.parent))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": rerun, "COMP": comp}
    if elapsed_h is not None:
        g["NB_T0"] = time.time() - elapsed_h * 3600
    exec(compile(mnc.cell_source(cfg), "nlc_cell", "exec"), g)  # noqa: S102 - our own generated cell
    return g["NLC_STATE"]


def _lists(work: Path) -> dict[str, list[str]]:
    df = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
    return {m: x.split(";") for m, x in zip(df.molecule_id, df.smiles)}


# --- vendored core --------------------------------------------------------------------------------------------

def test_sample_z():
    assert N._nlc_sample_z([]) == []
    assert N._nlc_sample_z([3.0]) == [0.0]
    assert N._nlc_sample_z([2.0, 2.0]) == [0.0, 0.0]
    z = N._nlc_sample_z([1.0, 2.0, 3.0])
    assert z == pytest.approx([-1.0, 0.0, 1.0])


def test_rerank_locks_slot0_and_stays_in_formula_groups():
    smi = ["x", "a", "c", "b", "d"]
    form = ["F", "F", "G", "F", "G"]
    # b has the best NLC in group F; d beats c in group G
    new, g = N._nlc_rerank_full_groups(smi, form, [0.0, 0.0, 0.0, 0.9, 5.0], lam=0.5)
    assert new[0] == "x"
    assert new == ["x", "b", "c", "a", "d"] or new == ["x", "b", "d", "a", "c"]
    assert sorted(new) == sorted(smi) and g >= 1
    # formula slots never change hands
    assert [form[smi.index(s)] for s in new] == form


def test_rerank_noop_without_scores_or_contrast():
    smi, form = ["x", "a", "b"], ["F", "F", "F"]
    assert N._nlc_rerank_full_groups(smi, form, [None, None, None])[0] == smi
    assert N._nlc_rerank_full_groups(smi, form, [0.3, 0.3, 0.3])[0] == smi
    assert N._nlc_rerank_full_groups(smi, [None, None, None], [0.0, 0.0, 1.0])[0] == smi
    # slot 0 stays even when its NLC is far below the others
    assert N._nlc_rerank_full_groups(smi, form, [0.0, 1.0, 1.0])[0][0] == "x"


def test_hcov_native_priority_proxy_and_sodium():
    V = N._NLCView
    h = V("s1", "[M+H]+", "pos", 1, 300.0, (1.0,), (1.0,))
    nh4 = V("s2", "[M+NH4]+", "pos", 1, 317.0, (1.0,), (1.0,))
    na = V("s3", "[M+Na]+", "pos", 1, 322.0, (1.0,), (1.0,))
    neg = V("s4", "[M-H]-", "neg", -1, 298.0, (1.0,), (1.0,))
    kept, _, _ = N._nlc_build_positive_views([h, nh4, na, neg])
    assert [v.spectrum_id for v in kept] == ["s1"]
    kept, _, prox = N._nlc_build_positive_views([nh4, na, neg])
    assert [(v.spectrum_id, v.adduct, v.nlc_weight) for v in kept] == [("s2", "[M+H]+", 1.0), ("s3", "[M+Na]+", 0.5)]
    assert kept[0].ms2_mzs == nh4.ms2_mzs and kept[0].precursor_mz == nh4.precursor_mz and prox == {"[M+NH4]+": 1}
    assert N._nlc_build_positive_views([neg])[0] == []


def test_nlc_score_needs_structural_cue():
    pytest.importorskip("rdkit")
    from rdkit import Chem
    prec = _mass(B) + PROTON
    peaks = ((prec - HEXOSE, 77.04), (1.0, 0.25))
    sb = N._nlc_score(Chem.MolFromSmiles(B), "pos", 1, "[M+H]+", prec, *peaks)
    sa = N._nlc_score(Chem.MolFromSmiles(A), "pos", 1, "[M+H]+", prec, *peaks)
    assert sb["supported"] and sb["score"] == pytest.approx(0.8)
    assert sa["supported"] and sa["score"] == 0.0
    assert not N._nlc_score(Chem.MolFromSmiles(B), "pos", 2, "[M+2H]2+", prec, *peaks)["supported"]
    assert not N._nlc_score(Chem.MolFromSmiles(B), "pos", 1, "[M+K]+", prec, *peaks)["supported"]


# --- whole cell -----------------------------------------------------------------------------------------------

def test_weak_isomer_promoted_rank1_locked(tmp_path, monkeypatch, capsys):
    work, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_text()
    raw = {m: x for m, x in (line.split(",", 1) for line in before.splitlines()[1:])}
    st = _run(work, comp, monkeypatch)
    assert st["status"] == "applied", st
    assert st["weak"] == 3 and st["changed"] == 1 and st["rank1_changed"] == 0 and st["active"] == 2
    L = _lists(work)
    assert L["m1"] == [X, B, C, A]
    after = {m: x for m, x in (line.split(",", 1) for line in (work / "submission.csv").read_text().splitlines()[1:])}
    for m in ("m2", "m3", "m4"):          # library hit, no positive view, single entry: byte-identical rows
        assert after[m] == raw[m]
    assert (work / "submission_pre_nlc.csv").read_text() == before
    rep = json.loads((work / "nlc_report.json").read_text())
    assert rep["status"] == "applied" and rep["cfg"]["NLC_LM_CAP"] == 0.5
    line = [x for x in capsys.readouterr().out.splitlines() if x.startswith("[nlc] ")][-1]
    d = json.loads(line[len("[nlc] "):])
    assert list(d)[:5] == ["elapsed_h", "weak", "changed", "rank1_changed", "seconds"]


def test_lambda_zero_and_off_keep_file(tmp_path, monkeypatch):
    work, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, comp, monkeypatch, NLC_LAMBDA=0.0)
    assert st["status"].startswith("no list changed") and (work / "submission.csv").read_bytes() == before
    st = _run(work, comp, monkeypatch, NLC_ON=False)
    assert st["status"].startswith("off") and (work / "submission.csv").read_bytes() == before


def test_session_guard_skips(tmp_path, monkeypatch):
    work, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, comp, monkeypatch, elapsed_h=8.6)
    assert st["status"].startswith("skipped: notebook elapsed") and st["elapsed_h"] == pytest.approx(8.6, abs=0.01)
    assert (work / "submission.csv").read_bytes() == before
    st = _run(work, comp, monkeypatch, elapsed_h=1.0)
    assert st["status"] == "applied"


def test_budget_overrun_keeps_file(tmp_path, monkeypatch):
    work, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, comp, monkeypatch, NLC_BUDGET_S=-1.0)
    assert st["status"].startswith("kept: _NLCSkip") and (work / "submission.csv").read_bytes() == before


@pytest.mark.parametrize("case", ["no_evidence", "bad_schema", "no_test"])
def test_fail_closed_rerun_never_raises(tmp_path, monkeypatch, case):
    work, comp = _layout(tmp_path)
    if case == "no_evidence":
        (work / "frozen_candidate_evidence.parquet").unlink()
    elif case == "bad_schema":
        pd.DataFrame({"molecule_id": ["m1"], "smiles": ["C"], "x": [1]}).to_csv(work / "submission.csv", index=False)
    else:
        (comp / "test.parquet").unlink()
    before = (work / "submission.csv").read_bytes()
    st = _run(work, comp, monkeypatch, rerun=True)
    assert st["status"].startswith("kept:"), st
    assert (work / "submission.csv").read_bytes() == before
    assert not (work / "submission.csv.nlc_tmp").exists()


def test_commit_run_raises_after_restoring(tmp_path, monkeypatch):
    work, comp = _layout(tmp_path)
    (work / "frozen_candidate_evidence.parquet").unlink()
    before = (work / "submission.csv").read_bytes()
    with pytest.raises(RuntimeError, match=r"\[nlc\] commit run failed"):
        _run(work, comp, monkeypatch, rerun=False)
    assert (work / "submission.csv").read_bytes() == before


def test_commit_exercise_lifts_library_gate_only_in_commit(tmp_path, monkeypatch):
    work, comp = _layout(tmp_path)
    st = _run(work, comp, monkeypatch, rerun=False)
    assert st["exercise"] is True and st["changed"] == 2 and st["rank1_changed"] == 0
    assert _lists(work)["m2"] == [X, B, C, A]
    work2, comp2 = _layout(tmp_path / "b")
    st = _run(work2, comp2, monkeypatch, rerun=True)
    assert st["exercise"] is False and st["changed"] == 1 and _lists(work2)["m2"] == [X, A, C, B]
    work3, comp3 = _layout(tmp_path / "c")
    st = _run(work3, comp3, monkeypatch, rerun=False, NLC_COMMIT_EXERCISE=False)
    assert st["changed"] == 1


# --- source, notebooks, validation ----------------------------------------------------------------------------

def test_cell_source_is_clean():
    src = mnc.cell_source()
    compile(src, "nlc_cell", "exec")
    for bad in ("/home/", "/root/", "—"):
        assert bad not in src, bad
    code = "\n".join(line for line in src.splitlines() if not line.lstrip().startswith("#"))
    for bad in ("subprocess", "os.system", "eval(", "exec(", "urllib", "socket", "requests", "pip", "kaggle.json",
                "b64decode", "lzma", "environ["):
        assert bad not in code, bad
    assert "NLC_LM_CAP = 0.5" in src and "NLC_SESSION_END_S = 30600.0" in src


def _base_cached(base: str = "0527") -> bool:
    b = mnc.BASES[base]
    return (mnc.BASE_CACHE / f"{b['cache']}.ipynb").is_file() and (mnc.BASE_CACHE / f"{b['cache']}.meta.json").is_file()


def test_build_appends_one_cell_after_base():
    if not _base_cached():
        pytest.skip("fork cache missing")
    nb_base, _ = mnc.base_notebook("0527")
    nb = mnc.build("0527")
    n = len(nb_base["cells"])
    assert len(nb["cells"]) == n + 1 and nb["cells"][-1]["id"] == mnc.CELL_ID
    assert [mnc._src(c) for c in nb["cells"][:n]] == [mnc._src(c) for c in nb_base["cells"]]
    assert "000-v66ag-proof.json" in mnc._src(nb["cells"][n - 1])
    assert nb["metadata"]["nlc"]["nlc_cell_index"] == n


def test_stack_inserts_before_va_cell():
    if not _base_cached():
        pytest.skip("fork cache missing")
    nb_base, _ = mnc.base_notebook("0527")
    n = len(nb_base["cells"])
    va = json.loads(json.dumps(nb_base))
    va["cells"].append({"cell_type": "code", "id": "va-insert", "metadata": {}, "outputs": [], "execution_count": None,
                        "source": "VA_ON = True\nprint('[va-insert]')\n"})
    va.setdefault("metadata", {})["va_insert"] = {"base": "0527", "appended": 1, "edited_fork_cells": []}
    out = mnc.stack(va)
    assert [c["id"] for c in out["cells"][n:]] == [mnc.CELL_ID, "va-insert"]
    assert mnc._src(out["cells"][-1]) == "VA_ON = True\nprint('[va-insert]')\n"
    assert out["metadata"]["va_insert"]["appended"] == 1 and out["metadata"]["nlc"]["va_cell_index"] == n + 1
    assert mnc.code_sha({"cells": out["cells"][:n]}) == mnc.code_sha(nb_base)
    with pytest.raises(ValueError):
        mnc.stack(out)                     # already stacked
    with pytest.raises(ValueError):
        mnc.stack(nb_base)                 # not a VA notebook


def test_validate(tmp_path):
    sample = tmp_path / "sample.csv"
    pd.DataFrame({"molecule_id": ["a", "b"], "smiles": ["C", "C"]}).to_csv(sample, index=False)
    good = tmp_path / "good.csv"
    pd.DataFrame({"molecule_id": ["b", "a"], "smiles": ["C;CC", "CCO"]}).to_csv(good, index=False)
    assert mnc.validate(good, sample) == []
    bad = tmp_path / "bad.csv"
    pd.DataFrame({"molecule_id": ["a", "c"], "smiles": [";".join(["C"] * 26), None]}).to_csv(bad, index=False)
    probs = mnc.validate(bad, sample)
    assert any("NaN" in p for p in probs) and any("molecule_id set" in p for p in probs)
    assert any("guesses" in p for p in probs)
