"""G11 no-swap twin of final 2 (scripts/make_noswap.py): the only difference from final 2
(casmi26-0527-swap-fix-nlc-src0 v1) is the swap cell's run guard, and nothing else reads what the swap cell makes.

Synthetic tests use a toy swap cell; the real notebook is built and checked when final 2's notebook is cached
(dist/kaggle/fast/). Nothing third-party runs: the swap cell's text is ours (council branch C2 port) and only its
definitions execute (no NB_T0, so the parent's run fails at once on the missing global)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as mf  # noqa: E402
import make_noswap as ns  # noqa: E402
import make_src0 as m0  # noqa: E402

need_parent = pytest.mark.skipif(not ns.PARENT_NB.is_file(), reason="final 2 notebook not cached (dist/kaggle/fast)")

TOY = ("C2_ARM = 'a'\nimport json as _c2j\n\n\ndef _c2_run(g=None):\n    raise RuntimeError('ran')\n\n\n"
       "if __name__ != 'c2_test':\n    _c2_run()\n")


def test_switch_is_one_line_and_inert():
    new = ns.switch_text(TOY)
    assert m0._code_lines_changed(TOY, new) == ["-" + ns.SWITCH_OLD.rstrip("\n"), "+" + ns.SWITCH_NEW.rstrip("\n")]
    ns._guard_is_off(new)
    with pytest.raises(AssertionError):
        ns._guard_is_off(TOY)                                  # the parent's guard can be true
    g = {"__name__": "__main__"}
    exec(compile(new, "toy", "exec"), g)                       # defines, never runs
    assert callable(g["_c2_run"])
    with pytest.raises(RuntimeError):
        exec(compile(TOY, "toy", "exec"), {"__name__": "__main__"})
    for bad in (TOY.replace(ns.SWITCH_OLD, ""), TOY + ns.SWITCH_OLD + "    pass\n"):
        with pytest.raises(AssertionError):
            ns.switch_text(bad)
    for ch in ("\u2014", "src_mask", "pc_src"):
        assert ch not in ns.SWITCH_NEW


def test_guard_rejects_top_level_calls():
    with pytest.raises(AssertionError):
        ns._guard_is_off("print('x')\nif False and __name__ != 'c2_test':\n    pass\n")


@need_parent
def test_parent_is_final2_as_pushed():
    p = ns.parent()
    assert ns.code_sha(p) == ns.PARENT_CODE_SHA
    assert p["metadata"]["w19_fast"]["slug"] == "casmi26-0527-swap-fix-nlc-src0"
    assert ns.SLUG == "casmi26-0527-fix-nlc-noswap-src0" and ns.CONFIG == "fix_1234_nlc_noswap_src0"


@need_parent
def test_only_difference_from_final2_is_the_swap_switch():
    p = ns.parent()
    nb = ns.build(p)
    rep = ns.diff_report(nb, p)
    assert rep["changed_cells"] == [mf.SWAP_ID] and len(rep["changed_lines"]) == 2
    assert rep["cells"] == len(p["cells"]) == 45
    # every other cell byte-identical, the swap cell identical but for the guard line
    same = [(c, q) for c, q in zip(nb["cells"], p["cells"]) if c.get("id") != mf.SWAP_ID]
    assert all(c == q for c, q in same)
    sw = [c for c in nb["cells"] if c.get("id") == mf.SWAP_ID][0]
    swp = [c for c in p["cells"] if c.get("id") == mf.SWAP_ID][0]
    assert mf._src(sw).replace(ns.SWITCH_NEW, ns.SWITCH_OLD) == mf._src(swp)
    # tampering: another cell, the swap cell elsewhere, the cell order, or the metadata fails the report
    for mutate in ("other", "swap", "order", "meta"):
        bad = json.loads(json.dumps(nb))
        if mutate == "other":
            k = [c.get("id") for c in bad["cells"]].index(mf.DEDUP_ID)
            bad["cells"][k]["source"] = mf._src(bad["cells"][k]).replace("W10_DEDUP_ON = True", "W10_DEDUP_ON = False")
        elif mutate == "swap":
            k = [c.get("id") for c in bad["cells"]].index(mf.SWAP_ID)
            bad["cells"][k]["source"] = mf._src(bad["cells"][k]).replace("C2_CAP = {'a': 15", "C2_CAP = {'a': 25")
        elif mutate == "order":
            bad["cells"][-1], bad["cells"][-2] = bad["cells"][-2], bad["cells"][-1]
        else:
            bad["metadata"]["kaggle"] = {}
        with pytest.raises(AssertionError):
            ns.diff_report(bad, p)


@need_parent
def test_dist_notebook_equals_builder_when_written():
    path = ns.OUT_DIR / f"{ns.SLUG}.ipynb"
    if not path.is_file():
        pytest.skip("no-swap notebook not written")
    nb = json.loads(path.read_text())
    built = ns.build()
    assert [(c.get("id"), mf._src(c), c["cell_type"]) for c in nb["cells"]] == \
           [(c.get("id"), mf._src(c), c["cell_type"]) for c in built["cells"]]
    ns.diff_report(nb)


@need_parent
def test_nlc_does_not_depend_on_the_swap():
    nb = ns.build()
    rep = ns.nlc_independence(nb)
    assert rep["name_hits"] == 0 and rep["file_hits"] == 0 and rep["swap_names"] > 20
    ids = [c.get("id") for c in nb["cells"]]
    assert ids[ids.index(mf.NLC_ID):] == [mf.NLC_ID, mf.SWAP_ID, mf.DEDUP_ID, ns.PROOF_ID]
    # the detector catches a later reader of a swap name or a swap file
    for cid, text in ((mf.DEDUP_ID, "\nprint(C2_ARM)\n"), (ns.PROOF_ID, "\nopen('/kaggle/working/c2a_real_audit.json')\n"),
                      (mf.NLC_ID, "\n_x = globals().get('_c2_run')\n")):
        bad = json.loads(json.dumps(nb))
        k = ids.index(cid)
        bad["cells"][k]["source"] = mf._src(bad["cells"][k]) + text
        with pytest.raises(AssertionError):
            ns.nlc_independence(bad)


@need_parent
def test_src0_check_and_same_fast_path(tmp_path):
    p = ns.parent()
    nb = ns.build(p)
    path = tmp_path / f"{ns.SLUG}.ipynb"
    path.write_text(json.dumps(nb))
    assert m0.main(["check", str(path)]) == 0
    assert not m0.scan(nb)["uses"]
    assert mf.fast_prefix(nb) == mf.fast_prefix(p) and len(mf.fast_prefix(nb)) == 10
    assert mf.commit_mode_reads(nb) == mf.commit_mode_reads(p)


@need_parent
def test_real_swap_cell_only_defines():
    nb, p = ns.build(), ns.parent()
    new = mf._src([c for c in nb["cells"] if c.get("id") == mf.SWAP_ID][0])
    old = mf._src([c for c in p["cells"] if c.get("id") == mf.SWAP_ID][0])
    for rerun in (True, False):
        assert ns.run_swap_cell(new, rerun) == {"raised": None, "printed": "", "defined_run": True}
    r = ns.run_swap_cell(old, rerun=False)          # the parent's cell runs the swap (fails here on the missing NB_T0)
    assert (r["raised"] or "").startswith("KeyError")
    r = ns.run_swap_cell(old, rerun=True)           # in a rerun it prints the error and keeps the file
    assert r["raised"] is None and "unexpected error" in r["printed"]
