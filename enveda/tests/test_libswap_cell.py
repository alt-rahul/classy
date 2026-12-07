"""W7 libswap cell (scripts/libswap_cell.py, appended by scripts/make_swaplib.py), offline on a synthetic layout."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_swaplib as ms  # noqa: E402

P = 1.007276
ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"            # 180.0423
CAFFEINE = "Cn1cnc2c1c(=O)n(C)c(=O)n2C"     # 194.0804
SYRINGIC = "COc1cc(C(=O)O)cc(OC)c1O"        # 198.0528; [M-H2O+H]+ = 181.0495, same m/z as aspirin [M+H]+
SALICYLIC = "OC(=O)c1ccccc1O"               # 138.0317
NIACIN = "OC(=O)c1cccnc1"                   # 123.0320


def _mass(smi: str) -> float:
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcExactMolWt
    return float(CalcExactMolWt(Chem.MolFromSmiles(smi)))


def _peaks(base: float, n: int, step: float = 7.3) -> list[float]:
    return [round(base + i * step, 4) for i in range(n)]


@pytest.fixture()
def layout(tmp_path: Path) -> dict:
    asp, caf, syr, sal, nia = (_mass(s) for s in (ASPIRIN, CAFFEINE, SYRINGIC, SALICYLIC, NIACIN))
    p1, p2, p3, p4, p5 = _peaks(40.1, 6), _peaks(45.2, 6), _peaks(50.3, 6), _peaks(55.4, 6), _peaks(60.5, 5)
    q = [  # molecule, precursor, adduct, peaks
        ("m1", asp + P, "[M+H]+", p1),            # new row identical -> insert at rank 1
        ("m2", caf + P, "[M+H]+", p2),            # new row cos 0.93, Source B identical -> ab_wins
        ("m3", asp + P, "[M+H]+", p3),            # new row identical but its structure is 18 Da heavier -> mass_rejected
        ("m4", nia + P, "[M+H]+", p4),            # new row identical but library_max 0.95 -> skipped
        ("m5", sal + P, "[M+H]+", p5),            # new row cos 0.79 -> rank-2 hedge
    ]
    comp = tmp_path / "comp"
    comp.mkdir()
    pd.DataFrame({"molecule_id": [x[0] for x in q], "spectrum_id": [f"s{i}" for i in range(len(q))],
                  "ms2_mzs": [x[3] for x in q], "ms2_normalized_intensities": [[1.0] * len(x[3]) for x in q],
                  "adduct": [x[2] for x in q], "ionization_mode": ["positive"] * len(q),
                  "precursor_mz": [x[1] for x in q]}).to_parquet(comp / "test.parquet")
    refs = [  # smiles, precursor, peaks, intensities
        (ASPIRIN, asp + P, p1, [1.0] * 6),
        (CAFFEINE, caf + P, p2 + [99.9], [1.0] * 7),
        (SYRINGIC, syr - 18.010565 + P, p3, [1.0] * 6),
        (NIACIN, nia + P, p4, [1.0] * 6),
        (SALICYLIC, sal + P, p5 + [97.1, 98.2, 99.3], [1.0] * 8),
    ]
    lib = tmp_path / "libswap"
    lib.mkdir()
    pd.DataFrame({"smiles": [r[0] for r in refs], "source": "mona", "sub_lib": "x",
                  "record_id": [f"r{i}" for i in range(len(refs))], "precursor_mz": [r[1] for r in refs],
                  "ionization_mode": "positive"}).to_parquet(lib / "libswap_meta.parquet")
    off = np.cumsum([0] + [len(r[2]) for r in refs]).astype(np.int64)
    np.save(lib / "libswap_offsets.npy", off)
    np.save(lib / "libswap_mz.npy", np.concatenate([r[2] for r in refs]).astype(np.float32))
    np.save(lib / "libswap_in.npy", np.concatenate([r[3] for r in refs]).astype(np.float32))
    mb = tmp_path / "massbank-harmonized"
    mb.mkdir()
    pd.DataFrame({"smiles": [CAFFEINE], "exact_mass": [caf], "ion_mode": ["positive"], "mzs": [p2],
                  "intensities": [[1.0] * 6], "is_casmi_subset": [False]}).to_parquet(mb / "spectra.parquet")
    sub = tmp_path / "sub.csv"
    pd.DataFrame({"molecule_id": [x[0] for x in q], "smiles": ["CCO;CCCO"] * len(q)}).to_csv(sub, index=False)
    ev = tmp_path / "ev.parquet"
    pd.DataFrame({"molecule_id": ["m1", "m4", "m4"], "library_max": [0.3, 0.95, 0.1]}).to_parquet(ev)
    return {"comp": comp, "lib": lib, "ab": [mb], "sub": sub, "ev": ev, "work": tmp_path / "work"}


def _run(L: dict, rerun: bool, **cfg) -> tuple[dict, pd.DataFrame]:
    st = ms.run_offline(L["comp"], L["sub"], L["lib"], L["ab"], L["work"], L["ev"], rerun=rerun, **cfg)
    out = pd.read_csv(L["work"] / ("submission.csv" if rerun else "libswap_dryrun.csv"), dtype=str)
    return st, out.set_index("molecule_id")


def test_rerun_writes_fork_rules(layout):
    st, out = _run(layout, rerun=True)
    acts = {h["molecule_id"]: h["action"] for h in st["hits"]}
    assert acts == {"m1": "insert_rank1", "m2": "ab_wins", "m3": "mass_rejected", "m5": "insert_rank2"}
    assert out.loc["m1", "smiles"] == f"{ASPIRIN};CCO;CCCO"
    assert out.loc["m5", "smiles"] == f"CCO;{SALICYLIC};CCCO"
    for m in ("m2", "m3", "m4"):
        assert out.loc[m, "smiles"] == "CCO;CCCO"
    assert st["skipped_library_max"] == 1 and st["changed"] == 2 and st["rank1_changed"] == 1
    assert st["reason"] == "written" and st["written"] == 2
    pre = pd.read_csv(layout["work"] / "submission_pre_libswap.csv", dtype=str)
    assert (pre.smiles == "CCO;CCCO").all()
    au = json.loads((layout["work"] / "libswap_audit.json").read_text())
    assert au["actions"]["insert_rank1"] == 1


def test_commit_is_dry_run(layout):
    st, dry = _run(layout, rerun=False)
    assert st["reason"] == "commit_dry_run" and st["written"] == 0
    sub = pd.read_csv(layout["work"] / "submission.csv", dtype=str)
    assert (sub.smiles == "CCO;CCCO").all()
    assert dry.loc["m1", "smiles"].split(";")[0] == ASPIRIN
    assert not (layout["work"] / "submission_pre_libswap.csv").exists()


def test_union_rule_and_switches(layout):
    st, out = _run(layout, rerun=True, LIBSWAP_VS_AB=False, LIBSWAP_TIER2=None)
    acts = {h["molecule_id"]: h["action"] for h in st["hits"]}
    assert acts["m2"] == "insert_rank1" and "m5" not in acts
    st, _ = _run(layout, rerun=True, LIBSWAP_ON=False)
    assert st["reason"] == "off"
    st, _ = _run(layout, rerun=True, LIBSWAP_SOURCES=("gnps",))
    assert st["new_rows"] == 0 and st["changed"] == 0


def test_already_ranked_lists_move_not_insert(layout):
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3", "m4", "m5"],
                  "smiles": [f"CCO;CCCO;{ASPIRIN}", "CCO", "CCO", "CCO", f"CCO;CCCO;N;{SALICYLIC}"]}).to_csv(
        layout["sub"], index=False)
    st, out = _run(layout, rerun=True)
    assert out.loc["m1", "smiles"] == f"{ASPIRIN};CCO;CCCO"
    assert out.loc["m5", "smiles"] == f"CCO;{SALICYLIC};CCCO;N"
    acts = {h["molecule_id"]: h["action"] for h in st["hits"]}
    assert acts["m1"] == "promote_rank1" and acts["m5"] == "promote_rank2"


def test_missing_dataset_is_a_no_op(layout, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    st = ms.run_offline(layout["comp"], layout["sub"], empty, [], layout["work"], None, rerun=True)
    assert st["reason"] == "dataset_missing"
    assert (pd.read_csv(layout["work"] / "submission.csv", dtype=str).smiles == "CCO;CCCO").all()


def test_add_libswap_places_cell_before_proof():
    nb = {"cells": [{"cell_type": "code", "id": "a", "metadata": {}, "outputs": [], "execution_count": None,
                     "source": "x = 1\n"},
                    {"cell_type": "code", "id": "proof", "metadata": {}, "outputs": [], "execution_count": None,
                     "source": "open('000-v66ag-proof.json', 'w')\n"}], "metadata": {}}
    out = ms.add_libswap(nb)
    assert [c["id"] for c in out["cells"]] == ["a", ms.CELL_ID, "proof"]
    assert out["metadata"]["libswap"]["cell_index"] == 1
    with pytest.raises(ValueError):
        ms.add_libswap(out)
    assert ms.add_dataset(["o/a"], "me") == ["o/a", f"me/{ms.DATASET_SLUG}"]
    assert ms.add_dataset([f"me/{ms.DATASET_SLUG}"], "me") == [f"me/{ms.DATASET_SLUG}"]


def test_cell_text_rules():
    src = ms.cell_source()
    assert chr(0x2014) not in src
    for line in ("LIBSWAP_TAU=0.80", "LIBSWAP_TIER2=0.72", "LIBSWAP_K=4", "LIBSWAP_LIB_TAU=0.90", "LIBSWAP_MAX_PPM=15.0"):
        assert line in src.replace(" ", "")


def test_build_provenance_and_peaks():
    import build_libswap as bl
    assert bl.nist("NIST14 | MS/MS") and bl.nist("source: nist20") and not bl.nist("GNPS-NIST14-MATCHES | x")
    assert not bl.nist("ADMINISTRATION | MassBank") and not bl.nist(float("nan")) and not bl.nist("")
    assert bl.norm_adduct("[M+H-H2O]+") == "[M-H2O+H]+" and bl.norm_adduct("[M+HCOO]-") == "[M+CH2O2-H]-"
    assert bl.norm_adduct("[M]+") is None and bl.norm_adduct("[2M+H]+") is None
    mz, it = bl.clean_peaks([50.0, 60.0, 70.0, 300.0, 80.0], [100.0, 0.1, 50.0, 90.0, 1.0], prec=200.0)
    assert mz.tolist() == [50.0, 70.0, 80.0] and it[0] == 1.0
