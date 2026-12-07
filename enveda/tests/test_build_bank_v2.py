"""Bank v2 (scripts/build_bank_v2.py: selection, shards, ids, the built shards) and the bank notebook wrapper
(scripts/make_rrf_bank_v2.py: slug mapping, pass-through to make_rrf_bank.main)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_bank_v2 as b2  # noqa: E402

BANK2 = ROOT / "data" / "processed" / "bank_v2"


def _mol(n_np: int, n_core: int, n_two: int, n_one: int) -> pd.DataFrame:
    rows = []
    for kind, k in (("np", n_np), ("core", n_core), ("two", n_two), ("one", n_one)):
        for i in range(k):
            rows.append({"mkey": f"{kind.upper():<4}{i:010d}".replace(" ", "X"), "np_like": kind == "np",
                         "np_score": float(i % 7) - 3.0, "mono_mass": 200.0 + 37.0 * (i % 9),
                         "n_core": 2 if kind == "core" else 0,
                         "n_available": 1 if kind == "one" else 3})
    return pd.DataFrame(rows)


def test_select_np_first_then_tiers():
    mol = _mol(5, 30, 20, 10)
    sel, info = b2.select(mol, 40)
    assert len(sel) == 40 and list(sel["order"]) == list(range(40))
    assert sel["np_like"].iloc[:5].all() and not sel["np_like"].iloc[5:].any()
    assert list(sel["tier"]) == sorted(sel["tier"])          # NP-like, then core >= 2, then >= 2 spectra, then 1
    assert (sel["tier"] == 1).sum() == 30 and (sel["tier"] == 2).sum() == 5 and (sel["tier"] == 3).sum() == 0
    assert info["np_like"] == {"available": 5, "chosen": 5}
    sel_all, _ = b2.select(mol, 1200)
    assert len(sel_all) == len(mol) and sel_all["mkey"].is_unique
    again, _ = b2.select(mol.sample(frac=1.0, random_state=3), 40)
    assert list(again["mkey"]) == list(sel["mkey"])           # deterministic, input order does not matter


def test_select_mass_bins_equal_quota():
    mol = _mol(0, 90, 0, 0)
    sel, info = b2.select(mol, 20)
    chosen = [v["chosen"] for v in info["core>=2"].values()]
    assert sum(chosen) == 20 and max(chosen) - min(chosen) <= 1


def test_assign_shards():
    for n, k in ((1200, 3), (400, 1), (385, 1), (401, 2), (800, 2), (1500, 3)):
        s = b2.assign_shards(n, 400, 3)
        assert len(s) == n and s.max() == k and s.min() == 1
        counts = np.bincount(s)[1:]
        assert counts.max() - counts.min() <= 1
    assert b2.shard_name(2) == "casmi-bank-v2-s2"


def test_new_id_avoids_used():
    used = {"m_" + b2._hex("K", 6, "mol", "0")}
    x = b2.new_id("K", "m_", 6, "mol", used)
    assert x != "m_" + b2._hex("K", 6, "mol", "0") and x in used and len(x) == 8
    assert b2.new_id("K2", "s_", 8, "spec", set()) == "s_" + b2._hex("K2", 8, "spec", "0")


def test_commands_text_mentions_every_shard():
    txt = b2.commands_text(["casmi-bank-v2-s1", "casmi-bank-v2-s2"])
    for s in ("casmi-bank-v2-s1", "casmi-bank-v2-s2"):
        assert f"kaggle_publish.py --name {s}" in txt and f"make_rrf_bank_v2.py push --dataset {s}" in txt
    assert "bank_truth_s2.parquet" in txt and chr(0x2014) not in txt


def test_wrapper_bank_entry():
    import make_rrf_bank_v2 as w
    key, e = w.bank_entry("casmi-bank-v2-s1")
    assert key == "v2-s1"
    assert e == {"slug": "casmi26-0527-bank-v2-s1", "title": "CASMI26 0527 bank v2 s1",
                 "dataset": "ograhulrajkumar/casmi-bank-v2-s1"}
    assert w.bank_entry("someone/casmi-bank-v2-s3")[1]["dataset"] == "someone/casmi-bank-v2-s3"
    for bad in ("casmi-bank-", "bank-v2-s1", "casmi-bank-V2", "casmi-bank-v2_s1"):
        with pytest.raises(ValueError):
            w.bank_entry(bad)


def test_wrapper_passes_through(monkeypatch):
    import make_rrf as mr
    import make_rrf_bank as mrb
    import make_rrf_bank_v2 as w
    seen = {}
    monkeypatch.setattr(mrb, "main", lambda argv: seen.setdefault("argv", argv) and 0)
    monkeypatch.setattr(mrb, "BANKS", dict(mrb.BANKS))
    monkeypatch.setattr(mr, "OWN_SLUGS", set(mr.OWN_SLUGS))
    w.main(["push", "--dataset", "casmi-bank-v2-s2", "--wait", "--fetch"])
    assert seen["argv"] == ["push", "--wait", "--fetch", "--bank", "v2-s2"]
    assert mrb.BANKS["v2-s2"]["slug"] == "casmi26-0527-bank-v2-s2" and "casmi26-0527-bank-v2-s2" in mr.OWN_SLUGS
    assert mrb.BANKS["v1"]["dataset"] == "ograhulrajkumar/casmi-bank-v1"          # v1 untouched
    with pytest.raises(SystemExit):
        w.main(["push", "--dataset", "casmi-bank-v2-s2", "--bank", "v1"])


@pytest.mark.data("data/processed/bank_v2/truth/bank_truth_v2.parquet", "data/processed/bank/bank_truth.parquet",
                  "data/processed/train/structures.parquet")
def test_built_shards_schema_and_disjoint():
    import pyarrow.parquet as pq

    from casmi import paths
    truth = pd.read_parquet(BANK2 / "truth" / "bank_truth_v2.parquet")
    v1 = pd.read_parquet(paths.PROCESSED / "bank" / "bank_truth.parquet")
    ts = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet", columns=["ik14", "mkey"])
    tk = set(ts["ik14"]) | set(ts["mkey"].dropna())
    keys = set(truth["ik14"]) | set(truth["ik14_plain"])
    assert not keys & tk
    assert not keys & (set(v1["ik14"]) | set(v1["ik14_plain"]))
    assert not set(truth["molecule_id"]) & set(v1["molecule_id"])
    assert truth["molecule_id"].is_unique and truth["ik14"].is_unique
    tschema = pq.read_schema(paths.TEST_PARQUET)
    seen = set()
    for k in sorted(truth["shard"].unique()):
        d = BANK2 / "shards" / b2.shard_name(int(k))
        assert sorted(p.name for p in d.iterdir()) == ["bank_info.json", "bank_sample_submission.csv", "bank_test.parquet"]
        assert pq.read_schema(d / "bank_test.parquet") == tschema
        q = pd.read_parquet(d / "bank_test.parquet")
        sub = pd.read_csv(d / "bank_sample_submission.csv")
        ids = set(truth.loc[truth["shard"] == k, "molecule_id"])
        assert set(q["molecule_id"]) == ids == set(sub["molecule_id"])
        assert q.groupby("molecule_id").size().max() <= 4
        assert not ids & seen
        seen |= ids
        assert len(ids) <= 400
    lk = __import__("json").loads((BANK2 / "leakage.json").read_text())
    assert lk["train"]["bank_hits"] == 0 and not set(lk["dropped"]) & set(truth["ik14"])
