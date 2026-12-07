"""W12: DreaMS-only RRF (scripts/eval_dreams_pool.py, scripts/eval_dreams_bank.py, scripts/make_dreams_arm.py).

No Kaggle, no models: the bank judge runs on a synthetic bank, the arms' generated cell runs with the scorer stubbed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import eval_bank_all as eb  # noqa: E402
import eval_dreams_bank as edb  # noqa: E402
import eval_dreams_pool as edp  # noqa: E402


# --- pool nested CV ---------------------------------------------------------------------------------------------

def _table(n: int = 200, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    rr0 = rng.choice([1.0, 0.5, 0.0], size=n)
    T = {"q": np.arange(n), "rr0": rr0, "rf": {}, "rl": {}, "r1": {},
         "mg": {k: rng.normal(size=n) for k in ("raw", "z", "sc")},
         "is_neg": rng.random(n) < 0.3, "is_np": rng.random(n) < 0.6}
    for w in edp.WS:
        up = rng.random(n) < 0.2 * w
        T["rf"][w] = np.where(up, 1.0, rr0)
        T["rl"][w] = rr0.copy()
        T["r1"][w] = np.zeros((n, 3), dtype=bool)
    T["grp"] = np.where(T["is_neg"], 0, np.where(T["is_np"], 1, 2))
    T["grp_dep"] = T["grp"]
    return T


def test_fam_rank_and_threshold():
    assert edp.fam_rank(np.array([0.0, 2.0, np.nan, 1.0])).tolist() == [3.0, 1.0, 2.0, 2.0]
    assert edp.fam_rank(np.array([1.0, 1.0])) is None
    m = np.arange(10, dtype=float)
    assert edp.thr_of(m, 0.0) == np.inf
    assert (m >= edp.thr_of(m, 0.5)).sum() in (5, 6)


def test_apply_switches_and_lock():
    T = _table()
    idx = np.arange(len(T["q"]))
    st_off = (1.0, 0.0, (0, 0, 0), "grp", "z")
    assert np.array_equal(edp.apply(T, st_off, idx, np.inf), T["rr0"])
    st_lock_all = (1.0, 1.0, (1, 1, 1), "grp", "z")
    assert np.array_equal(edp.apply(T, st_lock_all, idx, -np.inf), T["rl"][1.0])
    st_free = (1.0, 0.0, (1, 1, 1), "grp", "z")
    assert np.array_equal(edp.apply(T, st_free, idx, np.inf), T["rf"][1.0])


def test_nested_is_not_above_in_sample():
    T = _table()
    r = edp.nested(T, "WxL", repeats=3, n_boot=100)
    assert r["n_settings"] == 16 and r["nested"] <= r["insample_best"] + 1e-12
    assert r["insample_setting"].startswith("W1/L0")      # the synthetic gain grows with W and the lock only hurts


# --- bank judge -------------------------------------------------------------------------------------------------

def _bank(tmp_path: Path) -> eb.Bank:
    mids = [f"m{i}" for i in range(8)]
    lists = {m: [f"{m}_{i}" for i in range(6)] for m in mids}
    key = {s: s.upper().ljust(14, "X")[:14] for L in lists.values() for s in L}
    tkey = {m: key[lists[m][2 if i % 2 == 0 else 0]] for i, m in enumerate(mids)}
    fork = {"v10": {m: {s: 6.0 - j + (0.7 * i if j == 0 else 0.0) for j, s in enumerate(L)}
                    for i, (m, L) in enumerate(lists.items())}}       # the top-1 margin grows with i
    truth = tmp_path / "bank_truth.parquet"
    pd.DataFrame({"molecule_id": mids, "np_like": [i < 2 for i in range(8)], "in_np": [False] * 8,
                  "class_tag": ["enveda180_out_of_train"] * 8,
                  "np_score": [float(-i) for i in range(8)]}).to_parquet(truth, index=False)
    return eb.Bank(d=tmp_path, bank="v1", truth_path=truth, test_path=tmp_path, base_file="submission_pre_rrf.csv",
                   lists=lists, raw={}, mids=mids, truth={}, tkey=tkey, key=key, form={}, scores=fork,
                   lm={m: (0.9 if m == "m7" else 0.1) for m in mids}, lm_frozen={}, weak=set(), blind=set(),
                   all_pos={m: m != "m1" for m in mids}, e160={}, layers={}, top25={}, pool={})


def _scores(tmp_path: Path, B: eb.Bank) -> Path:
    rows = []
    for i, (m, L) in enumerate(B.lists.items()):
        for j, s in enumerate(L):
            # dg0 and dg1: the base #3 first, the base leader last (the leader falls at W 0.5)
            v0 = 5.0 if j == 2 else (-9.0 if j == 0 else -0.1 * j)
            v1 = v0 if i % 4 else -0.1 * j                    # fold 1 agrees on 6 of 8 lists
            rows.append({"molecule_id": m, "smiles": s, "mkey": B.key[s], "dg0": v0, "dg1": v1, "fw0": -v0,
                         "fw1": -v0})
    p = tmp_path / "hj_bank_scores.parquet"
    pd.DataFrame(rows).to_parquet(p, index=False)
    return p


def test_bank_judge_on_a_synthetic_bank(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    rep = edb.run(tmp_path, _scores(tmp_path, B), n_boot=200)
    assert rep["eligible"] == 7 and rep["n"]["lib"] == 1 and rep["n"]["neg"] == 1 and rep["n"]["npq"] == 2
    rob = rep["arms"][edb.ROBUST]
    assert rep["arm_info"][edb.ROBUST]["locked"] in (3, 4)    # the upper half of 7 margins (quantile mode)
    free = rep["arms"]["hj_dreams_w05"]["all"]
    assert free["r1_changed"] >= rob["all"]["r1_changed"] > 0
    assert rob["lib"]["changed"] == 0                          # library list untouched
    assert rob["rule"] in ("BOARD", "no") and set(rob) >= set(edb.SPLITS)
    f = rep["folds"]
    assert f["agreement"]["lists"] == 7 and 0 < f["agreement"]["top1_agree"] < 1
    assert set(f["rrf_dg01_minus_dg0"]) == {"n", "delta", "ci90"}
    assert "fork_top1_by_margin_quintile" in rep["lock"]
    assert "Decision" not in edb.markdown(rep) and edb.ROBUST in edb.markdown(rep)


def test_rule():
    ok = {"all": {"n": 400, "delta": 0.01, "ci90": [0.002, 0.02]}, "npq": {"n": 100, "ci90": [-0.004, 0.03]}}
    assert edb.rule(ok) == "BOARD"
    assert edb.rule(dict(ok, npq={"n": 100, "ci90": [-0.006, 0.03]})) == "no"
    assert edb.rule(dict(ok, all={"n": 400, "delta": 0.004, "ci90": [0.001, 0.02]})) == "no"


# --- arms -------------------------------------------------------------------------------------------------------

@pytest.mark.skipif(not (ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb").is_file(), reason="fork notebook not cached")
def test_arm_structure_and_smoke(tmp_path):
    import make_dreams_arm as mda
    for arm in mda.ARMS:
        nb = mda.build(arm)
        s = mda.structure(nb, arm)
        assert nb["cells"][s["dreams_index"]]["id"] == mda.CELL_ID and s["dreams_index"] > s["swap_index"]
        meta = nb["metadata"]["w12_dreams"]
        assert meta["settings"]["HJ_MLOCK_Q"] == 0.5 and meta["settings"]["HJ_W"] == {"dreams": 0.5}
    rep = mda.smoke("swap", tmp_path)
    assert rep["rerun"]["status"] == "applied" and rep["no_export"].startswith("kept")
    assert rep["session_guard"].startswith("kept") and rep["scorer_error"].startswith("kept")
    assert json.dumps(rep)


def test_runtime_reads_the_bank_timer(tmp_path):
    t0 = 1_000_000.0
    rows = [{"n": 0, "label": "# config", "t0": t0, "t1": t0 + 60, "s": 60.0},
            {"n": 1, "label": "# ===== ours (7 Dec, real attempt from council branch C2, arm a): NEURAL RANK-1 SWAP",
             "t0": t0 + 60, "t1": t0 + 8.0 * 3600, "s": 8.0 * 3600 - 60}]
    (tmp_path / "bank_stage_times.json").write_text(json.dumps(rows))
    au = tmp_path / "hj_bank_audit.json"
    au.write_text(json.dumps({"device": "cpu", "n_smiles": 12000, "model_seconds": {"dg0": 400.0}}))
    r = edb.runtime(tmp_path, tmp_path / "hj_bank_scores.parquet")
    assert r["swap_end_h"] == 8.0 and abs(r["room_before_hj_start_guard_h"] - 0.6) < 1e-9
    assert r["hj_cpu"]["n_smiles"] == 12000 and r["slowest_cells"][0]["n"] == 1


# --- own DreaMS-GINE weights (scripts/make_dg_train.py, eval_dreams_bank --extra) ---------------------------------

def test_bank_judge_with_our_models(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    monkeypatch.setattr(eb, "load_bank", lambda d, bank="auto": B)
    p = _scores(tmp_path, B)
    df = pd.read_parquet(p)
    ours = df[["molecule_id", "smiles", "mkey"]].copy()
    ours["dgF"] = df["dg0"]                       # our full-train model agrees with fold 0
    ours["dgR1"] = df["dg1"] + 0.01               # our fold-1 reproduction: the published fold 1, shifted
    ex = tmp_path / "w12_scores.parquet"
    ours.to_parquet(ex, index=False)
    rep = edb.run(tmp_path, p, n_boot=200, extra=[ex])
    own = rep["own"]
    assert set(own) == {"dgF", "dgR1"}
    assert own["dgR1"]["rrf_minus_dg1"]["delta"] == 0.0 and own["dgR1"]["standalone_minus_dg1"]["delta"] == 0.0
    assert own["dgF"]["verdict"] in ("ours", "fold ensemble")
    assert "w12_dgF+dg01_w05_mlock_q50" in own["dgF"] and own["dgF"]["w12_dgF_w05_mlock_q50"]["lib"]["changed"] == 0
    assert "Own models" in edb.markdown(rep)
    assert edb.own_verdict({"n": 400, "delta": -0.001, "ci90": [-0.008, 0.006]}, {"n": 100, "delta": -0.004}) == "ours"
    assert edb.own_verdict({"n": 400, "delta": -0.001, "ci90": [-0.012, 0.006]}, {"n": 100, "delta": 0.0}) != "ours"


_HJ_SRC = ROOT / "data" / "external" / "kaggle_notebooks" / "hukumjailer__casmi26-dreams-gine-fold1.ipynb"


@pytest.mark.skipif(not _HJ_SRC.is_file(), reason="the author's notebooks are not cached")
def test_dg_train_jobs(tmp_path, monkeypatch):
    import kaggle_common as kc
    import make_dg_train as mdt
    for job, j in mdt.JOBS.items():
        nb = mdt.build(job)
        rep = mdt.validate_job(job, nb)
        assert rep["slug"].startswith("casmi26-w12-dg-") and len(rep["slug"]) <= 50
        ids = [c["id"] for c in nb["cells"]]
        assert ids[:4] == ["w12-md", "w12-t0", "hj-setup", "hj-sources"] and ids[-1] == "w12-audit"
        prep = mdt._text(nb["cells"][ids.index("hj-prepare")])
        assert ("val_fold=-1" in prep) == j["full"]
        assert ("w12-patch" in ids) == (j["full"] and j["stage"] == "B")
        assert json.dumps(nb).count("\\u2014") >= 1 and "—" not in json.dumps(nb)   # escaped, not removed
    assert mdt._kernels("gine-full", "me") == ["me/casmi26-w12-dg-v3-full"]
    assert mdt._kernels("gine-f0", "me") == [mdt.HJ_V2] and mdt._kernels("v3-full", "me") == []
    monkeypatch.setattr(kc, "_retrying", kc._retrying)
    with pytest.raises(SystemExit):
        mdt.main(["push", "--job", "gine-full"])                 # GPU budget: refused without --after-verdict
    # bank scoring: our models pinned by the fetched config.json; same directory and config twice is refused
    monkeypatch.setattr(mdt, "FETCH_DIR", tmp_path)
    for job, cfg in (("gine-full", {"version": "a"}), ("gine-f1", {"version": "b"}), ("gine-f1-own", {"version": "b"})):
        d = tmp_path / f"{mdt.JOBS[job]['slug']}_v1"
        d.mkdir()
        (d / "config.json").write_text(json.dumps(cfg))
    models = mdt.bank_models(["gine-full", "gine-f1"], ["v1", "v1"])
    assert set(models) == {"dgF", "dgR1"} and models["dgF"]["dir"] == "dreams_gine_full_scorer"
    nb = mdt.bank_notebook(models)
    src = "".join(mdt._text(c) for c in nb["cells"])
    assert "_HJ_CFG_PINS.update(" in src and models["dgR1"]["pin"] in src and "'dgF', 'dgR1'" in src
    with pytest.raises(SystemExit):
        mdt.bank_models(["gine-f1", "gine-f1-own"], ["v1", "v1"])
