"""W2 arm builder (scripts/make_hjrrf.py): the dreams-glft arm (pre-registered primary 4) structure and its offline
smoke (every scorer stubbed; nothing third-party runs)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


@pytest.mark.skipif(not (ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb").is_file(), reason="fork notebook not cached")
def test_dreams_glft_arm_structure_and_smoke(tmp_path, monkeypatch):
    import make_hjrrf as mh
    monkeypatch.setattr(mh, "OUT_DIR", tmp_path / "out")        # build fresh, never read a stale notebook
    nb = mh.build("dreams-glft")
    m = nb["metadata"]["hjrrf"]
    ids = [c.get("id") for c in nb["cells"]]
    assert ids[m["glft_cell_index"]] == mh.GLFT_CELL_ID and ids[m["cell_index"]] == mh.CELL_ID
    assert m["glft_cell_index"] + 1 == m["cell_index"] and ids[m["cell_index"] - 2] == mh.ms.SWAP_CELL_ID
    assert m["kernels"] == mh.HJ_KERNELS[:2] + mh.GLFT_KERNELS
    s = m["settings"]
    assert s["HJ_MODE"] == "mlock" and s["HJ_W"] == {"dreams": 0.5, "glft": 0.5} and s["HJ_K"] == 10.0
    src = "".join(nb["cells"][m["cell_index"]]["source"])
    assert "HJ_MLOCK_Q = 0.5" in src and "('glft', ('gf0', 'gf1'))" in src
    assert "ext_scorers={'glft': globals().get('_w1_glft_score')}" in src
    gl = "".join(nb["cells"][m["glft_cell_index"]]["source"])
    for fn, sha in mh.GLFT_CKPTS.values():
        assert fn in gl and sha in gl
    # the CLI weight / lock overrides leave the fixed arm alone
    before = dict(mh.ARMS["dreams-glft"]["cfg"])
    monkeypatch.setattr(mh, "write", lambda arm: None)
    for arm in mh.ARMS.values():
        monkeypatch.setitem(arm, "cfg", dict(arm["cfg"]))
    mh.main(["notebook", "--arm", "hjrrf", "--w-dreams", "0.25", "--w-fwd", "0", "--mlock-q", "0.75"])
    assert mh.ARMS["dreams-glft"]["cfg"] == before and mh.ARMS["hjrrf"]["cfg"]["HJ_W"] == {"dreams": 0.25}
    rep = mh.smoke("dreams-glft", tmp_path / "smoke")
    assert rep["rerun"]["status"] == "applied" and rep["glft_error"]["equals_dreams_only"]
    assert rep["no_export"].startswith("kept") and rep["session_guard"].startswith("kept")
    assert rep["dreams_error"].startswith("kept") and rep["commit_glft_error"] == "raised, file kept"


@pytest.mark.skipif(not (ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb").is_file(), reason="fork notebook not cached")
@pytest.mark.parametrize("arm", ["swapb-dreams", "swapb-fix-dreams", "swapb-fix-dreams-glft"])
def test_swapb_stack_arms_order_and_smoke(tmp_path, monkeypatch, arm):
    """12-09 stack arms: the swap-b base (+ W10's fix bundle), our cell after the swap cell (after W10's dedup cell
    when fixed), the proof cell last; the DreaMS cell is the one of casmi26-0527-swap-dreams (W 0.5, mlock q 0.5)."""
    import make_hjrrf as mh
    monkeypatch.setattr(mh, "OUT_DIR", tmp_path / "out")
    a = mh.ARMS[arm]
    nb = mh.build(arm)
    m = nb["metadata"]["hjrrf"]
    ids = [c.get("id") for c in nb["cells"]]
    fixed = a["base"] == "swap-b-fix"
    tail = ["c2-swap"] + (["w10-dedup"] if fixed else []) + ([mh.GLFT_CELL_ID] if a.get("glft") else []) + [mh.CELL_ID]
    assert ids[-len(tail) - 1:-1] == tail and ids.index(mh.CELL_ID) == m["cell_index"] == len(ids) - 2
    assert "000-v66ag-proof.json" in "".join(nb["cells"][-1]["source"])
    assert m["after_cell"] == ("w10-dedup" if fixed else "c2-swap")
    src = "".join(nb["cells"][m["cell_index"]]["source"])
    assert "HJ_MLOCK_Q = 0.5" in src and "HJ_MODE = 'mlock'" in src
    if a.get("glft"):
        assert m["kernels"] == mh.HJ_KERNELS[:2] + mh.GLFT_KERNELS and m["settings"]["HJ_W"] == {"dreams": 0.5, "glft": 0.5}
    else:
        assert m["kernels"] == mh.HJ_KERNELS and m["settings"]["HJ_W"] == {"dreams": 0.5}
        assert "HJ_FAMILIES = (('dreams', ('dg0', 'dg1')),)\n" in src
    swap = "".join(next(c for c in nb["cells"] if c.get("id") == "c2-swap")["source"])
    assert "C2_CAPS = {'a': 15, 'b': 10, 'c': 25}" in swap and "C2_B_AGREE = 6" in swap and "C2_ARM = 'ab'" in swap
    rep = mh.smoke(arm, tmp_path / "smoke")
    assert rep["rerun"]["status"] == "applied" and rep["rerun"]["mlock"]["q"] == 0.5
    assert rep["no_export"].startswith("kept") and rep["dreams_error"].startswith("kept")


@pytest.mark.skipif(not (ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb").is_file(), reason="fork notebook not cached")
@pytest.mark.parametrize("arm", ["dreams-swapb-last", "fix-dreams-swapb-last", "dreams-swapb-last-lo",
                                 "fix-dreams-glft-swapb-last-lo"])
def test_swap_last_arms_order_settings_and_smoke(tmp_path, monkeypatch, arm):
    """SWAP-LAST (docs/FABLE_NEXT_1207.md): swap arm a (+ W10's dedup), our cell with LIB-TAIL (+ the union lock and
    W 0.25 for '-lo'), then the swap-b cell byte-identical to casmi26-0527-swap-b's, the proof cell last."""
    import make_hjrrf as mh
    monkeypatch.setattr(mh, "OUT_DIR", tmp_path / "out")
    a = mh.ARMS[arm]
    nb = mh.build(arm)
    m = nb["metadata"]["hjrrf"]
    ids = [c.get("id") for c in nb["cells"]]
    fixed = a["base"] == "swap-fix"
    tail = (["c2-swap"] + (["w10-dedup"] if fixed else []) + ([mh.GLFT_CELL_ID] if a.get("glft") else [])
            + [mh.CELL_ID, mh.POST_SWAP_CELL_ID])
    assert ids[-len(tail) - 1:-1] == tail and ids.count("c2-swap") == 1
    assert m["post_swap_cell_index"] == m["cell_index"] + 1 == len(ids) - 2
    assert "".join(nb["cells"][-2]["source"]) == mh.ms.swap_cell_source("b6")
    assert "000-v66ag-proof.json" in "".join(nb["cells"][-1]["source"])
    first = "".join(nb["cells"][ids.index("c2-swap")]["source"])
    assert "C2_ARM = 'a'\n" in first and "C2_B_AGREE" not in first                   # pass 1: arm a only
    s = m["settings"]
    lo = arm.endswith("-lo")
    assert s["HJ_LIB_TAIL"] is True and s["HJ_MLOCK_V109"] is lo and s["HJ_MLOCK_Q"] == 0.5
    w = 0.25 if lo else 0.5
    assert s["HJ_W"] == ({"dreams": w, "glft": w} if a.get("glft") else {"dreams": w})
    rep = mh.smoke(arm, tmp_path / "smoke")
    assert rep["rerun"]["status"] == "applied" and rep["rerun"]["lib_tail"]["lists"] == 5
    assert ("v109_only" in rep["rerun"]["mlock"]) is lo
