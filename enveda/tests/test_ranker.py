"""Tests for casmi.ranker (R8): weights, fit/predict determinism, gate, calibration, model IO."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

lgb = pytest.importorskip("lightgbm")

from casmi import ranker  # noqa: E402
from casmi.config import Config  # noqa: E402

CFG = Config().replace(rank_n_trees=15, rank_min_data_in_leaf=5, rank_threads=1)


def _table(n_groups: int = 40, n_rows: int = 12, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for g in range(n_groups):
        t = int(rng.integers(n_rows))
        for i in range(n_rows):
            x = rng.normal() + (2.0 if i == t else 0.0)
            rows.append({"set": "NP-OTHER", "cell": "C2-NP" if g % 2 else "C1", "molecule_id": f"M{g:03d}",
                         "ik14": f"K{g:03d}{i:02d}", "smiles": "CCO", "is_truth": i == t, "f1": x,
                         "f2": rng.normal(), "score": rng.normal(), "lib_pool_best": 0.5,
                         "is_pc_only": 1.0, "ctx_n_sl": np.log1p(n_rows), "fold": g % 5,
                         "mkey": f"MK{g:03d}"})
    return ranker.prepare_table(pd.DataFrame(rows))


def test_group_weights_shares_and_cap():
    groups = pd.DataFrame({"rcell": ["C1", "C1o", "C2-NP", "C2-NP", "C2-PC"],
                           "mkey": ["a", "b", "c", "d", "e"]})
    attrs = pd.DataFrame({"w_fast": [1.0] * 5, "pmid_count": [0, 0, 0, 100, 0]},
                         index=["a", "b", "c", "d", "e"])
    w = ranker.group_weights(groups, attrs, CFG, {"alpha": {"A": 1.0}})
    assert abs(w.sum() - 1.0) < 1e-9
    assert abs(w[4] - CFG.rank_pc_weight_cap) < 1e-9
    assert w[2] > w[3]          # w_obs: the famous molecule weighs less


def test_fit_is_deterministic_and_learns():
    df = _table()
    gw = np.ones(int(df["_g"].max()) + 1)
    b1 = ranker.fit(df, ["f1", "f2"], gw, CFG, seed=1)
    b2 = ranker.fit(df, ["f1", "f2"], gw, CFG, seed=1)
    X = ranker._matrix(df, ["f1", "f2"])
    assert np.array_equal(b1.predict(X), b2.predict(X))
    lead = ranker.leaders(df, b1.predict(X))
    acc = df["is_truth"].to_numpy()[lead["row"].to_numpy()].mean()
    assert acc > 0.6


def test_cross_fit_is_out_of_fold():
    df = _table()
    gw = np.ones(int(df["_g"].max()) + 1)
    oof = ranker.cross_fit(df, ["f1"], gw, df["fold"].to_numpy(), CFG, seeds=[1])
    assert oof.shape == (len(df),) and np.isfinite(oof).all()


def test_gate_reverts_low_margin_flips():
    df = _table(n_groups=10)
    full = df["f1"].to_numpy().copy()
    base = -full                                     # base leader differs everywhere
    out, fl = ranker.apply_gate(df, base, full, np.inf)
    lb = ranker.leaders(df, base)
    lo = ranker.leaders(df, out)
    assert np.array_equal(lb["row"].to_numpy(), lo["row"].to_numpy())   # all reverted
    out2, _ = ranker.apply_gate(df, base, full, -np.inf)
    assert np.array_equal(out2, full)                                     # none reverted


def test_calibration_and_predictions():
    df = _table()
    s = df["f1"].to_numpy()
    tl = ranker.top_lists(df, s, k=5)
    assert tl.groupby("_g").size().max() == 5
    X = ranker.calib_matrix(df, tl)
    y = df["is_truth"].to_numpy()[tl["row"].to_numpy()].astype(float)
    coef = ranker.fit_calibration(X, y, np.ones(len(y)))
    p = ranker.apply_calibration(X, coef)
    assert ((p >= 0) & (p <= 1)).all()
    assert p[tl["rank"].to_numpy() == 1].mean() > p[tl["rank"].to_numpy() == 5].mean()
    pr = ranker.ranked_predictions(df, s, coef, k=5)
    assert list(pr.columns[:3]) == ["molecule_id", "set", "cell"]
    assert {"rank", "ik14", "smiles", "score", "p_true"} <= set(pr.columns)


def test_model_save_load_score(tmp_path):
    df = _table()
    gw = np.ones(int(df["_g"].max()) + 1)
    full = [ranker.fit(df, ["f1", "f2", "b1_score"], gw, CFG, seed=1)]
    base = [ranker.fit(df, ["f1"], gw, CFG, seed=1)]
    m = ranker.RankerModel(["f1", "f2", "b1_score"], full, ["f1"], base, threshold=0.1,
                           meta={"calibration": {"coef": [0.0] * len(ranker.CAL_FEATURES)}})
    m.save(tmp_path)
    m2 = ranker.RankerModel.load(tmp_path)
    pool = df.drop(columns=["_g", "rcell", "b1_score"])
    assert np.allclose(m.score(pool), m2.score(pool))


def test_lib_twin_override_moves_near_identical_lib_match_to_top():
    pool = pd.DataFrame({"molecule_id": ["A", "A", "A", "B", "B"],
                         "lib_best_cos": [np.nan, 0.995, 0.9, 0.999, np.nan],
                         "lib_n_matched": [np.nan, 10, 20, 3, np.nan]})
    s = np.array([5.0, 1.0, 2.0, 0.0, 1.0])
    off = ranker.lib_twin_override(pool, s, CFG)
    assert np.array_equal(off, s)
    on = ranker.lib_twin_override(pool, s, CFG.replace(rank_lib_twin_cos=0.99, rank_lib_twin_min_matched=8))
    assert on[1] > on[0] > on[2]          # A: the twin goes first, the rest keep their order
    assert np.array_equal(on[3:], s[3:])  # B: too few matched peaks
