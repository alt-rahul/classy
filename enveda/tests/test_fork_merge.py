"""Offline tests for the Track A2 fork-merge helpers (scripts/fork_merge_plugin.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import fork_merge_plugin as fmp  # noqa: E402


def _key(s: str) -> str:
    return s.upper()   # stand-in metric key: case-insensitive duplicates


def test_merge_keeps_rank1_and_inserts_at_start():
    fork = ["A", "B", "C", "D"]
    ours = ["x", "a", "y", "z"]
    out = fmp.merge_lists(fork, ours, 2, _key, start=2)
    assert out == ["A", "x", "y", "B", "C", "D"]          # "a" is the fork's rank 1: skipped
    out = fmp.merge_lists(fork, ours, 2, _key, start=3)
    assert out == ["A", "B", "x", "y", "C", "D"]
    assert fmp.merge_lists(fork, ours, 0, _key) == fork
    assert fmp.merge_lists([], ours, 3, _key) == []


def test_merge_dedups_and_caps():
    fork = [f"F{i}" for i in range(25)]
    ours = ["f3", "N1", "N2", "f7"]
    out = fmp.merge_lists(fork, ours, 4, _key, start=2, top_k=25)
    assert out[0] == "F0" and out[1:3] == ["f3", "N1"] and len(out) == 25
    assert len({_key(s) for s in out}) == 25               # one entry per key
    assert "F3" not in out and "F7" not in out             # our copy replaced the fork's
    # None keys fall back to the SMILES string
    out = fmp.merge_lists(["A", "B"], ["B", "Q"], 2, lambda s: None)
    assert out == ["A", "B", "Q"]


def test_features_sorted_gap_and_dedup():
    df = pd.DataFrame({"molecule_id": ["m1"] * 3 + ["m2"],
                       "ik14": ["K1", "K1", "K2", "K9"],
                       "score": [3.0, 2.9, 1.0, 0.5],
                       "tier": ["lib", "np", "pubchem", "np"],
                       "is_lib": [True, False, False, False],
                       "in_np": [True, True, False, True],
                       "lib_best_cos": [0.8, np.nan, np.nan, np.nan]})
    f = fmp.features_sorted(df).set_index("molecule_id")
    assert f.loc["m1", "gap"] == 2.0 and f.loc["m1", "src_lib"] == 1.0
    assert f.loc["m1", "cos1"] == 0.8 and f.loc["m1", "lib_best"] == 0.8
    assert f.loc["m2", "gap"] == fmp.GAP_NONE and f.loc["m2", "src_np"] == 1.0
    assert set(fmp.FEATURES) <= set(f.columns)


def test_confidence_is_logistic():
    feats = pd.DataFrame({c: [0.0, 1.0] for c in fmp.FEATURES})
    model = {"features": list(fmp.FEATURES), "mean": [0.0] * 7, "scale": [1.0] * 7,
             "coef": [1.0] + [0.0] * 6, "intercept": 0.0}
    p = fmp.confidence(feats, model)
    assert np.allclose(p, [0.5, 1 / (1 + np.exp(-1))])
    assert np.isnan(fmp.confidence(feats, None)).all()


def test_fork_groups(tmp_path):
    work = tmp_path
    sub = pd.DataFrame({"molecule_id": ["a", "b", "c", "d", "e"],
                        "smiles": ["A1;A2", "B1;B2", "C1;C2", "D1;D2", "E1;E2"]})
    sub.to_csv(work / "submission.csv", index=False)
    pre = sub.copy()
    pre.loc[pre.molecule_id == "b", "smiles"] = "BX;B1"     # ExtLib moved b's rank 1
    pre.to_csv(work / "submission_pre_apex_extlib.csv", index=False)
    sub.to_csv(work / "submission_pre_uniq.csv", index=False)
    sub.to_csv(work / "submission_before_vt.csv", index=False)
    ev = pd.DataFrame({"molecule_id": ["a", "b", "c", "d", "e"],
                       "smiles": ["A1", "B1", "C1", "D1", "E1"],
                       "library_max": [0.5, 0.95, 0.95, 0.85, 0.3],
                       "main_rank": [1, 1, 1, 0, 1], "engine2_rank": [0, 0, 0, 0, 0],
                       "pubchem_rank": [0, 0, 0, 1, 0]})
    ev.to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    test = pd.DataFrame({"molecule_id": ["a", "b", "c", "d", "e", "e"],
                         "ionization_mode": ["positive"] * 5 + ["negative"]})
    test.to_parquet(work / "test.parquet", index=False)
    g = fmp.fork_groups(str(work), str(work / "test.parquet")).set_index("molecule_id")
    assert g["group"].to_dict() == {"a": "weak", "b": "ext", "c": "lib_hi", "d": "lib_mid",
                                    "e": "neg"}
    assert g.loc["d", "rank1_channel"] == "pubchem" and g.loc["a", "rank1_channel"] == "main"
    (work / "frozen_candidate_evidence.parquet").unlink()
    g = fmp.fork_groups(str(work), str(work / "test.parquet"))
    assert set(g["group"]) == {"unknown"}
