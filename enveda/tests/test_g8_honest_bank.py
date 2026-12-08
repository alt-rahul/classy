"""G8 (docs/G8_HONEST_BANK.md): the honest NP bank.

Structural: the CV substitution of bank-np's decoded e160 source loads only Stage-1 checkpoints (every one pinned), the
rescore kernel stops after step 3 and reads no truth, and the honest bank's replayed lists keep the kernel's list
order. Skipped without the cached bank-np notebook / outputs (dist/ and data/processed/ are not in git)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import g8_honest_bank as g  # noqa: E402

need_nb = pytest.mark.skipif(not g.BANKNP_NB.is_file() or not (g.BANKNP / "bank_e160_state.json").is_file(),
                             reason="bank-np notebook / output not cached")
need_honest = pytest.mark.skipif(not (g.HONEST_DIR / "g8_manifest.json").is_file(), reason="honest bank not assembled")


def test_pins_cover_both_stages():
    cv = {k for k in g.PINS if "best" in k}
    fin = set(g.PINS) - cv
    assert len(cv) == len(fin) == 5
    assert all(len(v) == 64 for v in g.PINS.values())


@need_nb
def test_cv_subst_loads_only_stage1():
    src = g.cv_subst(g.banknp_e160_source(), "cv")
    for old, new in g.CV_SUBST:
        assert old not in src and new in src
    for name in ("final_v10_fwdfrag.pt", "final_v9_fwdfrag.pt", "final_crossphys.pt", "v7_g_xinst_final",
                 "final_v11_isomercross.pt"):
        assert f"glob('/kaggle/input/**/{name}" not in src, name
    assert "_g8_mode = 'cv'" in src and "src_mask" not in src


@need_nb
def test_final_mode_keeps_loads():
    base = g.banknp_e160_source()
    src = g.cv_subst(base, "final")
    assert src.replace(g.pin_block("final"), "") == base


@need_nb
def test_rescore_notebook():
    nb = g.rescore_notebook("cv", 0, 2, 0)
    ids = [c["id"] for c in nb["cells"]]
    assert ids == ["g8-setup", "g8-e160", "g8-dump"]
    setup = nb["cells"][0]["source"]
    assert "bank_truth" not in setup and "metric/" not in setup and "rdkit-2026.3.3" in setup
    run = nb["cells"][1]["source"]
    assert "g8_stopped_after_step3" in run and "G8_TOP25" in run
    assert "metric/rdkit-2026-3-3-wheel" in g.DATASETS


@need_honest
def test_honest_bank_lists():
    man = json.loads((g.HONEST_DIR / "g8_manifest.json").read_text())
    n = man["n_lists"]
    assert all(v == n for v in man["self_check_kernel_dicts"].values())
    import eval_w4_bank as ew
    for f in g.REPLAYED:
        a, b = ew.read_lists(g.HONEST_DIR / f), ew.read_lists(g.BANKNP / f)
        assert set(a) == set(b), f
        assert all(sorted(a[m]) == sorted(b[m]) for m in a), f   # the checkpoints reorder lists, never change them
