"""Offline tests of the VA-insert cell (scripts/make_va_insert.py) on a synthetic /kaggle layout."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_va_insert as mvi  # noqa: E402

PROTON = 1.007276452091
# p = sigmoid(s1 - s2 - 2): margin 3 -> 0.73, margin 0 -> 0.12
MODEL = {"features": list(mvi.FEATURES), "intercept": -2.0, "coef": [0.0, 1.0, 0.0]}


def _layout(tmp: Path) -> tuple[Path, Path, Path]:
    work, inp, comp = tmp / "working", tmp / "input", tmp / "input" / "comp"
    for d in (work, comp, inp / "casmi-db-va-compact"):
        d.mkdir(parents=True, exist_ok=True)
    # tier: four rows near 300.10 (n_seeds 5, 2, 2, 2) and one far away
    va = pd.DataFrame({
        "ik14": ["AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB", "CCCCCCCCCCCCCC", "DDDDDDDDDDDDDD", "EEEEEEEEEEEEEE"],
        "smiles": ["OCC(O)c1ccccc1O", "CCCCO", "CCCCCO", "CCCCCCO", "CCCCCCCO"],
        "formula": ["x"] * 5,
        "mono_mass": [300.0995, 300.1000, 300.1001, 300.1002, 305.0],
        "seed_id": np.array([0, 1, 2, 3, 4], np.int32), "rule": np.zeros(5, np.int16),
        "n_seeds": np.array([5, 2, 2, 2, 9], np.int32), "n_pairs": np.array([6, 2, 2, 2, 9], np.int32)})
    va.to_parquet(inp / "casmi-db-va-compact" / "mass_0300.parquet", index=False)
    pd.DataFrame({"seed_id": np.arange(5, dtype=np.int32), "pubmed_count": np.array([1, 2, 3, 4, 5], np.int32)}
                 ).to_parquet(inp / "casmi-db-va-compact" / "seeds.parquet", index=False)
    # test: m1 weak (positive, no library), m2 negative, m3 library match
    M = 300.1
    pd.DataFrame({"molecule_id": ["m1", "m1", "m2", "m3"], "spectrum_id": ["s1", "s2", "s3", "s4"],
                  "adduct": ["[M+H]+", "[M+Na]+", "[M-H]-", "[M+H]+"],
                  "ionization_mode": ["positive", "positive", "negative", "positive"],
                  "precursor_mz": [M + PROTON, M + 22.989220700091, M - PROTON, M + PROTON]}
                 ).to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "smiles": ["CCO"] * 3}).to_csv(comp / "sample_submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "smiles": ["c1ccccc1;CC;CCC", "CN;CCN", "CO;CCO"]}
                 ).to_csv(work / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "library_max": [0.3, 0.2, 0.95]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    return work, inp, comp


def _run(work: Path, inp: Path, comp: Path, monkeypatch, **cfg) -> dict:
    c = dict(mvi.DEFAULT_CFG, **cfg)
    monkeypatch.setenv("VA_WORK_DIR", str(work))
    monkeypatch.setenv("VA_INPUT_DIR", str(inp))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": True, "COMP": comp}
    exec(compile(mvi.cell_source(c, MODEL), "va_cell", "exec"), g)  # noqa: S102
    return g["VA_STATE"]


def _lists(work: Path) -> dict[str, list[str]]:
    df = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
    return {m: x.split(";") for m, x in zip(df.molecule_id, df.smiles)}


def test_rank2_insert_weak_only(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5)
    assert st["status"] == "applied", st
    assert st["weak"] == 1 and st["eligible"] == 1 and st["rank1_changed"] == 0
    L = _lists(work)
    assert L["m1"] == ["c1ccccc1", "OCC(O)c1ccccc1O", "CC", "CCC"]
    assert L["m2"] == ["CN", "CCN"] and L["m3"] == ["CO", "CCO"]
    assert (work / "submission_pre_va.csv").is_file()
    rep = json.loads((work / "va_insert_report.json").read_text())
    assert rep["inserted_n_seeds"] == {"5": 1}
    assert not (work / "submission.csv.va_tmp").exists()


def test_threshold_and_modes(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, VA_T=0.9)        # p = 0.73 < 0.9: nothing changes
    assert st["status"].startswith("no list changed") and (work / "submission.csv").read_bytes() == before
    st = _run(work, inp, comp, monkeypatch, VA_MODE="rank3", VA_T=0.5)
    assert _lists(work)["m1"] == ["c1ccccc1", "CC", "OCC(O)c1ccccc1O", "CCC"]
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_MODE="replace", VA_T1=0.6)
    assert st["rank1_changed"] == 1
    assert _lists(work)["m1"] == ["OCC(O)c1ccccc1O", "c1ccccc1", "CC", "CCC"]
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_MODE="replace", VA_T1=0.8, VA_T2=0.5)   # below 0.8: rank-2 fallback
    assert st["rank1_changed"] == 0 and _lists(work)["m1"][1] == "OCC(O)c1ccccc1O"


def test_failure_keeps_fork_file(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    for f in (inp / "casmi-db-va-compact").iterdir():
        os.remove(f)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    assert st["status"].startswith("failed") and "not attached" in st["error"]
    assert (work / "submission.csv").read_bytes() == before


def test_cell_has_no_local_paths_or_em_dash():
    src = mvi.cell_source(dict(mvi.DEFAULT_CFG), MODEL)
    compile(src, "va_cell", "exec")
    assert "/home/" not in src and "/root/" not in src and "\u2014" not in src
    assert "VA_MODE = 'rank2'" in src                       # default: the fork's rank 1 never changes


def test_no_evidence_file_no_weak_group(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    os.remove(work / "frozen_candidate_evidence.parquet")
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    assert st["weak"] == 0 and st["status"].startswith("no eligible")
    assert (work / "submission.csv").read_bytes() == before


def test_control2_same_molecules_as_rank2(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    base = _lists(work)
    before = (work / "submission.csv").read_bytes()
    st2 = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    L2 = _lists(work)
    (work / "submission.csv").write_bytes(before)
    stc = _run(work, inp, comp, monkeypatch, VA_MODE="control2", VA_T=0.0)
    Lc = _lists(work)
    assert stc["status"] == "applied" and stc["rank1_changed"] == 0 and stc["eligible"] == st2["eligible"]
    assert Lc["m1"] == ["c1ccccc1", "C", "CC", "CCC"]           # methane at rank 2
    changed = lambda L: {m for m in L if L[m] != base[m]}       # noqa: E731
    assert changed(Lc) == changed(L2) == {"m1"}
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert [d["action"] for d in dec] == ["control2_inserted"]


_STUB = '''
import numpy as np


class _Conf:
    weights = {"ls": 1.0}
    calib_coef = {"gap": 1.0}


class VAScorer:
    def __init__(self):
        self.conf = _Conf()

    @classmethod
    def from_files(cls, ckpt, conf, device="auto", n_jobs=1):
        return cls()

    def encode(self, spec, deadline=None):
        return int(spec["molecule_id"].nunique())

    def prefetch(self, smiles):
        pass

    def rank(self, g, m):
        if FAIL:
            raise RuntimeError("stub failure")
        s = -g["n_seeds"].to_numpy(float)              # reverse of the n_seeds order; ties by ik14 as VAScorer
        o = np.lexsort((g["ik14"].astype(str).to_numpy(), -s))
        return g.iloc[o].assign(va_score=s[o]).reset_index(drop=True), 0.9
'''


def _joint_layout(inp: Path, fail: bool) -> None:
    code = inp / "casmi-code"
    (code / "casmi").mkdir(parents=True, exist_ok=True)
    (code / "configs").mkdir(parents=True, exist_ok=True)
    (code / "casmi" / "__init__.py").write_text("")
    (code / "casmi" / "va_score.py").write_text(f"FAIL = {fail}\n" + _STUB)
    (code / "configs" / "va_score.yaml").write_text("weights: {ls: 1.0}\n")
    enc = inp / "casmi-encoder-models" / "encoder" / "v1"
    enc.mkdir(parents=True, exist_ok=True)
    (enc / "encoder_e1_focal_con.pt").write_bytes(b"stub")


def test_joint_score_reorders_window(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint")
    assert st["joint"]["status"] == "ok", st["joint"]
    assert st["ranked"] == {"joint": 1} and st["status"] == "applied"
    # the stub prefers fewer seeds, ties by ik14: B (CCCCO) first
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCO", "CC", "CCC"]
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert dec[0]["p"] == 0.9 and dec[0]["s1"] == 2
    assert (work / "va_joint_child_status.json").is_file()


def test_joint_failure_falls_back_to_nseeds(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=True)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint")
    assert st["joint"]["status"].startswith("failed") and st["ranked"] == {"nseeds_fallback": 1}
    assert _lists(work)["m1"] == ["c1ccccc1", "OCC(O)c1ccccc1O", "CC", "CCC"]
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_JOINT_FALLBACK="skip")
    assert st["ranked"] == {"skipped": 1} and st["actions"].get("joint_missing") == 1


def test_build_on_other_base_keeps_base_cells(monkeypatch):
    """--base e160: the base's cells unchanged (plain: nothing else), the VA cell appended last, the
    COMMIT_MODE rewrite touches one line only."""
    base = {"cells": [{"cell_type": "markdown", "source": ["# e160\n"], "metadata": {}},
                      {"cell_type": "code", "source": ["COMMIT_MODE = 'smoke'         # note\n", "x = 1\n"],
                       "outputs": [{"output_type": "stream", "text": "old"}], "execution_count": 3,
                       "metadata": {}}],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    seen = []

    def fake_fork_notebook(refresh=False, base="0527"):
        seen.append(base)
        return json.loads(json.dumps(base_nb)), {}

    base_nb = base
    monkeypatch.setattr(mvi, "fork_notebook", fake_fork_notebook)
    plain = mvi.build(dict(mvi.DEFAULT_CFG), MODEL, base="e160", plain=True)
    assert seen == ["e160"] and len(plain["cells"]) == 2
    assert mvi.code_sha(plain) == mvi.code_sha(base) and plain["cells"][1]["outputs"] == []
    assert plain["metadata"]["va_insert"]["fork"] == "jnliang/" + mvi.BASES["e160"]["slug"]
    assert plain["metadata"]["va_insert"]["appended"] == 0
    full = mvi.build(dict(mvi.DEFAULT_CFG, VA_SCORE="joint"), MODEL, base="e160")
    assert len(full["cells"]) == 3 and full["cells"][-1]["id"] == "va-insert"
    assert "VA_SCORE = 'joint'" in mvi._src(full["cells"][-1])
    assert [mvi._src(c) for c in full["cells"][:2]] == [mvi._src(c) for c in plain["cells"]]
    fast = mvi.build(dict(mvi.DEFAULT_CFG), MODEL, commit_mode="fast", base="e160")
    assert fast["metadata"]["va_insert"]["edited_fork_cells"] == [1]
    assert mvi._src(fast["cells"][1]).splitlines()[1] == "x = 1"
