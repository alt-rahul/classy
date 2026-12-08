"""G10 MassSpecGym-train board probes (scripts/g10_msg_probe.py): the probe cell's logic on synthetic lists (OUR cell
only, RDKit only), the preflight's inertness, and, when the parents are cached, the real arms' structure: without the
two G10 cells each arm equals the pushed reference cell for cell, the probe is the last cell, the arms differ in one
line, and the src0 scan finds no use."""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import g10_msg_probe as g  # noqa: E402
import make_fast as mf  # noqa: E402
import make_src0 as m0  # noqa: E402

TRAIN = ["Cn1cnc2c1c(=O)n(C)c(=O)n2C",                       # caffeine: MassSpecGym train
         "O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12",        # quercetin: train
         "O=C1CC(c2ccc(O)cc2)Oc2cc(O)cc(O)c21"]               # naringenin: train
OTHER = ["CC(C)(C)c1ccc(S(=O)(=O)NC2CC2)cc1C#N", "CCCCCCCCOC(=O)c1cc(Cl)c(Br)cc1F", "CC1(C)OC(=O)C(c2ccc(I)cc2)N1"]
_HAVE = all(p.is_file() for p in (mf.FIX_V1, mf.SWAPB_V1, mf.NLCSWAP_V1, mf.SRC0_REF, g.REF_NB, m0.HJ_PARENT,
                                  ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"))
need_dist = pytest.mark.skipif(not _HAVE, reason="parent notebooks / fork notebook not cached")


def test_cells_text():
    for arm in g.ARMS:
        for src in (g.probe_cell(arm), g.pre_cell(arm)):
            compile(src, arm, "exec")
            for bad in ("\u2014", "/home/", "/root/", "src_mask", "pc_src", "COMMIT_MODE", "__ARM__", "__SHA__"):
                assert bad not in src, bad
        mf._gate_is_inert(g.pre_cell(arm))   # one 'if not RUN_PIPELINE:' statement, no else
        assert f"G10_ARM = '{g.ARMS[arm]['probe']}'" in g.probe_cell(arm)
    assert hashlib.sha256(g.MSG_TABLE.read_bytes()).hexdigest() == g.MSG_GZ_SHA256
    assert hashlib.sha256(gzip.decompress(g.MSG_TABLE.read_bytes())).hexdigest() == g.MSG_SHA256
    assert g.MSG_NAME == 'g9_msg_ik14.csv'   # Kaggle stores the uploaded .gz decompressed


def test_preflight_inert_in_rerun_and_checks_table(tmp_path):
    inp = g.stage_input(tmp_path / "input")
    arm = "swap-fix-src0-probe-msgtrain"
    assert g.run_preflight_locally(arm, inp, rerun=True)["printed"] == ""
    assert g.run_preflight_locally(arm, inp)["printed"].startswith("[g10] probe preflight ok")
    bad = tmp_path / "bad"
    (bad / "x").mkdir(parents=True)
    (bad / "x" / g.MSG_NAME).write_bytes(b"not the table")
    with pytest.raises(AssertionError):
        g.run_preflight_locally(arm, bad)


def _work(tmp_path: Path, rows: dict, lib: dict) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    pd.DataFrame({"molecule_id": list(rows), "smiles": [";".join(v) for v in rows.values()]}).to_csv(
        work / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": [m for m in lib for _ in range(2)],
                  "library_max": [x for m in lib for x in (lib[m], 0.1)]}).to_parquet(
        work / "frozen_candidate_evidence.parquet")
    return work


def _filler(n: int, start: int = 2) -> list[str]:
    return ["C" * k + "O" for k in range(start, start + n)]   # alcohols: distinct (only rank 1 decides a fire)


@pytest.mark.parametrize("arm", ["swap-fix-src0-probe-msgtrain", "swap-fix-src0-probe-msgother"])
def test_probe_logic(tmp_path, arm):
    ns = g.probe_namespace(arm)
    keys, comp = ns["_g10_keyer"]()
    ik, mk, _ = ns["_g10_table"](str(g.stage_input(tmp_path / "input")))
    assert all(ns["_g10_in_train"](s, keys, ik, mk) for s in TRAIN)
    assert not any(ns["_g10_in_train"](s, keys, ik, mk) for s in OTHER + ["C", "[He]"])
    rows = {
        "m_tr25": [TRAIN[0]] + _filler(24),          # non-library, train leader, 25 entries: drop the 25th
        "m_tr3": [TRAIN[1]] + _filler(2),             # non-library, train leader, short list: nothing dropped
        "m_trlib": [TRAIN[2]] + _filler(24),          # library list (0.9): never touched
        "m_ot25": [OTHER[0]] + _filler(24),           # non-library, other leader
        "m_ot_me": [OTHER[1], "C"] + _filler(23),     # other leader, methane already listed: next dummy
        "m_ot_lib": [OTHER[2]] + _filler(5),          # library via LIB_MAX only
    }
    lib = {"m_tr25": 0.2, "m_tr3": 0.824, "m_trlib": 0.9, "m_ot25": 0.0, "m_ot_me": 0.5, "m_ot_lib": 0.3}
    work = _work(tmp_path, rows, lib)
    st = ns["_g10_probe"](work=str(work), inp=str(tmp_path / "input"), arm=g.ARMS[arm]["probe"],
                          lib_extra={"m_ot_lib": 0.95, "m_tr25": None})
    out = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
    new = {m: x.split(";") for m, x in zip(out.molecule_id, out.smiles)}
    assert out.molecule_id.tolist() == list(rows)
    assert st["library"] == 2 and st["nonlib"] == 4 and st["nonlib_train"] == 2 and st["nonlib_other"] == 2
    want = {"m_tr25", "m_tr3"} if g.ARMS[arm]["probe"] == "msgtrain" else {"m_ot25", "m_ot_me"}
    assert set(st["fired_ids"]) == want and st["fired"] == 2
    for m, L in rows.items():
        if m in want:
            d = "[He]" if m == "m_ot_me" else "C"
            assert new[m] == ([d] + L)[:25] and len(new[m]) == min(25, len(L) + 1)
        else:
            assert new[m] == L
    assert st["dummy_not_methane"] == (1 if "m_ot_me" in want else 0)
    audit = json.loads((work / "g10_probe_audit.json").read_text())
    assert audit["fired_ids"] == sorted(want)


def test_probe_raises_without_library_file(tmp_path):
    ns = g.probe_namespace("swap-fix-src0-probe-msgtrain")
    work = _work(tmp_path, {"m_a": [TRAIN[0]] + _filler(3)}, {"m_a": 0.0})
    (work / "frozen_candidate_evidence.parquet").unlink()
    before = (work / "submission.csv").read_text()
    with pytest.raises(Exception):
        ns["_g10_probe"](work=str(work), inp=str(g.stage_input(tmp_path / "input")), arm="msgtrain")
    assert (work / "submission.csv").read_text() == before


@need_dist
@pytest.mark.parametrize("arm", list(g.ARMS))
def test_real_arm_structure(arm):
    nb = g.build(arm)
    rep = g.rerun_report(arm, nb)
    assert rep["cells"] == 46 and rep["probe_index"] == 45 and rep["preflight_index"] == 9
    assert rep["reference_proof"]["gate_index"] == 9
    ids = [c.get("id") for c in nb["cells"]]
    assert ids[-2:] == ["7b19f7a0", g.PROBE_ID] and ids[9:11] == [g.PRE_ID, mf.GATE_ID]
    assert not m0.scan(nb)["uses"]
    with pytest.raises(AssertionError):   # tampering with a reference cell fails the proof
        bad = json.loads(json.dumps(nb))
        bad["cells"][20]["source"] = mf._src(bad["cells"][20]) + "\n# x\n"
        g.rerun_report(arm, bad)
