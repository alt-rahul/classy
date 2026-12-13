"""H1 KEEP1 arms (scripts/make_h1_keep1.py): the fusion arithmetic against an independent reference, KEEP1, the
library shield, fail-safe behaviour, and the notebook structure on our two src0 bases.

Only our own cell text runs (np4ens is replaced by a stub scorer; nothing third-party executes)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as mfa  # noqa: E402
import make_h1_keep1 as k  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

need_bases = pytest.mark.skipif(not all(b["nb"].is_file() for b in k.BASES.values()), reason="base notebooks not cached")
TEST = ROOT / "data" / "raw" / "test.parquet"
need_test = pytest.mark.skipif(not TEST.is_file(), reason="test.parquet not cached")


# --- an independent reference of the public cell's rule (written from the static reading, docs/H1_532.md 1) ---------

def _z(v, ok):
    v = np.asarray(v, float)
    ok = ok & np.isfinite(v)
    out = np.zeros(len(v))
    if ok.sum() >= 2 and v[ok].std() >= 1e-8:
        out[ok] = (v[ok] - v[ok].mean()) / v[ok].std()
    return out


def _ref_order(top, nps, jn, alpha=0.45, w_log=0.31, ra=0.25, kk=4.0):
    K = len(top)
    raw = np.array([np.nan if x is None or not math.isfinite(x) else x for x in nps], float)
    valid = np.isfinite(raw)
    neural = _z(_z(raw, valid), valid)
    cols, acc, ws = [], np.zeros(K), 0.0
    for name, w in (("v10", 0.48), ("v9", 0.22), ("cp", 0.16), ("v11", 0.14)):
        d = jn.get(name)
        if not d:
            continue
        vals = np.array([d.get(s, np.nan) if d.get(s) is not None else np.nan for s in top], float)
        f = np.isfinite(vals)
        if f.sum() < 2 or vals[f].std() < 1e-9:
            continue
        zc = np.where(f, (vals - vals[f].mean()) / vals[f].std(), 0.0)
        cols.append(zc)
        acc += w * zc
        ws += w
    base_col = _z(raw, valid)
    if ws > 0:
        lin = (1 - alpha) * neural + alpha * _z(acc / ws, valid)
        mat = np.column_stack([base_col] + cols)
    else:
        lin, mat = neural, base_col[:, None]
    rrf = np.zeros(K)
    for j in range(mat.shape[1]):
        rk = np.empty(K)
        rk[np.argsort(-mat[:, j], kind="stable")] = np.arange(K)
        rrf += 1.0 / (kk + rk)
    sig = _z((1 - ra) * _z(lin, valid) + ra * _z(rrf, valid), valid)
    sc = -np.log1p(np.arange(K)) + w_log * sig
    return [0] + [1 + int(i) for i in np.argsort(-sc[1:], kind="stable")]


@pytest.fixture(scope="module")
def g():
    return k.cell_globals()


def test_fusion_matches_reference_and_keeps_rank1(g):
    rng = np.random.default_rng(7)
    moved = 0
    for t in range(300):
        K = int(rng.integers(3, 26))
        top = [f"S{t}_{i}" for i in range(K)]
        nps = [None if rng.random() < 0.08 else float(rng.normal() * 3) for _ in range(K)]
        jn = {}
        for name in ("v10", "v9", "cp", "v11"):
            if rng.random() < 0.8:
                jn[name] = {s: float(rng.normal()) for s in top if rng.random() < 0.9}
        order, _ = g["_h1k_order"](top, nps, jn)
        assert order == _ref_order(top, nps, jn), t
        assert order[0] == 0 and sorted(order) == list(range(K))
        moved += order != list(range(K))
    assert moved > 100                                        # the rule does reorder ranks 2-25


def test_fusion_without_any_signal_keeps_the_list(g):
    top = ["A", "B", "C", "D"]
    assert g["_h1k_order"](top, [None] * 4, {})[0] == [0, 1, 2, 3]
    assert g["_h1k_order"](top, [1.0, 1.0, 1.0, 1.0], {"v10": {s: 2.0 for s in top}})[0] == [0, 1, 2, 3]


def test_constants_are_the_public_rule(g):
    assert (g["H1K_ALPHA_JN"], g["H1K_W_LOG"], g["H1K_RRF_ALPHA"], g["H1K_RRF_K"], g["H1K_LIB_TAU"], g["H1K_TOP"]) == \
        (0.45, 0.31, 0.25, 4.0, 0.80, 25)
    assert g["H1K_JN4"] == (("v10", 0.48), ("v9", 0.22), ("cp", 0.16), ("v11", 0.14))
    assert g["H1K_SHA"] == k.NP4ENS_SHA


def test_cell_only_defines_under_selftest_and_runs_otherwise():
    k._keep1_guard_ok(k.keep1_text())
    with pytest.raises(AssertionError):
        k._keep1_guard_ok(k.keep1_text() + "print('x')\n")
    calls = []
    g2 = {"H1K_SELFTEST": True}
    exec(compile(k.keep1_text(), "c", "exec"), g2)
    g3 = {"IS_RERUN": True, "ROOT": "/nonexistent", "NB_T0": 0.0}
    text = k.keep1_text().replace("if H1K_ON and not globals().get('H1K_SELFTEST'):\n    _h1k_main()",
                                  "if H1K_ON and not globals().get('H1K_SELFTEST'):\n    _CALLS.append(1)")
    g3["_CALLS"] = calls
    exec(compile(text, "c", "exec"), g3)
    assert calls == [1]


def test_session_guard_and_rerun_fail_closed(tmp_path, capsys):
    import time
    gg = k.cell_globals()                                     # the functions' globals are this dict
    gg.update(IS_RERUN=True, ROOT=str(tmp_path), NB_T0=time.time() - 9 * 3600)
    gg["_h1k_main"]()
    assert "skipped: session" in capsys.readouterr().out
    gg["NB_T0"] = time.time()                                 # no submission.csv: error, kept in the rerun
    gg["_h1k_main"]()
    assert "failed in the scoring rerun" in capsys.readouterr().out
    gg["IS_RERUN"] = False                                    # a commit run raises
    with pytest.raises(Exception):
        gg["_h1k_main"]()


@need_test
def test_run_with_stub_scorer(tmp_path):
    g = k.cell_globals()
    ids = sorted(set(pd.read_parquet(TEST, columns=["molecule_id"]).molecule_id.astype(str)))[:6]
    c = ["CCO", "CC(=O)O", "c1ccccc1O", "CCN", "OCC(O)CO", "bad", "CC(C)O"]
    seen = {}

    def stub(bundle, jobs, test_path, timeout):
        seen.update(jobs)
        rng = np.random.default_rng(1)
        return {"scores": {m: [None if s == "bad" else float(rng.normal()) for s in L] for m, L in jobs.items()
                           if m != ids[5]}, "bad_spectra": 0, "spectra": 1, "device": "stub"}

    g["_h1k_score"] = stub
    rows = {m: ";".join(c) for m in ids}
    rows[ids[4]] = "CCO;CCN"                                   # under 3 candidates: untouched
    pd.DataFrame({"molecule_id": ids, "smiles": [rows[m] for m in ids]}).to_csv(tmp_path / "submission.csv",
                                                                                 index=False)
    pd.DataFrame({"molecule_id": [ids[0]], "library_max": [0.85]}).to_parquet(tmp_path / "frozen_candidate_evidence.parquet")
    pd.DataFrame({"molecule_id": [ids[1]], "direct": [0.81]}).to_csv(tmp_path / "analog_audit.csv", index=False)
    jn = {n: {m: {s: float(len(s) * (j + 1) % 7) for s in c} for m in ids} for j, (n, _) in enumerate(g["H1K_JN4"])}
    a = g["_h1k_run"](tmp_path, tmp_path / "submission.csv", jn, TEST, Path("/x"), 10.0)
    assert a["status"] == "written" and a["shielded"] == 2 and a["active"] == 3 and a["scored"] == 2
    assert sorted(seen) == sorted(ids[2:4] + [ids[5]])
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    before = pd.read_csv(tmp_path / "submission_pre_h1k.csv", dtype=str, keep_default_na=False)
    for m, x, y in zip(out.molecule_id, before.smiles, out.smiles):
        X, Y = x.split(";"), y.split(";")
        assert X[0] == Y[0] and sorted(X) == sorted(Y)
        if m in (ids[0], ids[1], ids[4], ids[5]):
            assert x == y, m                                  # shielded, short, or not scored
    assert json.loads((tmp_path / "h1k_audit.json").read_text())["status"] == "written"


def test_scorer_script_and_texts_clean():
    compile(k.SCORER, "scorer", "exec")
    for t in (k.SCORER, k.KEEP1_CELL, k.CHECK_CELL):
        for bad in ("—", "/home/", "/root/", "src_mask", "pc_src"):
            assert bad not in t
    assert "sys.path.insert(0, bundle)" in k.SCORER and "np4ens kit modules shadowed" in k.SCORER
    mfa._gate_is_inert(k.check_text())
    assert repr(k.keep1_text()) in k.check_text()             # the preflight runs the cell's exact text


def test_static_np4ens_copies_match_the_pins():
    d = ROOT / "data" / "external" / "np4ens_v5"
    if not d.is_dir():
        pytest.skip("np4ens static copies not cached")
    import hashlib
    for n, sha in k.NP4ENS_SHA.items():
        if (d / n).is_file():
            assert hashlib.sha256((d / n).read_bytes()).hexdigest() == sha, n


@need_bases
@pytest.mark.parametrize("arm", list(k.ARMS))
def test_arm_structure(arm):
    nb = k.build(arm)
    rep = k.diff_report(arm, nb)
    assert rep["added"] == [k.KEEP1_ID, k.CHECK_ID] and rep["base_cells_equal"] == 45
    assert not m0.scan(nb)["uses"] and m0.static_checks(nb)["uses"] == 0
    assert len(json.dumps(nb).encode()) < k.SOURCE_LIMIT - 8192
    bad = json.loads(json.dumps(nb))
    i = [c["id"] for c in bad["cells"]].index("w10-dedup")
    bad["cells"][i]["source"] += "\n# tamper\n"
    with pytest.raises(AssertionError):
        k.diff_report(arm, bad)


@need_bases
def test_arms_differ_only_by_the_base_swap_line():
    a, b = k.build("keep1-f2"), k.build("keep1-noswap")
    diff = [x["id"] for x, y in zip(a["cells"], b["cells"]) if mr._src(x) != mr._src(y)]
    assert diff == ["c2-swap"]
