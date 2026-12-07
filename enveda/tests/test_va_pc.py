"""Tests for casmi.va_pc (VA-PC offline test): targeted rule selection, the targeted
``va.seed_products`` call, the enumeration worker and per-molecule window rows with masking."""

from __future__ import annotations

import numpy as np
import pandas as pd

from casmi import va
from casmi import va_pc as vp
from casmi.metric import ik14

ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
SALICYLIC = "O=C(O)c1ccccc1O"


def test_merge_and_in_intervals():
    L, H = vp.merge_intervals(np.array([5.0, 1.0, 2.0, 10.0]), np.array([6.0, 3.0, 4.0, 11.0]))
    assert L.tolist() == [1.0, 5.0, 10.0] and H.tolist() == [4.0, 6.0, 11.0]
    assert vp.in_intervals(np.array([0.5, 1.0, 3.5, 4.5, 6.0, 10.5, 12.0]), L, H).tolist() == \
        [False, True, True, False, True, True, False]
    assert vp.in_intervals(np.array([1.0]), np.zeros(0), np.zeros(0)).tolist() == [False]


def test_window_bounds_match_ppm_definition():
    lo, hi = vp.window_bounds(np.array([400.0]), -4.0, 8.0)
    for m, ppm in ((lo[0], 8.0), (hi[0], -4.0)):
        assert abs((400.0 - m) / m * 1e6 - ppm) < 1e-6


def test_targeted_codes_selects_rules_by_product_mass():
    dm = np.array([10.0, 20.0, 30.0])
    out = vp.targeted_codes(np.array([100.0, 105.0, 200.0]), np.array([119.9, 134.9]), np.array([120.1, 135.1]), dm)
    assert out == {0: [1], 1: [2]}
    assert vp.targeted_codes(np.array([1.0]), np.array([500.0]), np.array([501.0]), dm) == {}


def test_seed_products_codes_subset_of_full():
    full, _, _ = va.seed_products(ASPIRIN)
    by = {p[0]: set(int(c) for c in p[6].split(";")) for p in full}
    code = next(iter(sorted(by[ik14(SALICYLIC)])))
    part, per_rule, cut = va.seed_products(ASPIRIN, codes=[code])
    assert not cut and set(per_rule) <= {code}
    want = {k for k, cs in by.items() if code in cs}
    assert {p[0] for p in part} == want
    assert all(p[4] == code and p[5] == 1 for p in part)
    assert va.seed_products(ASPIRIN, codes=[])[0] == []


def test_enum_chunk_keeps_pubchem_products_with_flags():
    full, _, _ = va.seed_products(ASPIRIN)
    sal = ik14(SALICYLIC)
    codes = sorted({int(c) for p in full for c in p[6].split(";")})
    other = next(p[0] for p in full if p[0] != sal)
    vp.init_keys(va.sorted_keys(va.ik14_keys([sal, other])), va.sorted_keys(va.ik14_keys([other])),
                 va.sorted_keys(va.ik14_keys([])))
    res = vp.enum_chunk([(7, ASPIRIN, codes)])
    df = vp.rows_frame(res["rows"])
    assert set(df["ik14"]) == {sal, other}
    assert df.set_index("ik14").loc[other, "in_np"] and not df.set_index("ik14").loc[sal, "in_np"]
    assert (df["seed_id"] == 7).all() and res["stats"]["pc"] == 2 and res["stats"]["pairs"] == len(codes)


def _pc_frame():
    return pd.DataFrame({
        "seed_id": [1, 2, 3, 1, 4, 5],
        "ik14": ["AAAAAAAAAAAAAA", "AAAAAAAAAAAAAA", "AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB", "CCCCCCCCCCCCCC",
                 "DDDDDDDDDDDDDD"],
        "smiles": ["CCO"] * 3 + ["CCN", "CCC", "CCS"], "formula": ["C2H6O"] * 6,
        "mono_mass": [300.0, 300.0, 300.0, 300.001, 300.0, 300.0],
        "rule": [3, 5, 1, 2, 0, 0], "n_rules": [1, 2, 1, 1, 1, 1],
        "in_np": [False, False, False, False, True, False], "in_train": [False, False, False, False, False, True]})


def test_window_rows_masked_counts_and_preferred_seed():
    P = _pc_frame()
    Q = pd.DataFrame({"molecule_id": ["m1", "m2"], "q_sim": [300.0, 300.0]})
    pri = np.array([0, 5, 1, 9, 0, 0])
    R = vp.window_rows(P, Q, {"m1": [2], "m2": []}, pri, {"m2": {"DDDDDDDDDDDDDD"}})
    r1 = R[(R["molecule_id"] == "m1")].set_index("ik14")
    assert set(r1.index) == {"AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB"}       # NP-tier and train rows dropped
    a = r1.loc["AAAAAAAAAAAAAA"]
    assert (a.n_seeds, a.n_pairs, a.n_seeds_m, a.n_pairs_m) == (3, 4, 2, 2)
    assert a.seed_id == 1 and a.rule == 3                               # lowest priority among allowed seeds
    r2 = R[(R["molecule_id"] == "m2")].set_index("ik14")
    assert (r2.loc["AAAAAAAAAAAAAA", "seed_id"], r2.loc["AAAAAAAAAAAAAA", "rule"]) == (2, 5)
    assert r2.loc["AAAAAAAAAAAAAA", "n_seeds_m"] == 3
    assert r2.loc["DDDDDDDDDDDDDD", "is_truth"]                         # own truth key kept although train
    assert not r1["is_truth"].any()
    # the 300.001 row sits at (300 - 300.001) / 300.001 x 1e6 = -3.3 ppm: outside a [-3, 8] window
    R2 = vp.window_rows(P, Q.iloc[:1], {"m1": []}, pri, None, lo_ppm=-3.0, hi_ppm=8.0)
    assert "BBBBBBBBBBBBBB" not in set(R2["ik14"])


def test_window_rows_drop_only_and_all_masked():
    P = _pc_frame()
    Q = pd.DataFrame({"molecule_id": ["m1"], "q_sim": [300.0]})
    pri = np.zeros(6, np.int64)
    R = vp.window_rows(P, Q, {"m1": [1, 2, 3]}, pri, None, drop_only=[1])
    r = R.set_index("ik14")
    assert "BBBBBBBBBBBBBB" not in r.index                              # made only by a drop_only seed
    assert r.loc["AAAAAAAAAAAAAA", "n_seeds_m"] == 0 and r.loc["AAAAAAAAAAAAAA", "n_seeds"] == 3
    assert vp.window_rows(P.iloc[:0], Q, {}, pri).empty
