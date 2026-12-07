"""W8 ICE-FT (scripts/make_iceft.py): the cell 36 patch is an anchored, reversible edit, composes with other
source patches, and its staging helper is fail-closed. No Kaggle access, no third-party code."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_iceft as mi  # noqa: E402
import make_rrf as mr  # noqa: E402

FORK_NB = ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"


def _fork_src() -> str:
    nb = json.loads(FORK_NB.read_text(encoding="utf-8"))
    return mr.unpack_e160(mr._src(nb["cells"][mr.E160_INDEX]))[1]


@pytest.mark.data("dist/kaggle/rrf/fork.ipynb")
def test_patch_ice_source_anchored_and_reversible():
    src = _fork_src()
    out = mi.patch_ice_source(src)
    assert out.count("_iceft_pkg(_ice_pkg, _is_rerun)") == 2
    assert "_audit['iceft']" in out and mi.CKPTS["ody"]["sha256"] in out
    with pytest.raises(AssertionError):
        mi.patch_ice_source(out)                      # never twice
    assert chr(0x2014) not in mi.helper_text()


@pytest.mark.data("dist/kaggle/rrf/fork.ipynb")
def test_repack_composes_with_another_source_patch():
    nb = json.loads(FORK_NB.read_text(encoding="utf-8"))
    tag = "# other agent's line\n"
    other = lambda s: s.replace("\n\ndef _run_e143():\n", "\n\n" + tag + "def _run_e143():\n", 1)   # noqa: E731
    one = mi.repack_e160(nb, [other, mi.patch_ice_source], "test")
    seq = mi.patch_ice(mi.repack_e160(nb, [other], "test"))
    s1 = mr.unpack_e160(mr._src(one["cells"][mi.e160_index(one)]))[1]
    s2 = mr.unpack_e160(mr._src(seq["cells"][mi.e160_index(seq)]))[1]
    assert s1 == s2 and tag in s1 and "_ICEFT_STATE" in s1


def _fake_ckpt(path: Path, scale: float, lr: float = 1e-3) -> None:
    torch = pytest.importorskip("torch")
    sd = {"w": torch.ones(3, 2) * scale, "b": torch.zeros(2)}
    torch.save({"state_dict": sd, "hyper_parameters": {"hidden_size": 8, "learning_rate": lr}}, path)


def _run_helper(helper: str, inp: Path, pkg: Path, is_rerun: bool):
    g: dict = {}
    exec("import json as _ig_json, shutil as _ig_shutil, torch as _ig_torch\nfrom pathlib import Path as _ig_Path\n", g)
    exec(helper.replace("'/kaggle/input'", repr(str(inp))), g)
    try:
        return g["_iceft_pkg"](str(pkg), is_rerun), g["_ICEFT_STATE"]
    except RuntimeError as exc:
        return f"raised {exc}", g["_ICEFT_STATE"]


def test_staging_helper_fail_closed(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    import hashlib
    import tempfile
    pkg, inp = tmp_path / "pkg", tmp_path / "input" / "ds"
    (pkg / "ckpt").mkdir(parents=True)
    (pkg / "wheels").mkdir()
    inp.mkdir(parents=True)
    (pkg / "ice_runner.py").write_text("#\n")
    (pkg / "ckpt" / "gen.pt").write_text("g")
    _fake_ckpt(pkg / "ckpt" / "inten.pt", 1.0)
    _fake_ckpt(inp / "ft.pt", 2.0, lr=5e-4)            # other weights, other learning rate only
    sha = hashlib.sha256((inp / "ft.pt").read_bytes()).hexdigest()
    monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp"))
    (tmp_path / "tmp").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", None)
    helper = mi.ICEFT_HELPER.replace("__FILE__", "ft.pt").replace("__SHA__", sha).replace("__DESC__", "test")
    stg, st = _run_helper(helper, inp.parent, pkg, False)
    assert st["status"] == "applied" and st["n_changed"] == 1
    assert os.path.realpath(Path(stg) / "ckpt" / "inten.pt") == os.path.realpath(inp / "ft.pt")
    assert os.path.realpath(Path(stg) / "ckpt" / "gen.pt") == os.path.realpath(pkg / "ckpt" / "gen.pt")
    assert not str(stg).startswith(str(tmp_path / "input"))
    r, st = _run_helper(helper.replace(sha, "0" * 64), inp.parent, pkg, True)
    assert r == str(pkg) and st["status"] == "skipped: sha256 mismatch"
    r, _ = _run_helper(helper.replace(sha, "0" * 64), inp.parent, pkg, False)
    assert r.startswith("raised")
    _fake_ckpt(inp / "ft.pt", 1.0)                      # same weights as stock: not a fine-tune
    sha2 = hashlib.sha256((inp / "ft.pt").read_bytes()).hexdigest()
    r, st = _run_helper(helper.replace(sha, sha2), inp.parent, pkg, True)
    assert r == str(pkg) and st["status"].startswith("skipped: checkpoint does not match")


def test_np_eval_ties_against_truth_and_subsets(tmp_path):
    pd = pytest.importorskip("pandas")
    # (key, bank, fold, adducts, smiles, is_truth, stock, fine-tuned)
    rows = [("np:a", "np", 0, "[M+H]+", "A1", True, 0.5, 0.9), ("np:a", "np", 0, "[M+H]+", "A2", False, 0.6, 0.1),
            ("np:b", "np", 3, "[M+H]+,[M+Na]+", "B1", True, 0.7, 0.2), ("np:b", "np", 3, "[M+H]+,[M+Na]+", "B2", False, 0.1, 0.2),
            ("np:b", "np", 3, "[M+H]+,[M+Na]+", "B3", False, None, 0.0),        # not scored by stock: left out
            ("np:c", "np", 1, "[M+H]+", "C1", True, None, 0.5), ("np:c", "np", 1, "[M+H]+", "C2", False, 0.1, 0.1),
            ("drug:d", "drug", -1, "[M+H]+", "D1", True, 0.9, 0.9), ("drug:d", "drug", -1, "[M+H]+", "D2", False, 0.1, 0.1)]
    pd.DataFrame([dict(key=k, bank=b, molecule_id=k.split(":")[1], fold=f, adducts=a, smiles=s, is_truth=t, source="x",
                       mkey=s) for k, b, f, a, s, t, _, _ in rows]).to_parquet(tmp_path / "np_cands.parquet")
    pd.DataFrame([dict(key=k, smiles=s, ice_stock=x, ice_ody=y) for k, _, _, _, s, _, x, y in rows]).to_parquet(tmp_path / "raw.parquet")
    out = mi.np_eval(boot=50, src=tmp_path / "raw.parquet", data_dir=tmp_path)
    s = out["subsets"]
    assert out["n_scored_sets"] == 3                          # np:c dropped (truth unscored)
    assert s["np"]["n"] == 2 and s["np"]["random_mrr"] == 0.75
    assert s["np"]["models"]["ice_ody"]["wins"] == 1 and s["np"]["models"]["ice_ody"]["losses"] == 1   # B: tie -> rank 2
    assert s["np_fold0"]["models"]["ice_ody"]["d_rank1"] == 1.0 and s["np_with_na"]["models"]["ice_ody"]["d_rank1"] == -1.0
    assert s["drug"]["models"]["ice_ody"]["verdict"] == "KILL"


def test_transport_keeps_rank1_and_carries_the_permutation():
    stock = ["a", "b", "c", "d", "e"]
    ft = ["a", "d", "c", "b", "e"]                       # b <-> d swapped by the fine-tuned ICE
    final = ["x", "b", "a", "d", "c", "e"]               # a later stage moved things around
    assert mi.transport(final, stock, ft) == ["x", "d", "a", "b", "c", "e"]
    assert mi.transport(["b", "x", "d"], stock, ft) == ["b", "x", "d"]   # rank 1 never moves (one slot left)
    assert mi.transport(final, stock, stock) == final


def test_rerank_groups_only_permutes_inside_formula_slots():
    smis, forms = ["p", "q", "r", "s"], ["F1", "F2", "F1", "F2"]
    ice = {"p": 0.1, "r": 0.9, "q": 0.5, "s": 0.5}       # F1 flips (r up), F2 tied in ice: base order kept
    order = mi._rerank_groups(smis, forms, [ice], [2.0])  # lam 1 would tie the 2-member group (z +-0.707 cancel)
    assert [smis[i] for i in order] == ["r", "q", "p", "s"]
    assert mi._rerank_groups(smis, forms, [ice], [1.0]) == [0, 1, 2, 3]   # exact tie: stable
    assert mi._rerank_groups(smis, forms, [{}], [1.0]) == [0, 1, 2, 3]
