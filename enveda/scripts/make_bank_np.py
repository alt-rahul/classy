"""W15 NP-JUDGE: the bank-np fork run (casmi26-0527-bank-np) with the full mask, the molecule subset and the
src-free frozen pipeline. Docs: docs/W15_NP_JUDGE.md.

Base: ``scripts/make_rrf_bank.py --bank np`` (the bank v1 stack: the fork with RRF off, the e160 / w4 dumps, the NLC +
swap tail with the _C2_E160_STATE export and bank_swap_all.json, the bank dump; the 265 bank InChIKey14 dropped from
a copy of train.parquet in the kernel). Added here (each a no-op unless the NP bank's environment is set):

1. Molecule subset, fixed before any result: the np-examples with neutral mass <= 600 Da (222 of 250; the 28 heavier
   ones, 608-1109 Da, are far outside the test's 246-439 Da and the most expensive to score). The setup cell filters
   its copies of bank_test.parquet and bank_sample_submission.csv to them. Reason: the 3.3 GPU h budget; the 250
   run was estimated at 3.2-3.4 h from bank v1's stage times.
2. ExtLib (fork cell 17, packed): Source A (taeyangg4 GNPS-full, 136 rows / 76 bank structures) and Source B
   (samartalwar MassBank harmonised, 8,564 rows / 215 structures incl. one metric-key twin) drop the rows of bank
   structures (InChIKey14 in bank_exclude_ik14.txt or BANK_EXTRA_IK14).
3. Frozen 0.465 pipeline (FROZEN_B64 in the pinned cell, frozen cell 36): the external-reference extension of the
   spectrum cache (MassBank / MoNA / GNPS spectra of train structures; 30 bank structures, 60 delta rows) skips the
   bank structures; its pinned row / key counts are checked as (added + skipped).
4. The src-free frozen pipeline (SRC_BONUS 0, no pc_src_mask load): ``scripts/make_src0.py`` (W18), applied when
   present; ``check`` decodes every layer and reports each pc_src_mask mention.

Commands::

    python scripts/make_bank_np.py notebook            # build + static checks (dist/kaggle/w15/casmi26-0527-bank-np.ipynb)
    python scripts/make_bank_np.py check                # decode the built notebook, list every src_mask mention
    python scripts/make_bank_np.py push [--wait --fetch] # GPU lease protocol (scripts/gpu_slots.py), private, T4
    python scripts/make_bank_np.py wait --fetch          # output-listing wait (poll >= 300 s), then fetch
"""

from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import lzma
import re
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_rrf_bank as mb  # noqa: E402

ROOT = kc.ENV_ROOT
SLUG, TITLE = "casmi26-0527-bank-np", "CASMI26 0527 bank np"
DATASET = "ograhulrajkumar/casmi-bank-np-v1"
OUT = ROOT / "dist" / "kaggle" / "w15" / f"{SLUG}.ipynb"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
BANK_NP_DIR = ROOT / "data" / "processed" / "bank_np"
MAX_MASS = 600.0
# metric-key twins of bank structures in an external library, not in train (scratchpad extkeys.py, 12-08):
# MassBank harmonised (Source B) holds WRIZWKOAYKZGHB, same metric key as a bank structure
EXTRA_IK14 = ("WRIZWKOAYKZGHB",)
LEASE_MIN = 210
EXTLIB_HEAD = "Stage 7: Dual-Band External Spectral Library Promotion"


def keep_ids() -> list[str]:
    import pandas as pd
    t = pd.read_parquet(BANK_NP_DIR / "bank_truth.parquet", columns=["molecule_id", "mono_mass"])
    return sorted(t.molecule_id[t.mono_mass <= MAX_MASS].astype(str))


# --- setup cell ---------------------------------------------------------------------------------------------

SETUP_COPY_ANCHOR = "_bk_sh.copyfile(_BK_DIR + '/bank_sample_submission.csv', BANK_COMP + '/sample_submission.csv')\n"
SETUP_SUBSET = r'''# ours (W15 NP-JUDGE): molecule subset fixed before any result (np-examples with neutral mass <= 600 Da; the
# test's molecules are 246-439 Da). Both copies are filtered; the bank dataset itself is unchanged.
_BK_KEEP = frozenset(__KEEP__)
if _bk_os.path.isfile(_BK_DIR + '/bank_exclude_ik14.txt'):
    import pandas as _bk_pd0, pyarrow as _bk_pa0, pyarrow.compute as _bk_pc0, pyarrow.parquet as _bk_pq0
    _bk_t0 = _bk_pq0.read_table(BANK_COMP + '/test.parquet')
    _bk_t1 = _bk_t0.filter(_bk_pc0.is_in(_bk_t0['molecule_id'], value_set=_bk_pa0.array(sorted(_BK_KEEP))))
    assert set(_bk_t1['molecule_id'].to_pylist()) == set(_BK_KEEP) and _bk_t1.schema == _bk_t0.schema
    _bk_pq0.write_table(_bk_t1, BANK_COMP + '/test.parquet')
    _bk_s0 = _bk_pd0.read_csv(BANK_COMP + '/sample_submission.csv', dtype=str)
    _bk_s0 = _bk_s0[_bk_s0.molecule_id.isin(_BK_KEEP)]
    assert len(_bk_s0) == len(_BK_KEEP)
    _bk_s0.to_csv(BANK_COMP + '/sample_submission.csv', index=False)
    print('[bank] W15 subset:', len(_BK_KEEP), 'molecules,', _bk_t1.num_rows, 'of', _bk_t0.num_rows, 'spectra', flush=True)
    del _bk_t0, _bk_t1, _bk_s0
'''
SETUP_ENV_ANCHOR = "    _bk_os.environ.update(BANK_META_TRAIN=_BK_TRAIN_SRC, BANK_EXCLUDE_FILE=_BK_EXCL)\n"
SETUP_ENV = r'''    # ours (W15 NP-JUDGE): the same structures leave the external libraries too (ExtLib sources A / B in cell 17, the
    # frozen pipeline's external-reference cache); BANK_EXTRA_IK14 = metric-key twins found only in those libraries
    _bk_os.environ['BANK_EXTRA_IK14'] = ','.join(__EXTRA__)
    _BK_NP_X = frozenset(_bk_x) | frozenset(__EXTRA__)

    def _bk_np_exclude_set():
        return _BK_NP_X
'''


def patch_setup(src: str, keep: list[str]) -> str:
    assert src.count(SETUP_COPY_ANCHOR) == 1 and src.count(SETUP_ENV_ANCHOR) == 1
    src = src.replace(SETUP_COPY_ANCHOR, SETUP_COPY_ANCHOR + SETUP_SUBSET.replace("__KEEP__", repr(tuple(keep))))
    return src.replace(SETUP_ENV_ANCHOR, SETUP_ENV_ANCHOR + SETUP_ENV.replace("__EXTRA__", repr(tuple(EXTRA_IK14))))


# --- ExtLib cell (fork cell 17, packed) ---------------------------------------------------------------------

_XS = "(globals().get('_bk_np_exclude_set') or (lambda: frozenset()))()"
EXTLIB_PATCHES = (
    ("      if 'exact_mass' in meta_df.columns:\n"
     "        meta_df = meta_df[meta_df['exact_mass'].notna() & (meta_df['exact_mass'] > 0)].copy()\n",
     f"      _bk_xs = {_XS}   # ours (NP bank): bank structures leave Source A\n"
     "      if _bk_xs and 'inchikey14' in meta_df.columns:\n"
     "        _bk_n0 = len(meta_df)\n"
     "        meta_df = meta_df[~meta_df['inchikey14'].astype(str).str[:14].isin(_bk_xs)].copy()\n"
     "        print(f'[apex-extlib] NP bank: Source A rows of bank structures dropped: {_bk_n0 - len(meta_df)}')\n"
     "      if 'exact_mass' in meta_df.columns:\n"
     "        meta_df = meta_df[meta_df['exact_mass'].notna() & (meta_df['exact_mass'] > 0)].copy()\n"),
    ("          columns=['smiles', 'exact_mass', 'ion_mode', 'mzs', 'intensities', 'is_casmi_subset'],\n",
     "          columns=['smiles', 'exact_mass', 'ion_mode', 'mzs', 'intensities', 'is_casmi_subset']\n"
     f"          + (['inchikey'] if {_XS} else []),   # ours (NP bank)\n"),
    ("      mb_df = mb_df[(~mb_df.is_casmi_subset.astype(bool)) & mb_df.smiles.notna()]\n",
     "      mb_df = mb_df[(~mb_df.is_casmi_subset.astype(bool)) & mb_df.smiles.notna()]\n"
     f"      _bk_xs = {_XS}   # ours (NP bank): bank structures leave Source B\n"
     "      if _bk_xs:\n"
     "        _bk_n0 = len(mb_df)\n"
     "        mb_df = mb_df[~mb_df['inchikey'].astype(str).str[:14].isin(_bk_xs)]\n"
     "        print(f'[apex-extlib] NP bank: Source B rows of bank structures dropped: {_bk_n0 - len(mb_df)}')\n"),
)

# --- frozen pipeline cell 36 (external-reference extension) -------------------------------------------------

FROZEN_PATCHES = (
    ("        extra_meta, extra_mz, extra_it, used_keys = [], [], [], set()\n",
     "        extra_meta, extra_mz, extra_it, used_keys = [], [], [], set()\n"
     "        _bk_xk = set()   # ours (NP bank): the bank structures' external reference spectra stay out of the library\n"
     "        if os.environ.get('BANK_EXCLUDE_FILE'):\n"
     "            _bk_xk = {l.strip() for l in open(os.environ['BANK_EXCLUDE_FILE']) if l.strip()}\n"
     "            _bk_xk |= {k for k in os.environ.get('BANK_EXTRA_IK14', '').split(',') if k}\n"
     "        _bk_skip_rows, _bk_skip_keys = 0, set()\n"),
    ("                extra_meta.append(d); extra_mz.append(x); extra_it.append(y); used_keys.add(r['scorer_key'])\n",
     "                if str(r['scorer_key'])[:14] in _bk_xk:   # ours (NP bank)\n"
     "                    _bk_skip_rows += 1; _bk_skip_keys.add(r['scorer_key']); continue\n"
     "                extra_meta.append(d); extra_mz.append(x); extra_it.append(y); used_keys.add(r['scorer_key'])\n"),
    ("        check(len(extra_meta) == pins['added_rows'] and len(used_keys) == pins['added_keys'], "
     "'eligible extension count differs')\n",
     "        check(len(extra_meta) + _bk_skip_rows == pins['added_rows'] and len(used_keys | _bk_skip_keys) == "
     "pins['added_keys'], 'eligible extension count differs')   # ours (NP bank): skipped bank rows counted\n"
     "        if _bk_skip_rows:\n"
     "            print(f'[bank] external reference: {_bk_skip_rows} rows / {len(_bk_skip_keys)} bank structures left out', flush=True)\n"),
    ("        return dict(path=str(target), added=len(extra_meta), keys=len(used_keys), base_rows=n, error=None)\n",
     "        return dict(path=str(target), added=len(extra_meta), keys=len(used_keys), base_rows=n, error=None,\n"
     "                    bank_skipped_rows=_bk_skip_rows, bank_skipped_keys=len(_bk_skip_keys))   # ours (NP bank)\n"),
)


def _src(c: dict) -> str:
    return "".join(c["source"]) if isinstance(c["source"], list) else c["source"]


def _unpack(cell_src: str) -> str:
    return mb._unpack_v66ag(cell_src)[1]


def _try_unpack(cell_src: str) -> str:
    try:
        return _unpack(cell_src)
    except (AssertionError, AttributeError, ValueError, lzma.LZMAError):
        return ""


def _repack(cell_src: str, body: str, note: str) -> str:
    """Repack a V66AG cell with a new body; header line kept, note added (as make_rrf_bank.patch_v66ag_cell)."""
    compile(body, "w15_patched", "exec")
    packed = base64.b85encode(lzma.compress(body.encode("utf-8"))).decode()
    h = hashlib.sha256(body.encode("utf-8")).hexdigest()
    first = cell_src.split("\n")[0]
    second = cell_src.split("\n")[1] if cell_src.split("\n")[1].startswith("# ours") else ""
    tail = f"exec(compile(_v66ag_body, 'v66ag_source_cell_{first.split('cell ')[1].split(',')[0]}', 'exec'), globals())\n"
    return (f"{first}\n" + (second + "\n" if second else "") + f"# ours (W15 NP bank): {note}\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{packed}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{h}'\n" + tail)


def _replace_all(text: str, patches, what: str) -> str:
    for old, new in patches:
        assert text.count(old) == 1, (what, old[:80])
        text = text.replace(old, new)
    return text


def patch_extlib(cells: list) -> int:
    hits = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "_v66ag_b64.b85decode" in _src(c)
            and EXTLIB_HEAD in _try_unpack(_src(c)).split("\n")[0]]
    assert len(hits) == 1, hits
    i = hits[0]
    body = _replace_all(_unpack(_src(cells[i])), EXTLIB_PATCHES, "extlib")
    cells[i]["source"] = _repack(_src(cells[i]), body, "ExtLib sources A and B drop the bank structures' rows "
                                 "(scripts/make_bank_np.py; no-op without _bk_np_exclude_set)")
    return i


def _frozen_edit(cells: list, fn, note: str) -> int:
    """Apply fn(frozen_notebook_dict) -> None to FROZEN_B64 in the pinned cell; FROZEN_SHA256 follows."""
    hits = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "_v66ag_b64.b85decode" in _src(c)
            and "FROZEN_B64 = '" in _try_unpack(_src(c))]
    assert len(hits) == 1, hits
    i = hits[0]
    body = _unpack(_src(cells[i]))
    lines = body.split("\n")
    i_sha = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_SHA256 = '")]
    i_b64 = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_B64 = '")]
    assert len(i_sha) == 1 and len(i_b64) == 1
    old_sha = lines[i_sha[0]].split("'")[1]
    fz = base64.b64decode(lines[i_b64[0]].split("'")[1])
    assert hashlib.sha256(fz).hexdigest() == old_sha
    nb = json.loads(fz.decode("utf-8"))
    fn(nb)
    new_fz = json.dumps(nb).encode("utf-8")
    new_sha = hashlib.sha256(new_fz).hexdigest()
    lines[i_sha[0]] = f"FROZEN_SHA256 = '{new_sha}'   # ours (W15 NP bank): {note}; was {old_sha}"
    lines[i_b64[0]] = f"FROZEN_B64 = '{base64.b64encode(new_fz).decode()}'"
    cells[i]["source"] = _repack(_src(cells[i]), "\n".join(lines), note)
    return i


def _patch_frozen_extref(nb: dict) -> None:
    done = []
    for j, c in enumerate(nb["cells"]):
        if c.get("cell_type") != "code":
            continue
        s = _src(c)
        if "def _build_external_reference_cache(" in s:
            t = _replace_all(s, FROZEN_PATCHES, "frozen extref")
            compile(t, f"frozen_cell_{j}", "exec")
            c["source"] = t.splitlines(keepends=True)
            done.append(j)
    assert len(done) == 1, done


def apply_src0(nb: dict) -> tuple[dict, str]:
    """W18's src-free patch of FROZEN_B64 (scripts/make_src0.py), if present. Returns (notebook, status)."""
    p = Path(__file__).resolve().parent / "make_src0.py"
    if not p.is_file():
        return nb, "make_src0.py missing"
    import importlib
    m = importlib.import_module("make_src0")
    for name in ("apply_src0", "patch_notebook", "apply", "src0_notebook"):
        fn = getattr(m, name, None)
        if callable(fn):
            out = fn(nb)
            return (out if isinstance(out, dict) else nb), f"make_src0.{name}"
    return nb, "make_src0.py has no known entry point"


def build(src0: bool = True) -> tuple[dict, dict]:
    mb.use_bank("np")
    nb = mb.build()
    cells = nb["cells"]
    assert cells[2].get("id") == "w4-bank-setup"
    keep = keep_ids()
    cells[2]["source"] = patch_setup(_src(cells[2]), keep)
    i_ext = patch_extlib(cells)
    i_pin = _frozen_edit(cells, _patch_frozen_extref, "frozen cell 36 external-reference cache skips the bank structures")
    status = "not applied"
    if src0:
        nb, status = apply_src0(nb)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    meta = {"keep": len(keep), "max_mass": MAX_MASS, "extra_ik14": list(EXTRA_IK14), "extlib_cell": i_ext,
            "pinned_cell": i_pin, "src0": status}
    nb["metadata"].setdefault("w4_rrf", {}).setdefault("bank", {})["w15"] = meta
    return nb, meta


# --- deep decode: every layer of the notebook, for the src-mask audit ---------------------------------------

def _layers(text: str, name: str, out: list, depth: int = 0) -> None:
    out.append((name, text))
    if depth > 6:
        return
    for m in re.finditer(r"b85decode\('([^']+)'\)", text):
        try:
            _layers(lzma.decompress(base64.b85decode(m.group(1))).decode("utf-8"), name + "/b85lzma", out, depth + 1)
        except Exception:  # noqa: BLE001
            pass
    for m in re.finditer(r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*) = '([A-Za-z0-9+/=]{200,})'", text):
        raw = None
        try:
            raw = base64.b64decode(m.group(2))
        except Exception:  # noqa: BLE001
            continue
        for dec in (lambda b: b, zlib.decompress, lzma.decompress):
            try:
                t = dec(raw).decode("utf-8")
            except Exception:  # noqa: BLE001
                continue
            try:
                j = json.loads(t)
                if isinstance(j, dict) and "cells" in j:
                    for k, c in enumerate(j["cells"]):
                        _layers(_src(c), f"{name}/{m.group(1)}[{k}]", out, depth + 1)
                    break
            except Exception:  # noqa: BLE001
                pass
            _layers(t, f"{name}/{m.group(1)}", out, depth + 1)
            break
    # long Python string literals (module sources stored as strings): decode the escapes
    for m in re.finditer(r"(?m)^([A-Za-z_][A-Za-z0-9_]*) = ('(?:[^'\\\n]|\\.){500,}')\s*$", text):
        try:
            val = ast.literal_eval(m.group(2))
        except Exception:  # noqa: BLE001
            continue
        if isinstance(val, str):
            _layers(val, f"{name}/{m.group(1)}(str)", out, depth + 1)


def src_mask_mentions(nb: dict) -> list[tuple[str, int, str]]:
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            _layers(_src(c), f"cell{i}:{c.get('id')}", out)
    hits = []
    for name, text in out:
        for k, ln in enumerate(text.split("\n")):
            if re.search(r"src_mask|SRC_BONUS|SRC_BITS", ln):
                hits.append((name, k + 1, ln.strip()[:220]))
    return hits


def check(nb: dict) -> int:
    hits = src_mask_mentions(nb)
    seen = set()
    for name, k, ln in hits:
        key = (name.split("/")[-1], ln)
        if key in seen:
            continue
        seen.add(key)
        kc.say(f"  {name} l.{k}: {ln}")
    kc.say(f"src_mask / SRC_BONUS / SRC_BITS mentions: {len(hits)} lines ({len(seen)} distinct)")
    loads = [h for h in hits if re.search(r"np\.load\(.*src_mask", h[2])]
    kc.say(f"np.load of a src_mask file: {len(loads)} line(s) (each must sit behind a guard that is false)")
    return 0


# --- Kaggle ---------------------------------------------------------------------------------------------------

def write(src0: bool = True) -> Path:
    nb, meta = build(src0)
    for c in nb["cells"]:
        if "—" in _src(c) and c.get("id", "").startswith(("w4-", "bank-")):
            kc.die("em-dash in an inserted cell")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {OUT.relative_to(ROOT)}: {len(nb['cells'])} cells, {OUT.stat().st_size / 1e6:.2f} MB; {meta}")
    return OUT


def _body(own: str, nb: dict) -> dict:
    _, meta = mr.fork_notebook()
    datasets = list(meta["datasetDataSources"]) + [DATASET]
    body = {"slug": f"{own}/{SLUG}", "newTitle": TITLE, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": datasets,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _lease_path() -> Path:
    return ROOT / "logs" / "gpu_lease" / SLUG


def push(a: argparse.Namespace) -> int:
    import make_swap as ms
    own = kc.owner(a.owner)
    if kc.dataset_status(*DATASET.split("/")) != "READY":
        kc.die(f"{DATASET} not READY")
    nb = json.loads(OUT.read_text(encoding="utf-8"))
    st = (nb["metadata"].get("w4_rrf", {}).get("bank", {}).get("w15") or {}).get("src0", "")
    if not str(st).startswith("make_src0.") and not a.allow_src_on:
        kc.die(f"src0 patch not applied ({st}); main's rule: bank-np runs src-free")
    body = _body(own, nb)
    ms._wait_slot(own, SLUG, a)
    _lease_path().parent.mkdir(parents=True, exist_ok=True)
    _lease_path().write_text(f"W15 {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {LEASE_MIN}\n")
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    with (OUT.parent / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": SLUG, "version": ver, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": SLUG})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, {len(pm.get('datasetDataSources') or [])} datasets")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    return wait_fetch(own, ver, a)


DONE = re.compile(r"^bank_dump\.json$")


def wait_fetch(own: str, ver, a: argparse.Namespace) -> int:
    import make_glft as mg
    mg.OWNER = own
    st = mg.wait_out(SLUG, DONE, poll_s=max(300.0, a.poll_s), timeout_s=a.timeout)
    if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
        try:
            _lease_path().unlink()
        except FileNotFoundError:
            pass
    kc.say(f"kernel {own}/{SLUG} v{ver}: {st}")
    if a.fetch and st == "COMPLETE":
        fetch(own, f"v{ver}" if ver not in (None, "current") else a.version_tag)
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, tag: str) -> Path:
    mb.use_bank("np")
    return mb.fetch(own, tag)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "check", "push", "wait", "fetch"))
    p.add_argument("--owner", default=None)
    p.add_argument("--no-src0", action="store_true", help="notebook: do not apply make_src0 (check only)")
    p.add_argument("--allow-src-on", action="store_true", help="push: allow a notebook without the src0 patch")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--timeout", type=float, default=9 * 3600.0)
    p.add_argument("--retry-gpu-s", type=float, default=6 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--version-tag", default="v1")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(not a.no_src0)
        return check(json.loads(OUT.read_text(encoding="utf-8")))
    if a.cmd == "check":
        return check(json.loads(OUT.read_text(encoding="utf-8")))
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    if a.cmd == "wait":
        return wait_fetch(own, "current", a)
    fetch(own, a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
