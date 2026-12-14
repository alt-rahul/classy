"""H3 GM arms (scripts/make_gm.py): GL-ft drop-in + MASS-TOP8 without KEEP1 on F2, NOSWAP, REF and REF-NOSWAP."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_gm as mg  # noqa: E402


def _have_inputs():
    return all((mg.PARENT_DIR / f"{slug}.ipynb").is_file() or (d / f"{slug}.ipynb").is_file()
               for slug, d, _ in mg.INPUTS.values())


pytestmark = pytest.mark.skipif(not _have_inputs(), reason="input notebooks not available")


def _ids(nb):
    return [c.get("id") for c in nb["cells"]]


@pytest.mark.parametrize("arm", list(mg.ARMS))
def test_gm_structure(arm):
    import make_src0 as m0
    nb = mg.build(arm)
    rep = mg.diff_report(arm, nb)
    assert rep["tail"] == ["c2-swap", "w10-dedup", "h3-mass-top8", "7b19f7a0"]
    assert rep["fast_tail"] == ["55ad3d85", "w19-glft-check", "w19-fast-gate"]
    assert rep["bytes"] < mg.SOURCE_LIMIT - mg.MARGIN
    assert not m0.scan(nb)["uses"]
    ids = _ids(nb)
    assert ids.index("w1-glft") + 1 == ids.index("035e4aed") == ids.index("w1-glft-audit") - 1
    assert not {"h1-keep1", "h1-keep1-check"} & set(ids), "no KEEP1"
    assert ("nlc-rerank" in ids) == (arm in ("gm-f2", "gm-noswap"))
    swap = "".join(nb["cells"][ids.index("c2-swap")]["source"])
    assert ("if False and __name__ != 'c2_test':" in swap) == (arm in ("gm-noswap", "gm-ref-noswap"))


def test_gm_f2_is_twin_plus_mt8():
    nb = mg.build("gm-f2")
    nb["cells"] = [c for c in nb["cells"] if c.get("id") != "h3-mass-top8"]
    nb["metadata"].pop("h3_gm")
    assert json.dumps(nb, sort_keys=True) == json.dumps(mg.inp("twin"), sort_keys=True)


@pytest.mark.parametrize("arm", list(mg.ARMS))
def test_gm_tamper_fails(arm):
    nb = mg.build(arm)
    for mutate in (
        lambda n: n["cells"].insert(_ids(n).index("w10-dedup"), n["cells"].pop(_ids(n).index("h3-mass-top8"))),
        lambda n: n["cells"][_ids(n).index("w1-glft")].update(
            source="".join(n["cells"][_ids(n).index("w1-glft")]["source"]).replace("GLFT_ON = True",
                                                                                  "GLFT_ON = False")),
        lambda n: n["cells"][_ids(n).index("c2-swap")].update(
            source="".join(n["cells"][_ids(n).index("c2-swap")]["source"]) + "\n# x\n"),
        lambda n: n["metadata"].update(extra=1),
    ):
        bad = copy.deepcopy(nb)
        mutate(bad)
        with pytest.raises(AssertionError):
            mg.diff_report(arm, bad)


def test_dist_equals_builder():
    for arm in mg.ARMS:
        p = mg.path_of(arm)
        if p.is_file():
            a, b = json.loads(p.read_text()), mg.build(arm)
            a["metadata"]["h3_gm"].pop("git")
            b["metadata"]["h3_gm"].pop("git")
            assert a == b
