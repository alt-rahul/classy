"""G6 coverage map: the funnel categorizer (scripts/g6_coverage.py, docs/G6_COVERAGE.md)."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import g6_coverage as g  # noqa: E402

NAN = math.nan


def row(**kw):
    base = dict(in_db=True, final_rank=NAN, pc_rank=NAN, out_src=None, pre_rank=NAN, eng_rank=NAN, tail_rank=NAN,
                ovf_rank=NAN, vt_rank=NAN)
    base.update(kw)
    return base


def test_category_order():
    assert g.category(row(in_db=False, final_rank=1)) == "A_noDB"
    assert g.category(row(final_rank=3, pc_rank=1)) == "in25"
    assert g.category(row(pc_rank=1)) == "D_pc1-5"
    assert g.category(row(pc_rank=g.PC_SLOTS)) == "D_pc1-5"
    assert g.category(row(pc_rank=g.PC_SLOTS + 1)) == "C_pc6-25"
    assert g.category(row(tail_rank=40)) == "E_cut_late"
    assert g.category(row(out_src="fusion_overflow")) == "E_cut_late"
    assert g.category(row()) == "B_window_only"


def test_category_none_and_strings():
    # parquet round trips give None or float NaN for missing ranks; both mean "absent"
    assert g.category(row(final_rank=None, pc_rank=None)) == "B_window_only"
    assert g.category(row(pc_rank="7")) == "C_pc6-25"
    assert set(g.CATS) == {"A_noDB", "in25", "D_pc1-5", "C_pc6-25", "E_cut_late", "B_window_only"}
