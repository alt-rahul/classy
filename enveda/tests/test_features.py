"""Tests for casmi.features (R5): shortlist, normalisations, feature groups, store layout."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from casmi import features
from casmi.config import Config

CFG = Config()


def _pool(n_pc: int = 20) -> pd.DataFrame:
    rows = []
    for m in ("A", "B"):
        rows.append({"molecule_id": m, "ik14": f"{m}LIB", "tier": "lib", "is_lib": True, "in_np": True,
                     "smiles": "CCO", "formula": "C2H6O"})
        rows.append({"molecule_id": m, "ik14": f"{m}NP", "tier": "np", "in_np": True,
                     "smiles": "CCO", "formula": "C2H6O"})
        rows.append({"molecule_id": m, "ik14": f"{m}VA", "tier": "va", "in_np": False,
                     "smiles": "CCO", "formula": "C2H6O"})
        for i in range(n_pc):
            rows.append({"molecule_id": m, "ik14": f"{m}PC{i:03d}", "tier": "pubchem", "in_np": False,
                         "smiles": "CCO", "formula": "C2H6O" if i % 2 else "C3H8O"})
    df = pd.DataFrame(rows)
    rng = np.random.default_rng(0)
    df["doc"] = rng.random(len(df))
    df["an1_tan_max"] = rng.random(len(df))
    df["an1_tan_wmean"] = rng.random(len(df))
    df["an1_tan_wmax"] = rng.random(len(df))
    df["enc_cos"] = np.nan
    df["enc_ll"] = np.nan
    df["fm_rank"] = np.where(df["formula"] == "C2H6O", 1.0, 2.0)
    df["fm_gap"] = np.where(df["formula"] == "C2H6O", 0.0, -0.5)
    return df


def test_shortlist_keeps_every_non_pubchem_row_and_caps_pubchem():
    df = _pool(20)
    cfg = CFG.replace(r5_pc_keep=("doc:3", "an1_max:2"), r5_formula_top=1, r5_formula_gap=0.0)
    keep, flags = features.shortlist_mask(df, cfg)
    pc = df["tier"].to_numpy() == "pubchem"
    assert keep[~pc].all()
    assert (flags[~pc] & (1 << features.KEEP_BIT)).all()
    for m in ("A", "B"):
        sel = pc & (df["molecule_id"].to_numpy() == m)
        assert 3 <= keep[sel].sum() <= 5
        # the top 3 by doc are kept with bit 0
        top = df[sel].sort_values("doc", ascending=False).index[:3]
        assert (flags[top] & 1).all()


def test_shortlist_prior_fm_restricts_to_top_formula_group():
    df = _pool(20)
    cfg = CFG.replace(r5_pc_keep=("prior_fm:4",), r5_formula_top=1, r5_formula_gap=0.0)
    keep, _ = features.shortlist_mask(df, cfg)
    pc = df["tier"].to_numpy() == "pubchem"
    assert set(df.loc[keep & pc, "formula"]) == {"C2H6O"}


def test_shortlist_rejects_unknown_criterion():
    with pytest.raises(ValueError):
        features.parse_keep(["library:10"])


def test_within_group_z_rank_gap():
    x = np.array([1.0, 3.0, 2.0, np.nan, 5.0, 5.0])
    g = np.array([0, 0, 0, 0, 1, 1])
    z, r, gap = features.within_group(x, g)
    assert list(r[:3]) == [3.0, 1.0, 2.0]
    assert np.isnan(r[3]) and np.isnan(z[3])
    assert list(gap[:3]) == [-2.0, 0.0, -1.0]
    assert list(r[4:]) == [1.0, 1.0] and list(z[4:]) == [0.0, 0.0]


def test_feature_groups_are_disjoint_enough_and_known():
    g = features.group_features()
    assert set(g) == {"b1", "priors", "formula", "fragments", "analogs", "encoder", "context"}
    cols = features.feature_columns(list(g))
    assert len(cols) == len(set(cols))
    # new LIB sources (external libraries) are picked up by prefix when available
    av = cols + ["lib_ext_cos", "ext_best_cos", "unrelated"]
    out = features.feature_columns(["b1"], av)
    assert "lib_ext_cos" in out and "ext_best_cos" in out and "unrelated" not in out


def test_doc_prior_monotone_and_missing_as_zero():
    a = pd.DataFrame({"sid_count": [0, 10, None], "pmid_count": [0, 0, 5], "synonym_count": [1, 1, 1]})
    d = features.doc_prior(a)
    assert d[1] > d[0] and d[2] > d[0]


def test_store_roundtrip(tmp_path):
    st = features.FeatureStore(tmp_path)
    st.begin("NP-TIMS", "C2-NP", {"A": frozenset({"ANP"})})
    pool = _pool(3).assign(score=np.arange(len(_pool(3)), dtype=float), source_rank=0, abs_ppm_err=0.0)
    st.capture(pool, None, CFG)
    out = st.close()
    assert len(out) == 1
    t = features.load_tables(tmp_path)
    assert t["is_truth"].sum() == 1 and t.loc[t["is_truth"], "ik14"].item() == "ANP"
    assert t["doc"].dtype == np.float32
    t2 = features.load_tables(tmp_path, columns=["molecule_id", "doc", "missing_col"])
    assert t2["missing_col"].isna().all()


def test_encoder_scores_match_encoder_model_score(monkeypatch):
    from types import SimpleNamespace

    from casmi import encoder

    rng = np.random.default_rng(1)
    n_bits = 4096
    proba = {m: rng.uniform(0.001, 0.999, n_bits) for m in ("A", "B")}
    fake = SimpleNamespace(spec=SimpleNamespace(n_bits=n_bits))
    fake.encode_frame = lambda df, cfg, mols: {"molecule_id": np.array(["A", "B"]), "z": np.zeros((2, 4)),
                                               "proba": np.stack([proba["A"], proba["B"]])}
    monkeypatch.setattr(encoder, "get_model", lambda cfg: fake)
    bits = (rng.random((6, n_bits)) < 0.02)
    packed = np.packbits(bits, axis=1)
    mids = np.array(["A", "A", "B", "B", "B", "C"], dtype=object)
    cfg = CFG.replace(enc_model_path="x.pt")
    out = features.encoder_scores(pd.DataFrame(), pd.DataFrame(), mids, packed, cfg)
    for i, m in enumerate(mids):
        if m == "C":
            assert np.isnan(out["enc_cos"][i])
            continue
        ref = encoder.EncoderModel.score(fake, np.zeros(4, np.float32), proba[m], packed[i:i + 1], cfg, cand_emb=np.zeros((1, 4)))
        assert np.isclose(out["enc_cos"][i], ref["fpcos"][0])
        assert np.isclose(out["enc_ll"][i], ref["bern"][0])
