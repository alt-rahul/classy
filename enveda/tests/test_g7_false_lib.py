"""G7 false-library-hit study: the pre-registered constants and the rule logic (no data needed)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import g7_false_lib as g  # noqa: E402


def _row(**kw):
    base = dict(kind="F", bank="np", lib=0.9, same=1, lead_mem=1, r2_mem=0, n_cov=6, n_up=6, fused=1.2, rank=2)
    base.update(kw)
    return base


def test_preregistered_constants_match_doc():
    doc = (ROOT / "docs" / "G7_FALSE_LIB.md").read_text()
    assert g.LIB_GATE == 0.825 and "0.825" in doc
    assert (g.S_F, g.S_T) == (0.085, 0.165) and "s_F = 0.085" in doc and "s_T = 0.165" in doc
    assert (g.N_BOOT, g.SEED) == (5000, 0) and "5,000 draws, seed 0" in doc
    fam = g.rule_family()
    assert len(fam) == 14 and "= 14" in doc
    assert len({r["name"] for r in fam}) == 14
    assert {r["fused"] for r in fam if r["fused"] is not None} == {0.0, 0.5, 1.0}


def test_split_is_deterministic():
    assert g.split_of("m_007b8d") == g.split_of("m_007b8d")
    assert {g.split_of(f"m_{i:06x}") for i in range(50)} == {0, 1}


def test_gate_formula_and_membership():
    fam = {r["name"]: r for r in g.rule_family()}
    d = pd.DataFrame([
        _row(),                                   # 0 fires everywhere
        _row(lib=0.80),                           # 1 below the library gate: never
        _row(same=0),                             # 2 other formula: never
        _row(kind="T", rank=1, lib=1.0),          # 3 a true hit passes the gate by definition
        _row(lead_mem=0),                         # 4 leader not a library member: blocked by c_mem only
        _row(r2_mem=1),                           # 5 rank 2 a member: blocked by c_mem only
    ])
    assert g.fires(fam["same"], d).tolist() == [True, False, False, True, True, True]
    assert g.fires(fam["same+mem"], d).tolist() == [True, False, False, True, False, False]


def test_agreement_and_fused():
    fam = {r["name"]: r for r in g.rule_family()}
    d = pd.DataFrame([
        _row(n_cov=6, n_up=6, fused=0.2),
        _row(n_cov=6, n_up=5, fused=0.2),         # all but one
        _row(n_cov=4, n_up=3, fused=0.6),         # negative-only list: 3 of 4 neural scorers
        _row(n_cov=3, n_up=3, fused=2.0),         # fewer than 4 scorers: never
        _row(n_cov=6, n_up=6, fused=-0.1),
    ])
    assert g.fires(fam["same+agree_all+fused>=0.0"], d).tolist() == [True, False, False, False, False]
    assert g.fires(fam["same+agree_m1+fused>=0.0"], d).tolist() == [True, True, True, False, False]
    assert g.fires(fam["same+agree_m1+fused>=0.5"], d).tolist() == [False, False, True, False, False]


def test_drr_signs():
    d = pd.DataFrame([_row(rank=2), _row(rank=1), _row(rank=5), _row(rank=0), _row(kind="T", rank=1, lib=1.0)])
    out = g.drr(d, np.array([True] * 5))
    assert out.tolist() == [0.5, -0.5, 0.0, 0.0, -0.5]
    assert g.drr(d, np.array([False] * 5)).tolist() == [0.0] * 5


def test_expected_effect_uses_worse_true_bank():
    fam = {r["name"]: r for r in g.rule_family()}
    rows = [_row(rank=2)] + [_row(rank=0)] * 3
    rows += [_row(kind="T", bank="np", rank=1, lib=1.0, n_up=0)] * 4
    rows += [_row(kind="T", bank="v1", rank=1, lib=1.0)] + [_row(kind="T", bank="v1", rank=1, lib=1.0, n_up=0)] * 3
    r = g.evaluate(fam["same+agree_all+fused>=0.0"], pd.DataFrame(rows), boot=False)
    assert r["F_promote"] == 1 and r["T"]["np"]["fire"] == 0 and r["T"]["v1"]["fire"] == 1
    assert r["T_worst_bank"] == "v1"
    assert abs(r["E"] - (g.S_F * 0.5 / 4 + g.S_T * (-0.5 / 4))) < 1e-12
