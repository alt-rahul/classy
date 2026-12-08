"""W18 src0: board notebooks that never read the PubChem source-group column (``pc_src_mask`` / ``src_mask``).

Standing rule (docs/AGENT_RULES.md line 27, ROADMAP item 12): a final submission never uses the ``pc_src_mask``
column of the public PubChem prior tables. Its bit 0 marks a spectral-library depositor, NIST Mass Spectrometry
Data Center included (frozen markdown cell 11); pool_popularity.csv and BENCHMARK_SOURCES.csv carry its decoded
groups as ``src_*`` columns. The 0.527 fork reads it in three places, all patched here by static text edits (no
third-party code is executed):

1. The frozen 0.465 pipeline (FROZEN_B64 in the pinned-sources cell, "Upstream V66AG code cell 5", base85 + lzma,
   sha256-pinned; FROZEN_SHA256 follows, the only pin on it: cell 7 ``materialise_sources``, runner.py and the p5tail
   runner all compare the file with that variable):
   - cell 26: ``SRC_BONUS, SRC_BITS = 0.0, 0`` (was 0.5, 1) and the existence assert on the column file removed;
   - cell 34 (the V17_PATCH string appended to probe_core2.py): the column load in ``init_worker`` and the bonus
     term in ``probe_one`` removed (``'sm'`` never enters ``_W``); the multi-store ``init_worker`` no longer requires
     or loads ``delta_pc_src_mask`` / ``growth_pc_src_mask`` nor their companion flags ``delta_pc_src_observed`` /
     ``growth_pc_src_observed`` (never read by ``probe_one``; every other array keeps its existence and
     row-alignment asserts) and ``_window_bundle`` no longer gathers them;
   - cells 12 and 14 (EDA, display only, in try/except): no ``src_*`` source-group column is read or named.
2. The e160 cell (``_E160_CELL35_Z``, zlib + base64, no pin): ``_fc_catalogue`` reads lsid, lpmid, lotus_refs and
   np only (pool_*.npy and the annotation parquet) and returns the same 5-tuples with src = 0, so the formula-
   consensus ``breadth`` term is 0 everywhere.
3. Fork cell 13 (packed "DocPrior" cell, sha256-pinned; the pin follows): ``_load_pop_prior`` reads neither
   ``src_spectral_library`` (its 0.12 x flag term on library-hit lists is 0) nor ``src_natural_product`` (one of the
   three ORed NP flags; the other two, np_coconut and np_lotus, stay).

Every other byte of the frozen notebook round-trips (its JSON layout is detected and kept), every other cell of the
board notebook is unchanged. ``check`` decodes every layer (cells, b85/lzma and b64/zlib/lzma blobs, the inner
frozen notebook, MODULES and other long string literals, recursively) and classifies every mention of
src_mask / pc_src / depositor-source: it fails on any mention in executable code (a load or a use).

Arms (private, GPU T4, internet off; the parent's Docker image, data sources and kernel mounts)::

    fix-dreams-swapb-last-src0   casmi26-0527-fix-dreams-swapb-last-src0   twin of casmi26-0527-fix-dreams-swapb-last
    swap-fix-src0                casmi26-0527-swap-fix-src0                twin of casmi26-0527-swap-fix

The parent is the notebook in dist/ (the exact stack); ``notebook`` also rebuilds it with its builder and checks it
cell for cell (the ``# git`` stamp line of the DreaMS cell aside). W15's scripts/make_bank_np.py calls
``apply_src0(nb)``.

Commands::

    python scripts/make_src0.py notebook --arm fix-dreams-swapb-last-src0|swap-fix-src0|all
    python scripts/make_src0.py smoke --arm ...          # diff vs parent, all-layer scan, compile, builder smoke
    python scripts/make_src0.py check NOTEBOOK [--show-info]   # all-layer scan of any notebook (exit 1 on a use)
    python scripts/make_src0.py push --arm ... [--wait --fetch]   # main only: GPU slot wait + lease, as the parents
    python scripts/make_src0.py wait|fetch|verify --arm ... [--version-tag v1]
"""

from __future__ import annotations

import argparse
import ast
import base64
import difflib
import hashlib
import io
import json
import lzma
import re
import sys
import time
import tokenize
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fix as mf  # noqa: E402  (V66AG codec: is_v66ag / unpack_v66ag / repack_v66ag)
import make_rrf as mr  # noqa: E402  (e160 codec, _src, _save, fork metadata)

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "src0"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "w18-src0"
TAG = "ours (src0, scripts/make_src0.py)"

HJ_PARENT = ROOT / "dist" / "kaggle" / "hjrrf" / "casmi26-0527-fix-dreams-swapb-last.ipynb"
FIX_PARENT = ROOT / "dist" / "kaggle" / "fix" / "casmi26-0527-swap-fix.ipynb"
ARMS = {
    "fix-dreams-swapb-last-src0": {"slug": "casmi26-0527-fix-dreams-swapb-last-src0",
                                   "title": "CASMI26 0527 fix dreams swapb last src0", "parent": HJ_PARENT,
                                   "parent_slug": "casmi26-0527-fix-dreams-swapb-last", "builder": "hjrrf",
                                   "builder_arm": "fix-dreams-swapb-last", "lease_min": 480},
    "swap-fix-src0": {"slug": "casmi26-0527-swap-fix-src0", "title": "CASMI26 0527 swap fix src0", "parent": FIX_PARENT,
                      "parent_slug": "casmi26-0527-swap-fix", "builder": "fix", "builder_arm": "fix", "lease_min": 120},
}
OWN = {a["slug"] for a in ARMS.values()}

# --- the frozen 0.465 pipeline: exact, once-only text edits ---------------------------------------------------------

C26_EDITS = (
    ("SRC_BONUS, SRC_BITS = 0.5, 1   # documentation prior + bonus for depositor-source groups (pc_src_mask.npy, "
     "dataset v5)\n"
     "os.environ['CASMI_SRC_BONUS'] = str(SRC_BONUS); os.environ['CASMI_SRC_BITS'] = str(SRC_BITS)\n"
     "assert os.path.exists(os.path.join(os.environ['CASMI_POP_DIR'], 'pc_src_mask.npy')), 'pc_src_mask.npy missing'\n",
     f"SRC_BONUS, SRC_BITS = 0.0, 0   # {TAG}: source-group bonus off (was 0.5, 1); its file is not required or read\n"
     "os.environ['CASMI_SRC_BONUS'] = str(SRC_BONUS); os.environ['CASMI_SRC_BITS'] = str(SRC_BITS)\n"),
)
C12_EDITS = (
    ("    cols = ['inchikey14', 'compound_name', 'pubchem_cid', 'pop', 'n_depositors', 'n_vendors',\n"
     "            'src_spectral_library', 'src_metabolite_pathway', 'src_chebi', 'log1p_mesh']\n",
     "    cols = ['inchikey14', 'compound_name', 'pubchem_cid', 'pop', 'n_depositors', 'n_vendors',\n"
     f"            'log1p_mesh']   # {TAG}: the three source-group flags are not read (display only)\n"),
    ("    t = t[['compound_name', 'inchikey14', 'pubchem_cid', 'pop', 'n_depositors', 'n_vendors', 'log1p_mesh',\n"
     "           'src_spectral_library', 'src_metabolite_pathway', 'src_chebi']]\n",
     "    t = t[['compound_name', 'inchikey14', 'pubchem_cid', 'pop', 'n_depositors', 'n_vendors', 'log1p_mesh']]\n"),
    ("                              'log1p_mesh': 'ln(1 + MeSH terms)', 'src_spectral_library': 'spectral library',\n"
     "                              'src_metabolite_pathway': 'metabolite/pathway', 'src_chebi': 'ChEBI'})\n",
     "                              'log1p_mesh': 'ln(1 + MeSH terms)'})\n"),
)
V17_EDITS = (   # inside the V17_PATCH string literal of frozen cell 34 (edited on its value, re-written with repr)
    ("        if _SRC_BONUS > 0 and _SRC_BITS:\n"
     "            _W['sm'] = np.load(os.path.join(_POP_DIR, 'pc_src_mask.npy'), mmap_mode='r')\n",
     f"        # {TAG}: no source-group column is loaded; 'sm' never enters _W\n"),
    ("    if use_pop and 'sm' in _W:\n"
     "        pop = pop + _SRC_BONUS * ((np.asarray(window_priors['sm']) & _SRC_BITS) != 0).astype(np.float32)\n",
     f"    # {TAG}: the source-group bonus term is removed\n"),
    ("    for key in ('ls', 'lp', 'sm', 'np', 'lotus', 'syn'):\n",
     "    for key in ('ls', 'lp', 'np', 'lotus', 'syn'):   # ours (src0): 'sm' dropped, it is never in _W\n"),
    # the multi-store supplements: neither delta_pc_src_mask.npy / growth_pc_src_mask.npy nor their companion
    # delta_pc_src_observed.npy / growth_pc_src_observed.npy (a has-source-groups flag, never read by probe_one) is
    # required or loaded; every other array keeps its existence and row-alignment asserts
    ("                            ('sm','src_mask'), ('np','np'), ('lotus','lotus_refs'), ('syn','lsynonyms'),\n"
     "                            ('src_observed','src_observed')]:\n",
     "                            ('np','np'), ('lotus','lotus_refs'), ('syn','lsynonyms')]:   # ours (src0): no source-group file\n"),
    ("        for key in ('ls','lp','sm','np','lotus','syn','src_observed'):\n",
     "        for key in ('ls','lp','np','lotus','syn'):   # ours (src0): every loaded array still checked\n"),
    ("    smis, parts, counts = [], {key: [] for key in ('ls','lp','sm','np','lotus','syn','src_observed')}, {}\n",
     "    smis, parts, counts = [], {key: [] for key in ('ls','lp','np','lotus','syn')}, {}   # ours (src0)\n"),
)
C14_EDITS = (
    ("    names = {'src_spectral_library': 'spectral libraries', 'src_metabolite_pathway': 'metabolite / pathway "
     "resources',\n"
     "             'src_chebi': 'ChEBI', 'src_toxicology': 'EPA toxicology', 'src_lipidmaps': 'LIPID MAPS',\n"
     "             'log1p_n_depositors': 'ln(1 + distinct depositors)', 'log1p_mesh': 'ln(1 + MeSH terms)'}\n",
     f"    names = {{'log1p_n_depositors': 'ln(1 + distinct depositors)', 'log1p_mesh': 'ln(1 + MeSH terms)'}}   "
     f"# {TAG}: no source-group signal (display only)\n"),
)
FROZEN_CELLS = {26: "SRC_BONUS, SRC_BITS = ", 34: "V17_PATCH = ", 12: "pool_popularity.csv', usecols=cols)",
                14: "BENCHMARK_SOURCES.csv')"}
FROZEN_PATCHED = [12, 14, 26, 34]

# --- fork cell 13 (packed "Stages 5 & 6 ... DocPrior", sha256-pinned): _load_pop_prior ----------------------------------
# pool_popularity.csv's decoded source-group flags: src_spectral_library (the 0.12 x flag term of pxm_merge on
# library-hit lists, lib_max >= LIB_HIT_GATE 0.78, ranks 2-25, and the NP promotion's scores) and
# src_natural_product (one of the three ORed NP flags). Neither is read; spec_map stays empty.
DOCPRIOR_MARK = "def _load_pop_prior(root, input_root):"
DOCPRIOR_EDITS = (
    ("            cols = ['inchikey14', 'pop', 'src_spectral_library', 'np_coconut', 'np_lotus', 'src_natural_product']\n",
     f"            cols = ['inchikey14', 'pop', 'np_coconut', 'np_lotus']   # {TAG}: no source-group flag is read\n"),
    ("            spec_map = dict(zip(p_df['inchikey14'], p_df.get('src_spectral_library', 0)))\n",
     "            spec_map = {}   # ours (src0): the spectral-library source-group flag is not read; its term is 0\n"),
    ("            _npc = [c for c in ('np_coconut', 'np_lotus', 'src_natural_product') if c in p_df.columns]\n",
     "            _npc = [c for c in ('np_coconut', 'np_lotus') if c in p_df.columns]   # ours (src0): no source-group flag\n"),
)

# --- the e160 cell (zlib + base64, no pin): _fc_catalogue ------------------------------------------------------------

E160_OLD = '''def _fc_catalogue(pool_file, annotation_file, wanted):
    cols = ["lsid", "lpmid", "lotus_refs", "np", "src_mask"]
    pool = _ig_pd.read_parquet(pool_file, columns=["key"])
    mask = pool.key.isin(wanted).to_numpy()
    ix = _ig_np.flatnonzero(mask)
    nums = [_ig_np.load(_ig_Path(annotation_file).parent / ("pool_" + c + ".npy"), mmap_mode="r")[ix] for c in cols]
    result = dict(zip(pool.key[mask], zip(*nums)))
    lite = _ig_pd.read_parquet(annotation_file, columns=["ik14", *cols])
    for key, *vals in lite[lite.ik14.isin(wanted)].itertuples(index=False, name=None):
        old = result.get(key, (0, 0, 0, 0, 0))
        result[key] = tuple(max(a, b) for a, b in zip(old[:3], vals[:3])) + (int(old[3]) | int(vals[3]), int(old[4]) | int(vals[4]))
    return result
'''
E160_NEW = f'''def _fc_catalogue(pool_file, annotation_file, wanted):
    # {TAG}: the source-group column is neither loaded (pool_*.npy) nor read
    # (annotation parquet); every entry keeps its 5-tuple shape with src = 0, so breadth = 0 in _fc_evidence_order
    cols = ["lsid", "lpmid", "lotus_refs", "np"]
    pool = _ig_pd.read_parquet(pool_file, columns=["key"])
    mask = pool.key.isin(wanted).to_numpy()
    ix = _ig_np.flatnonzero(mask)
    nums = [_ig_np.load(_ig_Path(annotation_file).parent / ("pool_" + c + ".npy"), mmap_mode="r")[ix] for c in cols]
    result = {{key: tuple(vals) + (0,) for key, vals in zip(pool.key[mask], zip(*nums))}}
    lite = _ig_pd.read_parquet(annotation_file, columns=["ik14", *cols])
    for key, *vals in lite[lite.ik14.isin(wanted)].itertuples(index=False, name=None):
        old = result.get(key, (0, 0, 0, 0, 0))
        result[key] = tuple(max(a, b) for a, b in zip(old[:3], vals[:3])) + (int(old[3]) | int(vals[3]), 0)
    return result
'''

PRIMARY = re.compile(r"src_mask|pc_src|depositor[- ]source", re.I)     # the column and its bonus (main's pattern)
GROUP = re.compile(r"\bsrc_(?:spectral|metabolite|chebi|toxicology|lipidmaps|natural|drug|vendor|wikidata)\w*")
INFO = re.compile(r"SRC_BONUS|SRC_BITS|src_observed|spectral[- ]library depositor|bit_count\(|\bspec_map\b")
# a string constant that is exactly 'src' (a bare src column): pool_meta.parquet of the casmi26-v2-pool assets in fork
# cells 23 (NPX) and 25 (E180X), ``src >= 2`` = COCONUT / LOTUS / NPAtlas pool members: the pool's own origin code,
# compared with >=, not a depositor bit mask. Listed by check, never a failure.
SRC_COL = re.compile(r"\Asrc\Z")


def _src(c: dict) -> str:
    return mr._src(c)


def _once(text: str, old: str, new: str, what: str) -> str:
    n = text.count(old)
    assert n == 1, f"src0 {what}: anchor occurs {n} times: {old[:80]!r}"
    return text.replace(old, new)


def _set_src(cell: dict, text: str) -> None:
    cell["source"] = text.splitlines(keepends=True) if isinstance(cell["source"], list) else text


def repack_v66ag(cell_src: str, new_body: str, note: str) -> str:
    """A packed V66AG cell with its blob and sha256 pin replaced by ``new_body`` (as make_fix.repack_v66ag, with
    our tag): one note line after the header line, round trip checked."""
    old = mf.unpack_v66ag(cell_src)
    assert new_body != old, "repack without a change"
    compile(new_body, "v66ag_repacked", "exec")
    raw = new_body.encode("utf-8")
    blob = base64.b85encode(lzma.compress(raw, format=lzma.FORMAT_XZ, preset=9)).decode("ascii")
    assert "'" not in blob and "\n" not in blob and lzma.decompress(base64.b85decode(blob)) == raw
    sha = hashlib.sha256(raw).hexdigest()
    out = mf.V66AG_BLOB.sub(lambda _m: f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{blob}'))", cell_src)
    out = mf.V66AG_SHA.sub(lambda _m: f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{sha}'", out)
    lines = out.split("\n")
    assert lines[0].startswith("# Upstream V66AG code cell"), lines[0][:80]
    h0 = hashlib.sha256(old.encode("utf-8")).hexdigest()[:16]
    lines.insert(1, f"# {TAG}: {note} Packed source = the previous one (sha256 {h0}...) with that edit "
                    f"(sha256 {sha[:16]}...).")
    out = "\n".join(lines)
    assert mf.unpack_v66ag(out) == new_body
    return out


def _json_layout(raw: bytes, nb: dict) -> dict:
    """json.dumps keyword arguments that reproduce ``raw`` byte for byte (the frozen notebook is compact JSON;
    a notebook re-serialised by make_rrf_bank uses the default layout); default layout if none does."""
    for kw in ({"separators": (",", ":")}, {}, {"indent": 1}, {"separators": (",", ":"), "ensure_ascii": False},
               {"ensure_ascii": False}, {"indent": 1, "ensure_ascii": False}):
        if json.dumps(nb, **kw).encode("utf-8") == raw:
            return kw
    return {}


def _patch_v17_cell(text: str) -> str:
    """Frozen cell 34: edit the value of the V17_PATCH literal and write it back with repr (the literal in the
    source is repr(value), checked), so CORE, RUNNER and the rest of the cell keep every byte."""
    tree = ast.parse(text)
    hits = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
            and getattr(n.targets[0], "id", None) == "V17_PATCH" and isinstance(n.value, ast.Constant)]
    assert len(hits) == 1, "src0: V17_PATCH assignment"
    seg = ast.get_source_segment(text, hits[0].value)
    val = hits[0].value.value
    assert repr(val) == seg and text.count(seg) == 1, "src0: V17_PATCH literal is not repr(value)"
    new = val
    for old, rep in V17_EDITS:
        new = _once(new, old, rep, "V17_PATCH")
    out = text.replace(seg, repr(new))
    assert ast.literal_eval(ast.get_source_segment(out, [n for n in ast.parse(out).body if isinstance(n, ast.Assign)
                                                         and getattr(n.targets[0], "id", None) == "V17_PATCH"][0].value)) == new
    return out


def patch_frozen(fz: bytes) -> tuple[bytes, dict]:
    """The frozen 0.465 notebook (JSON bytes) with cells 12, 14, 26 and 34 patched; same JSON layout."""
    nb = json.loads(fz.decode("utf-8"))
    kw = _json_layout(fz, nb)
    done = {}
    for i, c in enumerate(nb["cells"]):
        if c.get("cell_type") != "code":
            continue
        s = _src(c)
        t = s
        if FROZEN_CELLS[26] + "0.5, 1" in s:
            for old, rep in C26_EDITS:
                t = _once(t, old, rep, "frozen cell 26")
            done[26] = i
        if FROZEN_CELLS[34] in s and "def init_worker(" in s:
            t = _patch_v17_cell(t)
            done[34] = i
        if FROZEN_CELLS[12] in s and "'src_spectral_library'" in s:
            for old, rep in C12_EDITS:
                t = _once(t, old, rep, "frozen cell 12")
            done[12] = i
        if FROZEN_CELLS[14] in s and "'src_spectral_library'" in s:
            for old, rep in C14_EDITS:
                t = _once(t, old, rep, "frozen cell 14")
            done[14] = i
        if t != s:
            compile(t, f"frozen_cell_{i}", "exec")
            _set_src(c, t)
    assert sorted(done) == FROZEN_PATCHED and all(done[k] == k for k in done), f"src0: frozen cells {done}"
    out = json.dumps(nb, **kw).encode("utf-8")
    return out, {"cells": sorted(done.values()), "json_layout": {k: v for k, v in kw.items()},
                 "layout_round_trips": json.dumps(json.loads(fz), **kw).encode("utf-8") == fz}


def _pinned_index(nb: dict) -> int:
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and mf.is_v66ag(_src(c))
            and "\nFROZEN_B64 = '" in mf.unpack_v66ag(_src(c))]
    assert len(hits) == 1, f"src0: pinned-sources cells {hits}"
    return hits[0]


def _e160_index(nb: dict) -> int:
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"
            and re.search(rf"^{mr.E160_VAR} = '", _src(c), re.M)]
    assert len(hits) == 1, f"src0: e160 cells {hits}"
    return hits[0]


def frozen_of(cell_src: str) -> tuple[str, bytes]:
    """(FROZEN_SHA256, the frozen notebook bytes) of a pinned-sources cell, the pin checked."""
    body = mf.unpack_v66ag(cell_src)
    (sha,) = re.findall(r"^FROZEN_SHA256 = '([0-9a-f]{64})'", body, re.M)
    (b64,) = re.findall(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", body, re.M)
    fz = base64.b64decode(b64)
    assert hashlib.sha256(fz).hexdigest() == sha, "src0: FROZEN_SHA256 does not match FROZEN_B64"
    return sha, fz


def patch_pinned_cell(cell_src: str) -> tuple[str, dict]:
    body = mf.unpack_v66ag(cell_src)
    old_sha, fz = frozen_of(cell_src)
    new_fz, rep = patch_frozen(fz)
    new_sha = hashlib.sha256(new_fz).hexdigest()
    lines = body.split("\n")
    i_sha = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_SHA256 = '")]
    i_b64 = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_B64 = '")]
    assert len(i_sha) == 1 and len(i_b64) == 1
    lines[i_sha[0]] = (f"FROZEN_SHA256 = '{new_sha}'   # {TAG}: frozen cells 12, 14, 26, 34 without the "
                       f"source-group column; was {old_sha}")
    lines[i_b64[0]] = f"FROZEN_B64 = '{base64.b64encode(new_fz).decode()}'"
    new_body = "\n".join(lines)
    out = repack_v66ag(cell_src, new_body, "FROZEN_B64 / FROZEN_SHA256 = the frozen pipeline without the PubChem "
                                           "source-group column (frozen cells 12, 14, 26, 34).")
    assert frozen_of(out) == (new_sha, new_fz)
    rep.update(old_sha=old_sha, new_sha=new_sha)
    return out, rep


def _docprior_index(nb: dict) -> int:
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and mf.is_v66ag(_src(c))
            and DOCPRIOR_MARK in mf.unpack_v66ag(_src(c))]
    assert len(hits) == 1, f"src0: DocPrior cells {hits}"
    return hits[0]


def patch_docprior_cell(cell_src: str) -> tuple[str, dict]:
    body = mf.unpack_v66ag(cell_src)
    new = body
    for old, rep in DOCPRIOR_EDITS:
        new = _once(new, old, rep, "DocPrior _load_pop_prior")
    out = repack_v66ag(cell_src, new, "_load_pop_prior reads no source-group flag of pool_popularity.csv (the "
                                      "spectral-library and natural-product groups); spec_map stays empty.")
    assert mf.unpack_v66ag(out) == new
    return out, {"old_sha16": hashlib.sha256(body.encode()).hexdigest()[:16],
                 "new_sha16": hashlib.sha256(new.encode()).hexdigest()[:16]}


def patch_e160_cell(cell_src: str) -> tuple[str, dict]:
    _, src = mr.unpack_e160(cell_src)
    new = _once(src, E160_OLD, E160_NEW, "e160 _fc_catalogue")
    compile(new, "e160_src0", "exec")
    blob = base64.b64encode(zlib.compress(new.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == new
    lines = cell_src.split("\n")
    i = [j for j, ln in enumerate(lines) if ln.startswith(f"{mr.E160_VAR} = '")]
    assert len(i) == 1
    lines[i[0]] = f"{mr.E160_VAR} = '{blob}'"
    h0, h1 = (hashlib.sha256(x.encode()).hexdigest()[:16] for x in (src, new))
    lines.insert(1, f"# {TAG}: packed source = the above (sha256 {h0}) with _fc_catalogue reading no source-group "
                    f"column, src = 0 (sha256 {h1}).")
    return "\n".join(lines), {"old_sha16": h0, "new_sha16": h1}


def patch_notebook(nb: dict) -> tuple[dict, dict]:
    """(src0 copy of ``nb``, report). Asserts that every edit applies exactly once; only the pinned-sources cell, the
    e160 cell and the DocPrior cell change."""
    out = json.loads(json.dumps(nb))
    ip, ie, idp = _pinned_index(out), _e160_index(out), _docprior_index(out)
    out["cells"][ip]["source"], rep_f = patch_pinned_cell(_src(out["cells"][ip]))
    out["cells"][ie]["source"], rep_e = patch_e160_cell(_src(out["cells"][ie]))
    out["cells"][idp]["source"], rep_d = patch_docprior_cell(_src(out["cells"][idp]))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    rep = {"pinned_cell": ip, "pinned_id": out["cells"][ip].get("id"), "e160_cell": ie,
           "e160_id": out["cells"][ie].get("id"), "docprior_cell": idp, "docprior_id": out["cells"][idp].get("id"),
           "frozen": rep_f, "e160": rep_e, "docprior": rep_d, "git": mr._git_commit()}
    out.setdefault("metadata", {})["src0"] = rep
    return out, rep


def apply_src0(nb: dict) -> dict:
    """Entry point for other builders (W15 scripts/make_bank_np.py): the src0 copy of ``nb``."""
    return patch_notebook(nb)[0]


# --- all-layer scan ---------------------------------------------------------------------------------------------------

def _decode_blob(s: str) -> list[tuple[str, str]]:
    """Decodings of a long ASCII constant: base64 or base85, raw / zlib / lzma, as UTF-8 text."""
    outs = []
    raws = []
    if len(s) < 200:
        return outs
    if re.fullmatch(r"[A-Za-z0-9+/=\s]+", s):
        try:
            raws.append(("b64", base64.b64decode(s)))
        except Exception:  # noqa: BLE001
            pass
    try:
        raws.append(("b85", base64.b85decode(s)))
    except Exception:  # noqa: BLE001
        pass
    for name, raw in raws:
        for dn, dec in (("lzma", lzma.decompress), ("zlib", zlib.decompress), ("raw", lambda b: b)):
            try:
                t = dec(raw).decode("utf-8")
            except Exception:  # noqa: BLE001
                continue
            if dn == "raw" and (not t.isprintable() and not all(ch.isprintable() or ch in "\n\r\t" for ch in t)):
                continue
            outs.append((f"{name}+{dn}", t))
            break
        if outs:
            break
    return outs


def _strings(text: str) -> list[tuple[str, str]]:
    """Long string constants of a Python text (and ''.join([...]) of constants), with a label."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)) and len(node.value) >= 200:
            v = node.value if isinstance(node.value, str) else node.value.decode("latin-1")
            out.append((f"str@{node.lineno}", v))
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join"
              and isinstance(node.func.value, ast.Constant) and node.args
              and isinstance(node.args[0], (ast.List, ast.Tuple))
              and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.args[0].elts)):
            out.append((f"join@{node.lineno}", node.func.value.value.join(e.value for e in node.args[0].elts)))
    return out


def layers(nb: dict, max_depth: int = 8) -> list[tuple[str, str, str]]:
    """Every decoded layer of a notebook: (path, kind, text); kind 'markdown' or 'text' (code or decoded data)."""
    out, seen = [], set()

    def visit(path: str, kind: str, text: str, depth: int) -> None:
        h = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
        if h in seen:
            return
        seen.add(h)
        try:
            j = json.loads(text) if text.lstrip()[:1] in ("{", "[") else None
        except ValueError:
            j = None
        if isinstance(j, dict) and isinstance(j.get("cells"), list):   # a notebook: its cells are the layers
            out.append((path, "json-notebook", text))
            if depth < max_depth:
                for k, c in enumerate(j["cells"]):
                    visit(f"{path}/cell{k}", "markdown" if c.get("cell_type") == "markdown" else "text", _src(c),
                          depth + 1)
            return
        out.append((path, "json" if j is not None else kind, text))
        if depth >= max_depth:
            return
        for label, s in _strings(text):
            dec = _decode_blob(s)
            for dn, t in dec:
                visit(f"{path}/{label}:{dn}", "text", t, depth + 1)
            if not dec:
                visit(f"{path}/{label}", "text", s, depth + 1)
        if kind == "markdown" or not _strings(text):   # non-Python text: long base64 / base85 runs
            for m in re.finditer(r"[A-Za-z0-9+/=]{400,}", text):
                for dn, t in _decode_blob(m.group(0)):
                    visit(f"{path}/run:{dn}", "text", t, depth + 1)

    for i, c in enumerate(nb["cells"]):
        visit(f"cell{i}:{c.get('id')}", "markdown" if c["cell_type"] == "markdown" else "text", _src(c), 0)
    return out


def _parent_map(tree: ast.AST) -> dict:
    par = {}
    for p in ast.walk(tree):
        for ch in ast.iter_child_nodes(p):
            par[ch] = p
    return par


def _classify(text: str, kind: str, rx: re.Pattern, names: bool = True) -> list[tuple[int, str, str]]:
    """(line, class, line text) of every match of ``rx`` in one layer. Classes: markdown, data (JSON), prose (not
    Python), comment, docstring, log (a string in a print call), assert-message, nested (a long literal scanned as
    its own layer), CODE (a string or name in executable code: a load or a use). A notebook layer is scanned through
    its cells."""
    lines = text.split("\n")
    if kind == "json-notebook":   # scanned cell by cell
        return []
    if kind in ("markdown", "json"):
        return [(k + 1, "markdown" if kind == "markdown" else "data", ln.strip()) for k, ln in enumerate(lines)
                if rx.search(ln)]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [(k + 1, "prose", ln.strip()) for k, ln in enumerate(lines) if rx.search(ln)]
    hits = []
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        toks = []
        hits += [(k + 1, "CODE", ln.strip()) for k, ln in enumerate(lines) if rx.search(ln)]   # fail closed
    for tok in toks:
        if tok.type == tokenize.COMMENT and rx.search(tok.string):
            hits.append((tok.start[0], "comment", lines[tok.start[0] - 1].strip()))
        elif names and tok.type == tokenize.NAME and rx.search(tok.string):
            hits.append((tok.start[0], "CODE", lines[tok.start[0] - 1].strip()))
    par = _parent_map(tree)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str) and rx.search(node.value)):
            continue
        p = par.get(node)
        while isinstance(p, ast.JoinedStr):
            p = par.get(p)
        if len(node.value) >= 200:
            cls = "nested"
        elif isinstance(p, ast.Expr):
            cls = "docstring"
        elif isinstance(p, ast.Call) and getattr(p.func, "id", None) == "print":
            cls = "log"
        elif isinstance(p, ast.Assert) and p.msg is not None and (p.msg is node or node in ast.walk(p.msg)):
            cls = "assert-message"
        else:
            cls = "CODE"
        hits.append((node.lineno, cls, lines[node.lineno - 1].strip()))
    return sorted(set(hits))


def scan(nb: dict) -> dict:
    """All-layer scan. PRIMARY (src_mask / pc_src / depositor-source) and GROUP (the decoded source-group columns of
    pool_popularity.csv / BENCHMARK_SOURCES.csv: src_spectral_library, src_natural_product, ...) mentions are
    classified; ``uses`` = those in executable code (a load or a use: CHECK fails). INFO mentions (the bonus names,
    src_observed, spec_map, bit_count) are listed with their class; ``info_code_loads`` = those in code on a
    file-reading line."""
    ls = layers(nb)
    prim, group, info, srccol = [], [], [], []
    for path, kind, text in ls:
        for rx, acc, names in ((PRIMARY, prim, True), (GROUP, group, True), (INFO, info, True), (SRC_COL, srccol, False)):
            if rx is SRC_COL and kind in ("markdown", "json"):
                continue
            for line, cls, s in _classify(text, kind, rx, names):
                acc.append({"layer": path, "line": line, "class": cls, "text": s[:200]})
    uses = [h for h in prim + group if h["class"] == "CODE"]
    loads = [h for h in info if h["class"] == "CODE"
             and re.search(r"np\.load|read_parquet|read_table|read_csv|open\(|mmap|\.npy", h["text"])]
    return {"layers": len(ls), "primary": prim, "group": group, "info": info, "uses": uses, "info_code_loads": loads,
            "src_column": srccol}


def report_scan(res: dict, show_info: bool = False) -> None:
    kc.say(f"layers decoded: {res['layers']}")
    kc.say(f"PRIMARY mentions (src_mask | pc_src | depositor-source): {len(res['primary'])}")
    for h in res["primary"]:
        kc.say(f"  [{h['class']}] {h['layer']} l.{h['line']}: {h['text'][:150]}")
    kc.say(f"GROUP mentions (decoded source-group columns src_spectral_library, src_natural_product, ...): "
           f"{len(res['group'])}")
    for h in res["group"]:
        kc.say(f"  [{h['class']}] {h['layer']} l.{h['line']}: {h['text'][:150]}")
    kc.say(f"INFO mentions (SRC_BONUS / SRC_BITS, src_observed, spec_map, bit_count): {len(res['info'])}"
           + ("" if show_info else " (--show-info lists them)"))
    if show_info:
        for h in res["info"]:
            kc.say(f"  [{h['class']}] {h['layer']} l.{h['line']}: {h['text'][:150]}")
    kc.say(f"bare 'src' column constants (pool_meta.parquet origin code of the v2-pool assets, not a depositor group): "
           f"{len(res['src_column'])}")
    for h in res["src_column"]:
        kc.say(f"  [{h['class']}] {h['layer']} l.{h['line']}: {h['text'][:150]}")
    kc.say(f"PRIMARY or GROUP mentions in executable code (a load or a use): {len(res['uses'])}")
    for h in res["uses"]:
        kc.say(f"  USE {h['layer']} l.{h['line']}: {h['text'][:150]}")
    kc.say(f"INFO mentions in executable code on a file-reading line: {len(res['info_code_loads'])}")
    for h in res["info_code_loads"]:
        kc.say(f"  [{h['class']}] {h['layer']} l.{h['line']}: {h['text'][:150]}")


# --- build / smoke ----------------------------------------------------------------------------------------------------

def parent_notebook(arm: str, rebuild_check: bool = True) -> dict:
    """The parent notebook in dist/ (the exact stack). With ``rebuild_check``, its builder must reproduce it cell for
    cell (the DreaMS cell's '# git <commit>' stamp line aside)."""
    a = ARMS[arm]
    nb = json.loads(a["parent"].read_text(encoding="utf-8"))
    if rebuild_check:
        if a["builder"] == "hjrrf":
            import make_hjrrf as mh
            ref = mh.build(a["builder_arm"])
        else:
            ref = mf.build(a["builder_arm"])
        strip = lambda s: re.sub(r"(?m)^# git [0-9a-f]+$", "# git -", s)  # noqa: E731
        sig = lambda n: [(strip(_src(c)), c.get("id"), c["cell_type"]) for c in n["cells"]]  # noqa: E731
        assert sig(nb) == sig(ref), f"the {a['builder']} builder no longer reproduces {a['parent'].name}"
    return nb


def build(arm: str, rebuild_check: bool = True) -> dict:
    a = ARMS[arm]
    parent = parent_notebook(arm, rebuild_check)
    nb, rep = patch_notebook(parent)
    rep.update(arm=arm, slug=a["slug"], parent=str(a["parent"].relative_to(ROOT)), parent_slug=a["parent_slug"],
               parent_sha256=hashlib.sha256(a["parent"].read_bytes()).hexdigest())
    return nb


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def write(arm: str, rebuild_check: bool = True) -> Path:
    nb = build(arm, rebuild_check)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for t in (E160_NEW,) + tuple(n for _, n in C26_EDITS + C12_EDITS + C14_EDITS + V17_EDITS + DOCPRIOR_EDITS):
        assert "\u2014" not in t and "/home/" not in t and "/root/" not in t
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    m = nb["metadata"]["src0"]
    kc.say(f"wrote {_rel(path)}: {len(nb['cells'])} cells, patched cells {m['docprior_cell']} ({m['docprior_id']}), {m['pinned_cell']} "
           f"({m['pinned_id']}) and {m['e160_cell']} ({m['e160_id']}), FROZEN_SHA256 {m['frozen']['old_sha'][:12]} -> "
           f"{m['frozen']['new_sha'][:12]} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def _code_lines_changed(a: str, b: str) -> list[str]:
    return [ln for ln in difflib.unified_diff(a.split("\n"), b.split("\n"), lineterm="", n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


def diff_report(parent: dict, nb: dict) -> dict:
    """Cell-for-cell comparison of a src0 notebook with its parent, down to the frozen notebook's cells and the
    V17_PATCH / e160 / DocPrior sources; asserts that nothing else changed."""
    assert [(c.get("id"), c["cell_type"]) for c in parent["cells"]] == [(c.get("id"), c["cell_type"]) for c in nb["cells"]]
    changed = [i for i, (x, y) in enumerate(zip(parent["cells"], nb["cells"])) if x != y]
    ip, ie, idp = _pinned_index(nb), _e160_index(nb), _docprior_index(nb)
    assert changed == sorted([ip, ie, idp]), changed
    for i in changed:   # only the source differs
        x, y = dict(parent["cells"][i]), dict(nb["cells"][i])
        x.pop("source"), y.pop("source")
        assert x == y, i
    meta_keys = sorted(set(nb["metadata"]) ^ set(parent["metadata"]))
    assert meta_keys == ["src0"] and all(nb["metadata"][k] == parent["metadata"][k] for k in parent["metadata"])
    # pinned cell: MODULES / MODULE_SHA256 / MODEL_PINS unchanged, only the two FROZEN lines
    pb, nbb = mf.unpack_v66ag(_src(parent["cells"][ip])), mf.unpack_v66ag(_src(nb["cells"][ip]))
    pl, nl = pb.split("\n"), nbb.split("\n")
    diff_lines = [k for k, (u, v) in enumerate(zip(pl, nl)) if u != v]
    assert len(pl) == len(nl) and [pl[k].split(" = ")[0] for k in diff_lines] == ["FROZEN_SHA256", "FROZEN_B64"]
    (_, fz0), (_, fz1) = frozen_of(_src(parent["cells"][ip])), frozen_of(_src(nb["cells"][ip]))
    f0, f1 = json.loads(fz0), json.loads(fz1)
    assert {k: v for k, v in f0.items() if k != "cells"} == {k: v for k, v in f1.items() if k != "cells"}
    assert len(f0["cells"]) == len(f1["cells"])
    fchanged = [k for k, (u, v) in enumerate(zip(f0["cells"], f1["cells"])) if u != v]
    assert fchanged == FROZEN_PATCHED, fchanged
    for k in fchanged:
        u, v = dict(f0["cells"][k]), dict(f1["cells"][k])
        u.pop("source"), v.pop("source")
        assert u == v, k
    frozen_diff = {k: _code_lines_changed(_src(f0["cells"][k]), _src(f1["cells"][k])) for k in (12, 14, 26)}

    def lit(text: str, name: str) -> str:
        n = [x for x in ast.parse(text).body if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", None) == name]
        return n[0].value.value

    s0, s1 = _src(f0["cells"][34]), _src(f1["cells"][34])
    for name in ("CORE", "RUNNER"):
        assert lit(s0, name) == lit(s1, name), name
    v0, v1 = lit(s0, "V17_PATCH"), lit(s1, "V17_PATCH")
    assert s0.replace(repr(v0), "") == s1.replace(repr(v1), ""), "cell 34 outside V17_PATCH"
    frozen_diff[34] = _code_lines_changed(v0, v1)
    _, e0 = mr.unpack_e160(_src(parent["cells"][ie]))
    _, e1 = mr.unpack_e160(_src(nb["cells"][ie]))
    assert e1.replace(E160_NEW, E160_OLD) == e0, "e160 outside _fc_catalogue"
    pe, ne = _src(parent["cells"][ie]).split("\n"), _src(nb["cells"][ie]).split("\n")
    assert ne[1].startswith(f"# {TAG}")
    rest = ne[:1] + ne[2:]   # the cell without our note line: only the blob line differs
    assert len(rest) == len(pe) and [k for k, (u, v) in enumerate(zip(pe, rest)) if u != v] == \
        [k for k, x in enumerate(pe) if x.startswith(f"{mr.E160_VAR} = '")]
    d0, d1 = mf.unpack_v66ag(_src(parent["cells"][idp])), mf.unpack_v66ag(_src(nb["cells"][idp]))
    back = d1
    for old, new in DOCPRIOR_EDITS:
        back = back.replace(new, old)
    assert back == d0, "DocPrior outside _load_pop_prior's three lines"
    return {"changed_cells": changed, "pinned_body_lines": [pl[k].split(" = ")[0] for k in diff_lines],
            "frozen_changed_cells": fchanged, "frozen_cell_line_diffs": frozen_diff,
            "e160_diff": _code_lines_changed(e0, e1), "docprior_diff": _code_lines_changed(d0, d1),
            "frozen_layout_kept": json.dumps(f1, separators=(",", ":")).encode() == fz1}


def static_checks(nb: dict) -> dict:
    """Compile every layer that runs (notebook code cells, frozen code cells, probe_core2 = CORE + V17_PATCH, RUNNER,
    MODULES, the e160 source) and check the src0 invariants by AST / tokens; nothing is executed."""
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    ip, ie = _pinned_index(nb), _e160_index(nb)
    body = mf.unpack_v66ag(_src(nb["cells"][ip]))
    tree = ast.parse(body)
    mods = {}
    for n in tree.body:
        if (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript)
                and getattr(n.targets[0].value, "id", None) == "MODULES"):
            mods[n.targets[0].slice.value] = n.value.value
    shas = ast.literal_eval([n for n in tree.body if isinstance(n, ast.Assign)
                             and getattr(n.targets[0], "id", None) == "MODULE_SHA256"][0].value)
    for k, v in mods.items():
        compile(v, k, "exec")
        assert hashlib.sha256(v.encode()).hexdigest() == shas[k], k
    _, fz = frozen_of(_src(nb["cells"][ip]))
    f = json.loads(fz)
    for k, c in enumerate(f["cells"]):
        if c["cell_type"] == "code":
            compile(_src(c), f"frozen_cell_{k}", "exec")
    s34 = _src(f["cells"][34])
    t34 = ast.parse(s34)
    lit = {x.targets[0].id: x.value.value for x in t34.body if isinstance(x, ast.Assign)
           and isinstance(x.value, ast.Constant) and isinstance(getattr(x.targets[0], "id", None), str)}
    probe = lit["CORE"] + lit["V17_PATCH"]
    compile(probe, "probe_core2.py", "exec")
    compile(lit["RUNNER"], "pc_runner.py", "exec")
    toks = [t.string for t in tokenize.generate_tokens(io.StringIO(probe).readline) if t.type == tokenize.STRING]
    assert not [t for t in toks if t in ("'sm'", '"sm"') or "src_mask" in t], "probe_core2 still names 'sm' / src_mask"
    sfx = [t for t in toks if t.strip("'\"") in ("src_mask", "src_observed")]
    assert sfx == ["'src_observed'"], f"only the dead np.full default may name src_observed: {sfx}"
    names = [t.string for t in tokenize.generate_tokens(io.StringIO(probe).readline) if t.type == tokenize.NAME]
    assert names.count("_SRC_BONUS") == 1 and names.count("_SRC_BITS") == 1, "the two env reads only"
    s26 = _src(f["cells"][26])
    assert "SRC_BONUS, SRC_BITS = 0.0, 0" in s26 and "src_mask" not in s26
    _, e = mr.unpack_e160(_src(nb["cells"][ie]))
    compile(e, "e160", "exec")
    fn = [x for x in ast.parse(e).body if isinstance(x, ast.FunctionDef) and x.name == "_fc_catalogue"]
    assert len(fn) == 1
    cols = [x for x in ast.walk(fn[0]) if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", None) == "cols"]
    assert len(cols) == 1 and ast.literal_eval(cols[0].value) == ["lsid", "lpmid", "lotus_refs", "np"]
    consts = [x.value for x in ast.walk(fn[0]) if isinstance(x, ast.Constant) and isinstance(x.value, str)]
    assert not [x for x in consts if "src" in x], consts
    rets = [x for x in ast.walk(fn[0]) if isinstance(x, ast.BinOp) and isinstance(x.right, ast.Tuple)]
    assert len(rets) == 2 and all(isinstance(r.right.elts[-1], ast.Constant) and r.right.elts[-1].value == 0
                                  for r in rets), "every catalogue entry ends with src = 0"
    dp = mf.unpack_v66ag(_src(nb["cells"][_docprior_index(nb)]))
    fn = [x for x in ast.parse(dp).body if isinstance(x, ast.FunctionDef) and x.name == "_load_pop_prior"]
    consts = [x.value for x in ast.walk(fn[0]) if isinstance(x, ast.Constant) and isinstance(x.value, str)]
    assert not [x for x in consts if x.startswith("src_")], consts
    res = scan(nb)
    assert not res["uses"], res["uses"]
    cls = lambda hs: dict(sorted({h["class"]: sum(1 for x in hs if x["class"] == h["class"]) for h in hs}.items()))  # noqa: E731
    return {"modules": sorted(mods), "frozen_code_cells": sum(c["cell_type"] == "code" for c in f["cells"]),
            "scan_layers": res["layers"], "primary_classes": cls(res["primary"]), "group_classes": cls(res["group"]),
            "info_classes": cls(res["info"]), "uses": len(res["uses"]), "info_code_loads": len(res["info_code_loads"])}


def smoke(arm: str, tmp: Path) -> dict:
    """Offline: the src0 notebook vs its parent (cell for cell, frozen cells, V17_PATCH, e160), the static checks and
    the all-layer scan (no use left; the parent has some), and the parent builder's own smoke on the src0 notebook
    (make_hjrrf.smoke: our DreaMS cell with stubs; nothing third-party runs)."""
    a = ARMS[arm]
    path = OUT_DIR / f"{a['slug']}.ipynb"
    nb = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else build(arm)
    parent = json.loads(a["parent"].read_text(encoding="utf-8"))
    rep = {"diff": diff_report(parent, nb), "static": static_checks(nb)}
    pres = scan(parent)
    assert pres["uses"], "the parent should still show the source-group reads"
    rep["parent_uses"] = len(pres["uses"])
    if a["builder"] == "hjrrf":
        import make_hjrrf as mh
        tmp.mkdir(parents=True, exist_ok=True)
        (tmp / "nb").mkdir(exist_ok=True)
        (tmp / "nb" / f"{a['slug']}.ipynb").write_text(json.dumps(nb), encoding="utf-8")
        saved_out, saved_arm = mh.OUT_DIR, mh.ARMS.get(arm)
        mh.OUT_DIR = tmp / "nb"
        mh.ARMS[arm] = dict(mh.ARMS[a["builder_arm"]], slug=a["slug"])
        try:
            rep["hj_smoke"] = mh.smoke(arm, tmp / "hj")
        finally:
            mh.OUT_DIR = saved_out
            if saved_arm is None:
                mh.ARMS.pop(arm, None)
            else:
                mh.ARMS[arm] = saved_arm
    return rep


# --- Kaggle (main only) -----------------------------------------------------------------------------------------------

def _body(arm: str, own: str) -> dict:
    """The parent's push body (same data sources, kernel mounts, GPU, Docker image), with the src0 notebook."""
    a = ARMS[arm]
    nb = json.loads(write(arm).read_text(encoding="utf-8"))
    _, meta = mr.fork_notebook()
    kernels = list(meta["kernelDataSources"])
    if a["builder"] == "hjrrf":
        import make_hjrrf as mh
        kernels += list(mh.ARMS[a["builder_arm"]].get("kernels", mh.HJ_KERNELS))
    assert a["title"].lower().replace(" ", "-") == a["slug"]
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]), "kernelDataSources": kernels,
            "modelDataSources": [], "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _lease(slug: str, minutes: int) -> None:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {minutes}\n")


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def push(a: argparse.Namespace) -> int:
    import make_swap as ms
    arm = ARMS[a.arm]
    own = kc.owner(a.owner)
    slug = arm["slug"]
    body = _body(a.arm, own)
    res = scan(json.loads(body["text"]))
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    ms._wait_slot(own, slug, a)          # scripts/gpu_slots.py: fewer than 2 casmi GPU kernels RUNNING/QUEUED
    _lease(slug, arm["lease_min"])
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": a.arm, "slug": slug, "version": ver,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    if not a.wait:
        return 0
    return wait(a, own, ver)


def wait(a: argparse.Namespace, own: str, ver) -> int:
    slug = ARMS[a.arm]["slug"]
    assert slug in OWN
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            break
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(300.0, a.poll_s))
    if a.fetch and st == "COMPLETE":
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        return verify(a.arm, fetch(own, a.arm, f"v{ver}"))
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission[^/]*\.csv|hj_[a-z0-9_]*\.(?:json|parquet)|c2[a-z_]*\.(json|csv)|w10_[a-z_]+\.json|"
                  r"uniq_audit\.json|apex_extlib_audit\.json|e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json|"
                  r"pc_lists\.json|pubchem_promotion_audit\.csv|run_manifest\.json|frozen_candidate_evidence\.parquet)$")


def fetch(own: str, arm: str, tag: str) -> Path:
    import requests
    slug = ARMS[arm]["slug"]
    dest = FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": own, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if KEEP.match(name) and ".." not in name:
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {_rel(dest)}")
    for line in lines:
        if "depositor-source bonus" in line or line.startswith(("[hj]", "[w10", "[c2")) or "merge stats" in line:
            kc.say("  " + line[:600])
    return dest


def verify(arm: str, dest: Path) -> int:
    """The parent builder's output check, then the src0 marks in the log, the diff vs the parent's fetched output."""
    a = ARMS[arm]
    if a["builder"] == "hjrrf":
        import make_hjrrf as mh
        rc = mh.check(a["builder_arm"], dest)
    else:
        rc = mf.check(a["builder_arm"], dest)
    log = (dest / f"{a['slug']}.log.txt").read_text() if (dest / f"{a['slug']}.log.txt").is_file() else ""
    src0_log = "depositor-source bonus 0.0 bits 0" in log
    kc.say(f"log shows 'depositor-source bonus 0.0 bits 0': {src0_log} (the frozen pipeline's own print, cell 26)")
    ref = max(FETCH_DIR.glob(f"{a['parent_slug']}_v*"), default=None, key=lambda p: p.stat().st_mtime)
    if ref is not None and (ref / "submission.csv").is_file() and (dest / "submission.csv").is_file():
        x, y = mf._lists(ref / "submission.csv"), mf._lists(dest / "submission.csv")
        d = mf.diff_lists(y, x)
        r1 = sum(1 for m in x if x[m][:1] != y.get(m, [])[:1])
        kc.say(f"vs {ref.name}: {len(d)} lists differ, {r1} rank-1 changes")
    return rc if src0_log or not log else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "check", "push", "wait", "fetch", "verify"))
    p.add_argument("path", nargs="?", default=None, help="check: the notebook to scan")
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--no-rebuild-check", action="store_true", help="notebook: skip the parent builder comparison")
    p.add_argument("--show-info", action="store_true")
    p.add_argument("--retry-gpu-s", type=float, default=10 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="latest")
    a = p.parse_args(argv)
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd == "check":
        if not a.path:
            p.error("check needs NOTEBOOK")
        res = scan(json.loads(Path(a.path).read_text(encoding="utf-8")))
        report_scan(res, a.show_info)
        kc.say("CHECK " + ("OK: no load or use of the source-group column" if not res["uses"] else "FAILED"))
        return 0 if not res["uses"] else 1
    if a.cmd == "notebook":
        for arm in arms:
            write(arm, not a.no_rebuild_check)
        return 0
    if a.cmd == "smoke":
        import tempfile
        for arm in arms:
            with tempfile.TemporaryDirectory() as td:
                rep = smoke(arm, Path(td))
            kc.say(f"smoke OK {arm}: " + json.dumps(rep, default=str)[:4000])
        return 0
    if len(arms) != 1:
        p.error(f"{a.cmd} needs one --arm")
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    if a.cmd == "wait":
        return wait(a, own, "current")
    if a.cmd == "fetch":
        fetch(own, a.arm, a.version_tag)
        return 0
    return verify(a.arm, FETCH_DIR / f"{ARMS[a.arm]['slug']}_{a.version_tag}")


if __name__ == "__main__":
    sys.exit(main())
