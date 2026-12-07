"""casmi.va_score: window features, the joint score and its configuration (E2)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from casmi import paths
from casmi import va_score as vs

SMILES = ["CCO", "CCCO", "c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)O", "CCN(CC)CC"]


def _window(n_seeds=(5, 2, 3, 2, 1), n_pairs=(6, 2, 3, 4, 1), rule=(0, 1, 2, 3, 4)) -> pd.DataFrame:
    return pd.DataFrame({"ik14": [f"K{i:013d}" for i in range(len(SMILES))], "smiles": SMILES,
                         "n_seeds": list(n_seeds), "n_pairs": list(n_pairs), "rule": list(rule)})


def _conf(**w) -> vs.VAScoreConfig:
    weights = {"ls": 1.0, "lpp": 0.0, "rate": 0.0, "tb": 0.0, "z_con": 0.0, "z_fpcos": 0.0, "z_bern": 0.0}
    weights.update(w)
    return vs.VAScoreConfig.from_dict({"weights": weights, "rule_np_rate": [0.1, 0.2, 0.3, 0.4, 0.5],
                                       "rate_fill": 0.05, "min_seeds": 2,
                                       "calibration": {"intercept": -1.0, "coef": {"p_soft": 2.0, "ls1": 0.5}}})


class _StubModel:
    """Encoder stand-in: con = number of set bits / 100, fpcos = -con, bern = 0."""

    def score(self, z, proba, packed, cfg=None, cand_emb=None):
        bits = np.unpackbits(np.asarray(packed, np.uint8), axis=1).sum(1).astype(np.float64)
        return {"con": bits / 100.0, "fpcos": -bits / 100.0, "bern": np.zeros(len(bits))}


def test_window_z_groups_constant_and_nan():
    z = vs.window_z(np.array([1.0, 2.0, 3.0, 5.0, 5.0, np.nan]), np.array(["a", "a", "a", "b", "b", "b"]))
    assert np.allclose(z[:3], [-1.224744871, 0.0, 1.224744871])
    assert np.all(z[3:] == 0.0)
    assert vs.window_z(np.array([4.0])).tolist() == [0.0]
    assert len(vs.window_z(np.zeros(0))) == 0


def test_features_definitions():
    D = pd.DataFrame({"molecule_id": ["m", "m", "n"], "n_seeds": [4, 2, 3], "n_pairs": [8, 1, 3],
                      "rate": [0.2, np.nan, 0.1], "tb": [1.0, np.nan, 0.0],
                      "enc_con": [1.0, 0.0, 7.0], "enc_fpcos": [0.5, 0.5, 0.1], "enc_bern": [-1.0, -3.0, 2.0]})
    F = vs.features(D, rate_fill=0.07)
    assert np.allclose(F["ls"], np.log([4, 2, 3]))
    assert np.allclose(F["lpp"], [math.log(2.0), 0.0, 0.0])     # n_pairs below n_seeds counts as n_seeds
    assert np.allclose(F["rate"], [0.2, 0.07, 0.1])
    assert np.allclose(F["tb"], [1.0, 0.0, 0.0])
    assert np.allclose(F["z_con"], [1.0, -1.0, 0.0])             # per molecule; a single row gives 0
    assert np.allclose(F["z_fpcos"], [0.0, 0.0, 0.0])
    assert set(vs.FEATS) <= set(F.columns)


def test_scorer_family_terms_and_min_seeds():
    sc = vs.VAScorer(_StubModel(), _conf(ls=1.0, rate=1.0))
    w = _window()
    s = sc.score(w)                       # no molecule id: family terms only
    assert np.isneginf(s[4])              # n_seeds 1 < min_seeds
    exp = np.log([5, 2, 3, 2]) + np.array([0.1, 0.2, 0.3, 0.4])
    assert np.allclose(s[:4], exp)
    assert int(np.argmax(s)) == 0
    # rates from a 'rate' column win over 'rule'; tb from seed_pubmed_count
    sc2 = vs.VAScorer(_StubModel(), _conf(ls=0.0, tb=1.0))
    s2 = sc2.score(w.assign(seed_pubmed_count=[0, 10, 100, 0, 0]))
    assert np.allclose(s2[:4], np.log1p([0, 10, 100, 0]))


def test_scorer_encoder_terms_with_stub():
    sc = vs.VAScorer(_StubModel(), _conf(ls=0.0, z_con=1.0))
    sc.enc["M1"] = (np.zeros(4, np.float32), np.full(4096, 0.5))
    w = _window(n_seeds=(2, 2, 2, 2, 2))
    s = sc.score(w, "M1")
    from casmi import chem

    fp, ok = chem.morgan_fps(SMILES)
    bits = np.unpackbits(fp, axis=1).sum(1).astype(float)
    assert ok.all()
    assert np.allclose(s, vs.window_z(bits / 100.0))
    # an unknown molecule scores with zero encoder terms
    assert np.allclose(sc.score(w, "unknown"), 0.0)
    p = sc.p_top(w, s)
    assert 0.0 < p < 1.0
    x = vs.calib_features(w, s)
    assert x is not None and 0.0 < x["p_soft"] <= 1.0 and x["lnw"] == pytest.approx(math.log(5))
    assert vs.calib_features(w, np.full(5, -np.inf)) is None


def test_va_score_requires_one_molecule():
    sc = vs.VAScorer(_StubModel(), _conf())
    q = pd.DataFrame({"molecule_id": ["a", "b"]})
    with pytest.raises(ValueError):
        vs.va_score(_window(), q, scorer=sc)
    assert np.allclose(vs.va_score(_window(), None, scorer=sc)[:4], np.log([5, 2, 3, 2]))


def test_config_file():
    p = paths.CONFIGS / "va_score.yaml"
    if not p.is_file():
        pytest.skip("configs/va_score.yaml not written yet")
    c = vs.VAScoreConfig.load(p)
    assert set(c.weights) <= set(vs.FEATS) and c.weights
    assert len(c.rule_np_rate) == 107
    assert c.min_seeds == 2
    assert set(c.calib_coef) <= {"p_soft", "ls1", "lratio", "gap", "lnw"}


@pytest.mark.data("models/encoder/v1/encoder_e1_focal_con.pt", "data/processed/va/valpack/queries_np_tims.parquet",
                  "data/processed/db/va/mass_0250.parquet")
def test_real_encoder_scores_a_window():
    pytest.importorskip("torch")
    from casmi import va

    q = pd.read_parquet(paths.PROCESSED / "va" / "valpack" / "queries_np_tims.parquet")
    q = q[q["molecule_id"] == q["molecule_id"].iloc[0]]
    sc = vs.VAScorer.from_files(paths.MODELS / "encoder" / "v1" / "encoder_e1_focal_con.pt", device="cpu", n_jobs=1)
    from casmi.io import mass_tables

    M = float(mass_tables(vs.normalise_spectra(q))[0]["M"].iloc[0])
    t = va.VATier(paths.PROCESSED / "db" / "va").window(M * (1 - 20e-6), M * (1 + 20e-6))
    if t is None or t.num_rows < 2:
        pytest.skip("empty window")
    w = t.to_pandas()
    s = vs.va_score(w, q, scorer=sc)
    assert len(s) == len(w) and np.isfinite(s).all()
    assert str(q["molecule_id"].iloc[0]) in sc.enc


def test_rank_orders_and_drops_low_seed_rows():
    sc = vs.VAScorer(_StubModel(), _conf(ls=1.0))
    w = _window(n_seeds=(2, 5, 3, 5, 1))
    ranked, p = sc.rank(w)
    assert list(ranked["n_seeds"]) == [5, 5, 3, 2]                     # the n_seeds 1 row is dropped
    assert list(ranked["ik14"][:2]) == sorted(ranked["ik14"][:2])     # tie broken by ik14
    assert 0.0 < p < 1.0
    empty, p0 = sc.rank(w.iloc[:0])
    assert len(empty) == 0 and p0 == 0.0
