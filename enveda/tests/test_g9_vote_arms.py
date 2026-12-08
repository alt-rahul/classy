"""G9's two fast-commit arms with the stock GLACIER + ICEBERG open vote (scripts/make_g9_vote.py, the cell driver
scripts/g9_vote_cell.py).

Synthetic tests execute the exact cell text with stubbed fork globals; the structural tests build both notebooks
when final 2's parents are cached; the parity test runs the cell on the bank-np dump when it is present."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as f  # noqa: E402
import make_g9_vote as g  # noqa: E402
import make_noswap as mns  # noqa: E402
import make_src0 as m0  # noqa: E402

_HAVE = all(p.is_file() for p in (f.FIX_V1, f.SWAPB_V1, f.NLCSWAP_V1, f.SRC0_REF, m0.HJ_PARENT,
                                  ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb",
                                  ROOT / "dist" / "kaggle" / "nlc" / "casmi26-0527-nlc.ipynb"))
need_dist = pytest.mark.skipif(not _HAVE, reason="parent notebooks / fork notebook not cached")
NP_DIR = g.FETCH_DIR / "casmi26-0527-bank-np_v1"
need_bank = pytest.mark.skipif(not (NP_DIR / "bank_e160_state.json").is_file(), reason="bank-np dump not fetched")
SCORERS = ("v10", "v9", "cp", "v11", "ice", "gl")
KEYS = {"v10": "_v10_out", "v9": "_v9_out", "cp": "_cp_out", "v11": "_v11_out", "ice": "_ice_out", "gl": "_gl_out"}


# --- the cell text ---------------------------------------------------------------------------------------------------

def test_cell_text_lints_and_holds_hj_helpers_verbatim():
    src = g.cell_source()
    compile(src, g.VOTE_ID, "exec")
    hj = g.HJ_CELL.read_text(encoding="utf-8")
    body = g.hj_helpers()
    imports, defs = body.split("\n\n", 1)
    assert imports.splitlines() == list(g.HJ_IMPORTS) and all(ln in hj.splitlines() for ln in g.HJ_IMPORTS)
    segs = defs.split("\n\n\n")
    assert len(segs) == len(g.HJ_NAMES)
    for seg in segs:
        assert seg.strip() in hj, seg[:80]
    assert body in src and g.DRIVER.read_text(encoding="utf-8").rstrip("\n") in src
    for bad in ("—", "/home/", "COMMIT_MODE", "src_mask", "subprocess", "requests"):
        assert bad not in src
    # the settings are the frozen spec (docs/G9_GLICE_VOTE.md 3.1)
    d = g.driver_defaults()
    assert d == {"G9V_ON": True, "G9V_SCORERS": ("gl", "ice"), "G9V_LIST_TOP": 25, "G9V_K": 10.0, "G9V_W_BASE": 1.0,
                 "G9V_W": 0.5, "G9V_Q": 0.5, "G9V_LIB_TAU": 0.825, "G9V_START_MAX_H": 8.80}
    import g9_glice_vote as gv
    assert (d["G9V_K"], d["G9V_W"], d["G9V_Q"], d["G9V_LIB_TAU"], d["G9V_LIST_TOP"]) == (
        gv.VOTE["k"], gv.VOTE["w"], gv.VOTE["q"], gv.VOTE["lib_tau"], gv.VOTE["list_top"])
    assert d["G9V_SCORERS"] == gv.VOTE["scorers"]


# --- the cell on synthetic inputs ------------------------------------------------------------------------------------

def _setup(tmp: Path, lists: dict, lib: dict, scores: dict, status: str = "applied") -> dict:
    tmp.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"molecule_id": list(lists), "smiles": [";".join(v) for v in lists.values()]}).to_csv(
        tmp / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": list(lib), "library_max": list(lib.values())}).to_parquet(
        tmp / "frozen_candidate_evidence.parquet", index=False)
    state = {KEYS[k]: v for k, v in scores.items()}
    state["_audit"] = {"status": status}
    return {"lib_extra": {}, "fork_state": state}


def _read(tmp: Path) -> dict:
    d = pd.read_csv(tmp / "submission.csv", dtype=str, keep_default_na=False)
    return {m: s.split(";") for m, s in zip(d.molecule_id, d.smiles)}


def _expected(cands, gl, ice, locked):
    """The frozen spec by hand: z-sum of GL and ICE (population sd), RRF 1/(10 + pos) + 0.5/(10 + r)."""
    tot = [0.0] * len(cands)
    for d in (gl, ice):
        v = [d[c] for c in cands]
        mu = sum(v) / len(v)
        sd = math.sqrt(sum((x - mu) ** 2 for x in v) / len(v))
        tot = [t + (x - mu) / sd for t, x in zip(tot, v)]
    order = sorted(range(len(cands)), key=lambda i: (-tot[i], i))
    r = {i: k + 1 for k, i in enumerate(order)}
    s = [1.0 / (10 + i + 1) + 0.5 / (10 + r[i]) for i in range(len(cands))]
    free = sorted(range(len(cands)), key=lambda i: (-s[i], i))
    out = [cands[i] for i in free]
    return [cands[0]] + [c for c in out if c != cands[0]] if locked else out


def _synthetic(tmp: Path, status: str = "applied"):
    a = ["CCO", "CCN", "CCC", "CCCl"]          # open, low fork margin -> unlocked: GL + ICE lift rank 2 to rank 1
    b = ["CO", "CN", "CS", "CF"]               # open, high fork margin -> locked: rank 1 kept, ranks 2..n by s
    c = ["OCO", "OCN", "OCC"]                  # library list: untouched
    d = ["NCO", "NCN"]                         # ICE-blind: no GL / ICE score -> vote inactive, untouched
    lists = {"m_a": a, "m_b": b, "m_c": c, "m_d": d}
    lib = {"m_a": 0.2, "m_b": 0.3, "m_c": 0.95, "m_d": 0.1}
    gl = {"m_a": {"CCO": 0.1, "CCN": 0.9, "CCC": 0.5, "CCCl": 0.3},
          "m_b": {"CO": 0.1, "CN": 0.5, "CS": 0.3, "CF": 0.9}, "m_c": {"OCO": 0.1, "OCN": 0.9, "OCC": 0.5}}
    ice = {"m_a": {"CCO": 0.0, "CCN": 1.0, "CCC": 0.4, "CCCl": 0.2},
           "m_b": {"CO": 0.0, "CN": 0.6, "CS": 0.2, "CF": 1.0}, "m_c": {"OCO": 0.0, "OCN": 1.0, "OCC": 0.4}}
    v10 = {"m_a": {"CCO": 0.50, "CCN": 0.49, "CCC": 0.1, "CCCl": 0.0},     # tiny rank-1 margin
           "m_b": {"CO": 1.0, "CN": 0.0, "CS": 0.1, "CF": 0.05},           # large rank-1 margin
           "m_d": {"NCO": 1.0, "NCN": 0.0}}
    scores = {"v10": v10, "v9": {}, "cp": {}, "v11": {}, "ice": ice, "gl": gl}
    inp = _setup(tmp, lists, lib, scores, status)
    return lists, gl, ice, inp


def test_cell_applies_the_frozen_spec(tmp_path):
    lists, gl, ice, inp = _synthetic(tmp_path)
    before = (tmp_path / "submission.csv").read_bytes()
    ns = g.run_cell(tmp_path, inp, is_rerun=True, nb_t0=None)
    st = ns["G9V_STATE"]
    out = _read(tmp_path)
    assert st["status"] == "applied" and st["n_eligible"] == 3 and st["n_lib"] == 1
    assert out["m_a"] == _expected(lists["m_a"], gl["m_a"], ice["m_a"], locked=False) == ["CCN", "CCO", "CCC", "CCCl"]
    assert out["m_b"] == _expected(lists["m_b"], gl["m_b"], ice["m_b"], locked=True)
    assert out["m_b"] == ["CO", "CN", "CF", "CS"]
    assert out["m_c"] == lists["m_c"] and out["m_d"] == lists["m_d"]
    assert st["counts"]["r1_changed"] == 1 and st["counts"]["locked"] >= 1
    assert (tmp_path / "submission_pre_g9vote.csv").read_bytes() == before
    audit = json.loads((tmp_path / "g9_vote_audit.json").read_text())
    assert audit["status"] == "applied" and audit["cfg"]["G9V_W"] == 0.5
    # untouched rows keep their text byte for byte
    after = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    pre = pd.read_csv(tmp_path / "submission_pre_g9vote.csv", dtype=str, keep_default_na=False)
    assert after.smiles.tolist()[2:] == pre.smiles.tolist()[2:]


@pytest.mark.parametrize("case", ["no_state", "e160_failed", "no_evidence", "session", "bad_columns"])
def test_cell_fails_closed(tmp_path, case):
    lists, gl, ice, inp = _synthetic(tmp_path, status="failed" if case == "e160_failed" else "applied")
    nb_t0 = None
    if case == "no_state":
        inp["fork_state"] = None
    if case == "no_evidence":
        (tmp_path / "frozen_candidate_evidence.parquet").unlink()
    if case == "session":
        import time
        nb_t0 = time.time() - 9.0 * 3600
    if case == "bad_columns":
        (tmp_path / "submission.csv").write_text("id,guess\nm_a,CCO;CCN\n")
    before = (tmp_path / "submission.csv").read_bytes()
    st = g.run_cell(tmp_path, inp, is_rerun=True, nb_t0=nb_t0)["G9V_STATE"]
    assert st["status"].startswith("kept:"), st["status"]
    assert (tmp_path / "submission.csv").read_bytes() == before
    with pytest.raises(RuntimeError):          # a commit run raises on the same failure
        g.run_cell(tmp_path, inp, is_rerun=False, nb_t0=nb_t0)
    assert (tmp_path / "submission.csv").read_bytes() == before


def test_cell_off_and_no_eligible(tmp_path):
    lists, gl, ice, inp = _synthetic(tmp_path / "a")
    before = (tmp_path / "a" / "submission.csv").read_bytes()
    st = g.run_cell(tmp_path / "a", inp, cfg={"G9V_ON": False})["G9V_STATE"]
    assert st["status"] == "off" and (tmp_path / "a" / "submission.csv").read_bytes() == before
    st = g.run_cell(tmp_path / "a", inp, cfg={"G9V_LIB_TAU": 0.0})["G9V_STATE"]
    assert st["status"].startswith("applied: no eligible") and (tmp_path / "a" / "submission.csv").read_bytes() == before


# --- parity with the offline replay -----------------------------------------------------------------------------------

@need_bank
def test_cell_equals_offline_vote_on_bank_np():
    r = g.parity_one("np", NP_DIR)
    assert r["equal"] == r["lists"] == 222 and not r["lm_diff"], r
    assert r["status"] == "applied" and r["r1_changed"] == 15 and r["offline_locked"] == r["counts"]["locked"]
    assert r["thr"] == r["offline_thr"]


# --- the notebooks -----------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built():
    ref = g.final2()
    return ref, {arm: g.build(arm) for arm in g.ARMS}


@need_dist
def test_arms_equal_final2_plus_the_vote_cell(built, tmp_path):
    ref, nbs = built
    for arm, nb in nbs.items():
        rep = g.rerun_report(arm, nb, ref)
        ids = [c.get("id") for c in nb["cells"]]
        swap = g.ARMS[arm]["swap"]
        assert rep["equal_to_final2"] == len(ref["cells"]) - (0 if swap else 1)
        assert ids[ids.index("d4f1820b") + 1:ids.index("d4f1820b") + 6] == [f.NLC_ID, g.VOTE_ID, f.SWAP_ID, f.DEDUP_ID,
                                                                           "7b19f7a0"]
        assert rep["commit_mode_reads"] == 8 and rep["gate_index"] == 9
        swap_src = f._src(nb["cells"][ids.index(f.SWAP_ID)])
        assert ("if False and __name__ != 'c2_test':" in swap_src) == (not swap)
        assert f.fast_prefix(nb) == f.fast_prefix(ref)
        assert nb["metadata"]["w19_fast"]["slug"] == g.ARMS[arm]["slug"] and nb["metadata"]["g9_vote"]["swap"] == swap
        res = m0.scan(nb)
        assert not res["uses"], res["uses"][:2]
        p = tmp_path / f"{arm}.ipynb"
        p.write_text(json.dumps(nb))
        assert m0.main(["check", str(p)]) == 0
        # tampering with another cell, the vote cell, or adding a COMMIT_MODE reader is caught
        for k, extra in ((ids.index(f.DEDUP_ID), "\n# drift\n"), (ids.index(g.VOTE_ID), "\n# drift\n"),
                         (ids.index(f.DEDUP_ID), "\nprint(COMMIT_MODE)\n")):
            bad = json.loads(json.dumps(nb))
            bad["cells"][k]["source"] = f._src(bad["cells"][k]) + extra
            with pytest.raises(AssertionError):
                g.rerun_report(arm, bad, ref)
    # the two arms differ by G11's one swap-cell line only
    a, b = nbs["fix-nlc-vote-swap-src0"], nbs["fix-nlc-vote-noswap-src0"]
    sig = lambda nb: [(c.get("id"), f._src(c)) for c in nb["cells"] if c.get("id") != f.SWAP_ID]  # noqa: E731
    assert sig(a) == sig(b)
    ia = [c.get("id") for c in a["cells"]].index(f.SWAP_ID)
    assert m0._code_lines_changed(f._src(a["cells"][ia]), f._src(b["cells"][ia])) == [
        "-" + mns.SWITCH_OLD.rstrip("\n"), "+" + mns.SWITCH_NEW.rstrip("\n")]
    # a removed swap cell (instead of G11's switch) is refused
    bad = json.loads(json.dumps(b))
    del bad["cells"][ia]
    with pytest.raises(AssertionError):
        g.rerun_report("fix-nlc-vote-noswap-src0", bad, ref)
    for arm, x in g.ARMS.items():
        assert x["title"].lower().replace(" ", "-") == x["slug"] and len(x["slug"]) <= 50
        assert not x["cpu_slug"].startswith("casmi") and x["cpu_title"].lower().replace(" ", "-") == x["cpu_slug"]


@need_dist
def test_builder_matches_dist_when_written(built):
    _, nbs = built
    for arm, nb in nbs.items():
        p = g.path_of(arm)
        if p.is_file():
            sig = lambda n: [(f._src(c), c.get("id"), c["cell_type"]) for c in n["cells"]]  # noqa: E731
            assert sig(json.loads(p.read_text())) == sig(nb), arm
