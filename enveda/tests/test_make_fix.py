"""W10 bug-fix bundle (scripts/make_fix.py): the packed-cell codec, each patch on the cached fork (hits exactly one place,
changes nothing else, toggles independently), the adduct deltas, and the two inserted cells on a fake working dir."""

from __future__ import annotations

import base64
import difflib
import hashlib
import json
import lzma
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fix as mf  # noqa: E402

FORK = ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"
SANPIER = ROOT / "data" / "external" / "kaggle_notebooks" / "sanpier__casmi26-lb-0-531-neural-rank-1-swap.ipynb"
need = pytest.mark.skipif(not (FORK.is_file() and SANPIER.is_file()), reason="fork / sanpier notebook not cached")


def _packed(body: str, n: int = 7) -> str:
    raw = body.encode()
    blob = base64.b85encode(lzma.compress(raw)).decode()
    return (f"# Upstream V66AG code cell {n}, stored losslessly to fit the source-size limit.\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{blob}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{hashlib.sha256(raw).hexdigest()}'\n"
            f"exec(compile(_v66ag_body, 'v66ag_source_cell_{n}', 'exec'), globals())\n")


def _run_packed(cell: str) -> dict:
    g: dict = {}
    exec(compile(cell, "packed", "exec"), g)   # noqa: S102 - our own synthetic cell
    return g


def test_packed_codec_round_trip():
    cell = _packed("X = 1\nY = 'a'\n")
    assert mf.is_v66ag(cell) and mf.unpack_v66ag(cell) == "X = 1\nY = 'a'\n"
    new = mf.repack_v66ag(cell, "X = 2\nY = 'a'\n", "test edit.")
    assert mf.unpack_v66ag(new) == "X = 2\nY = 'a'\n"
    assert _run_packed(new)["X"] == 2                                  # the sha256 pin was updated
    assert new.split("\n")[1].startswith("# ours (W10, scripts/make_fix.py): test edit.")
    with pytest.raises(AssertionError):
        mf.repack_v66ag(cell, "X = 1\nY = 'a'\n", "no change")
    bad = cell.replace(hashlib.sha256(b"X = 1\nY = 'a'\n").hexdigest(), "0" * 64)
    with pytest.raises(AssertionError):
        mf.unpack_v66ag(bad)


def test_adduct_deltas_follow_the_table_convention():
    # the table's own '[M-H2O+H]+' is proton - water with its rounded constants
    assert round(mf.PROTON - mf.WATER, 6) == -17.003289
    assert mf.NEW_ADDUCTS == {"[M-2H2O+H]+": -35.013854, "[M-H2O-H]-": -19.017841}
    # exact (IUPAC monoisotopic) values agree to within the table's 1e-6 rounding
    h, o, e = 1.00782503207, 15.99491461956, 0.00054857990946
    proton, water = h - e, 2 * h + o
    assert abs(mf.NEW_ADDUCTS["[M-2H2O+H]+"] - (proton - 2 * water)) < 2e-6
    assert abs(mf.NEW_ADDUCTS["[M-H2O-H]-"] - (-proton - water)) < 2e-6


@pytest.fixture(scope="module")
def swap_nb():
    if not (FORK.is_file() and SANPIER.is_file()):
        pytest.skip("fork / sanpier notebook not cached")
    return mf.swap_notebook()


def _dec(cell: dict) -> str:
    s = mf._src(cell)
    return mf.unpack_v66ag(s) if mf.is_v66ag(s) else s


def _changed(a: dict, b: dict) -> list[int]:
    """Indices in b whose (source, id) is not in a."""
    have = {(mf._src(c), c.get("id")) for c in a["cells"]}
    return [i for i, c in enumerate(b["cells"]) if (mf._src(c), c.get("id")) not in have]


def _diff(a: str, b: str) -> list[str]:
    return [ln for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


@need
def test_fix1_only_cell16_one_line(swap_nb):
    out = mf.fix1_sign(swap_nb)
    assert _changed(swap_nb, out) == [16] and len(out["cells"]) == len(swap_nb["cells"])
    d = _diff(_dec(swap_nb["cells"][16]), _dec(out["cells"][16]))
    assert d == ["-    TIMSTOF_SCALE = 1.0 - (-1.5) * 1e-6", "+" + mf.SIGN_NEW.rstrip("\n")]
    with pytest.raises(AssertionError):            # the anchor is gone: applying twice fails
        mf.fix1_sign(out)


@need
def test_fix2_only_extlib_table(swap_nb):
    out = mf.fix2_adducts(swap_nb)
    assert _changed(swap_nb, out) == [17]
    d = _diff(_dec(swap_nb["cells"][17]), _dec(out["cells"][17]))
    assert len(d) == 2 and all(x.startswith("+      '[M-") for x in d)
    assert "'[M-2H2O+H]+': -35.013854," in d[0] and "'[M-H2O-H]-': -19.017841," in d[1]
    with pytest.raises(AssertionError):
        mf.fix2_adducts(out)


@need
def test_fix4_inserts_before_uniq_and_drops_its_conditional_write(swap_nb):
    out = mf.fix4_pre_uniq(swap_nb)
    assert len(out["cells"]) == len(swap_nb["cells"]) + 1
    assert out["cells"][21]["id"] == mf.PREUNIQ_CELL_ID
    assert _changed(swap_nb, out) == [21, 22]
    d = _diff(_dec(swap_nb["cells"][21]), _dec(out["cells"][22]))
    assert d == ["-" + mf.UNIQ_WRITE_OLD.rstrip("\n"), "+" + mf.UNIQ_WRITE_NEW.rstrip("\n")]
    assert "def uniq_run(" in _dec(out["cells"][22])
    readers = [i for i, c in enumerate(out["cells"]) if "submission_pre_uniq.csv" in _dec(c)]
    assert readers[0] == 21 and all(i > 21 for i in readers[1:])
    with pytest.raises(AssertionError):
        mf.fix4_pre_uniq(out)


@need
def test_fix3_goes_after_swap_before_proof(swap_nb):
    out = mf.fix3_dedup(swap_nb)
    ids = [c.get("id") for c in out["cells"]]
    i = ids.index(mf.DEDUP_CELL_ID)
    assert ids[i - 1] == "c2-swap" and mf.PROOF_NEEDLE in mf._src(out["cells"][i + 1]) and i + 2 == len(ids)
    assert _changed(swap_nb, out) == [i]


@need
def test_arms_and_toggles(swap_nb):
    full = mf.apply_fixes(swap_nb, (1, 2, 3, 4))
    assert _changed(swap_nb, full) == [16, 17, 21, 22, 41]
    assert _changed(swap_nb, mf.apply_fixes(swap_nb, (1,))) == [16]
    assert _changed(swap_nb, mf.apply_fixes(swap_nb, (2, 3))) == [17, 40]
    assert mf.ARMS["fix"]["fixes"] == (1, 2, 3, 4) and mf.ARMS["fix1"]["fixes"] == (1,)
    for a in mf.ARMS.values():
        assert a["title"].lower().replace(" ", "-") == a["slug"]
    # nothing else changed: the cells outside the patched ones are the swap notebook's, in order
    rest = [c for i, c in enumerate(full["cells"]) if i not in (21, 41)]
    same = [i for i, (a, b) in enumerate(zip(swap_nb["cells"], rest)) if mf._src(a) != mf._src(b)]
    assert same == [16, 17, 21]
    for t in (mf.SIGN_NEW, mf.ADDUCT_NEW, mf.DEDUP_CELL, mf.PREUNIQ_CELL, mf.UNIQ_WRITE_NEW):
        assert "\u2014" not in t


# --- inserted cells on a fake working dir ---------------------------------------------------------------------

def _dedup_ns() -> dict:
    g = {"__name__": "w10_test"}
    exec(compile(mf.DEDUP_CELL, "w10_dedup", "exec"), g)   # noqa: S102 - our own cell
    return g


def _write(p: Path, rows: dict) -> None:
    pd.DataFrame({"molecule_id": list(rows), "smiles": list(rows.values())}).to_csv(p, index=False)


def test_dedup_cell_removes_metric_key_duplicates_and_backfills(tmp_path):
    sub = {
        "m1": "Oc1ccccn1;CCO;O=c1cccc[nH]1;CCN",                      # 2-hydroxypyridine / 2-pyridone: one key
        "m2": "C[C@H](N)C(=O)O;CCC;C[C@@H](N)C(=O)O",                # stereo pair: one key
        "m3": "CCCC;CCCCC",                                          # no duplicate: byte-identical
        "m4": "CCO",                                                 # filler
        "m5": "CCOC;CCOC;not_a_smiles;not_a_smiles",                 # exact string duplicates (parsable and not)
    }
    _write(tmp_path / "submission.csv", sub)
    _write(tmp_path / "submission_pre_overlay.csv", {"m1": "CCO;O=c1cccc[nH]1;c1ccccc1;CCCl", "m2": "CCC;CCBr",
                                                     "m3": "C", "m4": "C", "m5": "bad;CCOCC"})
    a = _dedup_ns()["_w10_dedup"](work=str(tmp_path), nb_t0=None)
    out = dict(pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False).values)
    assert out["m1"] == "Oc1ccccn1;CCO;CCN;c1ccccc1"          # rank 3 dropped, refilled from the snapshot tail
    assert out["m2"] == "C[C@H](N)C(=O)O;CCC;CCBr"
    assert out["m3"] == sub["m3"] and out["m4"] == sub["m4"]
    assert out["m5"] == "CCOC;not_a_smiles;CCOCC"            # unparsable backfill skipped: left one short
    assert a["status"] == "applied" and a["changed"] == 3 and a["dup_slots"] == 4 and a["filled"] == 3
    assert a["left_short"] == 1
    assert (tmp_path / "submission_pre_w10dedup.csv").read_text() == pd.DataFrame(
        {"molecule_id": list(sub), "smiles": list(sub.values())}).to_csv(index=False)
    assert json.loads((tmp_path / "w10_dedup_audit.json").read_text())["changed"] == 3


def test_dedup_cell_leaves_clean_file_untouched_and_honours_guard(tmp_path):
    _write(tmp_path / "submission.csv", {"m1": "CCO;CCN", "m2": "C"})
    before = (tmp_path / "submission.csv").read_bytes()
    ns = _dedup_ns()
    a = ns["_w10_dedup"](work=str(tmp_path))
    assert a["changed"] == 0 and (tmp_path / "submission.csv").read_bytes() == before
    assert not (tmp_path / "submission_pre_w10dedup.csv").exists()
    _write(tmp_path / "submission.csv", {"m1": "CCO;OCC"})
    import time
    a = ns["_w10_dedup"](work=str(tmp_path), nb_t0=time.time() - 8.95 * 3600)
    assert a["status"].startswith("skipped") and "OCC" in (tmp_path / "submission.csv").read_text()


def test_pre_uniq_cell_copies_unconditionally(tmp_path):
    _write(tmp_path / "submission.csv", {"m1": "CCO;CCN"})
    g = {"ROOT": tmp_path, "IS_RERUN": False}
    exec(compile(mf.PREUNIQ_CELL, "w10_pre_uniq", "exec"), g)   # noqa: S102 - our own cell
    assert (tmp_path / "submission_pre_uniq.csv").read_bytes() == (tmp_path / "submission.csv").read_bytes()


@pytest.mark.data
def test_verify_sign_on_train():
    r = mf.verify_sign()
    np_, e180 = r["enveda-np-examples"], r["enveda-180"]
    assert np_["dual"] == 98 and np_["shipped"]["outside_pct"] == 32.7 and np_["fixed"]["outside_pct"] == 4.1
    assert e180["shipped"]["outside_pct"] > 40 and e180["fixed"]["outside_pct"] < 1
    assert np_["fixed"]["median_signed_ppm"] > np_["shipped"]["median_signed_ppm"]


@need
def test_hypothesis_toggles_5_6_off_in_arms(swap_nb):
    assert all(5 not in a["fixes"] and 6 not in a["fixes"] for a in mf.ARMS.values())
    out = mf.fix5_vt_window(swap_nb)
    assert _changed(swap_nb, out) == [33]
    d = _diff(_dec(swap_nb["cells"][33]), _dec(out["cells"][33]))
    assert len(d) == 2 and d[1].startswith("+VT_CFG = {'ERR_LO': -2.3, 'ERR_HI': 5.3, 'BUDGET_S': 6000, ")
    assert d[0][1:] == d[1][1:].replace("'ERR_LO': -2.3, 'ERR_HI': 5.3, ", "")
    out = mf.fix6_mass_free(swap_nb)
    assert _changed(swap_nb, out) == [1]
    assert _diff(_dec(swap_nb["cells"][1]), _dec(out["cells"][1]))[1].startswith(
        "+MASS_CENTER, MASS_FREE, MASS_FULL, MASS_W = -1.5, 4.0, 8.0, 0.15")
    both = mf.apply_fixes(swap_nb, (1, 2, 3, 4, 5, 6))
    assert _changed(swap_nb, both) == [1, 16, 17, 21, 22, 34, 41]
