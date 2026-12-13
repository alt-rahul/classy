"""H1 arms on the public 0.532 notebook (scripts/make_h532.py): structure, src0, fast gate, neon preflight.

The real notebooks are built when the pulled 0.532 source is cached (data/external/kaggle_notebooks, gitignored);
otherwise those tests skip. Nothing third-party executes: only our gate and preflight cells run, with stubs or a fake
input tree, and the third-party modules the preflight would import are replaced by toy files."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as mfa  # noqa: E402
import make_h532 as h  # noqa: E402
import make_noswap as mn  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

need_src = pytest.mark.skipif(not h.SRC_NB.is_file(), reason="0.532 source notebook not cached")


def _fake_tree(root: Path, mods: dict[str, str]) -> None:
    ds = root / "casmi26-neon-3neural-scorers"
    ds.mkdir(parents=True)
    for n, sz in h.NEON_CKPTS.items():
        with open(ds / n, "wb") as fh:
            fh.truncate(sz)                      # sparse file of the pinned size
    for n, text in mods.items():
        (ds / n).write_text(text)
    (root / "fpnet" / "code" / "casmi").mkdir(parents=True)
    for n in ("fpnet6.py", "chem.py"):
        (root / "fpnet" / "code" / "casmi" / n).write_text("")
    (root / "pool_v2").mkdir()
    (root / "pool_v2" / "fp_bits.npy").write_bytes(b"x")


def test_check_cell_is_inert_and_clean():
    t = h.check_cell_text()
    mfa._gate_is_inert(t.strip("\n") + "\n")
    for bad in ("—", "/home/", "/root/", "src_mask", "pc_src"):
        assert bad not in h.CHECK_CELL
    assert h.run_check_locally(Path("/nonexistent"), rerun=True) == {"ran": False, "mods": None}


def test_check_cell_on_a_fake_tree(tmp_path, monkeypatch):
    toy = {n: f"X_{i} = {i}\n" for i, n in enumerate(h.NEON_MODS)}
    monkeypatch.setattr(h, "NEON_MODS", {n: hashlib.sha256(t.encode()).hexdigest() for n, t in toy.items()})
    _fake_tree(tmp_path / "ok", toy)
    r = h.run_check_locally(tmp_path / "ok")
    assert r["ran"] and r["mods"] == {n: 1 for n in toy}
    _fake_tree(tmp_path / "badsize", toy)                     # one checkpoint of the wrong size
    with open(tmp_path / "badsize" / "casmi26-neon-3neural-scorers" / "fragdiff_v2.pt", "wb") as fh:
        fh.truncate(10)
    with pytest.raises(AssertionError, match="checkpoints"):
        h.run_check_locally(tmp_path / "badsize")
    _fake_tree(tmp_path / "badsha", {**toy, "neon4_isoset_fusion.py": "Y = 2\n"})
    with pytest.raises(AssertionError, match="module sha256"):
        h.run_check_locally(tmp_path / "badsha")


def test_static_neon_modules_match_the_pins():
    d = ROOT / "data" / "external" / "neon_scripts_v11"
    if not d.is_dir():
        pytest.skip("neon modules not cached")
    for n, sha in h.NEON_MODS.items():
        text = (d / n).read_bytes()
        assert hashlib.sha256(text).hexdigest() == sha, n
        low = text.decode().lower()
        for bad in ("src_mask", "pc_src", "subprocess", "urllib", "requests."):
            assert bad not in low, (n, bad)
        assert not re.search(r"\bnist", low), n


@need_src
def test_source_is_sanpier_plus_iter17():
    nb = h.source_notebook()
    ids = [c["id"] for c in nb["cells"]]
    assert ids.index(h.SWAP_ID) + 1 == ids.index(h.NEON_ID) == ids.index(h.PROOF_ID) - 1
    neon = mr._src(nb["cells"][ids.index(h.NEON_ID)])
    assert neon.startswith("# Bridge _C2_E160_STATE -> _E160_JN4_CACHE") and "NEON17_ON = True" in neon
    for bad in ("src_mask", "pc_src"):
        assert bad not in neon


@need_src
@pytest.mark.parametrize("arm", list(h.ARMS))
def test_arm_structure(arm):
    nb = h.build(arm)
    rep = h.diff_report(arm, nb)
    assert rep["kinds"]["src0"] == 3 and rep["kinds"]["W19 gate"] == 1
    assert rep["kinds"]["neon preflight (fast commit only)"] == 1
    assert ("swap switched off (G11 line)" in rep["kinds"]) == (not h.ARMS[arm]["swap"])
    assert ("W10 fix" in rep["kinds"]) == bool(h.ARMS[arm]["fixes"])
    res = m0.scan(nb)
    assert not res["uses"]
    assert m0.static_checks(nb)["uses"] == 0
    assert len(json.dumps(nb).encode()) < h.SOURCE_LIMIT - 8192


@need_src
def test_tampering_fails_the_report():
    nb = h.build("h532")
    ids = [c["id"] for c in nb["cells"]]
    bad = json.loads(json.dumps(nb))
    k = ids.index(h.NEON_ID)
    bad["cells"][k]["source"] = bad["cells"][k]["source"].replace("NEON17_W_LOG = 0.31", "NEON17_W_LOG = 0.5")
    with pytest.raises(AssertionError):
        h.diff_report("h532", bad)
    bad = json.loads(json.dumps(nb))
    k = ids.index(h.SWAP_ID)
    bad["cells"][k]["source"] = mn.switch_text(bad["cells"][k]["source"])
    with pytest.raises(AssertionError):
        h.diff_report("h532", bad)                            # the swap may only be off in the noswap arm
    bad = json.loads(json.dumps(nb))
    bad["cells"].insert(len(bad["cells"]) - 1, mr._code("print(COMMIT_MODE)", "x-extra"))
    with pytest.raises(AssertionError):
        h.diff_report("h532", bad)


@need_src
def test_noswap_differs_from_h532_by_one_line_and_fast_prefix_is_shared():
    a, b, f = h.build("h532"), h.build("h532-noswap"), h.build("h532-fix")
    diff = [(x["id"], m0._code_lines_changed(mr._src(x), mr._src(y))) for x, y in zip(a["cells"], b["cells"])
            if mr._src(x) != mr._src(y)]
    assert diff == [(h.SWAP_ID, ["-" + mn.SWITCH_OLD.rstrip("\n"), "+" + mn.SWITCH_NEW.rstrip("\n")])]
    pre = lambda nb: [(c["id"], mr._src(c)) for c in nb["cells"][:[d["id"] for d in nb["cells"]].index(mfa.GATE_ID) + 1]]  # noqa: E731
    assert pre(a) == pre(b) == pre(f)                         # the cells a fast commit runs


@need_src
def test_dist_notebooks_equal_the_builder():
    for arm, a in h.ARMS.items():
        p = h.OUT_DIR / f"{a['slug']}.ipynb"
        if not p.is_file():
            continue
        got = json.loads(p.read_text())
        want = h.build(arm)
        assert [(c["id"], mr._src(c)) for c in got["cells"]] == [(c["id"], mr._src(c)) for c in want["cells"]]
