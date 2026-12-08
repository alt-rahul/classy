"""W18 src0 (scripts/make_src0.py): the notebooks that never read the PubChem source-group column.

A synthetic fork notebook (pinned-sources V66AG cell carrying a compact-JSON frozen notebook, a packed DocPrior cell,
a zlib e160 cell) tests the patch, its pins, the cell-for-cell diff report and the all-layer scanner without dist/;
the real arms are tested when their parents are cached. Nothing third-party is executed, only compiled."""
from __future__ import annotations

import base64
import hashlib
import json
import lzma
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_src0 as m  # noqa: E402

PAD = "# " + " ".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(8)) + "\n"   # incompressible


def _pack_v66ag(n: int, body: str) -> str:
    raw = body.encode("utf-8")
    blob = base64.b85encode(lzma.compress(raw, format=lzma.FORMAT_XZ, preset=9)).decode("ascii")
    return (f"# Upstream V66AG code cell {n}\n"
            "import base64 as _v66ag_b64, hashlib as _v66ag_hash, lzma as _v66ag_lz\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{blob}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{hashlib.sha256(raw).hexdigest()}'\n"
            "exec(compile(_v66ag_body.decode('utf-8'), 'v66ag', 'exec'))\n")


def _code(src: str, cid: str | None = None, as_list: bool = True) -> dict:
    c = {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
         "source": src.splitlines(keepends=True) if as_list else src}
    if cid:
        c["id"] = cid
    return c


def _frozen() -> bytes:
    """A frozen notebook with the four real anchors at cells 12, 14, 26 and 34 (compact JSON, as the real one)."""
    cells = [_code(f"x{k} = {k}\n") for k in range(46)]
    cells[11] = {"cell_type": "markdown", "metadata": {}, "source": ["bit 0 = spectral-library depositor\n"]}
    c12 = ("import pandas as pd\ntry:\n" + m.C12_EDITS[0][0]
           + "    t = pd.read_csv('pool_popularity.csv', usecols=cols)\n" + m.C12_EDITS[1][0]
           + "    t = t.rename(columns={'pop': 'pop',\n" + m.C12_EDITS[2][0] + "except Exception:\n    pass\n")
    c14 = ("import pandas as pd\ntry:\n    b = pd.read_csv('BENCHMARK_SOURCES.csv')\n" + m.C14_EDITS[0][0]
           + "except Exception:\n    pass\n")
    c26 = ("import os\n" + m.C26_EDITS[0][0]
           + "print('depositor-source bonus', SRC_BONUS, 'bits', SRC_BITS, flush=True)\n")
    v17 = ("import os\nimport numpy as np\n_W = {}\n"
           "_SRC_BONUS = float(os.environ.get('CASMI_SRC_BONUS', '0')); _SRC_BITS = int(os.environ.get('CASMI_SRC_BITS', '0'))\n"
           "def init_worker(_POP_DIR):\n    if True:\n" + m.V17_EDITS[0][0]
           + "def probe_one(window_priors, use_pop):\n    pop = 0\n" + m.V17_EDITS[1][0]
           + m.V17_EDITS[2][0] + "        pass\n"
           + "    for key, suffix in [('ls','lsid'), ('lp','lpmid'),\n" + m.V17_EDITS[3][0] + "        pass\n"
           + "    if True:\n" + m.V17_EDITS[4][0] + "            pass\n" + m.V17_EDITS[5][0] + "    return pop\n")
    compile(v17, "v17", "exec")
    c34 = f"CORE = {PAD!r}\nV17_PATCH = {v17!r}\nRUNNER = 'print(1)'\n"
    for k, s in ((12, c12), (14, c14), (26, c26), (34, c34)):
        compile(s, f"c{k}", "exec")
        cells[k] = _code(s)
    nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}
    return json.dumps(nb, separators=(",", ":")).encode("utf-8")


def _fork() -> dict:
    fz = _frozen()
    pinned = ("MODULES = {}\nMODULE_SHA256 = {}\n"
              f"FROZEN_SHA256 = '{hashlib.sha256(fz).hexdigest()}'\n"
              f"FROZEN_B64 = '{base64.b64encode(fz).decode()}'\n")
    docprior = ("import pandas as pd\n\n\n" + m.DOCPRIOR_MARK + "\n    spec_map, np_map = {}, {}\n    try:\n"
                "        if root:\n" + m.DOCPRIOR_EDITS[0][0]
                + "            p_df = pd.read_csv(root, usecols=cols)\n" + m.DOCPRIOR_EDITS[1][0]
                + m.DOCPRIOR_EDITS[2][0] + "            np_map = dict.fromkeys(p_df['inchikey14'], 1) if _npc else {}\n"
                "    except Exception:\n        pass\n    return spec_map, np_map\n")
    e160 = ("import numpy as _ig_np\nimport pandas as _ig_pd\nfrom pathlib import Path as _ig_Path\n\n\n"
            + m.E160_OLD + "\n\ndef _fc_breadth(src):\n    return int(src).bit_count() / 4\n" + PAD)
    e160_cell = ("# e160: packed source of the formula-consensus cell\nimport base64 as _b, zlib as _z\n"
                 f"{m.mr.E160_VAR} = '{base64.b64encode(zlib.compress(e160.encode(), 9)).decode()}'\n"
                 f"exec(_z.decompress(_b.b64decode({m.mr.E160_VAR})).decode('utf-8'))\n")
    cells = [{"cell_type": "markdown", "metadata": {}, "source": ["# fork\n"], "id": "md0"},
             _code(_pack_v66ag(5, pinned), "c802e720"), _code(_pack_v66ag(13, docprior), "3d46a71b"),
             _code("print('other')\n", "other1", as_list=False), _code(e160_cell, "035e4aed")]
    return {"cells": cells, "metadata": {"kernelspec": {"name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def test_patch_synthetic_pins_and_diff():
    nb0 = _fork()
    nb1, rep = m.patch_notebook(nb0)
    assert (rep["pinned_cell"], rep["docprior_cell"], rep["e160_cell"]) == (1, 2, 4)
    assert rep["frozen"]["cells"] == [12, 14, 26, 34] and rep["frozen"]["layout_round_trips"]
    sha, fz = m.frozen_of(m._src(nb1["cells"][1]))
    assert sha == rep["frozen"]["new_sha"] != rep["frozen"]["old_sha"] and hashlib.sha256(fz).hexdigest() == sha
    assert fz == json.dumps(json.loads(fz), separators=(",", ":")).encode()          # compact layout kept
    d = m.diff_report(nb0, nb1)                                                         # asserts nothing else moved
    assert d["changed_cells"] == [1, 2, 4] and d["pinned_body_lines"] == ["FROZEN_SHA256", "FROZEN_B64"]
    assert d["frozen_changed_cells"] == [12, 14, 26, 34] and d["frozen_layout_kept"]
    f1 = json.loads(fz)
    c26 = m._src(f1["cells"][26])
    assert "SRC_BONUS, SRC_BITS = 0.0, 0" in c26 and "pc_src_mask" not in c26 and "assert" not in c26
    v17 = [x for x in m.ast.parse(m._src(f1["cells"][34])).body if x.targets[0].id == "V17_PATCH"][0].value.value
    strs = [t.string for t in m.tokenize.generate_tokens(m.io.StringIO(v17).readline) if t.type == m.tokenize.STRING]
    assert "'sm'" not in strs and not [s for s in strs if "src_mask" in s] and v17.count("_SRC_BONUS") == 2
    assert "_SRC_BONUS *" not in v17 and "_W['sm']" not in v17 and "src_observed" not in v17
    _, e = m.mr.unpack_e160(m._src(nb1["cells"][4]))
    assert m.E160_NEW in e and "src_mask" not in e
    assert "src_" not in m.mf.unpack_v66ag(m._src(nb1["cells"][2])).replace("src0", "")
    assert nb1["metadata"]["src0"]["frozen"]["new_sha"] == sha and "src0" not in nb0["metadata"]
    for c in nb1["cells"]:
        if c["cell_type"] == "code":
            compile(m._src(c), "cell", "exec")
    with pytest.raises(AssertionError):     # every edit applies exactly once: a second pass finds no anchor
        m.patch_notebook(nb1)
    assert m.apply_src0(nb0)["cells"] == nb1["cells"]


def test_scan_synthetic_parent_uses_and_src0_clean():
    nb0 = _fork()
    nb1 = m.apply_src0(nb0)
    r0, r1 = m.scan(nb0), m.scan(nb1)
    used = {h["text"] for h in r0["uses"]}
    assert any("pc_src_mask.npy missing" in t for t in used)                      # frozen cell 26 assert
    assert any("_W['sm'] = np.load" in t for t in used)                            # V17_PATCH load
    assert any('"src_mask"' in t for t in used)                                    # e160 cols
    assert any("src_natural_product" in t for t in used)                           # DocPrior
    assert any("'src_chebi'" in t for t in used)                                   # frozen EDA cells
    assert any("cell34" in h["layer"] and "b64+raw" in h["layer"] for h in r0["uses"])   # decoded to the inner cell
    assert r1["uses"] == [] and r1["group"] == [] and r1["info_code_loads"] == []
    assert {h["class"] for h in r1["primary"]} <= {"log", "comment", "nested", "markdown", "docstring"}
    assert any(h["class"] == "log" and "depositor-source bonus" in h["text"] for h in r1["primary"])


def test_classify_and_nested_layers(tmp_path):
    text = ("import numpy as np\n"
            "def f():\n    '''reads src_mask'''\n    return 1\n"
            "# src_mask in a comment\n"
            "print('src_mask', 1)\n"
            "assert True, 'src_mask missing'\n"
            "x = np.load('pc_src_mask.npy')\n"
            "src_mask = 1\n")
    got = {(line, cls) for line, cls, _ in m._classify(text, "text", m.PRIMARY)}
    assert got == {(3, "docstring"), (5, "comment"), (6, "log"), (7, "assert-message"), (8, "CODE"), (9, "CODE")}
    assert [c for _, c, _ in m._classify("no python: src_mask (", "text", m.PRIMARY)] == ["prose"]
    assert [c for _, c, _ in m._classify("src_mask", "markdown", m.PRIMARY)] == ["markdown"]
    pool = "import pyarrow.parquet as pq\nsrc = 'x.parquet'\npm = pq.read_table(src, columns=['key', 'src'])\n"
    assert [(ln, c) for ln, c, _ in m._classify(pool, "text", m.SRC_COL, names=False)] == [(3, "CODE")]
    # a load two encodings deep: b64 + zlib around a cell that holds a b85 + lzma blob
    inner = "import numpy as np\nw = np.load('pool_src_mask.npy')\n" + PAD
    b85 = base64.b85encode(lzma.compress(inner.encode())).decode()
    mid = f"B = '{b85}'\n"
    cell = f"A = '{base64.b64encode(zlib.compress(mid.encode())).decode()}'\n"
    nb = {"cells": [_code(cell, "x"), {"cell_type": "markdown", "metadata": {}, "source": "pc_src only in prose"}],
          "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    res = m.scan(nb)
    assert [h["layer"].count("+") for h in res["uses"]] == [2] and "b64+zlib" in res["uses"][0]["layer"]
    assert "b85+lzma" in res["uses"][0]["layer"] and [h["class"] for h in res["primary"]].count("markdown") == 1
    p = tmp_path / "x.ipynb"
    p.write_text(json.dumps(nb))
    assert m.main(["check", str(p)]) == 1
    p.write_text(json.dumps(m.apply_src0(_fork())))
    assert m.main(["check", str(p)]) == 0


def test_repack_v66ag_and_layout():
    src = _pack_v66ag(7, "a = 1\n" + PAD)
    out = m.repack_v66ag(src, "a = 2\n" + PAD, "a is 2.")
    assert m.mf.unpack_v66ag(out) == "a = 2\n" + PAD and out.split("\n")[1].startswith(f"# {m.TAG}: a is 2.")
    with pytest.raises(AssertionError):
        m.repack_v66ag(src, "a = 1\n" + PAD, "no change")
    nb = {"cells": [], "metadata": {"x": "é"}}
    for kw in ({"separators": (",", ":")}, {}, {"indent": 1, "ensure_ascii": False}):
        assert m._json_layout(json.dumps(nb, **kw).encode("utf-8"), nb) == kw


_HAVE = all(p.is_file() for p in (m.HJ_PARENT, m.FIX_PARENT, ROOT / "dist" / "kaggle" / "rrf" / "fork.ipynb"))


@pytest.mark.skipif(not _HAVE, reason="parent notebooks / fork notebook not cached")
@pytest.mark.parametrize("arm", sorted(m.ARMS))
def test_real_arm_build_and_smoke(arm, tmp_path, monkeypatch):
    monkeypatch.setattr(m, "OUT_DIR", tmp_path / "out")       # build fresh, never read a stale notebook
    path = m.write(arm)                                         # rebuilds the parent with its builder, cell for cell
    nb = json.loads(path.read_text(encoding="utf-8"))
    meta = nb["metadata"]["src0"]
    assert (meta["pinned_id"], meta["docprior_id"], meta["e160_id"]) == ("c802e720", "3d46a71b", "035e4aed")
    rep = m.smoke(arm, tmp_path / "smoke")
    assert rep["diff"]["changed_cells"] == sorted([meta["pinned_cell"], meta["docprior_cell"], meta["e160_cell"]])
    assert rep["diff"]["frozen_changed_cells"] == [12, 14, 26, 34] and rep["diff"]["frozen_layout_kept"]
    assert rep["static"]["uses"] == 0 and rep["static"]["info_code_loads"] == 0 and rep["parent_uses"] > 0
    assert set(rep["static"]["primary_classes"]) <= {"log", "comment", "nested"}
    res = m.scan(nb)   # the bare 'src' constants are the v2-pool origin code of NPX (bbc3ee37) and E180X (392bcfa1)
    assert {h["layer"].split(":")[1].split("/")[0] for h in res["src_column"]} == {"bbc3ee37", "392bcfa1"}
    assert all(h["text"].startswith(("pm = pq.read_table(pool, columns=['key', 'src'])", "table |=", "nat |="))
               for h in res["src_column"])
    if m.ARMS[arm]["builder"] == "hjrrf":
        assert rep["hj_smoke"]["rerun"]["status"] == "applied" and rep["hj_smoke"]["commit"]["status"] == "applied"
