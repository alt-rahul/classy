"""G4 (docs/G4_RERUN_COMPUTE.md): the two arm-b cap arms in scripts/make_fast.py and the bank evidence behind them.

Structural: each new arm differs from its final (dist/kaggle/fast) only in the c2-swap cell; on final 1 that cell
differs only in the arm-b cap line, and final 2's arm carries the same swap cell right after NLC. The bank test re-runs
the arm-b dose on bank-np (our static swap reimplementation; no third-party code) and is skipped without the outputs."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as f  # noqa: E402
import make_src0 as m0  # noqa: E402

FAST = ROOT / "dist" / "kaggle" / "fast"
FINALS = {"swap-fix-b15-src0": "swap-fix-b-src0", "swap-fix-nlc-b15-src0": "swap-fix-nlc-src0"}
_HAVE = all(p.is_file() for p in (f.FIX_V1, f.SWAPB_V1, f.NLCSWAP_V1, f.SRC0_REF, m0.HJ_PARENT,
                                  ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb",
                                  ROOT / "dist" / "kaggle" / "nlc" / "casmi26-0527-nlc.ipynb"))
need_dist = pytest.mark.skipif(not _HAVE, reason="parent notebooks / fork notebook not cached")
CAP_LINE = "C2_CAPS = {'a': 15, 'b': 15, 'c': 25}"


def _final(arm: str) -> dict:
    p = FAST / f"{f.ARMS[arm]['slug']}.ipynb"
    return json.loads(p.read_text()) if p.is_file() else f.build(arm)


def _cells(nb: dict) -> list[tuple]:
    return [(c.get("id"), c["cell_type"], f._src(c)) for c in nb["cells"]]


def test_arm_table():
    for new, old in FINALS.items():
        a, b = f.ARMS[new], f.ARMS[old]
        assert a["b_cap"] == 15 and a["base"] in f.SWAPB_BASES and not a.get("glft")
        assert a["slug"].startswith("casmi26-0527-") and a["slug"].endswith("-src0")
        assert not a["cpu_slug"].startswith("casmi") and a["cpu_slug"] != b["cpu_slug"]
        assert (a["base"] in f.NLC_BASES) == (b["base"] in f.NLC_BASES)
    for a in f.ARMS.values():
        for v in (a["slug"], a["title"], a["message"], a["config"]):
            assert chr(0x2014) not in v


def test_b_cap_text_refuses_bad_input():
    src = "x = 1\n" + f.B_CAP_OLD + "y = 2\n"
    out = f.b_cap_text(src, 15)
    assert out.count(CAP_LINE) == 1 and out.startswith("x = 1\n") and out.endswith("y = 2\n")
    assert m0._code_lines_changed(src, out) == ["-" + f.B_CAP_OLD.rstrip("\n"),
                                                "+" + f.B_CAP_NEW.replace("__B__", "15").rstrip("\n")]
    ast.parse(out)
    for cap in (10, 9, 26, 15.0, "15"):
        with pytest.raises(AssertionError):
            f.b_cap_text(src, cap)
    for bad in ("x = 1\n", src + f.B_CAP_OLD, src.replace("'b': 10", "'b': 12"), out):
        with pytest.raises(AssertionError):
            f.b_cap_text(bad, 15)


@need_dist
@pytest.mark.parametrize("arm", sorted(FINALS))
def test_arm_differs_from_its_final_only_in_the_swap_cell(arm):
    new, old = f.build(arm), _final(FINALS[arm])
    a, b = _cells(new), _cells(old)
    assert [x[0] for x in a] == [x[0] for x in b]
    diff = [x[0] for x, y in zip(a, b) if x != y]
    assert diff == [f.SWAP_ID], diff
    s = f._src(new["cells"][[x[0] for x in a].index(f.SWAP_ID)])
    assert s.count(CAP_LINE) == 1 and "'b': 10" not in s
    compile(s, f.SWAP_ID, "exec")
    assert new["metadata"]["w19_fast"]["b_cap"] == 15
    assert new["metadata"]["w19_fast"]["gate_index"] == old["metadata"]["w19_fast"]["gate_index"]
    assert not m0.scan(new)["uses"]
    if arm == "swap-fix-b15-src0":   # final 1 already runs swap-b: one line changes
        swb = f._src(old["cells"][[x[0] for x in b].index(f.SWAP_ID)])
        assert m0._code_lines_changed(swb, s) == ["-" + f.B_CAP_OLD.rstrip("\n"),
                                                  "+" + f.B_CAP_NEW.replace("__B__", "15").rstrip("\n")]
    else:   # final 2: NLC stays right before the swap cell, which is final 1's b15 swap cell
        ids = [x[0] for x in a]
        assert ids.index(f.NLC_ID) + 1 == ids.index(f.SWAP_ID)
        other = f.build("swap-fix-b15-src0")
        assert s == f._src(other["cells"][[c.get("id") for c in other["cells"]].index(f.SWAP_ID)])


@need_dist
def test_dist_b15_notebooks_match_builder():
    for arm in FINALS:
        p = FAST / f"{f.ARMS[arm]['slug']}.ipynb"
        if p.is_file():
            assert _cells(json.loads(p.read_text())) == _cells(f.build(arm)), arm


@pytest.mark.data("dist/kaggle/output/casmi26-0527-bank-np_v1/bank_lists_nlc.csv",
                  "dist/kaggle/output/casmi26-0527-bank-np_v1/bank_lists_final.csv",
                  "data/processed/bank_np/honest95/bank_truth.parquet")
def test_bank_np_arm_b_dose():
    import g4_caps as g
    c = g.caps(n_boot=200, banks=("np",))["np"]
    assert c["arm_b6"]["eligible"] == 9 and c["arm_b6"]["cap_scaled"] == 6 and c["final2_replay_equal"] == 222
    d = {(x["chain"][:7], x["b_cap_per400"], x["split"]): x for x in c["b6_dose"]}
    one, two = d[("final 1", 15, "all")], d[("final 2", 15, "all")]
    assert one["b_cap_scaled"] == 8 and one["b_fired"] == 8 and (one["gained"], one["lost"]) == (2, 0)
    assert one["delta"] > 0 and two["delta"] > d[("final 2", 10, "all")]["delta"] > 0
    assert d[("final 1", 10, "all")]["delta"] == 0.0
    # past 8 fires (scaled cap 11 and up) the 9th fire is a loss
    assert d[("final 1", "none", "all")]["lost"] == 1 and d[("final 1", "none", "all")]["delta"] < one["delta"]
