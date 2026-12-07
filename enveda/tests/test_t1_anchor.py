"""Offline tests of the T1 test-anchored generation cell (scripts/make_t1_anchor.py) on a synthetic /kaggle layout."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_t1_anchor as mta  # noqa: E402

PROTON = 1.007276452091
FERULIC = "COc1cc(C=CC(=O)O)ccc1O"          # anchor A, 194.0579
HYDROXY = "COc1cc(C=CC(=O)O)cc(O)c1O"       # query B = A + O (one of A's hydroxylation products), 210.0528
O = 15.9949146


def _spec(mzs, ints):
    return np.asarray(mzs, dtype=np.float32), np.asarray(ints, dtype=np.float32)


def _layout(tmp: Path) -> tuple[Path, Path, Path]:
    work, inp, comp = tmp / "working", tmp / "input", tmp / "input" / "comp"
    for d in (work, comp):
        d.mkdir(parents=True, exist_ok=True)
    MA, MB = 194.0579088, 194.0579088 + O
    a_mz = [177.0546, 149.0597, 145.0284, 134.0362, 117.0335, 89.0386]
    a_it = [1.0, 0.6, 0.5, 0.4, 0.3, 0.2]
    b_mz = [177.0546 + O, 149.0597 + O, 145.0284 + O, 134.0362, 117.0335, 89.0386]   # three shifted, three not
    rows = [("mA", "sA", "[M+H]+", "positive", MA + PROTON, *_spec(a_mz, a_it)),
            ("mB", "sB", "[M+H]+", "positive", MB + PROTON, *_spec(b_mz, a_it)),
            ("mC", "sC", "[M-H]-", "negative", 300.1 - PROTON, *_spec([100.0, 120.0], [1.0, 0.5]))]
    pd.DataFrame(rows, columns=["molecule_id", "spectrum_id", "adduct", "ionization_mode", "precursor_mz",
                                "ms2_mzs", "ms2_normalized_intensities"]).to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["mA", "mB", "mC"], "smiles": ["CCO"] * 3}).to_csv(comp / "sample_submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["mA", "mB", "mC"],
                  "smiles": [FERULIC + ";CCCC", "c1ccccc1;CC;CCC", "CN;CCN"]}).to_csv(work / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["mA", "mB", "mC"], "library_max": [0.95, 0.30, 0.20]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    return work, inp, comp


def _run(work: Path, inp: Path, comp: Path, monkeypatch, rerun: bool = True, **cfg) -> dict:
    from casmi import config, fragments, va

    c = dict(mta.DEFAULT_CFG, **cfg)
    monkeypatch.setenv("T1_WORK_DIR", str(work))
    monkeypatch.setenv("T1_INPUT_DIR", str(inp))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": rerun, "COMP": comp,
         "T1_PKG": {"config": config, "va": va, "fragments": fragments}}
    exec(compile(mta.cell_source(c), "t1_cell", "exec"), g)  # noqa: S102
    return g["T1_STATE"]


def _lists(path: Path) -> dict[str, list[str]]:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {m: x.split(";") for m, x in zip(df.molecule_id, df.smiles)}


def _ik(smi: str) -> str:
    from rdkit import Chem
    return Chem.MolToInchiKey(Chem.MolFromSmiles(smi))[:14]


def test_rank2_insert_from_anchor(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch)
    assert st["status"] == "applied", st
    assert st["weak"] == 1 and st["anchors"] == 2 and st["queries"] == 1 and st["edges"] == 1
    assert st["rank1_changed"] == 0 and st["changed"] == 1
    L = _lists(work / "submission.csv")
    assert L["mA"] == [FERULIC, "CCCC"] and L["mC"] == ["CN", "CCN"]
    assert L["mB"][0] == "c1ccccc1" and L["mB"][2:] == ["CC", "CCC"]
    dec = json.loads((work / "t1_anchor_decisions.json").read_text())
    assert len(dec) == 1 and dec[0]["anchors"] == ["mA"] and dec[0]["cos"] > 0.9
    # the inserted structure is a one-edit product of the anchor at the query's mass
    from casmi import va
    prods = {p[0]: p[3] for p in va.seed_products(FERULIC)[0]}
    ins = _ik(L["mB"][1])
    assert ins in prods and abs(prods[ins] - (194.0579088 + O)) < 1e-3
    assert (work / "submission_pre_t1.csv").is_file() and not (work / "submission.csv.t1_tmp").exists()


def test_already_listed_product_is_skipped(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch)
    first = _lists(work / "submission.csv")["mB"][1]
    work2, inp2, comp2 = _layout(tmp_path / "b")
    pd.DataFrame({"molecule_id": ["mA", "mB", "mC"], "smiles": [FERULIC + ";CCCC", "c1ccccc1;CC;" + first, "CN;CCN"]}
                 ).to_csv(work2 / "submission.csv", index=False)
    st = _run(work2, inp2, comp2, monkeypatch)
    L = _lists(work2 / "submission.csv")["mB"]
    assert st["status"] == "applied" and L[1] != first and _ik(L[1]) != _ik(first) and L[-1] == first


def test_commit_exercise_never_writes(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, rerun=False)
    assert st["status"].startswith("exercised"), st
    assert (work / "submission.csv").read_bytes() == before
    ex = _lists(work / "t1_anchor_exercise.csv")
    assert ex["mB"][0] == "c1ccccc1" and len(ex["mB"]) == 4


def test_failure_keeps_fork_file(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    pd.read_parquet(comp / "test.parquet").drop(columns=["ms2_mzs"]).to_parquet(comp / "test.parquet", index=False)
    st = _run(work, inp, comp, monkeypatch)
    assert st["status"].startswith("failed") and "ms2_mzs" in st["error"]
    assert (work / "submission.csv").read_bytes() == before


def test_no_evidence_no_query(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    (work / "frozen_candidate_evidence.parquet").unlink()
    st = _run(work, inp, comp, monkeypatch)
    assert st["weak"] == 0 and st["status"].startswith("no query")
    assert (work / "submission.csv").read_bytes() == before


def test_cell_text():
    src = mta.cell_source(dict(mta.DEFAULT_CFG))
    compile(src, "t1_cell", "exec")
    assert "/home/" not in src and "/root/" not in src and "\u2014" not in src
    assert "T1_R1 = None" in src and "T1_POS = 2" in src
    assert src.count("T1_RULE_DELTA = [") == 1 and len(mta.rule_tables()[0]) == 107


def test_nonweak_option(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    pd.DataFrame({"molecule_id": ["mA", "mB", "mC"], "library_max": [0.95, 0.95, 0.20]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch)                       # default: weak queries only, none here
    assert st["weak"] == 0 and st["status"].startswith("no query") and (work / "submission.csv").read_bytes() == before
    st = _run(work, inp, comp, monkeypatch, T1_NONWEAK_POS=3)
    assert st["status"] == "applied" and st["rank1_changed"] == 0, st
    L = _lists(work / "submission.csv")
    assert L["mB"][:2] == ["c1ccccc1", "CC"] and len(L["mB"]) == 4 and L["mB"][3] == "CCC"
    dec = {d["molecule_id"]: d for d in json.loads((work / "t1_anchor_decisions.json").read_text())}
    assert dec["mB"]["action"] == "rank3_nonweak"
