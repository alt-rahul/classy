"""Tests of the forward MS/MS model (casmi.fwdmodel) and its scripts (X3)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from casmi import fwdmodel as F
from casmi import paths
from casmi.config import Config

SCRIPTS = paths.ROOT / "scripts"
HAS_TORCH = importlib.util.find_spec("torch") is not None
SMALL = dict(hidden=32, n_blocks=2, n_bins=400, fp_bits=1024, meta_hidden=16)


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SCRIPTS))
    spec.loader.exec_module(mod)
    return mod


def _spec() -> F.FwdSpec:
    return F.FwdSpec.from_config(Config(), **SMALL)


def _frame(n: int = 3, mol: str = "m0") -> pd.DataFrame:
    rng = np.random.default_rng(1)
    rows = []
    for k in range(n):
        mz = np.sort(rng.uniform(40, 170, 12))
        rows.append({"molecule_id": mol, "ms2_mzs": mz.tolist(),
                     "ms2_normalized_intensities": rng.uniform(0.01, 1, 12).tolist(),
                     "precursor_mz": 181.0707, "adduct": "[M+H]+",
                     "ionization_mode": "positive", "collision_energy_ev": [20.0 * (k + 1)],
                     "instrument_type": "timsTOF", "base_peak_intensity": 1e5})
    return pd.DataFrame(rows)


def test_struct_features_layout():
    sf = F.struct_features(["CCO", "not a smiles", None, "c1ccccc1O"], spec=_spec())
    assert sf.ok.tolist() == [True, False, False, True]
    assert len(sf.off) == 5 and sf.off[0] == 0 and sf.off[-1] == len(sf.idx) == len(sf.val)
    assert np.diff(sf.off)[1] == 0 and np.diff(sf.off)[2] == 0
    assert sf.idx.max() < 1024 and (sf.val > 0).all()
    d = dict(zip(F.DESC_FIELDS, sf.desc[0]))
    assert d["C/50"] == pytest.approx(2 / 50) and d["H/100"] == pytest.approx(6 / 100)
    assert d["O/20"] == pytest.approx(1 / 20)
    assert d["mono_mass/1000"] == pytest.approx(0.046042, abs=1e-5)
    t = sf.take(np.array([3, 0]))
    assert t.ok.tolist() == [True, True]
    assert np.array_equal(t.idx[t.off[1]:t.off[2]], sf.idx[sf.off[0]:sf.off[1]])
    both = F.StructFeats.concat([sf, t])
    assert len(both) == 6 and both.off[-1] == len(both.idx)


def test_meta_matrix_one_hots():
    m = F.meta_matrix(np.array([0, 6, 10]), np.array([1, -1, 1]), np.array([20.0, np.nan, 40]),
                      np.array([1, 0, 3]), np.array([0, 1, 3]), np.array([181.07, 179.05, 300]))
    f = {k: i for i, k in enumerate(F.META_FIELDS)}
    assert m.shape == (3, len(F.META_FIELDS)) == (3, 20)
    assert m[0, f["adduct=[M+H]+"]] == 1 and m[1, f["adduct=[M-H]-"]] == 1
    assert m[2, f["adduct=other"]] == 1
    assert m[:, f["positive"]].tolist() == [1, 0, 1]
    assert m[1, f["ce_missing"]] == 1 and m[0, f["ce"]] == pytest.approx(0.2)
    assert m[2, f["ce_merged"]] == 1
    assert m[1, f["inst=qtof"]] == 1 and m[2, f["inst=other"]] == 1
    assert m[:, 0:11].sum(1).tolist() == [1, 1, 1]


def test_bin_spectra_defect_and_norm():
    mz = np.array([43.0178, 43.0542, 91.0542, 120.0])
    it = np.array([1.0, 1.0, 0.25, 0.0])
    Q, D = F.bin_spectra(mz, it, np.array([0, 4]), 200, 1.0005)
    nz = np.flatnonzero(Q[0])
    assert nz.tolist() == [43, 91]
    assert np.linalg.norm(Q[0]) == pytest.approx(1.0)
    # bin 43 holds two equal peaks: sqrt(2) vs sqrt(0.25)
    assert Q[0, 43] / Q[0, 91] == pytest.approx(np.sqrt(2) / 0.5)
    exp43 = np.mean([43.0178 / 1.0005 - 43, 43.0542 / 1.0005 - 43])
    assert D[0, 43] == pytest.approx(exp43, abs=1e-6)
    assert D[0, 91] == pytest.approx(91.0542 / 1.0005 - 91, abs=1e-6)


def test_combine_heads_masks_above_precursor():
    spec = _spec()
    out = np.ones((2, 5 * spec.n_bins), np.float32)
    I, D = F.combine_heads(out, np.array([100.05, 250.1]), spec)
    assert (I[0, 101:] == 0).all() and (I[0, :100] > 0).all()
    assert (I[1, 251:] == 0).all() and I[1, 250] > 0


def test_similarity_properties():
    rng = np.random.default_rng(0)
    I = np.abs(rng.normal(size=(3, 50))).astype(np.float32)
    D = rng.normal(0, 0.05, size=(3, 50)).astype(np.float32)
    s = F.similarity(I, D, I, D, (0.0, 0.01))
    assert np.allclose(s, 1.0, atol=1e-5)
    s2 = F.similarity(I, D, I, D + 0.02, (0.0, 0.01))
    assert np.allclose(s2[:, 0], 1.0, atol=1e-5) and (s2[:, 1] < 0.5).all()
    z = F.similarity(np.zeros((1, 50), np.float32), D[:1], I[:1], D[:1])
    assert z[0, 0] == 0


@pytest.mark.skipif(not HAS_TORCH, reason="torch not installed")
def test_numpy_forward_matches_torch():
    import torch

    spec = _spec()
    p = F.random_params(spec, 3)
    sf = F.struct_features(["CCO", "CC(=O)Nc1ccc(O)cc1", "OCC1OC(O)C(O)C(O)C1O"], spec=spec)
    rows = np.array([0, 1, 2, 1])
    prec = np.array([47.05, 152.07, 203.05, 150.06])
    meta = F.meta_matrix(np.array([0, 0, 4, 6]), np.array([1, 1, 1, -1]),
                         np.array([20, 40, np.nan, 60]), np.array([1, 1, 0, 2]),
                         np.array([0, 1, 2, 0]), prec)
    I, D = F.forward_numpy(p, spec, sf, rows, meta, prec)
    net = F._torch_net(spec, p)
    net.eval()
    with torch.no_grad():
        It, Dt = net(*F._torch_batch(sf, rows, meta, prec, "cpu"))
    assert np.allclose(I, It.numpy(), atol=1e-4)
    assert np.allclose(D, Dt.numpy(), atol=1e-5)


@pytest.mark.skipif(not HAS_TORCH, reason="torch not installed")
def test_train_export_load_and_score(tmp_path: Path):
    mod = _script("train_fwdmodel")
    path = mod.main(["--synthetic", "--arm", "tiny", "--device", "cpu", "--max-steps", "40",
                     "--out", str(tmp_path / "m")])
    assert (tmp_path / "m" / "train_log.csv").exists()
    model = F.FwdModel.load(path, device="cpu")
    assert model.spec.n_bins == 400 and model.info["arm"] == "tiny"
    cands = ["OCC1OC(O)C(O)C(O)C1O", "CC(C)(C)c1ccccc1", "nonsense"]
    df = _frame(3)
    s = F.score(cands, df, model=model)
    assert s.shape == (3,) and np.isfinite(s[:2]).all() and np.isnan(s[2])
    # list scoring of two molecules gives the same numbers as per-molecule scoring
    spectra = pd.concat([df, _frame(2, "m1")], ignore_index=True)
    lists = pd.DataFrame({"molecule_id": ["m0"] * 3 + ["m1", "m9"],
                          "smiles": cands + [cands[0], cands[0]]})
    got = F.score_lists(lists, spectra, model=model)
    assert np.allclose(got[:3][:2], s[:2], atol=1e-5) and np.isnan(got[2]) and np.isnan(got[4])
    s1 = F.score([cands[0]], _frame(2, "m1"), model=model)
    assert got[3] == pytest.approx(float(s1[0]), abs=1e-5)
    # dict input and a zero time budget
    q = [{"mz": [50.0, 80.0], "intensity": [1.0, 0.5], "precursor_mz": 181.07,
          "adduct": "[M+H]+", "collision_energy": 40.0}]
    assert np.isfinite(F.score(cands[:1], q, model=model)).all()
    assert np.isnan(F.score_lists(lists, spectra, model=model, time_budget_s=1e-9)).all()


def test_sampling_weights_shares():
    cfg = Config().replace(fwd_train_lib_shares=(("a", 0.75), ("b", 0.25)), fwd_train_np_boost=1.0)
    lib = np.array([0, 0, 0, 1, 1, 2])
    st = np.array([0, 0, 1, 2, 3, 4])
    w = F.sampling_weights(lib, st, ["a", "b", "c"], np.zeros(5, bool), cfg)
    assert w.sum() == pytest.approx(1.0)
    assert w[:3].sum() == pytest.approx(0.75) and w[3:5].sum() == pytest.approx(0.25)
    assert w[5] == 0
    # structure 0 has two spectra: each gets 1/sqrt(2) of structure 1's single spectrum
    assert w[0] / w[2] == pytest.approx(1 / np.sqrt(2))


def test_eval_report_helpers():
    ev = _script("eval_fwdmodel")
    rows = []
    for m in range(6):
        for r in range(1, 6):
            truth_rank = 1 + (m % 3)
            rows.append({"molecule_id": f"M{m}", "rank": r, "is_truth": r == truth_rank,
                         "score": -float(r), "fold": m % 2, "mkey": f"K{m}",
                         "fwd": 1.0 if r == truth_rank else 0.1 * r})
    d = pd.DataFrame(rows)
    base = ev.list_ranks(d, -d["rank"].to_numpy(float))
    assert base["rank"].tolist() == [1, 2, 3, 1, 2, 3]
    rep = ev.cell_report(d, "fwd", np.ones(len(d)))
    assert rep["fwd_alone"]["mrr"] == pytest.approx(1.0)
    assert rep["base_mrr"] == pytest.approx((1 + 0.5 + 1 / 3) / 3)
    assert rep["rrf"]["d_mrr"] > 0
    assert rep["rrf_lock1"]["leaders_changed"] == 0
    assert rep["r8+w*z_cf"]["mrr"] >= rep["base_mrr"]
    iso = pd.DataFrame({"set": "S", "molecule_id": ["a"] * 3 + ["b"] * 3,
                        "is_truth": [True, False, False] * 2, "frag_score": [3, 1, 2, 0, 1, 2],
                        "enc_cos": [1, 0, 0, 1, 0, 0], "enc_ll": 0.0, "score": 0.0,
                        "fwd_x": [1, 0, 0, 1, 2, 0]})
    rep = ev.iso_report(iso, ["fwd_x"])["S"]
    assert rep["frag_score"]["auc"] == pytest.approx(0.5) and rep["frag_score"]["top1"] == 0.5
    assert rep["fwd_x"]["auc"] == pytest.approx(0.75)
