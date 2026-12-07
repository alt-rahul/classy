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


# ======================================================================================
# v5 byte identity and the E5 switch (one_flag)
# ======================================================================================

V5_REF_SHA = "44ee78712d1c774386d53a99e69a73f6de9ff7105a4fa6d760c8fc7d4b520a63"   # casmi-code v5 casmi/va_score.py
V5_YAML_SHA = "0ce2649597e6f7d7381e2c59b2cda934dd009678fb527163884ac2b91b300fe1"  # casmi-code v5 configs/va_score.yaml
MORE_SMILES = SMILES + ["CC(C)O", "OCC(O)CO", "CC(=O)O", "c1ccc2ccccc2c1", "CCOC(=O)C", "NCC(=O)O",
                        "CC(N)C(=O)O", "OC1CCCCC1", "C1CCOC1", "CC=CC=O", "not_a_smiles"]


def _sha(p) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _v5_module():
    """The va_score module exactly as published in casmi-code v5 (tests/data copy)."""
    import importlib.util
    import sys
    from pathlib import Path

    p = Path(__file__).parent / "data" / "va_score_v5_ref.py"
    assert _sha(p) == V5_REF_SHA
    name = "casmi._va_score_v5_ref"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def _random_windows(seed: int = 0, n_mol: int = 6) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(n_mol):
        n = int(rng.integers(1, 40))
        s = rng.choice([1, 1, 1, 2, 2, 3, 5, 9], n)
        parts.append(pd.DataFrame({
            "molecule_id": f"M{i}", "ik14": [f"K{i:02d}{j:011d}" for j in rng.permutation(n)],
            "smiles": rng.choice(MORE_SMILES, n), "n_seeds": s, "n_pairs": s + rng.integers(0, 4, n),
            "rule": rng.integers(-1, 107, n), "seed_id": rng.integers(0, 50, n),
            "mono_mass": 300.0 + rng.normal(0, 1e-3, n), "ppm": rng.uniform(-4, 8, n)}))
    return pd.concat(parts, ignore_index=True)


@pytest.mark.parametrize("with_ppm", [True, False])
def test_v5_outputs_byte_identical(with_ppm):
    """configs/va_score.yaml and every scorer output equal casmi-code v5 bit for bit."""
    from pandas.testing import assert_frame_equal

    v5 = _v5_module()
    p = paths.CONFIGS / "va_score.yaml"
    assert _sha(p) == V5_YAML_SHA
    cn, co = vs.VAScoreConfig.load(p), v5.VAScoreConfig.load(p)
    assert cn.one_flag is False and cn.min_seeds == co.min_seeds
    pub = np.arange(50, dtype=np.float64) * 3.0
    new = vs.VAScorer(_StubModel(), cn, seed_pubmed=pub)
    old = v5.VAScorer(_StubModel(), co, seed_pubmed=pub)
    W = _random_windows()
    rng = np.random.default_rng(1)
    for m, w in W.groupby("molecule_id", sort=True):
        w = w.drop(columns=["molecule_id"]) if with_ppm else w.drop(columns=["molecule_id", "ppm"])
        if m != "M5":                                       # M5 stays unencoded (family terms only)
            enc = (rng.normal(size=8).astype(np.float32), rng.uniform(0.01, 0.99, 4096))
            new.enc[m] = old.enc[m] = enc
        qm = 300.002
        sn, so = new.score(w, m, qm), old.score(w, m, qm)
        assert sn.tobytes() == so.tobytes()
        rn, pn = new.rank(w, m, qm)
        ro, po = old.rank(w, m, qm)
        assert_frame_equal(rn, ro, check_exact=True)
        assert pn == po
        assert vs.va_score(w, None, scorer=new, molecule_id=m, query_mass=qm).tobytes() == \
            v5.va_score(w, None, scorer=old, molecule_id=m, query_mass=qm).tobytes()
        assert vs.calib_features(w, sn) == v5.calib_features(w, so)
    D = W.assign(tb=np.log1p(W["seed_id"]), rate=np.where(W["rule"] % 3 == 0, np.nan, 0.1),
                 enc_con=np.cos(W.index), enc_fpcos=np.sin(W.index), enc_bern=W.index % 7)
    assert_frame_equal(vs.features(D, 0.03), v5.features(D, 0.03), check_exact=True)


def test_e5_features_and_switch():
    D = pd.DataFrame({"molecule_id": ["m"] * 4, "n_seeds": [1, 2, 1, 3], "n_pairs": [1, 2, 3, 3],
                      "rate": [0.2, 0.1, np.nan, 0.3], "tb": [0.0] * 4,
                      "enc_con": [1.0, 2.0, 3.0, 4.0], "enc_fpcos": [0.0] * 4, "enc_bern": [4.0, 3.0, 2.0, 1.0]})
    F0 = vs.features(D, rate_fill=0.05)
    assert not set(vs.ONE_FEATS) & set(F0.columns)
    F = vs.features(D, rate_fill=0.05, one_flag=True)
    assert np.array_equal(F["one"], [1.0, 0.0, 1.0, 0.0])
    assert np.allclose(F["one_rate"], [0.2, 0.0, 0.05, 0.0])
    assert np.allclose(F["one_z_con"], F["z_con"] * F["one"])
    assert np.allclose(F["one_z_bern"], F["z_bern"] * F["one"]) and np.all(F["one_z_fpcos"] == 0.0)
    for c in vs.FEATS:                                    # the v5 features are unchanged by the switch
        assert np.array_equal(F[c].to_numpy(), F0[c].to_numpy())
    conf = vs.VAScoreConfig.from_dict({"weights": {"ls": 1.0, "one": -0.5, "one_rate": 2.0},
                                       "rule_np_rate": [0.1, 0.2, 0.3, 0.4, 0.5], "rate_fill": 0.05,
                                       "min_seeds": 1, "one_flag": True,
                                       "calibration": {"intercept": -1.0, "coef": {"p_soft": 2.0, "one1": -1.0}}})
    sc = vs.VAScorer(_StubModel(), conf)
    w = _window()                                         # n_seeds (5, 2, 3, 2, 1), rule 0..4
    s = sc.score(w)
    assert np.isfinite(s).all()
    assert s[4] == pytest.approx(0.0 - 0.5 + 2.0 * 0.5)  # ls 0, one -0.5, one_rate 2 x 0.5
    assert s[0] == pytest.approx(math.log(5))
    ranked, p = sc.rank(w)
    assert len(ranked) == 5 and 0.0 < p < 1.0
    x = vs.calib_features(w, s, one_flag=True)
    assert x["one1"] == 0.0 and "one1" not in vs.calib_features(w, s)


def test_load_windows_from_a_tier(tmp_path):
    from casmi import va

    mass = np.array([299.9, 300.0, 300.001, 300.0024, 300.004, 300.5])
    t = pd.DataFrame({"ik14": [f"K{i:013d}" for i in range(6)], "smiles": ["CCO"] * 6, "formula": ["C2H6O"] * 6,
                      "mono_mass": mass, "seed_id": np.arange(6), "rule": np.zeros(6, np.int16),
                      "n_seeds": [1, 1, 2, 1, 3, 1], "n_pairs": [1, 1, 2, 1, 3, 1]})
    t[t.mono_mass < 300].to_parquet(tmp_path / "mass_0290.parquet", index=False)
    t[t.mono_mass >= 300].to_parquet(tmp_path / "mass_0300.parquet", index=False)
    M = 300.0024                                          # -4..+8 ppm: mono in [M / (1 + 8e-6), M / (1 - 4e-6)]
    W = vs.load_windows(va.VATier(tmp_path), {"b": 299.9, "a": M})
    assert list(W["molecule_id"]) == ["b", "a", "a", "a"]         # 300.004 is -5.3 ppm from M: outside
    assert list(W.loc[W.molecule_id == "a", "ik14"]) == ["K0000000000001", "K0000000000002", "K0000000000003"]
    assert np.all((W["ppm"] >= -4 - 1e-9) & (W["ppm"] <= 8 + 1e-9))
    W2 = vs.load_windows(tmp_path, {"a": M}, min_seeds=2)
    assert list(W2["ik14"]) == ["K0000000000002"]
    assert len(vs.load_windows(tmp_path, {"z": 900.0})) == 0


def test_e5_config_file():
    p = paths.CONFIGS / vs.E5_CONFIG_NAME
    if not p.is_file():
        pytest.skip("configs/va_score_e5.yaml not written yet")
    c = vs.VAScoreConfig.load(p)
    assert c.one_flag and c.min_seeds == 1
    assert set(c.weights) <= set(vs.FEATS) | set(vs.ONE_FEATS) and set(vs.ONE_FEATS) <= set(c.weights)
    assert len(c.rule_np_rate) == 107
    assert set(c.calib_coef) <= {"p_soft", "ls1", "lratio", "gap", "lnw", "one1"}
    assert vs.default_config_path(vs.E5_CONFIG_NAME) == p


@pytest.mark.data("models/encoder/v1/encoder_e1_focal_con.pt", "data/processed/va/valpack/queries_np_tims.parquet",
                  "data/processed/db/va/mass_0250.parquet")
def test_v5_real_encoder_byte_identical():
    pytest.importorskip("torch")
    from pandas.testing import assert_frame_equal

    from casmi import va
    from casmi.io import mass_tables

    v5 = _v5_module()
    q = pd.read_parquet(paths.PROCESSED / "va" / "valpack" / "queries_np_tims.parquet")
    q = q[q["molecule_id"] == q["molecule_id"].iloc[0]]
    new = vs.VAScorer.from_files(paths.MODELS / "encoder" / "v1" / "encoder_e1_focal_con.pt",
                                 paths.CONFIGS / "va_score.yaml", device="cpu", n_jobs=1)
    old = v5.VAScorer(new.model, v5.VAScoreConfig.load(paths.CONFIGS / "va_score.yaml"), n_jobs=1)
    M = float(mass_tables(vs.normalise_spectra(q))[0]["M"].iloc[0])
    t = va.VATier(paths.PROCESSED / "db" / "va").window(M * (1 - 20e-6), M * (1 + 20e-6))
    if t is None or t.num_rows < 2:
        pytest.skip("empty window")
    w = t.to_pandas()
    m = str(q["molecule_id"].iloc[0])
    new.encode(q)
    old.encode(q)
    rn, pn = new.rank(w, m)
    ro, po = old.rank(w, m)
    assert_frame_equal(rn, ro, check_exact=True) and pn == po
