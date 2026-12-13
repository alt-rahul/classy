"""H4 variants (scripts/make_h4.py): STACK-REF structure; KEEP1-PB fusion (two new scorers in the 55% neural half)
against H1's KEEP1 and an independent reference, its fail-closed PhysBreak path, and the STACK-F2-PB structure.

Only our own cell text runs: np4ens and PhysBreak are replaced by stub scorers (nothing third-party executes)."""
from __future__ import annotations

import copy
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as mfa  # noqa: E402
import make_h1_keep1 as k1  # noqa: E402
import make_h4 as h4  # noqa: E402
import make_src0 as m0  # noqa: E402


def _have(spec):
    return (h4.PARENT_DIR / f"{spec['slug']}.ipynb").is_file() or spec["src"].is_file()


need_ref = pytest.mark.skipif(not (_have(h4.REF) and _have(h4.STACK_F2)), reason="REF / STACK-F2 not cached")
need_stack = pytest.mark.skipif(not _have(h4.STACK_F2), reason="STACK-F2 not cached")
TEST = ROOT / "data" / "raw" / "test.parquet"
need_test = pytest.mark.skipif(not TEST.is_file(), reason="test.parquet not cached")


# --- an independent reference: Iter17's rule with the 55% half = weighted mean of np4ens and PhysBreak z columns ---

def _z(v, ok):
    v = np.asarray(v, float)
    ok = ok & np.isfinite(v)
    out = np.zeros(len(v))
    if ok.sum() >= 2 and v[ok].std() >= 1e-8:
        out[ok] = (v[ok] - v[ok].mean()) / v[ok].std()
    return out


def _ref_order(top, nps, pbs, jn, alpha=0.45, w_log=0.31, ra=0.25, kk=4.0, w_np=0.5, w_pb=0.5):
    K = len(top)
    f = lambda xs: np.array([np.nan if x is None or not math.isfinite(x) else x for x in xs], float)  # noqa: E731
    raw = f(nps)
    valid = np.isfinite(raw)
    neural_cols, ws = [(_z(raw, valid), w_np)], [w_np]
    if pbs is not None:
        rp = f(pbs)
        okp = np.isfinite(rp) & valid
        if okp.sum() >= 2 and rp[okp].std() >= 1e-8:
            neural_cols.append((_z(rp, okp), w_pb))
    norm = sum(w for _, w in neural_cols)
    neural = _z(sum(w / norm * c for c, w in neural_cols), valid)
    cols, acc, wsum = [], np.zeros(K), 0.0
    for name, w in (("v10", 0.48), ("v9", 0.22), ("cp", 0.16), ("v11", 0.14)):
        d = jn.get(name)
        if not d:
            continue
        vals = np.array([d.get(s, np.nan) if d.get(s) is not None else np.nan for s in top], float)
        fin = np.isfinite(vals)
        if fin.sum() < 2 or vals[fin].std() < 1e-9:
            continue
        zc = np.where(fin, (vals - vals[fin].mean()) / vals[fin].std(), 0.0)
        cols.append(zc)
        acc += w * zc
        wsum += w
    if wsum > 0:
        lin = (1 - alpha) * neural + alpha * _z(acc / wsum, valid)
        mat = np.column_stack([c for c, _ in neural_cols] + cols)
    else:
        lin, mat = neural, np.column_stack([c for c, _ in neural_cols])
    rrf = np.zeros(K)
    for j in range(mat.shape[1]):
        rk = np.empty(K)
        rk[np.argsort(-mat[:, j], kind="stable")] = np.arange(K)
        rrf += 1.0 / (kk + rk)
    sig = _z((1 - ra) * _z(lin, valid) + ra * _z(rrf, valid), valid)
    sc = -np.log1p(np.arange(K)) + w_log * sig
    return [0] + [1 + int(i) for i in np.argsort(-sc[1:], kind="stable")]


def _rand_case(rng, t):
    K = int(rng.integers(3, 26))
    top = [f"S{t}_{i}" for i in range(K)]
    nps = [None if rng.random() < 0.08 else float(rng.normal() * 3) for _ in range(K)]
    pbs = [None if rng.random() < 0.1 else float(rng.normal()) for _ in range(K)]
    jn = {}
    for name in ("v10", "v9", "cp", "v11"):
        if rng.random() < 0.8:
            jn[name] = {s: float(rng.normal()) for s in top if rng.random() < 0.9}
    return top, nps, pbs, jn


@pytest.fixture(scope="module")
def g():
    return h4.cell_globals()


def test_without_physbreak_equals_h1_keep1(g):
    g1 = k1.cell_globals()
    rng = np.random.default_rng(11)
    for t in range(300):
        top, nps, _, jn = _rand_case(rng, t)
        o1, n1 = g1["_h1k_order"](top, nps, jn)
        o4, n4, nc = g["_h4k_order"](top, nps, None, jn)
        assert (o4, n4, nc) == (o1, n1, 1), t
        # a PhysBreak column with under 2 distinct valid values is dropped: still H1
        assert g["_h4k_order"](top, nps, [0.5] * len(top), jn)[0] == o1
        assert g["_h4k_order"](top, nps, [None] * len(top), jn)[0] == o1


def test_two_scorer_fusion_matches_reference_and_keeps_rank1(g):
    rng = np.random.default_rng(7)
    moved, two = 0, 0
    for t in range(300):
        top, nps, pbs, jn = _rand_case(rng, t)
        order, _, nc = g["_h4k_order"](top, nps, pbs, jn)
        assert order == _ref_order(top, nps, pbs, jn), t
        assert order[0] == 0 and sorted(order) == list(range(len(top)))
        moved += order != list(range(len(top)))
        two += nc == 2
    assert moved > 100 and two > 280


def test_constants(g):
    assert (g["H4K_ALPHA_JN"], g["H4K_W_LOG"], g["H4K_RRF_ALPHA"], g["H4K_RRF_K"], g["H4K_LIB_TAU"], g["H4K_TOP"]) == \
        (0.45, 0.31, 0.25, 4.0, 0.80, 25)
    assert g["H4K_JN4"] == (("v10", 0.48), ("v9", 0.22), ("cp", 0.16), ("v11", 0.14))
    assert g["H4K_NEURAL_W"] == (("np4ens", 0.5), ("physbreak", 0.5))
    assert g["H4K_SHA"] == k1.NP4ENS_SHA and g["H4K_PB_SHA"] == h4.PB_SHA
    assert g["H4K_SCORER"] == k1.SCORER.strip("\n") + "\n"            # np4ens child = H1's, verbatim
    assert (g["H4K_START_MAX_H"], g["H4K_END_H"], g["H4K_PB_START_MAX_H"]) == (8.0, 8.6, 7.9)


def test_cell_only_defines_under_selftest():
    h4._keep1pb_guard_ok(h4.keep1pb_text())
    with pytest.raises(AssertionError):
        h4._keep1pb_guard_ok(h4.keep1pb_text() + "print('x')\n")


def test_session_guard_and_rerun_fail_closed(tmp_path, capsys):
    gg = h4.cell_globals()
    gg.update(IS_RERUN=True, ROOT=str(tmp_path), NB_T0=time.time() - 9 * 3600)
    gg["_h4k_main"]()
    assert "skipped: session" in capsys.readouterr().out
    gg["NB_T0"] = time.time()                                 # no bundles, no submission.csv: kept in the rerun
    gg["_h4k_main"]()
    out = capsys.readouterr().out
    assert "PhysBreak bundle unusable" in out and "failed in the scoring rerun" in out
    gg["IS_RERUN"] = False                                    # a commit run raises
    with pytest.raises(Exception):
        gg["_h4k_main"]()


def _setup(tmp_path, ids, c):
    rows = {m: ";".join(c) for m in ids}
    rows[ids[4]] = "CCO;CCN"                                  # under 3 candidates: untouched
    pd.DataFrame({"molecule_id": ids, "smiles": [rows[m] for m in ids]}).to_csv(tmp_path / "submission.csv",
                                                                                 index=False)
    pd.DataFrame({"molecule_id": [ids[0]], "library_max": [0.85]}).to_parquet(
        tmp_path / "frozen_candidate_evidence.parquet")
    pd.DataFrame({"molecule_id": [ids[1]], "direct": [0.81]}).to_csv(tmp_path / "analog_audit.csv", index=False)


def _np_stub(ids):
    def stub(jobs):
        rng = np.random.default_rng(1)
        return {"scores": {m: [None if s == "bad" else float(rng.normal()) for s in L] for m, L in sorted(jobs.items())
                           if m != ids[5]}, "bad_spectra": 0, "spectra": 1, "device": "stub"}
    return stub


@need_test
@pytest.mark.parametrize("pb_mode", ["ok", "fail", "late", "none"])
def test_run_with_stub_scorers(tmp_path, pb_mode):
    ids = sorted(set(pd.read_parquet(TEST, columns=["molecule_id"]).molecule_id.astype(str)))[:6]
    c = ["CCO", "CC(=O)O", "c1ccccc1O", "CCN", "OCC(O)CO", "bad", "CC(C)O"]
    jn = {n: {m: {s: float(len(s) * (j + 1) % 7) for s in c} for m in ids} for j, (n, _) in
          enumerate(k1.cell_globals()["H1K_JN4"])}
    npstub = _np_stub(ids)
    # H1's KEEP1 on the same inputs and the same np4ens stub
    (tmp_path / "h1").mkdir()
    _setup(tmp_path / "h1", ids, c)
    g1 = k1.cell_globals()
    g1["_h1k_score"] = lambda bundle, jobs, test_path, timeout: npstub(jobs)
    g1["_h1k_run"](tmp_path / "h1", tmp_path / "h1" / "submission.csv", jn, TEST, Path("/x"), 10.0)
    h1_out = (tmp_path / "h1" / "submission.csv").read_bytes()
    # KEEP1-PB
    (tmp_path / "h4").mkdir()
    w = tmp_path / "h4"
    _setup(w, ids, c)
    g = h4.cell_globals()
    seen = {}

    def child(script, bundle, jobs, test_path, timeout, tag):
        seen[tag] = sorted(jobs)
        if tag == "np4ens":
            assert script == g["H4K_SCORER"]
            return npstub(jobs)
        assert script == g["H4K_PB_SCORER"] and tag == "physbreak"
        if pb_mode == "fail":
            raise RuntimeError("stub PhysBreak failure")
        rng = np.random.default_rng(2)
        return {"scores": {m: [None if s in ("bad", "CCN") else float(rng.normal()) for s in L]
                           for m, L in sorted(jobs.items())}, "failed": 0, "fail_sample": {}, "spectra": 1,
                "structures": 6, "device": "stub", "seconds": 0.0}

    g["_h4k_child"] = child
    g["NB_T0"] = time.time() - (7.95 * 3600 if pb_mode == "late" else 0.0)
    pb = None if pb_mode == "none" else (Path("/pb"), 100.0)
    a = g["_h4k_run"](w, w / "submission.csv", jn, TEST, Path("/x"), 10.0, pb=pb, pb_strict=False)
    assert a["status"] == "written" and a["shielded"] == 2 and a["active"] == 3 and a["scored"] == 2
    assert seen["np4ens"] == sorted(ids[2:4] + [ids[5]])
    out = pd.read_csv(w / "submission.csv", dtype=str, keep_default_na=False)
    before = pd.read_csv(w / "submission_pre_h4k.csv", dtype=str, keep_default_na=False)
    for m, x, y in zip(out.molecule_id, before.smiles, out.smiles):
        X, Y = x.split(";"), y.split(";")
        assert X[0] == Y[0] and sorted(X) == sorted(Y)
        if m in (ids[0], ids[1], ids[4], ids[5]):
            assert x == y, m
    if pb_mode == "ok":
        assert seen["physbreak"] == sorted(ids[2:4])           # PhysBreak only scores lists np4ens scored
        assert a["pb_status"] == "scored" and a["pb_scored"] == 2 and a["neural_columns"] == {"2": 2}
        assert (w / "submission.csv").read_bytes() != h1_out
    else:                                                     # fail-closed: byte for byte H1's KEEP1
        assert "physbreak" not in seen or pb_mode == "fail"
        assert a["neural_columns"] == {"1": 2}
        assert (w / "submission.csv").read_bytes() == h1_out
        assert {"fail": "failed", "late": "skipped", "none": "not run"}[pb_mode] in a["pb_status"]
    # a commit run (pb_strict) raises on a PhysBreak failure
    if pb_mode == "fail":
        _setup(w, ids, c)
        with pytest.raises(RuntimeError):
            g["_h4k_run"](w, w / "submission.csv", jn, TEST, Path("/x"), 10.0, pb=pb, pb_strict=True)


def test_texts_clean_and_preflight_embeds_the_cell():
    compile(h4.pb_scorer_text(), "pb", "exec")
    for t in (h4.PB_SCORER, h4.KEEP1PB_CELL, h4.PBCHECK_CELL, h4.keep1pb_text(), h4.pbcheck_text()):
        for bad in ("—", "/home/", "/root/", "src_mask", "pc_src", "weights_only=False"):
            assert bad not in t, bad
    s = h4.pb_scorer_text()
    assert "sys.path.insert(0, pb_dir)" in s and "PhysBreak modules shadowed" in s and "weights_only=True" in s
    assert "ck['st_folds_refit']" in s
    for key in ("ck['lgb_folds_refit']", "npx_trees", "msgym_clean", "metaphys", "st_folds_cv", "lgb_folds_cv"):
        assert key not in s, key                               # only the refit set-transformer folds are read
    mfa._gate_is_inert(h4.pbcheck_text())
    assert h4.embedded_keep1pb(h4.pbcheck_text()) == h4.keep1pb_text()


def test_pb_pins_match_the_static_download():
    d = Path("/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/h4/physbreak_dl")
    if not d.is_dir():
        pytest.skip("static PhysBreak download not cached")
    import hashlib
    manifest = json.loads((d / "sha256.json").read_text())
    for n, sha in h4.PB_SHA.items():
        assert manifest[n] == sha, n
        assert hashlib.sha256((d / n).read_bytes()).hexdigest() == sha, n


@need_ref
def test_stack_ref_structure_and_tamper():
    nb = h4.build("stack-ref")
    rep = h4.diff_report("stack-ref", nb)
    assert rep["tail"] == ["c2-swap", "h1-keep1", "w10-dedup", "h3-mass-top8", "7b19f7a0"]
    assert rep["fast_tail"][-3:] == ["w19-glft-check", "h1-keep1-check", "w19-fast-gate"]
    assert rep["base_cells_equal"] == 44 and rep["cells"] == 50
    assert not m0.scan(nb)["uses"] and m0.static_checks(nb)["uses"] == 0
    for mutate in (
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("w10-dedup")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("w10-dedup")]["source"] + "\n# tamper\n"),
        lambda n: n["cells"].insert([c.get("id") for c in n["cells"]].index("h1-keep1"),
                                    n["cells"].pop([c.get("id") for c in n["cells"]].index("h3-mass-top8"))),
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("h1-keep1")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("h1-keep1")]["source"].replace(
                "H1K_ON = True", "H1K_ON = False")),
        lambda n: n["metadata"].update(extra=1),
    ):
        bad = copy.deepcopy(nb)
        mutate(bad)
        with pytest.raises(AssertionError):
            h4.diff_report("stack-ref", bad)


@need_stack
def test_stack_f2pb_structure_and_tamper():
    nb = h4.build("stack-f2pb")
    rep = h4.diff_report("stack-f2pb", nb)
    assert rep["tail"] == ["c2-swap", "h4-keep1pb", "w10-dedup", "h3-mass-top8", "7b19f7a0"]
    assert rep["fast_tail"][-3:] == ["w19-glft-check", "h4-keep1pb-check", "w19-fast-gate"]
    assert rep["bytes"] < h4.SOURCE_LIMIT - h4.MARGIN
    assert not m0.scan(nb)["uses"] and m0.static_checks(nb)["uses"] == 0
    for mutate in (
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("nlc-rerank")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("nlc-rerank")]["source"] + "\n# tamper\n"),
        lambda n: n["cells"][[c.get("id") for c in n["cells"]].index("h4-keep1pb")].update(
            source=n["cells"][[c.get("id") for c in n["cells"]].index("h4-keep1pb")]["source"].replace(
                "('physbreak', 0.5)", "('physbreak', 0.6)")),
        lambda n: n["metadata"].update(extra=1),
    ):
        bad = copy.deepcopy(nb)
        mutate(bad)
        with pytest.raises(AssertionError):
            h4.diff_report("stack-f2pb", bad)


def test_dist_equals_builder():
    for arm in h4.ARMS:
        p = h4.path_of(arm)
        if p.is_file() and _have(h4.STACK_F2) and (arm != "stack-ref" or _have(h4.REF)):
            a, b = json.loads(p.read_text()), h4.build(arm)
            a["metadata"]["h4"].pop("git")
            b["metadata"]["h4"].pop("git")
            assert a == b, arm
