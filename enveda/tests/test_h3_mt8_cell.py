"""H3 MASS-TOP8 cell (scripts/h3_mt8_cell.py) and its arms (scripts/make_mt8.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import h3_mt8_cell as hm  # noqa: E402

CFG = hm.H3M_DEFAULTS


def _rank(cands, row, **kw):
    return hm._h3m_rank(cands, row, kw.get("band", 7.0), kw.get("top", 8), kw.get("center", -1.5))


# --- the rule ----------------------------------------------------------------------------------------------------------

def test_rank_partition_window_only():
    row = {"A": 30.0, "B": -1.0, "C": -20.0, "D": 0.0, "E": 15.0, "F": -2.0, "G": 3.0, "H": 99.0, "I": 50.0}
    cands = ["A", "C", "B", "E", "D", "F", "G", "H", "I", "J"]
    out = _rank(cands, row)
    # rank 1 stays even when out of band; in-band of positions 2..8 first, stable; 9.. untouched
    assert out[0] == "A"
    assert out[1:8] == ["B", "D", "F", "G", "C", "E", "H"]
    assert out[8:] == ["I", "J"]
    assert sorted(out) == sorted(cands)


def test_rank_band_edges_and_centre():
    # |ppm - (-1.5)| <= 7: -8.5 and +5.5 are in, -8.6 and +5.6 are out
    row = {"x": 0.0, "in_lo": -8.5, "in_hi": 5.5, "out_lo": -8.6, "out_hi": 5.6}
    out = _rank(["x", "out_lo", "in_lo", "out_hi", "in_hi"], row)
    assert out == ["x", "in_lo", "in_hi", "out_lo", "out_hi"]


def test_rank_noop_cases():
    row = {"a": 0.0, "b": 0.0, "c": 0.0}
    assert _rank(["a", "b", "c"], row) == ["a", "b", "c"]                 # all in band
    assert _rank(["a", "b", "c"], {"a": 0.0, "b": 50, "c": 60}) == ["a", "b", "c"]   # all out of band
    assert _rank(["a", "b", "c"], {}) == ["a", "b", "c"]                  # no masses at all
    assert _rank(["a"], {"a": 99.0}) == ["a"]                             # one entry
    assert _rank([], {}) == []


def test_unparsable_counts_as_out_of_band_and_nan():
    row = {"a": 0.0, "c": 0.0, "d": float("nan")}
    assert _rank(["a", "bad", "c", "d"], row) == ["a", "c", "bad", "d"]


def test_rank_idempotent_and_rank1_locked_randomised():
    import random
    rnd = random.Random(7)
    for _ in range(300):
        n = rnd.randint(1, 25)
        cands = [f"s{i}" for i in range(n)]
        row = {s: rnd.uniform(-20, 20) for s in cands if rnd.random() > 0.1}
        out = _rank(cands, row)
        assert out[0] == cands[0] and out[8:] == cands[8:] and sorted(out) == sorted(cands)
        assert _rank(out, row) == out


def test_neutral_mass_median_and_adducts():
    rows = [("m1", 101.007276, "[M+H]+"), ("m1", 101.008276, "[M+H]+"), ("m1", 98.992724, "[M-H]-"),
            ("m2", 30.0, "[M+H]+"), ("m3", 200.0, "[M+Unknown]+"), ("m4", "nan", "[M+H]+"),
            ("m5", 123.0 + 22.989218, "[M+Na]+")]
    nm = hm._h3m_neutral(rows)
    assert set(nm) == {"m1", "m5"}                                         # nm <= 50, unknown adduct, NaN dropped
    assert nm["m1"] == pytest.approx(100.0)
    assert nm["m5"] == pytest.approx(123.0)


def test_lists_with_rdkit_masses():
    mass = hm._h3m_exact_mass_fn()
    caff = "Cn1cnc2c1c(=O)n(C)c(=O)n2C"                                     # 194.080376
    nm = mass(caff) * (1 + 1.5e-6)                                          # caffeine at -1.5 ppm (timsTOF)
    lists = {"m": ["CCO", "CCCCCCCCCCCC", caff, "not_a_smiles", caff.replace("n(C)", "n([13CH3])")]}
    out, cnt = hm._h3m_lists(CFG, lists, {"m": nm}, mass)
    assert out["m"] == ["CCO", caff, "CCCCCCCCCCCC", "not_a_smiles", caff.replace("n(C)", "n([13CH3])")]
    assert cnt["changed"] == 1 and cnt["with_nm"] == 1
    out2, cnt2 = hm._h3m_lists(CFG, out, {"m": nm}, mass)
    assert out2 == out and cnt2["changed"] == 0
    out3, cnt3 = hm._h3m_lists(CFG, lists, {}, mass)                       # no neutral mass: untouched
    assert out3 == lists and cnt3["changed"] == 0


# --- the guard and the file path ------------------------------------------------------------------------------------

def _csv(rows):
    return ("molecule_id,smiles\n" + "".join(f"{m},{';'.join(v)}\n" for m, v in rows)).encode()


def test_guard():
    a = _csv([("m1", ["A", "B", "C"]), ("m2", ["X", "Y"])])
    assert hm._h3m_guard(a, _csv([("m1", ["A", "C", "B"]), ("m2", ["X", "Y"])])) == 1
    for bad in (_csv([("m1", ["B", "A", "C"]), ("m2", ["X", "Y"])]),       # rank 1 moved
                _csv([("m1", ["A", "C", "D"]), ("m2", ["X", "Y"])]),       # multiset
                _csv([("m2", ["X", "Y"]), ("m1", ["A", "B", "C"])]),       # order
                _csv([("m1", ["A", "B", "C"])]),                            # row count
                a.replace(b"m2,X;Y", b'm2,"X;Y"')):                         # unchanged row, other bytes
        with pytest.raises(hm._H3MFail):
            hm._h3m_guard(a, bad)
    long_a = _csv([("m1", [f"s{i}" for i in range(12)])])
    moved_tail = _csv([("m1", [f"s{i}" for i in range(8)] + ["s9", "s8", "s10", "s11"])])
    with pytest.raises(hm._H3MFail):
        hm._h3m_guard(long_a, moved_tail)


def _setup(tmp_path, rows, spectra):
    w, c = tmp_path / "work", tmp_path / "comp"
    w.mkdir()
    c.mkdir()
    pd.DataFrame({"molecule_id": [m for m, _ in rows], "smiles": [";".join(v) for _, v in rows]}).to_csv(
        w / "submission.csv", index=False)
    pd.DataFrame(spectra, columns=["molecule_id", "precursor_mz", "adduct"]).to_parquet(c / "test.parquet")
    return w, c


CAFF = "Cn1cnc2c1c(=O)n(C)c(=O)n2C"


def _spectra():
    mass = hm._h3m_exact_mass_fn()
    mz = mass(CAFF) * (1 + 1.5e-6) + 1.007276
    return [("m1", mz, "[M+H]+"), ("m2", mz, "[M+H]+")]


def test_driver_applies_and_keeps_other_rows(tmp_path):
    import make_mt8 as mm
    rows = [("m1", ["CCO", "CCCCCCCCCCCC", CAFF]), ("m2", ["CCO", CAFF, "CCCCCCCCCCCC"])]
    w, c = _setup(tmp_path, rows, _spectra())
    before = (w / "submission.csv").read_bytes()
    mass = hm._h3m_exact_mass_fn()
    nm = _spectra()[0][1] - 1.007276
    g = mm.run_cell(w, c, mass_ppm={"m1": {CAFF: (mass(CAFF) - nm) / nm * 1e6}})
    st = g["H3M_STATE"]
    assert st["status"] == "applied" and st["counts"]["changed"] == 1
    assert st["mass_ppm_check"] == {"compared": 1, "differ": 0}
    after = (w / "submission.csv").read_bytes()
    assert after.split(b"\n")[2] == before.split(b"\n")[2]                  # m2 unchanged, same bytes
    assert after.split(b"\n")[1] == f"m1,CCO;{CAFF};CCCCCCCCCCCC".encode()
    assert (w / "submission_pre_h3mt8.csv").read_bytes() == before
    assert json.loads((w / "h3_mt8_audit.json").read_text())["status"] == "applied"
    pd.read_csv(w / "submission.csv")                                       # still a valid CSV
    g2 = mm.run_cell(w, c)                                                  # idempotent
    assert g2["H3M_STATE"]["status"].startswith("applied: no list changed")
    assert (w / "submission.csv").read_bytes() == after


@pytest.mark.parametrize("kw,status", [
    ({"pipeline_done": False}, "skipped: no pipeline answer"),
    ({"nb_t0": 0.0}, "skipped: session past"),
    ({"mass_center": -2.0}, "kept: _H3MFail"),
    ({"cfg": {"H3M_ON": False}}, "off"),
    ({"cfg": {"H3M_CAP_S": -1.0}}, "kept: _H3MFail: work budget"),
])
def test_driver_fails_closed(tmp_path, kw, status):
    import make_mt8 as mm
    rows = [("m1", ["CCO", "CCCCCCCCCCCC", CAFF])]
    w, c = _setup(tmp_path, rows, _spectra())
    before = (w / "submission.csv").read_bytes()
    g = mm.run_cell(w, c, **kw)
    assert g["H3M_STATE"]["status"].startswith(status), g["H3M_STATE"]
    assert (w / "submission.csv").read_bytes() == before
    assert not list(w.glob("*.h3m_tmp"))


def test_driver_bad_file_kept_and_commit_raises(tmp_path):
    import make_mt8 as mm
    w, c = _setup(tmp_path, [("m1", ["CCO", "CCCCCCCCCCCC", CAFF])], _spectra())
    (w / "submission.csv").write_bytes(b"molecule_id,smiles\nm1,CCO\nm1,CCO\n")   # repeated id
    before = (w / "submission.csv").read_bytes()
    g = mm.run_cell(w, c, is_rerun=True)
    assert g["H3M_STATE"]["status"].startswith("kept: _H3MFail: repeated molecule id")
    assert (w / "submission.csv").read_bytes() == before
    with pytest.raises(RuntimeError):
        mm.run_cell(w, c, is_rerun=False)
    assert (w / "submission.csv").read_bytes() == before


# --- the arms -------------------------------------------------------------------------------------------------------

def _have_parents():
    import make_mt8 as mm
    return all(a["parent_nb"].is_file() for a in mm.ARMS.values())


@pytest.mark.skipif(not _have_parents(), reason="parent notebooks not built")
@pytest.mark.parametrize("arm", ["f2-mt8", "noswap-mt8"])
def test_arm_is_parent_plus_one_cell(arm):
    import copy
    import make_mt8 as mm
    import make_src0 as m0
    nb = mm.build(arm)
    rep = mm.diff_report(arm, nb)
    assert rep["after"] == "w10-dedup" and rep["before"] == "7b19f7a0" and rep["metadata_added"] == ["h3_mt8"]
    assert not m0.scan(nb)["uses"]
    # tampering with any other cell, the order or the metadata fails
    bad = copy.deepcopy(nb)
    k = [c.get("id") for c in bad["cells"]].index("w10-dedup")
    bad["cells"][k]["source"] = bad["cells"][k]["source"].replace("W10_DEDUP_ON = True", "W10_DEDUP_ON = False")
    with pytest.raises(AssertionError):
        mm.diff_report(arm, bad)
    bad = copy.deepcopy(nb)
    i = [c.get("id") for c in bad["cells"]].index(mm.MT8_ID)
    bad["cells"].insert(i - 1, bad["cells"].pop(i))
    with pytest.raises(AssertionError):
        mm.diff_report(arm, bad)
    bad = copy.deepcopy(nb)
    bad["metadata"]["extra"] = 1
    with pytest.raises(AssertionError):
        mm.diff_report(arm, bad)


@pytest.mark.skipif(not _have_parents(), reason="parent notebooks not built")
def test_dist_notebooks_equal_builder_and_twins():
    import make_mt8 as mm
    for arm in mm.ARMS:
        p = mm.path_of(arm)
        if p.is_file():
            a, b = json.loads(p.read_text()), mm.build(arm)
            a["metadata"]["h3_mt8"].pop("git")
            b["metadata"]["h3_mt8"].pop("git")
            assert a == b
    if all(mm.path_of(a).is_file() for a in mm.ARMS):
        assert mm.twin_report()["differ"] == ["c2-swap"]


def test_cell_lint_and_names():
    import make_mt8 as mm
    src = mm.cell_source()
    assert "COMMIT_MODE" not in src and "src_mask" not in src and "\u2014" not in src
    assert all(n.lower().startswith(("_h3m", "h3m")) for n in mm.cell_names())
