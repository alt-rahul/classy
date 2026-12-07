"""NP bank setup cell (scripts/make_rrf_bank.py --bank np) on a fake /kaggle tree, and the swap arms' build
(scripts/make_swap.py). Needs the cached fork notebook (dist/kaggle/rrf/fork.ipynb) and the public sanpier notebook."""

from __future__ import annotations

import glob
import hashlib
import json
import os
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

FORK = ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"
SANPIER = ROOT / "data" / "external" / "kaggle_notebooks" / "sanpier__casmi26-lb-0-531-neural-rank-1-swap.ipynb"
need = pytest.mark.skipif(not (FORK.is_file() and SANPIER.is_file()), reason="fork / sanpier notebook not cached")
COMP = "competitions/enveda-CASMI26-molecule-id-mass-spectra"


def _train(path: Path, keys: list[str]) -> None:
    rows = []
    for i, k in enumerate(keys):
        rows.append({"ingest_lib": "enveda-np-examples" if k.startswith("B") else "gnps", "normalized_smiles": "C" * (1 + i % 5),
                     "inchikey": k + "-X", "inchikey14": k, "molecular_formula": "C", "ionization_mode": "positive",
                     "instrument_type": "timsTOF", "adduct": "[M+H]+", "adduct_orig": "[M+H]+", "precursor_mz": 100.0 + i,
                     "precursor_error_ppm": 0.0, "ms2_mzs": [50.0, 60.0], "ms2_normalized_intensities": [1.0, 0.5],
                     "num_peaks": 2, "base_peak_intensity": 1e4, "collision_energy_ev": [20.0],
                     "collision_energy_orig": "20", "collision_energy_orig_units": "eV"})
    t = pa.Table.from_pylist(rows)
    with pq.ParquetWriter(path, t.schema, compression="zstd") as w:   # three row groups
        for j in range(0, len(rows), 7):
            w.write_table(t.slice(j, 7))


def _tree(tmp: Path) -> dict:
    inp = tmp / "input"
    comp = inp / COMP
    comp.mkdir(parents=True)
    keys = [f"B{i:013d}" for i in range(260)][:5] + [f"A{i:013d}" for i in range(12)] + [f"B{i:013d}" for i in range(5)]
    _train(comp / "train.parquet", keys)
    test = pd.DataFrame({"molecule_id": ["m_000001"], "spectrum_id": ["s_00000001"]})
    test.to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["m_000001"], "smiles": ["CCO"]}).to_csv(comp / "sample_submission.csv", index=False)
    bank = inp / "datasets" / "ograhulrajkumar" / "casmi-bank-np-v1"
    bank.mkdir(parents=True)
    pd.DataFrame({"molecule_id": ["m_b00001", "m_b00002"], "spectrum_id": ["s_b0000001", "s_b0000002"]}).to_parquet(
        bank / "bank_test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["m_b00001", "m_b00002"], "smiles": ["CCO", "CCO"]}).to_csv(
        bank / "bank_sample_submission.csv", index=False)
    (bank / "bank_exclude_ik14.txt").write_text("\n".join(f"B{i:013d}" for i in range(260)) + "\n")
    decoy = inp / "datasets" / "x" / "other"
    decoy.mkdir(parents=True)
    _train(decoy / "train.parquet", ["A0000000000099"])
    return {"inp": inp, "comp": comp, "bank": bank}


@need
def test_np_setup_cell_filters_train_and_redirects(tmp_path, monkeypatch):
    import make_rrf_bank as mb
    mb.use_bank("np")
    nb = mb.build()
    t = _tree(tmp_path)
    R = lambda s: (s.replace("/kaggle/input", str(t["inp"])).replace("/kaggle/working", str(tmp_path / "working"))  # noqa: E731
                   .replace("/tmp/bank-train", str(tmp_path / "tmpbank")))
    for k in ("KAGGLE_IS_COMPETITION_RERUN", "BANK_META_TRAIN", "BANK_EXCLUDE_FILE", "BANK_COMP"):
        monkeypatch.delenv(k, raising=False)
    import glob as G
    import pathlib as PL
    saved = (G.glob, G.iglob, PL.Path.glob, PL.Path.rglob, getattr(G, "_bk_patched", None))
    try:
        g = {"__name__": "__main__", "Path": Path, "pd": pd, "hashlib": hashlib}
        exec(compile(R(nb["cells"][2]["source"]), "setup", "exec"), g)   # noqa: S102 - our own cell
        exec(compile(R(nb["cells"][4]["source"]), "override", "exec"), g)  # noqa: S102
        bank_train = Path(g["BANK_COMP"]) / "train.parquet"
        assert os.readlink(bank_train) == str(tmp_path / "tmpbank" / "train.parquet")
        kept = pq.read_table(bank_train).to_pandas()
        assert len(kept) == 12 and not kept.inchikey14.str.startswith("B").any()
        assert g["_bk_train_info"]["dropped_by_lib"] == {"enveda-np-examples": 10}
        assert pq.ParquetFile(bank_train).schema_arrow == pq.ParquetFile(t["comp"] / "train.parquet").schema_arrow
        # every locator: the filtered copy first, never the competition file
        key = lambda p: ("mass-spectra" not in str(p).lower(), len(str(p)))  # noqa: E731
        hits = sorted(map(str, Path(t["inp"]).rglob("train.parquet")), key=key)
        assert hits[0] == str(bank_train) and str(t["comp"] / "train.parquet") not in hits
        assert str(bank_train) in glob.glob(str(t["inp"]) + "/**/train.parquet", recursive=True)
        assert os.environ["BANK_META_TRAIN"] == str(t["comp"] / "train.parquet")
        assert os.environ["BANK_EXCLUDE_FILE"].endswith("bank_exclude_ik14.txt")
        assert g["IS_RERUN"] and g["SAMPLE_IDS"] == ["m_b00001", "m_b00002"]
    finally:
        G.glob, G.iglob, PL.Path.glob, PL.Path.rglob = saved[:4]
        G._bk_patched = saved[4] if saved[4] is not None else False


@need
def test_np_bank_patches_only_expected_cells():
    import make_rrf as mr
    import make_rrf_bank as mb
    mb.use_bank("np")
    nb = mb.build()
    fork, _ = mr.fork_notebook()
    cells = nb["cells"][:2] + nb["cells"][3:4] + nb["cells"][5:]          # drop the two inserted bank cells
    assert cells[mr.STRAT_INDEX + 1]["id"] == "w4-rrf"                       # the RRF cell (mode off)
    cells = cells[:mr.STRAT_INDEX + 1] + cells[mr.STRAT_INDEX + 2:]
    changed = [i for i, (a, b) in enumerate(zip(cells, fork["cells"])) if mr._src(a) != mr._src(b)]
    assert changed == sorted([mb.PINNED_INDEX, mb.NPX_INDEX, mb.NPF_INDEX, mr.E160_INDEX])
    for i in (mb.NPX_INDEX, mb.NPF_INDEX):
        a = mb._unpack_v66ag(mr._src(fork["cells"][i]))[1]
        b = mb._unpack_v66ag(mr._src(cells[i]))[1]
        removed = [ln for ln in a.split("\n") if ln not in b.split("\n")]
        assert all("pq.read_table(train_path" in ln for ln in removed)
    mb.use_bank("v1")
    v1 = mb.build()
    assert mr._src(v1["cells"][mb.NPX_INDEX + 2]) == mr._src(fork["cells"][mb.NPX_INDEX])
    mb.use_bank("np")


@need
def test_swap_arms_build():
    import make_rrf as mr
    import make_swap as ms
    fork, _ = mr.fork_notebook()
    san = json.loads(SANPIER.read_text(encoding="utf-8"))
    sw = ms.build("swap")
    code = lambda nb: [mr._src(c) for c in nb["cells"] if c["cell_type"] == "code"]  # noqa: E731
    cs, cw = code(san), code(sw)
    diff = [i for i, (a, b) in enumerate(zip(cs, cw)) if a != b]
    assert len(cs) == len(cw) and diff == [30, 31, 35]                       # analog_core edit (equivalent) + e160 wrapper
    assert mr.unpack_e160(cs[35])[1] == mr.unpack_e160(cw[35])[1]
    assert cw[38] == cs[38] == ms.swap_cell_source()                          # after STRAT, before the proof cell
    ns = ms.build("nlc-swap")
    assert [c.get("id") for c in ns["cells"][-2:]] == ["nlc-rerank", ms.SWAP_CELL_ID]
    assert sum(mr._src(a) != mr._src(b) for a, b in zip(ns["cells"], fork["cells"])) == 1
