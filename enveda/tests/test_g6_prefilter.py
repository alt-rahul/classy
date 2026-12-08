"""G6 step 0 (G3 item B): the prefilter classifier and the kernel driver's hygiene (scripts/g6_prefilter.py)."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import g6_prefilter as g  # noqa: E402


def test_pass1_status():
    assert g.pass1_status({"n_truth_rows": 0}) == "not_in_tier"
    assert g.pass1_status({"n_truth_rows": math.nan}) == "not_run" and g.pass1_status({}) == "not_run"
    assert g.pass1_status({"n_truth_rows": 2, "truth_in_pool": True, "n5000_in": True, "n5000_rank": 1}) == "pool_structure"
    assert g.pass1_status({"n_truth_rows": 1, "n5000_in": False}) == "lost_at_prefilter"
    assert g.pass1_status({"n_truth_rows": 1, "n5000_in": True, "n5000_rank": None}) == "lost_after_prefilter"
    assert g.pass1_status({"n_truth_rows": 1, "n5000_in": True, "n5000_rank": math.nan}) == "lost_after_prefilter"
    assert g.pass1_status({"n_truth_rows": 1, "n5000_in": True, "n5000_rank": 5}) == "pc_top5"
    assert g.pass1_status({"n_truth_rows": 1, "n5000_in": True, "n5000_rank": 6.0}) == "pc_6_25"


def test_bucket():
    assert [g.bucket(x) for x in (1, 2, 3, 4, 5, 6, 10, 11, 25)] == ["1", "2", "3", "4-5", "4-5", "6-10", "6-10",
                                                                      "11-25", "11-25"]
    assert g.bucket(None) == "none" and g.bucket(math.nan) == "none"


def test_driver_is_clean_and_src0():
    for text in (g.RDKIT_CELL, g.DRIVER, g.cell_settings({"G6P_MIDS": ["m_0"]})):
        compile(text, "cell", "exec")
        g.lint(text)
    assert "PC_N1" not in g.DRIVER and "'n5000': int(G6P_N1)" in g.DRIVER
    assert g.DEFAULTS["G6P_N1"] == 5000 and g.DEFAULTS["G6P_UNION"] == 200 and g.DEFAULTS["G6P_LAM"] == 0.15
    assert all(not s["slug"].startswith("casmi") for s in g.SHARDS.values())
