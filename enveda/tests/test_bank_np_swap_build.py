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


@need
def test_bank_stack_tail_and_dump_cell(tmp_path):
    """The bank notebook's tail mirrors casmi26-0527-nlc-swap; the timer, snapshot and dump cells (ours) run on a
    synthetic /kaggle/working and write every file the offline harness reads."""
    import types
    import make_rrf as mr
    import make_rrf_bank as mb
    import make_swap as ms
    mb.use_bank("np")
    nb = mb.build()
    ids = [c.get("id") for c in nb["cells"]]
    assert ids[-5:] == ["bank-snap-fork", "nlc-rerank", "bank-snap-nlc", ms.SWAP_CELL_ID, "bank-dump"]
    ns = ms.build("nlc-swap")
    assert mr._src(nb["cells"][-4]) == mr._src(ns["cells"][-2])                      # NLC cell verbatim
    sw = mr._src(nb["cells"][-2])
    assert sw.replace(ms.BANK_FIRES_LINE, "") == ms.swap_cell_source()               # sanpier's cell + one line
    assert ms.has_export(nb["cells"][mr.E160_INDEX + 2]["source"])
    w = tmp_path / "working"
    w.mkdir()
    R = lambda s: s.replace("/kaggle/working", str(w))  # noqa: E731
    # timer (end of the setup cell) with a fake IPython
    setup = mr._src(nb["cells"][2])
    timer = setup[setup.index("# Per-cell wall times"):]
    hooks = {}
    ip = types.SimpleNamespace(events=types.SimpleNamespace(register=lambda ev, fn: hooks.__setitem__(ev, fn)))
    g = {"get_ipython": lambda: ip, "pd": pd}
    exec(compile(R(timer), "timer", "exec"), g)  # noqa: S102 - our own cell
    hooks["pre_run_cell"](types.SimpleNamespace(raw_cell="\n# ===== stage x =====\nx = 1"))
    hooks["post_run_cell"](types.SimpleNamespace(success=True))
    t = json.loads((w / "bank_stage_times.json").read_text())
    assert t[0]["label"] == "# ===== stage x =====" and t[0]["ok"] and t[0]["s"] >= 0
    # lists, evidence, test, and the globals the dump reads
    L = {"m1": "CCO;CCN;CCC", "m2": "CCCl;CC"}
    pd.DataFrame({"molecule_id": list(L), "smiles": list(L.values())}).to_csv(w / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m1", "m2"], "library_max": [0.2, 0.3, 0.9]}).to_parquet(
        w / "frozen_candidate_evidence.parquet", index=False)
    comp = tmp_path / "comp"
    comp.mkdir()
    pd.DataFrame({"molecule_id": ["m1", "m2", "m2"], "ionization_mode": ["positive", "negative", "positive"]}).to_parquet(
        comp / "test.parquet", index=False)
    exec(compile(R(mr._src(nb["cells"][-5])), "snap", "exec"), g)  # noqa: S102
    import numpy as np
    S = {"_v10_out": {"m1": {"CCO": np.float32(0.5), "CCN": float("nan")}}, "_v9_out": {"m1": {"CCO": 1.0}},
         "_cp_out": {}, "_v11_out": {}, "_ice_out": {"m2": {"CC": 0.1}}, "_gl_out": {}, "_audit": {"status": "applied"},
         "_ice_cands_by_mid": {"m2": {"CC", "CCCl"}}, "_top25_by_mid": {"m1": ["CCO", "CCN", "CCC"]}, "_is_rerun": True}
    g.update(_C2_E160_STATE=S, COMP=comp, NLC_LM_CAP=0.5, NLC_STATE={"status": "applied"}, C2_ARM="a", C2_CAP=15,
             _C2_BANK_ALL={"a": [{"mid": "m1", "lead": "CCO", "chal": "CCN", "margin": np.float64(0.3)}], "b": [], "c": []},
             _weak_group=lambda work: {"m1"}, NB_T0=0.0, LIB_MAX=pd.Series({"m1": 0.35}), BANK_NP=True)
    exec(compile(R(mr._src(nb["cells"][-1])), "dump", "exec"), g)  # noqa: S102
    d = json.loads((w / "bank_dump.json").read_text())
    assert d["errors"] == {}
    assert {"bank_lists_fork.csv", "bank_lists_final.csv", "bank_stage_times.json"} <= set(d["files"])
    assert d["scores"]["covered"] == {"v10": 1, "v9": 1, "cp": 0, "v11": 0, "ice": 1, "gl": 0}
    assert d["library_max"]["max_e160"] == {"m1": 0.35, "m2": 0.9}
    assert d["weak"]["weak_group"] == ["m1"] and d["weak"]["nlc_weak"] == ["m1"]
    assert d["ionization_modes"] == {"m1": ["positive"], "m2": ["negative", "positive"]}
    assert d["swap"]["eligible"] == {"a": 1, "b": 0, "c": 0} and d["times"]["cells"][0]["n"] == 0
    st = json.loads((w / "bank_e160_state.json").read_text())
    assert st["scorers"]["v10"]["m1"] == {"CCO": 0.5, "CCN": None} and st["ice_cands_by_mid"]["m2"] == ["CC", "CCCl"]
    assert json.loads((w / "bank_swap_all.json").read_text())["a"][0]["margin"] == 0.3
    assert (w / "bank_lists_final.csv").read_bytes() == (w / "submission.csv").read_bytes()


@need
def test_add_swap_api_and_variants():
    import make_rrf as mr
    import make_swap as ms
    fork, _ = mr.fork_notebook()
    nb = ms.add_swap(fork)
    assert nb["cells"][-1]["id"] == ms.SWAP_CELL_ID and len(nb["cells"]) == len(fork["cells"]) + 1
    assert mr._src(nb["cells"][-1]) == ms.swap_cell_source() and fork["cells"][-1].get("id") != ms.SWAP_CELL_ID
    with pytest.raises(ValueError):
        ms.add_swap(nb)                                                    # one swap cell per notebook
    again = ms.add_swap(dict(nb, cells=nb["cells"][:-1]), arm="b6")       # e160 already exported: kept as is
    assert again["cells"][mr.E160_INDEX]["source"] == nb["cells"][mr.E160_INDEX]["source"]
    b6, a25 = ms.swap_cell_source("b6"), ms.swap_cell_source("a", 25)
    assert "C2_ARM = 'ab'" in b6 and "sel = [e for _c2a in C2_ARM for e in fires[_c2a]]" in b6
    assert b6.count("C2_CAPS.get(arm, C2_CAP)") == 2 and "C2_CAP = 25" in a25
    assert "C2_CAPS = {'a': 15, 'b': 10, 'c': 25}" in b6 and "C2_B_AGREE = 6" in b6
    assert b6.count("_c2_f(di.get(c)) > _c2_f(di.get(lead)) and _c2_f(dg.get(c)) > _c2_f(dg.get(lead))") == 1
    base = ms.swap_cell_source().split("\n")
    assert sum(1 for x in a25.split("\n") if x not in base) == 1
    assert sum(1 for x in b6.split("\n") if x not in base) == 9
    for arm in ("swap-b", "swap-a25"):
        b = ms.build(arm)
        assert b["cells"][mr.STRAT_INDEX + 1]["id"] == ms.SWAP_CELL_ID


@need
def test_v1_setup_cell_symlinks_train_and_redirects(tmp_path, monkeypatch):
    import make_rrf_bank as mb
    mb.use_bank("v1")
    try:
        nb = mb.build()
    finally:
        mb.use_bank("v1")
    t = _tree(tmp_path)
    (t["bank"] / "bank_exclude_ik14.txt").unlink()
    v1 = t["bank"].parent / "casmi-bank-v1"
    t["bank"].rename(v1)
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
        assert not g["BANK_NP"] and "BANK_META_TRAIN" not in os.environ
        bank_train = Path(g["BANK_COMP"]) / "train.parquet"
        assert os.path.realpath(bank_train) == os.path.realpath(t["comp"] / "train.parquet")
        hits = glob.glob(str(t["inp"]) + "/**/test.parquet", recursive=True)
        assert str(Path(g["BANK_COMP"]) / "test.parquet") in hits and str(t["comp"] / "test.parquet") not in hits
        assert g["IS_RERUN"] and g["SAMPLE_IDS"] == ["m_b00001", "m_b00002"]
    finally:
        G.glob, G.iglob, PL.Path.glob, PL.Path.rglob = saved[:4]
        G._bk_patched = saved[4] if saved[4] is not None else False
