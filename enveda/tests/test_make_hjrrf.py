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
