"""W19 fast commit (scripts/make_fast.py): the fast-commit gate and the three src0 board notebooks.

Synthetic tests run OUR gate cell with stubs (no third-party code); the real arms are built and checked when their
parents (dist/kaggle/fix, swap, src0 and the fork cache) are present. With nbclient + ipykernel installed, the gate
also runs inside a real IPython kernel."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fast as f  # noqa: E402
import make_src0 as m0  # noqa: E402

SAMPLE = ROOT / "data" / "raw" / "sample_submission.csv"
_HAVE = all(p.is_file() for p in (f.FIX_V1, f.SWAPB_V1, f.NLCSWAP_V1, f.SRC0_REF, m0.HJ_PARENT,
                                  ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb",
                                  ROOT / "dist" / "kaggle" / "nlc" / "casmi26-0527-nlc.ipynb"))
need_dist = pytest.mark.skipif(not _HAVE, reason="parent notebooks / fork notebook not cached")


def _sample(tmp_path: Path, n: int = 7) -> Path:
    p = tmp_path / "comp" / "sample_submission.csv"
    p.parent.mkdir(parents=True)
    p.write_text("molecule_id,smiles\n" + "".join(f"m_{i:06x},{';'.join(['CCO'] * 25)}\n" for i in range(n)))
    return p


def test_gate_cell_text_and_ast():
    src = f.GATE_CELL.strip("\n") + "\n"
    compile(src, "gate", "exec")
    f._gate_is_inert(src)   # one 'if not RUN_PIPELINE:' statement, no else
    assert "—" not in src and "/home/" not in src and "/root/" not in src
    tree = ast.parse(src)
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Raise)], "the gate never raises SystemExit"
    for bad in ("if RUN_PIPELINE:\n    pass\n", "if not RUN_PIPELINE:\n    pass\nelse:\n    pass\n",
                "x = 1\nif not RUN_PIPELINE:\n    pass\n", "if not IS_RERUN:\n    pass\n"):
        with pytest.raises(AssertionError):
            f._gate_is_inert(bad)


def test_gate_fast_path_writes_valid_placeholder(tmp_path):
    sample = _sample(tmp_path)
    rep = f.run_gate_locally(tmp_path / "work", sample)
    assert rep["stage0"] == ["stage0"] and rep["transformers"] == 1 and rep["wrote"]
    assert rep["skipped_as"] == ["# W19 fast commit: this cell is skipped in the commit run (the scoring rerun runs it)\n"]
    lines = (tmp_path / "work" / "submission.csv").read_text().splitlines()
    assert lines[0] == "molecule_id,smiles" and len(lines) == 8
    ids = [ln.split(",")[0] for ln in lines[1:]]
    assert ids == [f"m_{i:06x}" for i in range(7)]
    for ln in lines[1:]:
        guesses = ln.split(",")[1].split(";")
        assert len(guesses) == 25 == len(set(guesses)) and guesses[0] == "C" and guesses[-1] == "C" * 25
        assert ln.split(",")[1] == f.DUMMY


def test_gate_rerun_and_smoke_do_nothing(tmp_path):
    sample = _sample(tmp_path)
    rep = f.run_gate_locally(tmp_path / "work", sample, rerun=True)
    assert rep == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}


def test_gate_refuses_inconsistent_mode(tmp_path):
    sample = _sample(tmp_path)
    g = {"RUN_PIPELINE": False, "IS_RERUN": True, "COMMIT_MODE": "fast"}   # impossible by cell 2: fails loudly
    with pytest.raises(AssertionError):
        exec(compile(f.GATE_CELL, "gate", "exec"), g)
    assert sample.is_file()


def test_gate_without_ipython_falls_back(tmp_path, capsys):
    sample = _sample(tmp_path)
    g = {"RUN_PIPELINE": False, "IS_RERUN": False, "COMMIT_MODE": "fast", "ROOT": tmp_path, "COMP": sample.parent}
    exec(compile(f.GATE_CELL, "gate", "exec"), g)
    assert "upstream fast path" in capsys.readouterr().out and not (tmp_path / "submission.csv").exists()


def test_add_fast_gate_synthetic():
    import make_fix as mf
    body = ("x = 1\n" + f.GATE_ANCHOR + "\nif not PIPELINE_DONE and not IS_RERUN and COMMIT_MODE == 'fast':\n"
            "    pass\n" + f.EXIT_LINE + "\n")
    import base64
    import hashlib
    import lzma
    raw = body.encode()
    blob = base64.b85encode(lzma.compress(raw, format=lzma.FORMAT_XZ, preset=9)).decode()
    packed = ("# Upstream V66AG code cell 8, stored losslessly to fit the source-size limit.\n"
              "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
              f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{blob}'))\n"
              f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{hashlib.sha256(raw).hexdigest()}'\n"
              "exec(compile(_v66ag_body, 'v66ag_source_cell_8', 'exec'), globals())")
    assert mf.unpack_v66ag(packed) == body
    code = lambda s, i: {"cell_type": "code", "id": i, "metadata": {}, "outputs": [], "execution_count": None,  # noqa: E731
                         "source": s}
    nb = {"cells": [code("VARIANT = 1\n" + f.MODE_OLD + "X = 2\n", f.CONFIG_ID), code("y = 2\n", "a"),
                    code(packed, "c9"), code("z = 3\n", "b")], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    out = f.add_fast_gate(nb)
    assert [c["id"] for c in out["cells"]] == [f.CONFIG_ID, "a", f.GATE_ID, "c9", "b"]
    assert "COMMIT_MODE = 'fast'" in out["cells"][0]["source"] and "'smoke'" in out["cells"][0]["source"]
    assert [c["source"] for c in out["cells"][3:]] == [packed, "z = 3\n"]
    with pytest.raises(AssertionError):   # applied twice: the config anchor is gone
        f.add_fast_gate(out)


@need_dist
@pytest.mark.parametrize("arm", sorted(f.ARMS))
def test_real_arm_rerun_path_equals_validated_parents(arm):
    nb = f.build(arm)
    rep = f.rerun_report(arm, nb)
    changed = rep["changed"]
    assert changed["gate"] == [f.GATE_ID] and changed["COMMIT_MODE line"] == [f.CONFIG_ID]
    assert changed["src0 (= W18 swap-fix-src0)"] == list(f.SRC0_IDS)
    extra = {k: v for k, v in changed.items() if k not in ("gate", "COMMIT_MODE line", "src0 (= W18 swap-fix-src0)")}
    glft = {"W1 GL-ft cell (ft0: glacier_timstof.pt)": [f.GLFT_ID, f.GLFT_AUDIT_ID],
            "GL-ft preflight (fast commit only)": [f.GLFT_CHECK_ID]}
    assert extra == {"swap-fix-b-src0": {"= casmi26-0527-swap-b v1": [f.SWAP_ID]},
                     "swap-fix-nlc-src0": {"= casmi26-0527-nlc-swap v1": [f.NLC_ID]},
                     "swap-fix-nlc-glft-src0": {"= casmi26-0527-nlc-swap v1": [f.NLC_ID], **glft},
                     "swap-fix-src0-fast": {},
                     "swap-fix-b15-src0": {"= casmi26-0527-swap-b v1, arm-b cap 15": [f.SWAP_ID]},
                     "swap-fix-nlc-b15-src0": {"= casmi26-0527-nlc-swap v1": [f.NLC_ID],
                                               "= casmi26-0527-swap-b v1, arm-b cap 15": [f.SWAP_ID]}}[arm]
    assert rep["commit_mode_reads"] == 8 and rep["gate_index"] == (10 if f.ARMS[arm].get("glft") else 9)
    # tampering with any other cell is caught
    bad = json.loads(json.dumps(nb))
    k = [c.get("id") for c in bad["cells"]].index(f.DEDUP_ID)
    bad["cells"][k]["source"] = bad["cells"][k]["source"] + "\n# drift\n"
    with pytest.raises(AssertionError):
        f.rerun_report(arm, bad)
    # a new COMMIT_MODE reader is caught too
    bad = json.loads(json.dumps(nb))
    bad["cells"][k]["source"] = bad["cells"][k]["source"] + "\nprint(COMMIT_MODE)\n"
    with pytest.raises(AssertionError):
        f.rerun_report(arm, bad)


@need_dist
def test_real_arms_src0_clean_and_same_fast_path(tmp_path):
    nbs = {arm: f.build(arm) for arm in f.ARMS}
    prefixes = {arm: f.fast_prefix(nb, drop_glft=True) for arm, nb in nbs.items()}
    first = prefixes[sorted(prefixes)[0]]
    assert all(p == first for p in prefixes.values()), "the cells a fast commit runs differ between arms"
    assert len(first) == 10 and first[-1][0] == f.GATE_ID
    for arm, nb in nbs.items():
        res = m0.scan(nb)
        assert not res["uses"], (arm, res["uses"][:2])
        p = tmp_path / f"{arm}.ipynb"
        p.write_text(json.dumps(nb))
        assert m0.main(["check", str(p)]) == 0
        ids = [c.get("id") for c in nb["cells"]]
        assert ids[ids.index(f.GATE_ID) + 1] == "c3e82948"
        assert nb["metadata"]["w19_fast"]["slug"] == f.ARMS[arm]["slug"]
    for arm in ("swap-fix-nlc-src0", "swap-fix-nlc-glft-src0", "swap-fix-nlc-b15-src0"):
        ids = [c.get("id") for c in nbs[arm]["cells"]]
        assert ids[ids.index("d4f1820b") + 1:ids.index("d4f1820b") + 5] == [f.NLC_ID, f.SWAP_ID, f.DEDUP_ID, "7b19f7a0"]
    # the GL-ft arm = the NLC arm plus W1's two cells around e160 and the preflight before the gate (fast path only)
    g, n = nbs["swap-fix-nlc-glft-src0"], nbs["swap-fix-nlc-src0"]
    extra = {f.GLFT_ID, f.GLFT_AUDIT_ID, f.GLFT_CHECK_ID}
    sig = lambda nb: [(c.get("id"), f._src(c)) for c in nb["cells"] if c.get("id") not in extra]  # noqa: E731
    assert sig(g) == sig(n)
    ids = [c.get("id") for c in g["cells"]]
    assert ids[ids.index(f.E160_ID) - 1:ids.index(f.E160_ID) + 2] == [f.GLFT_ID, f.E160_ID, f.GLFT_AUDIT_ID]
    assert ids[ids.index(f.GATE_ID) - 1] == f.GLFT_CHECK_ID
    assert [p[0] for p in f.fast_prefix(g)][-2:] == [f.GLFT_CHECK_ID, f.GATE_ID]


@need_dist
def test_builder_matches_dist_when_written():
    for arm, a in f.ARMS.items():
        p = f.OUT_DIR / f"{a['slug']}.ipynb"
        if not p.is_file():
            continue
        sig = lambda n: [(f._src(c), c.get("id"), c["cell_type"]) for c in n["cells"]]  # noqa: E731
        assert sig(json.loads(p.read_text())) == sig(f.build(arm)), arm


def test_glft_stays_out_of_swap_b_and_uses_fold0_file():
    import make_glft as mg
    for arm, a in f.ARMS.items():
        if a.get("glft"):
            assert a["base"] != "swap-b-fix" and a["glft"] == "ft0"
            assert mg.CKPTS["ft0"]["file"] == "glacier_timstof.pt"
    setup, audit, check = f.glft_cells("ft0")
    for c in (setup, check):
        assert mg.CKPTS["ft0"]["sha256"] in f._src(c) and "'glacier_timstof.pt'" in f._src(c)
    f._gate_is_inert(f._src(check))
    with pytest.raises(AssertionError):   # no e160 cell: refused
        f.add_glft({"cells": [], "metadata": {}})


def _ckpt_tree(tmp_path: Path, torch, change: bool = True, shape_ok: bool = True) -> tuple[Path, str]:
    """A fake /kaggle/input: casmi26-glacier (gl_runner.py / gl_fuse.py stubs with the checked anchors, a tiny stock
    checkpoint) and a fine-tuned file; returns (input root, sha256 of the fine-tuned file)."""
    import hashlib
    inp = tmp_path / "input"
    pkg = inp / "datasets" / "ahmedberatozer" / "casmi26-glacier"
    (pkg / "ckpt").mkdir(parents=True)
    (pkg / "gl_runner.py").write_text("ap.add_argument('--ckpt', default=None)\n")
    (pkg / "gl_fuse.py").write_text("def run_gl(pkg_dir, items, extra_args=()):\n    pass\n")
    hp = {"hidden": 8, "_private": 1}
    sd = {"w": torch.zeros(2, 3), "b": torch.zeros(3)}
    torch.save({"hyper_parameters": hp, "state_dict": sd}, pkg / "ckpt" / "glacier.pt")
    sd2 = {"w": torch.ones(2, 3) if change else torch.zeros(2, 3), "b": torch.zeros(3 if shape_ok else 4)}
    ft = inp / "notebooks" / "hukumjailer" / "casmi26-timstof-glacier-fold0-np" / "timstof_glacier_fold0"
    ft.mkdir(parents=True)
    torch.save({"hyper_parameters": dict(hp), "state_dict": sd2}, ft / "glacier_timstof.pt")
    return inp, hashlib.sha256((ft / "glacier_timstof.pt").read_bytes()).hexdigest()


def _run_check(inp: Path, sha: str, run_pipeline: bool = False) -> dict:
    src = f._src(f.glft_cells("ft0")[2])
    src = src.replace(f._ck("ft0")["sha256"], sha).replace("Path('/kaggle/input')", f"Path({str(inp)!r})")
    g = {"RUN_PIPELINE": run_pipeline, "Path": Path}
    exec(compile(src, "w19-glft-check", "exec"), g)
    return g


def test_glft_preflight_synthetic(tmp_path, capsys):
    torch = pytest.importorskip("torch")
    inp, sha = _ckpt_tree(tmp_path, torch)
    _run_check(inp, sha)
    assert "[w19] GL-ft preflight ok" in capsys.readouterr().out
    g = _run_check(inp, "0" * 64, run_pipeline=True)          # rerun / smoke: inert, even with a wrong pin
    assert not [k for k in g if k.startswith("_w19g")]
    with pytest.raises(AssertionError, match="sha256"):
        _run_check(inp, "0" * 64)
    for kw, what in (({"change": False}, "same weights"), ({"shape_ok": False}, "architecture")):
        d = tmp_path / what.replace(" ", "_")
        d.mkdir()
        inp2, sha2 = _ckpt_tree(d, torch, **kw)
        with pytest.raises(AssertionError, match=what):
            _run_check(inp2, sha2)
    (inp / "datasets" / "ahmedberatozer" / "casmi26-glacier" / "gl_runner.py").write_text("no option\n")
    with pytest.raises(AssertionError, match="runner"):
        _run_check(inp, sha)


def test_glft_preflight_refuses_a_shadowing_package(tmp_path):
    torch = pytest.importorskip("torch")
    inp, sha = _ckpt_tree(tmp_path, torch)
    shadow = inp / "glacier"            # a shorter glacier path with a gl_runner.py would become the e160 package
    shadow.mkdir()
    (shadow / "gl_runner.py").write_text("x\n")
    with pytest.raises(AssertionError, match="another package"):
        _run_check(inp, sha)


def test_gate_in_real_ipython_kernel(tmp_path):
    """OUR gate in a real kernel: a fast commit skips later failing cells and cell magics and completes; in a rerun
    the magics run and a later SystemExit still fails the run."""
    pytest.importorskip("ipykernel")
    nbformat = pytest.importorskip("nbformat")
    nbclient = pytest.importorskip("nbclient")
    from nbclient.exceptions import CellExecutionError
    sample = _sample(tmp_path)

    def run(rerun: bool, later: list[str]) -> str:
        stub = (f"import hashlib, pandas as pd\nfrom pathlib import Path\nROOT = Path({str(tmp_path)!r})\n"
                f"COMP = Path({str(sample.parent)!r})\nIS_RERUN = {rerun}; COMMIT_MODE = 'fast'\n"
                "RUN_PIPELINE = IS_RERUN or COMMIT_MODE != 'fast'\n"
                "SAMPLE_IDS = pd.read_csv(COMP / 'sample_submission.csv', dtype=str).molecule_id.tolist()\n"
                "FROZEN_SHA256 = 'f' * 64; MODULES = {'m.py': ''}\n"
                "def materialise_sources():\n    return str(ROOT / 'bundle')\n")
        nb = nbformat.v4.new_notebook()
        nb.cells = [nbformat.v4.new_code_cell(c) for c in [stub, f.GATE_CELL] + later]
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        try:
            nbclient.NotebookClient(nb, timeout=120, kernel_name="python3").execute()
        except CellExecutionError:
            return "ERROR"
        return "COMPLETE"

    bad = ["%%capture\nraise RuntimeError('later cell magic ran')", "raise SystemExit('cell 9 ran')"]
    assert run(False, bad) == "COMPLETE" and (tmp_path / "submission.csv").is_file()
    (tmp_path / "submission.csv").unlink()
    assert run(True, ["%%capture cap\nprint('x')", "assert cap.stdout.strip() == 'x'"]) == "COMPLETE"
    assert run(True, bad[1:]) == "ERROR" and not (tmp_path / "submission.csv").exists()
