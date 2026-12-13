"""H3 STACK arms (scripts/make_stack.py): H1's KEEP1 notebooks + W1's GL-ft cells + H3's MASS-TOP8 cell."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_stack as ms  # noqa: E402


def _have_inputs():
    snaps = all((ms.PARENT_DIR / f"{a['parent_slug']}.ipynb").is_file()
                or (ms.H1_DIR / f"{a['parent_slug']}.ipynb").is_file() for a in ms.ARMS.values())
    return snaps and ms.GLFT_TWIN.is_file()


pytestmark = pytest.mark.skipif(not _have_inputs(), reason="H1 notebooks / GL-ft twin not available")


@pytest.mark.parametrize("arm", list(ms.ARMS))
def test_stack_structure(arm):
    import make_src0 as m0
    nb = ms.build(arm)
    rep = ms.diff_report(arm, nb)
    assert rep["tail"] == ["c2-swap", "h1-keep1", "w10-dedup", "h3-mass-top8", "7b19f7a0"]
    assert rep["fast_tail"][-3:] == ["w19-glft-check", "h1-keep1-check", "w19-fast-gate"]
    assert rep["bytes"] < ms.SOURCE_LIMIT - 8192
    assert not m0.scan(nb)["uses"]
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.index("w1-glft") + 1 == ids.index("035e4aed") == ids.index("w1-glft-audit") - 1
    assert ids.index("h1-keep1") < ids.index("h3-mass-top8"), "MT8 runs after KEEP1"


@pytest.mark.parametrize("arm", list(ms.ARMS))
def test_stack_tamper_fails(arm):
    nb = ms.build(arm)
    for mutate in (
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("h1-keep1")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("h1-keep1")]["source"].replace(
                "H1K_ON = True", "H1K_ON = False")),
        lambda n: n["cells"].insert([c.get("id") for c in n["cells"]].index("h1-keep1"),
                                    n["cells"].pop([c.get("id") for c in n["cells"]].index("h3-mass-top8"))),
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("w1-glft")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("w1-glft")]["source"].replace(
                "GLFT_ON = True", "GLFT_ON = False")),
        lambda n: n["metadata"].update(extra=1),
    ):
        bad = copy.deepcopy(nb)
        mutate(bad)
        with pytest.raises(AssertionError):
            ms.diff_report(arm, bad)


def test_dist_equals_builder_and_twins():
    for arm in ms.ARMS:
        p = ms.path_of(arm)
        if p.is_file():
            a, b = json.loads(p.read_text()), ms.build(arm)
            a["metadata"]["h3_stack"].pop("git")
            b["metadata"]["h3_stack"].pop("git")
            assert a == b
    if all(ms.path_of(a).is_file() for a in ms.ARMS):
        assert ms.twin_report()["differ"] == ["c2-swap"]
