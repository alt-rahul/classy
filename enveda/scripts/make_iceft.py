"""W8 ICE-FT: a timsTOF fine-tuned ICEBERG intensity model as a drop-in for the fork's e160 cell (docs/W8_ICEFT.md).

STATUS 2026-12-07: KILLED (e160 cap). e160 uses ICE only to reorder ranks 2-25 inside same-formula groups (rank 1
locked); in the exact step 6 replay on bank v1 even sign-flipped ICE moves final-list MRR@25 by -0.0018, so no
fine-tuned ICE can clear the +0.005 board bar. Arms built and tested, never pushed. Reusable: ``e160_input`` /
``e160_replay`` / ``transport`` / ``bank_lists_eval`` judge any ranks 2-25 reorder of e160 on a bank run, on CPU.

The fork's cell 36 (e160, packed source) runs ICEBERG in step 5 through ``fuse.run_ice(<pkg>, ...)``, which starts
``<pkg>/ice_runner.py <pkg> ...``; the runner loads ``<pkg>/ckpt/gen.pt`` and ``<pkg>/ckpt/inten.pt``
(``IntenGNN(**hyper_parameters)`` + strict ``load_state_dict``). There is no checkpoint option, so the patch stages a
copy of the package (symlinks, under the temp dir, never in /kaggle/working) whose ``ckpt/inten.pt`` is the fine-tuned
file and ``ckpt/gen.pt`` the stock generator, and passes that directory at both call sites (the site-ok branch and the
``_v9_stage_ice_pkg`` compat branch, which then stages from it). Fail-closed: a missing file, another sha256, other
architecture hyper-parameters (training-only keys such as learning_rate excluded) or other tensor names / shapes /
dtypes leave the stock package (the commit run raises so a broken arm never reaches the board; the scoring rerun goes
on with stock ICEBERG). The e160 audit json gets an ``iceft`` entry; nothing else in the cell changes.

Composable patches (all edit cell 36's packed source; each decodes the CURRENT blob, so they stack in any order)::

    import make_iceft
    nb = make_iceft.patch_ice(nb)                       # any fork-lineage notebook JSON -> copy with ICE-FT
    nb = make_iceft.repack_e160(nb, [f, g], note)       # decode once, apply str -> str patches f, g, encode once
    nb = make_iceft.ftpair(nb)                          # W1's GLACIER patch (scripts/make_glft.py) + ICE-FT

Arms (private, GPU T4, internet off, the fork's Docker image and data sources + the checkpoint source):

    iceft   casmi26-0527-swap-iceft   the swap arm's notebook (make_swap.build('swap'), code sha pinned) + patch_ice
    ftpair  casmi26-0527-ftpair       the swap arm's notebook + W1's patch_gl + patch_ice (needs make_glft.patch_gl)

Bank job (casmi26-iceft-bank, GPU, short): ICEBERG stock and fine-tuned scores of every candidate of the bank kernel's
final lists (``casmi26-0527-bank-v1`` output, ``casmi-bank-v1`` spectra; covered [M+H]+ / [M+Na]+ spectra, as e160);
``bank-scores`` adds metric keys locally and writes the harness parquets (molecule_id, metric_key, score) to
data/processed/iceft/; ``bank-eval`` applies the kill rule (positive same-formula groups, ICEBERG alone: rank-1 of the
fine-tuned model must beat stock by 0.02 or more).

NP job (w8-iceft-np-cpu, CPU, no lease): stock and fine-tuned ICEBERG on same-formula candidate sets (truth + W6-recipe
PubChem / NP-tier decoys) of the NP bank (casmi-bank-np-v1, the 250 enveda-np-examples) and the drug bank; ``np-eval``
reports the truth's rank per model separately for NP (all, identity fold 0, [M+H]+ only, with [M+Na]+) and drug.

Commands::

    python scripts/make_iceft.py notebook [--arm iceft|ftpair] [--ck ody]
    python scripts/make_iceft.py push --arm iceft [--wait-slot] [--wait --fetch]
    python scripts/make_iceft.py status|wait|fetch|check --arm iceft [--tag v1]
    python scripts/make_iceft.py bank-notebook | bank-push [--wait-slot] [--wait] | bank-fetch | bank-scores | bank-eval
    python scripts/make_iceft.py bank-after         # local wait (wait_bank_local.py, no API) for bank-v1, then bank-push --wait-slot
                                                    # --wait --fetch (fetch also runs bank-scores and bank-eval)
    python scripts/make_iceft.py np-notebook | np-push [--only np] [--wait --fetch] | np-wait | np-fetch | np-eval
    python scripts/make_iceft.py bank-lists          # list-level board rule from the fetched bank job (e160 replay)

GPU leases per docs/AGENT_RULES.md (scripts/gpu_slots.py, logs/gpu_lease/<slug>). Never submits. No third-party code
runs locally; checkpoints were only opened with torch.load(weights_only=True).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import re
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_rrf as mr  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "iceft"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
DATA_DIR = ROOT / "data" / "processed" / "iceft"
AGENT = "w8-iceft"
OWNER = "ograhulrajkumar"
E160_VAR = mr.E160_VAR

SWAP_SLUG = "casmi26-0527-swap"
SWAP_CODE_SHA = "596f4f3d6b4ee64b"          # casmi26-0527-swap v1 as pushed 2026-12-07 14:17 UTC (= make_swap.build)
STOCK_INTEN_SHA = "c49e330e049d3a8b0095026ed694fcf70045c24305354853732aaa5f89d55068"   # ahmedberatozer ckpt/inten.pt

# Fine-tuned intensity checkpoints. Checked offline 2026-12-07 with torch.load(weights_only=True) against the stock
# ckpt/inten.pt: same 80 tensor names / shapes / dtypes, 68 tensors changed, hyper_parameters equal except
# learning_rate (training only). ``src`` is a Kaggle dataset or kernel output attached to the arm.
CKPTS = {
    "ody": {"kind": "dataset", "src": "odyssey189/casmi26-c-timsice-t1v5-dens20-v1",
            "file": "timsice_t1v5_dens20_inten.pt", "bytes": 13792909,
            "sha256": "0b28157323369d74c7305bb7929f0c29b59370b8b4a4198172ee24ede27cbd15",
            "desc": "odyssey189 TIMSICE T1 v5 dens20 (MIT): official contrastive fine-tune of the msg_all intensity "
                    "model on train.parquet spectra; producer code in odyssey189/casmi26-c-release-1205-code"},
    # hukumjailer ICEBERG-PosNeg fold 0 (trainer in the notebook, asserts 0 NIST rows): still running on 12-07 14:50
    # UTC; fill sha256 / bytes after the key check of the finished file (then --ck hjpn).
    "hjpn": {"kind": "kernel", "src": "hukumjailer/casmi26-iceberg-posneg-fold0", "file": "inten_posneg_fold0.pt",
             "bytes": None, "sha256": None,
             "desc": "hukumjailer ICEBERG-PosNeg fold 0 (public notebook trainer, 0 NIST asserted)"},
}
DEFAULT_CK = "ody"

ARMS = {"iceft": {"slug": "casmi26-0527-swap-iceft", "title": "CASMI26 0527 swap iceft", "minutes": 70},
        "ftpair": {"slug": "casmi26-0527-ftpair", "title": "CASMI26 0527 ftpair", "minutes": 70}}
BANK = {"slug": "casmi26-iceft-bank", "title": "CASMI26 iceft bank", "minutes": 20, "ft_budget_s": 780.0,
        "bank_kernel": f"{OWNER}/casmi26-0527-bank-v1", "bank_dataset": f"{OWNER}/casmi-bank-v1"}

KEEP = re.compile(r"^(submission\.csv|submission_pre_(e160|strat|overlay|c2a?|c2probe)\.csv|c2_real_dryrun\.csv|"
                  r"c2a?_real_audit\.json|glft_audit\.json|e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json|"
                  r"ice_work/ice_out\.json(\.meta\.json)?|gl_work/gl_out\.json(\.meta\.json)?|"
                  r"iceft_(bank|np)_[a-z_]+\.(parquet|json))$")


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def code_sha(nb: dict) -> str:
    return hashlib.sha256("".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code").encode()).hexdigest()


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def _check_text(t: str, what: str) -> None:
    compile(t, what, "exec")
    for bad in ("/home/", "/root/", chr(0x2014)):
        assert bad not in t, (what, bad)


# --- the cell 36 patch ------------------------------------------------------------------------------------------

ICEFT_HELPER = r'''

# ===== ours (W8 ICE-FT, scripts/make_iceft.py): fine-tuned ICEBERG intensity model for step 5 =====
# __DESC__
# ice_runner.py loads <pkg>/ckpt/gen.pt + <pkg>/ckpt/inten.pt; _iceft_pkg stages a symlink copy of the ICEBERG package
# (temp dir) whose ckpt/inten.pt is the fine-tuned file, ckpt/gen.pt the stock generator. Fail-closed: missing file,
# other sha256, other architecture hyper-parameters or tensor names / shapes / dtypes -> the stock package (the commit
# run raises, the scoring rerun goes on with stock ICEBERG).
_ICEFT_FILE = '__FILE__'
_ICEFT_SHA256 = '__SHA__'
_ICEFT_TRAIN_HP = ('learning_rate', 'lr_decay_rate', 'weight_decay', 'warmup', 'sk_tau', 'contr_weight', 'loss_fn',
                   'track_cosine', 'dropout')
_ICEFT_STATE = {'status': 'init', 'file': _ICEFT_FILE}


def _iceft_pkg(pkg_dir, is_rerun):
    st = _ICEFT_STATE
    if st.get('status') == 'applied':
        return st['pkg']
    try:
        import hashlib as _ift_hl, tempfile as _ift_tf
        pkg = _ig_Path(str(pkg_dir))
        hits = sorted(_ig_Path('/kaggle/input').rglob(_ICEFT_FILE), key=lambda p: len(str(p)))
        if not hits:
            st['status'] = 'skipped: checkpoint not found'
        else:
            ck = hits[0]
            h = _ift_hl.sha256()
            with open(ck, 'rb') as fh:
                for b in iter(lambda: fh.read(1 << 22), b''):
                    h.update(b)
            st.update(ckpt=str(ck), sha256=h.hexdigest())
            if h.hexdigest() != _ICEFT_SHA256:
                st['status'] = 'skipped: sha256 mismatch'
            else:
                a = _ig_torch.load(str(pkg / 'ckpt' / 'inten.pt'), map_location='cpu', weights_only=True)
                b = _ig_torch.load(str(ck), map_location='cpu', weights_only=True)
                hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items()
                                if not str(k).startswith('_') and k not in _ICEFT_TRAIN_HP}
                shp = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
                same_hp, same_sd = hp(a) == hp(b), shp(a) == shp(b)
                n_chg = sum(1 for k, v in a['state_dict'].items() if not _ig_torch.equal(v, b['state_dict'][k])) if same_sd else -1
                st.update(same_hp=same_hp, same_tensors=same_sd, n_tensors=len(b['state_dict']), n_changed=n_chg)
                del a, b
                if not (same_hp and same_sd and n_chg > 0):
                    st['status'] = 'skipped: checkpoint does not match the stock architecture'
                else:
                    stg = _ig_Path(_ift_tf.gettempdir()) / 'iceft_pkg'
                    if stg.is_symlink() or stg.is_file():
                        stg.unlink()
                    elif stg.exists():
                        _ig_shutil.rmtree(stg)
                    (stg / 'ckpt').mkdir(parents=True)
                    for e in sorted(pkg.iterdir()):
                        if e.name != 'ckpt':
                            (stg / e.name).symlink_to(e, target_is_directory=e.is_dir())
                    for e in sorted((pkg / 'ckpt').iterdir()):
                        if e.name != 'inten.pt':
                            (stg / 'ckpt' / e.name).symlink_to(e, target_is_directory=e.is_dir())
                    (stg / 'ckpt' / 'inten.pt').symlink_to(ck)
                    st.update(status='applied', pkg=str(stg), stock_pkg=str(pkg))
    except Exception as _ift_e:
        st['status'] = f'error: {_ift_e!r}'
    print('[iceft] setup', _ig_json.dumps({k: v for k, v in st.items()}, default=str), flush=True)
    if st.get('status') != 'applied':
        if not is_rerun:
            raise RuntimeError(f"[iceft] not applied in the commit run: {st.get('status')}")
        return str(pkg_dir)
    return st['pkg']
'''

ICE_ANCHOR_HELPER = "\n\ndef _zscore_dict(smis, d):\n"
ICE_CALL_OLD = ("                _ice_out = _ice_fuse.run_ice(_ice_pkg, _items, workdir=str(_root / 'ice_work'), "
                "device=_dev, budget_s=_bgt, site=_site_dir)\n")
ICE_CALL_NEW = ("                _ice_out = _ice_fuse.run_ice(_iceft_pkg(_ice_pkg, _is_rerun), _items, "
                "workdir=str(_root / 'ice_work'), device=_dev, budget_s=_bgt, site=_site_dir)   # ours (W8 ICE-FT)\n")
STAGE_OLD = "                    _xargs = _v9_stage_ice_pkg(_ice_pkg, _stg, '/kaggle/input')\n"
STAGE_NEW = ("                    _xargs = _v9_stage_ice_pkg(_iceft_pkg(_ice_pkg, _is_rerun), _stg, '/kaggle/input')"
             "   # ours (W8 ICE-FT)\n")
AUDIT_ANCHOR = ("            _audit['n_gl_scored'] = sum(1 for v in _gl_out.values() if isinstance(v, dict) and "
                "any(x is not None for x in v.values()))\n")
AUDIT_LINE = ("            _audit['iceft'] = {_k: _v for _k, _v in _ICEFT_STATE.items() if _k != 'pkg'}"
              "   # ours (W8 ICE-FT)\n")


def helper_text(ck: str = DEFAULT_CK) -> str:
    c = CKPTS[ck]
    assert c["sha256"], f"checkpoint {ck!r} has no pinned sha256 yet"
    t = (ICEFT_HELPER.replace("__FILE__", c["file"]).replace("__SHA__", c["sha256"])
         .replace("__DESC__", f"{c['src']} {c['file']}: {c['desc']}"[:400].replace("\n", " ")))
    return t


def patch_ice_source(src: str, ck: str = DEFAULT_CK) -> str:
    """The decoded e160 source (fork's, or already patched by others) -> ICE-FT version. Pure text edit, anchored."""
    assert "_ICEFT_STATE" not in src, "ICE-FT already applied"
    for a in (ICE_ANCHOR_HELPER, ICE_CALL_OLD, STAGE_OLD, AUDIT_ANCHOR):
        assert src.count(a) == 1, f"anchor {a.strip()[:60]!r}: {src.count(a)} hits"
    helper = helper_text(ck)
    out = src.replace(ICE_ANCHOR_HELPER, helper.rstrip("\n") + "\n" + ICE_ANCHOR_HELPER)
    out = out.replace(ICE_CALL_OLD, ICE_CALL_NEW).replace(STAGE_OLD, STAGE_NEW)
    out = out.replace(AUDIT_ANCHOR, AUDIT_ANCHOR + AUDIT_LINE)
    compile(out, "e160_iceft", "exec")
    # reversible: undoing the four edits gives the input back exactly
    back = (out.replace(helper.rstrip("\n") + "\n" + ICE_ANCHOR_HELPER, ICE_ANCHOR_HELPER)
            .replace(ICE_CALL_NEW, ICE_CALL_OLD).replace(STAGE_NEW, STAGE_OLD).replace(AUDIT_LINE, ""))
    assert back == src, "ICE-FT patch is not a pure insertion / call-site swap"
    return out


def e160_index(nb: dict) -> int:
    idx = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and f"{E160_VAR} = '" in _src(c)]
    assert len(idx) == 1, f"{len(idx)} e160 cells"
    return idx[0]


def repack_e160(nb: dict, patches, note: str) -> dict:
    """Copy of ``nb`` whose e160 cell is decoded ONCE, run through every ``str -> str`` patch in order, encoded ONCE.
    ``note`` becomes a comment line right after the cell's first line (as the swap and W4 patches do)."""
    out = json.loads(json.dumps(nb))
    i = e160_index(out)
    cell_src = _src(out["cells"][i])
    _, src = mr.unpack_e160(cell_src)
    new_src = src
    for f in patches:
        new_src = f(new_src)
    compile(new_src, "e160_repacked", "exec")
    blob = base64.b64encode(zlib.compress(new_src.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == new_src
    lines = cell_src.split("\n")
    j = [k for k, ln in enumerate(lines) if ln.startswith(f"{E160_VAR} = '")]
    assert len(j) == 1
    lines[j[0]] = f"{E160_VAR} = '{blob}'"
    h0, h1 = (hashlib.sha256(x.encode()).hexdigest()[:16] for x in (src, new_src))
    lines.insert(1, f"# ours ({note}): packed source sha256 {h0} -> {h1} (scripts/make_iceft.py).")
    out["cells"][i]["source"] = "\n".join(lines)
    compile(out["cells"][i]["source"], "e160_cell", "exec")
    return out


def patch_ice(nb: dict, ck: str = DEFAULT_CK) -> dict:
    """Any fork-lineage notebook JSON -> a copy whose cell 36 runs step 5 ICEBERG with the fine-tuned intensity model."""
    return repack_e160(nb, [lambda s: patch_ice_source(s, ck)], f"W8 ICE-FT {ck}: step 5 run_ice -> fine-tuned inten.pt")


GL_CK = "pn"      # W1's patch_gl default: GLACIER-PosNeg fold 0 on every mapped adduct (GL-ALL)


def ftpair(nb: dict, ck: str = DEFAULT_CK, gl_ck: str = GL_CK) -> dict:
    """W1's fine-tuned GLACIER (scripts/make_glft.py ``patch_gl``, read only) + ICE-FT on one notebook.

    Cell 36 is decoded ONCE from ``nb``, run through W1's source patch (``make_glft.patch_e160_source``) and then
    ``patch_ice_source``, and encoded ONCE; W1's inserted cells (GL-ALL audit after cell 36, 5-of-5 rule after the
    swap cell) are taken from ``make_glft.patch_gl(nb)``. Checked: the result's packed source equals the sequential
    form (``patch_ice`` applied to ``patch_gl``'s output, which re-decodes W1's blob), so neither edit is lost."""
    import importlib
    mg = importlib.import_module("make_glft")
    if not hasattr(mg, "patch_gl"):
        raise RuntimeError("scripts/make_glft.py has no patch_gl yet (W1)")
    seq = patch_ice(mg.patch_gl(json.loads(json.dumps(nb)), gl_ck), ck)        # sequential reference
    i0 = e160_index(nb)
    _, orig = mr.unpack_e160(_src(nb["cells"][i0]))
    if hasattr(mg, "patch_e160_source"):
        out = mg.patch_gl(json.loads(json.dumps(nb)), gl_ck)
        i = e160_index(out)
        gl_src = mg.patch_e160_source(orig, gl_ck)
        assert mr.unpack_e160(_src(out["cells"][i]))[1] == gl_src, "patch_gl's blob != its source patch"
        base_cell = json.loads(json.dumps(nb))
        base_cell = {"cells": [dict(base_cell["cells"][i0], source=_src(base_cell["cells"][i0]))]}
        one = repack_e160(base_cell, [lambda s: mg.patch_e160_source(s, gl_ck), lambda s: patch_ice_source(s, ck)],
                          f"W1 GL-ALL {gl_ck} + W8 ICE-FT {ck}: one decode, both source patches, one encode")
        out["cells"][i]["source"] = one["cells"][0]["source"]
    else:
        out = seq
    i = e160_index(out)
    s_one = mr.unpack_e160(_src(out["cells"][i]))[1]
    s_seq = mr.unpack_e160(_src(seq["cells"][e160_index(seq)]))[1]
    assert s_one == s_seq, "single-encode and sequential FT-PAIR sources differ"
    assert "_ICEFT_STATE" in s_one and "_GLALL" in s_one and "_C2_E160_STATE" in s_one
    assert [c.get("id") for c in out["cells"]] == [c.get("id") for c in seq["cells"]]
    return out


# --- arms ---------------------------------------------------------------------------------------------------------

def swap_base() -> dict:
    import make_swap as ms
    nb = ms.build("swap")
    if not code_sha(nb).startswith(SWAP_CODE_SHA):
        kc.die(f"swap notebook code sha256 {code_sha(nb)[:16]} != pushed {SWAP_CODE_SHA} (swap changed: rebuild on purpose)")
    return nb


def build(arm: str, ck: str = DEFAULT_CK) -> dict:
    base = swap_base()
    out = patch_ice(base, ck) if arm == "iceft" else ftpair(base, ck)
    i = e160_index(out)
    if arm == "iceft":
        changed = [k for k, (a, b) in enumerate(zip(out["cells"], base["cells"])) if _src(a) != _src(b)]
        assert len(out["cells"]) == len(base["cells"]) and changed == [i], changed
    else:
        ids = [c.get("id") for c in out["cells"]]
        assert ids.count("w1-glall-audit") == 1 and ids.count("w1-glall-swap5") == 1, ids
        kept = [c for c in out["cells"] if c.get("id") not in ("w1-glall-audit", "w1-glall-swap5")]
        changed = [k for k, (a, b) in enumerate(zip(kept, base["cells"])) if _src(a) != _src(b)]
        assert len(kept) == len(base["cells"]) and changed == [i], changed
    _, s = mr.unpack_e160(_src(out["cells"][i]))
    assert s.count("_iceft_pkg(_ice_pkg, _is_rerun)") == 2 and "_C2_E160_STATE" in s
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    _check_text(helper_text(ck), "iceft_helper")
    out.setdefault("metadata", {})["w8_iceft"] = {
        "base": f"{OWNER}/{SWAP_SLUG} (make_swap.build('swap'), code sha256 {code_sha(base)[:16]})",
        "arm": arm, "ckpt": f"{CKPTS[ck]['src']} {CKPTS[ck]['file']} sha256 {CKPTS[ck]['sha256']}",
        "patched_cell": i}
    return out


def write(arm: str, ck: str = DEFAULT_CK) -> Path:
    nb = build(arm, ck)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}: {len(nb['cells'])} cells, code sha256 {code_sha(nb)[:16]}, "
           f"{p.stat().st_size / 1e6:.2f} MB, ckpt {ck}")
    return p


# --- Kaggle plumbing ------------------------------------------------------------------------------------------------

def _busy() -> dict:
    import gpu_slots
    return gpu_slots.busy_kernels(kc.owner())


def wait_slot(poll_s: float = 180.0, max_s: float = 10 * 3600.0) -> None:
    import gpu_slots
    t0 = time.time()
    while True:
        b = _busy()
        if len(b) < gpu_slots.MAX_SLOTS:
            kc.say(f"GPU slot free ({b})")
            return
        if time.time() - t0 > max_s:
            kc.die(f"no free GPU slot after {max_s:.0f} s: {b}")
        kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} slots busy {b} - check again in {poll_s:.0f} s "
               f"({time.time() - t0:.0f} s waited)")
        time.sleep(max(poll_s, 180.0))


def yield_to(slugs: list[str], max_s: float, poll_s: float = 300.0) -> None:
    """GPU priority (docs/AGENT_RULES.md): board arms, then the bank, then exploration. Wait (at most ``max_s``)
    until every higher-priority kernel in ``slugs`` has been pushed (its status is readable), so this push never takes
    the slot one of them is waiting for."""
    t0 = time.time()
    while slugs and time.time() - t0 < max_s:
        missing = []
        for s in slugs:
            try:
                kc.kernel_status(OWNER, s)
            except kc.KaggleError:
                missing.append(s)
        if not missing:
            kc.say(f"  {slugs} all pushed - going ahead")
            return
        kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} yielding to {missing} (not pushed yet; "
               f"{time.time() - t0:.0f} s of {max_s:.0f} s)")
        time.sleep(max(poll_s, 180.0))
    if slugs:
        kc.say(f"  yield limit {max_s:.0f} s reached - going ahead")


def _lease(slug: str, minutes: int) -> Path:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    p = LEASE_DIR / slug
    p.write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {minutes}\n")
    return p


def _unlease(slug: str) -> None:
    p = LEASE_DIR / slug
    if p.is_file() and p.read_text().startswith(AGENT):
        p.unlink()
        kc.say(f"  lease {p.name} removed")


def _meta() -> dict:
    _, meta = mr.fork_notebook()
    return meta


def save(slug: str, title: str, nb: dict, datasets: list[str], kernels: list[str], gpu: bool = True) -> dict:
    meta = _meta()
    body = {"slug": f"{OWNER}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": gpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(datasets),
            "competitionDataSources": list(meta.get("competitionDataSources") or [kc.COMPETITION]),
            "kernelDataSources": list(kernels), "modelDataSources": [], "categoryIds": []}
    if gpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    t0 = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                           "invalidKernelSources") if d.get(k)}
        if "session count" in str(problems.get("error", "")).lower() and time.time() - t0 < 6 * 3600:
            kc.say(f"  {problems['error']} (slot taken meanwhile) - retry in 300 s")
            time.sleep(300)
            if gpu:
                wait_slot()
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": slug, "version": d.get("versionNumber"), "code_sha256": code_sha(nb)[:16],
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kernels": kernels,
                             "datasets_added": [x for x in datasets if x not in meta["datasetDataSources"]]}) + "\n")
    pm = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": slug})["metadata"]
    kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU {pm.get('enableGpu')} "
           f"{pm.get('machineShape')}, docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, "
           f"{len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
    assert pm.get("isPrivate") is True and pm.get("enableInternet") is False
    return d


def sources(arm: str, ck: str) -> tuple[list[str], list[str]]:
    meta = _meta()
    datasets, kernels = list(meta["datasetDataSources"]), list(meta.get("kernelDataSources") or [])
    c = CKPTS[ck]
    (datasets if c["kind"] == "dataset" else kernels).append(c["src"])
    if arm == "ftpair":
        import make_glft as mg
        gl = mg.CKPTS[GL_CK]["kernel"]
        if gl not in kernels:
            kernels.append(gl)
    return datasets, kernels


def wait(slug: str, poll_s: float = 180.0, timeout_s: float = 12 * 3600.0) -> str:
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(OWNER, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} kernel {slug}: {st} after {time.time() - t0:.0f} s "
                   f"{msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            return st
        if time.time() - t0 > timeout_s:
            kc.die(f"kernel {slug} still {st} after {timeout_s:.0f} s")
        time.sleep(max(poll_s, 180.0))


def fetch(slug: str, dest: Path, keep: re.Pattern = KEEP, owner: str = OWNER) -> Path:
    import requests
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": owner, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if not keep.match(name) or ".." in Path(name).parts or name.startswith("/"):
                continue
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / name).parent.mkdir(parents=True, exist_ok=True)
                (dest / name).write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[iceft]", "[glft]", "[c2a]", "[bank-iceft]")):
            kc.say("  " + line[:700])
    return dest


# --- validation and the diff against the plain swap arm ----------------------------------------------------------

def _lists(p: Path) -> dict:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(x).split(";") if t] for m, x in zip(df.molecule_id, df.smiles)}


def validate(sub: Path) -> tuple[bool, dict]:
    import pandas as pd
    raw = pd.read_csv(sub, dtype=str)
    nan = int(raw.isna().sum().sum())
    df = raw.fillna("")
    n_g = df["smiles"].map(lambda x: len([t for t in x.split(";") if t]))
    ids = set(pd.read_csv(ROOT / "data" / "raw" / "sample_submission.csv", dtype=str).molecule_id)
    shape = dict(rows=len(df), unique_ids=int(df.molecule_id.nunique()), ids_eq_sample=set(df.molecule_id) == ids,
                 guesses_min=int(n_g.min()), guesses_max=int(n_g.max()), nan=nan, columns=list(df.columns))
    good = (shape["rows"] == 400 and shape["unique_ids"] == 400 and shape["ids_eq_sample"] and shape["guesses_min"] >= 1
            and shape["guesses_max"] <= 25 and nan == 0 and shape["columns"] == ["molecule_id", "smiles"])
    return good, shape


def diff(dest: Path, ref: Path) -> dict:
    out = {}
    A, B = _lists(dest / "submission.csv"), _lists(ref / "submission.csv")
    common = sorted(set(A) & set(B))
    out["lists"] = dict(common=len(common), multi=sum(len(B[m]) > 1 for m in common),
                        rank1_differs=sum(A[m][:1] != B[m][:1] for m in common),
                        top5_order_differs=sum(A[m][:5] != B[m][:5] for m in common),
                        top5_set_differs=sum(set(A[m][:5]) != set(B[m][:5]) for m in common),
                        any_change=sum(A[m] != B[m] for m in common),
                        candidate_set_differs=sum(set(A[m]) != set(B[m]) for m in common))
    ia, ib = dest / "ice_work" / "ice_out.json", ref / "ice_work" / "ice_out.json"
    if ia.is_file() and ib.is_file():
        import numpy as np
        fa, fb = json.loads(ia.read_text()), json.loads(ib.read_text())
        pairs = [(fa[m][s], fb[m][s]) for m in fa if m in fb for s in fa[m]
                 if s in fb[m] and fa[m][s] is not None and fb[m][s] is not None]
        cov = (sum(v is not None for d in fa.values() for v in d.values()),
               sum(v is not None for d in fb.values() for v in d.values()))
        if pairs:
            x = np.array(pairs, dtype=float)
            out["ice"] = dict(pairs=len(x), identical=int((x[:, 0] == x[:, 1]).sum()), mean_ft=round(float(x[:, 0].mean()), 4),
                              mean_stock=round(float(x[:, 1].mean()), 4),
                              corr=round(float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]), 3) if len(x) > 2 else None,
                              scored_ft=cov[0], scored_stock=cov[1])
    return out


def check(dest: Path, ref: Path | None) -> int:
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    ok, shape = validate(sub)
    kc.say(f"validation {shape} -> {'OK' if ok else 'FAIL'}")
    au = sorted(dest.glob("e160_*_audit.json"))
    if au:
        e = json.loads(au[0].read_text())
        ift = e.get("iceft") or {}
        kc.say(f"{au[0].name}: status {e.get('status')}, n_ice_scored {e.get('n_ice_scored')}, n_gl_scored "
               f"{e.get('n_gl_scored')}, n_5p_reranked {e.get('n_5p_reranked')}, iceft {ift}")
        good = ift.get("status") == "applied" and ift.get("same_tensors") and ift.get("n_changed", 0) > 0
        if not good and e.get("n_ice_scored", 0):
            kc.say("FAIL: ICE-FT not applied although ICEBERG ran")
            ok = False
    else:
        kc.say("FAIL: no e160 audit")
        ok = False
    if ref is not None and (ref / "submission.csv").is_file():
        d = diff(dest, ref)
        kc.say(f"diff vs {ref.name}: {json.dumps(d)}")
        (dest / "iceft_diff_vs_swap.json").write_text(json.dumps(d, indent=1) + "\n")
    else:
        kc.say(f"no reference output for the diff ({ref})")
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def ref_dir(tag: str) -> Path:
    return OUT_DIR / "ref" / f"{SWAP_SLUG}_{tag}"


def ensure_ref(tag: str = "v1") -> Path:
    ref = ref_dir(tag)
    if not (ref / "submission.csv").is_file():
        st, _ = kc.kernel_status(OWNER, SWAP_SLUG)
        if st == "COMPLETE":
            fetch(SWAP_SLUG, ref)
        else:
            kc.say(f"swap kernel {SWAP_SLUG}: {st} (no reference yet)")
    return ref


# --- bank job -------------------------------------------------------------------------------------------------------

BANK_CELL = r'''
# ===== ours (W8 ICE-FT bank job, scripts/make_iceft.py): fine-tuned vs stock ICEBERG on the bank's e160 ICE candidates =====
# GPU budget (docs/AGENT_RULES.md): under 20 min. Only the fine-tuned model is run; the stock scores are the bank run's
# own (casmi26-0527-bank-v1 output w4_icegl.json 'ice': e160 step 5, same runner, same candidates, same spectra). The
# candidate sets are exactly e160's (same-formula groups of its top 25, the keys of w4_icegl['ice']), the spectra the
# covered ones ([M+H]+ / [M+Na]+) of casmi-bank-v1 bank_test.parquet. A parity check re-runs STOCK on the first
# PARITY_N molecules and compares with the bank run's values. No truth is read here.
import hashlib, json, os, sys, tempfile, time
from pathlib import Path
import pandas as pd
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
TMP = Path(tempfile.gettempdir())
CKPTS = __CKPTS__
STOCK_SHA = '__STOCK_SHA__'
FT_BUDGET_S, PARITY_N, PARITY_BUDGET_S = __FT_BUDGET__, 6, 150.0
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
test_p = first(INP.rglob('bank_test.parquet'))
icegl_p = first([p for p in INP.rglob('w4_icegl.json') if 'casmi26-0527-bank' in str(p)])
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower() and (p.parent / 'ice_runner.py').is_file()]).parent
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert sha(ice_pkg / 'ckpt' / 'inten.pt') == STOCK_SHA
ckf = {}
for name, (fn, h) in CKPTS.items():
    ckf[name] = first(INP.rglob(fn))
    assert sha(ckf[name]) == h, (name, sha(ckf[name]))
print('[bank-iceft] inputs', dict(test=str(test_p), icegl=str(icegl_p), ice_pkg=str(ice_pkg), ckpts={k: str(v) for k, v in ckf.items()}), flush=True)
if str(ice_pkg) not in sys.path:
    sys.path.insert(0, str(ice_pkg))
import fuse as ice_fuse


def stage(pkg_dir, staging, inten, kaggle_input):                     # = e160 _v9_stage_ice_pkg + the ICE-FT ckpt swap
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg = Path(pkg_dir); stg = Path(staging)
    (stg / 'ckpt').mkdir(parents=True, exist_ok=True)
    whls = stg / 'wheels'; whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name not in ('wheels', 'ckpt'):
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    for entry in (pkg / 'ckpt').iterdir():
        if entry.name != 'inten.pt':
            (stg / 'ckpt' / entry.name).symlink_to(entry)
    (stg / 'ckpt' / 'inten.pt').symlink_to(inten)
    winfo = lambda p: parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w); has_rd |= (nm == 'rdkit')
    if has_rd:
        return ()
    for w in sorted(Path(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
        if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
            (whls / w.name).symlink_to(w)
            return ('--any-rdkit',)
    return ('--any-rdkit',)


def run(name, inten, items, budget):
    t1 = time.time()
    stg = TMP / f'stg_{name}'
    xargs = list(stage(ice_pkg, stg, inten, '/kaggle/input'))
    out = ice_fuse.run_ice(str(stg), items, workdir=str(W / 'iceft_bank_work' / name), device='cuda', budget_s=budget,
                           site=str(TMP / 'ice_site'), extra_args=xargs)
    mp = W / 'iceft_bank_work' / name / 'ice_out.json.meta.json'
    m = {k: v for k, v in (json.load(open(mp)) if mp.is_file() else {}).items() if k not in ('log_tail', 'errors')}
    print(f'[bank-iceft] {name}: {sum(1 for v in out.values() if any(x is not None for x in v.values()))} molecules scored in {time.time() - t1:.0f} s', flush=True)
    return out, m


test = pd.read_parquet(test_p)
stock = json.load(open(icegl_p))['ice']                                # {mid: {smiles: score | None}}, e160 order
cands = {str(m): list(d.keys()) for m, d in stock.items() if d}
items = ice_fuse.build_ice_input(test, cands, covered_only=True)
nspec = {it['mid']: len(it['spectra']) for it in items}
print('[bank-iceft] e160 ICE molecules', len(cands), 'candidates', sum(map(len, cands.values())), 'with covered spectra',
      sum(1 for v in nspec.values() if v), 'stock scored', sum(1 for d in stock.values() for v in d.values() if v is not None), flush=True)
meta = {}
par_items = [it for it in items if it['spectra']][:PARITY_N]
par, meta['parity_stock'] = run('parity_stock', ice_pkg / 'ckpt' / 'inten.pt', par_items, PARITY_BUDGET_S)
pairs = [(par[m][s], stock[m][s]) for m in par for s in par[m] if par[m][s] is not None and stock.get(m, {}).get(s) is not None]
meta['parity'] = dict(pairs=len(pairs), max_abs=max((abs(a - b) for a, b in pairs), default=None))
print('[bank-iceft] parity stock rerun vs bank run', meta['parity'], flush=True)
res = {'ice_stock': stock}
for name, ck in ckf.items():
    res[name], meta[name] = run(name, ck, items, FT_BUDGET_S / max(1, len(ckf)))
rows = []
for m, cs in cands.items():
    for r, s in enumerate(cs, 1):
        rows.append(dict(molecule_id=m, e160_order=r, smiles=s, n_ice_spectra=nspec.get(m, 0),
                         **{n: (res[n].get(m) or {}).get(s) for n in res}))
out = pd.DataFrame(rows)
out.to_parquet(W / 'iceft_bank_raw.parquet', index=False)
meta.update(rows=len(out), icegl=str(icegl_p), scored={n: int(out[n].notna().sum()) for n in res}, seconds=round(time.time() - T0, 1))
json.dump(meta, open(W / 'iceft_bank_meta.json', 'w'), indent=1, default=str)
print('[bank-iceft] done', json.dumps(meta, default=str), flush=True)
assert all(v > 0 for v in meta['scored'].values()), meta['scored']
'''


def bank_cks() -> list[str]:
    return [k for k, v in CKPTS.items() if v["sha256"]]


def bank_build() -> dict:
    cks = {"ice_" + k: (CKPTS[k]["file"], CKPTS[k]["sha256"]) for k in bank_cks()}
    text = (BANK_CELL.replace("__CKPTS__", repr(cks)).replace("__STOCK_SHA__", STOCK_INTEN_SHA)
            .replace("__FT_BUDGET__", repr(BANK["ft_budget_s"])))
    _check_text(text, "bank_iceft")
    nb = {"cells": [_code(text, "w8-iceft-bank")],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{BANK['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)} (fine-tuned models: {', '.join(bank_cks())}; stock from the bank run)")
    return nb


def bank_sources() -> tuple[list[str], list[str]]:
    datasets = [BANK["bank_dataset"], "ahmedberatozer/casmi26-iceberg", kc.RDKIT_WHEEL_DATASET]
    kernels = [BANK["bank_kernel"]]
    for k in bank_cks():
        (datasets if CKPTS[k]["kind"] == "dataset" else kernels).append(CKPTS[k]["src"])
    return datasets, kernels


def bank_scores(tag: str = "v1", src: Path | None = None, data_dir: Path | None = None) -> Path:
    """Local post-processing: metric keys (casmi.metric.mkeys = tautomer-canonical InChIKey-14, as the metric), the
    neutral formula, and one harness parquet per model (molecule_id, metric_key, score)."""
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import mkeys
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")
    df = pd.read_parquet(src or FETCH_DIR / f"{BANK['slug']}_{tag}" / "iceft_bank_raw.parquet")
    data_dir = data_dir or DATA_DIR
    smi = sorted(set(df.smiles))
    km = dict(zip(smi, mkeys(smi, n_jobs=3)))

    def formula(s):
        m = Chem.MolFromSmiles(s)
        return rdMolDescriptors.CalcMolFormula(m) if m is not None else None

    df["metric_key"] = df.smiles.map(km)
    df["formula"] = df.smiles.map({s: formula(s) for s in smi})
    data_dir.mkdir(parents=True, exist_ok=True)
    dest = data_dir / "bank_ice_scores.parquet"
    models = [c for c in df.columns if c.startswith("ice_")]
    df[["molecule_id", "e160_order", "smiles", "metric_key", "formula", "n_ice_spectra"] + models].to_parquet(dest, index=False)
    for c in models:
        x = df[["molecule_id", "metric_key", c]].rename(columns={c: "score"}).dropna(subset=["score", "metric_key"])
        x.to_parquet(data_dir / f"bank_{c}.parquet", index=False)
    kc.say(f"wrote {dest}: {len(df)} rows, {df.molecule_id.nunique()} molecules, scored "
           + ", ".join(f"{c} {int(df[c].notna().sum())}" for c in models) + f", no key {int(df.metric_key.isna().sum())}; "
           + "harness parquets " + ", ".join(str(data_dir / f"bank_{c}.parquet") for c in models))
    return dest


def bank_eval(boot: int = 2000, seed: int = 20261207, data_dir: Path | None = None,
              bank_dir: Path = ROOT / "data" / "processed" / "bank") -> dict:
    """Kill rule: positive-mode bank molecules whose truth is among e160's ICE candidates (a same-formula group of its
    top 25) with >= 2 members scored by every model; ICEBERG alone ranks the group (ties: e160 order). Rank-1 and group
    MRR per model, paired bootstrap over molecules of (ft - stock). Pass iff rank-1 rises by >= 0.02."""
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import mkeys
    data_dir = data_dir or DATA_DIR
    df = pd.read_parquet(data_dir / "bank_ice_scores.parquet")
    truth = pd.read_parquet(bank_dir / "bank_truth.parquet")
    tk = dict(zip(truth.molecule_id.astype(str), mkeys(truth.smiles.tolist(), n_jobs=3)))
    test = pd.read_parquet(bank_dir / "bank_test.parquet", columns=["molecule_id", "ionization_mode"])
    pos = set(test[test.ionization_mode == "positive"].molecule_id.astype(str))
    models = [c for c in df.columns if c.startswith("ice_")]
    per = {m: [] for m in models}
    mids = []
    for mid, g in df.sort_values(["molecule_id", "e160_order"]).groupby("molecule_id", sort=True):
        mid = str(mid)
        t = tk.get(mid)
        if mid not in pos or not t or t not in set(g.metric_key):
            continue
        f = g.loc[g.metric_key == t, "formula"].iloc[0]
        grp = g[g.formula == f]
        if len(grp) < 2 or any(grp[c].notna().sum() < 2 for c in models) or grp.loc[grp.metric_key == t, models].isna().any(axis=None):
            continue
        mids.append(mid)
        for c in models:
            s = grp[c].fillna(-np.inf).to_numpy()
            r = np.argsort(-s, kind="stable")
            keys = grp.metric_key.to_numpy()[r]
            rank = int(np.where(keys == t)[0][0]) + 1
            per[c].append(rank)
    out = {"n_groups": len(mids), "models": {}}
    rng = np.random.default_rng(seed)
    st = np.array(per["ice_stock"], dtype=float) if mids else np.array([])
    for c in models:
        rk = np.array(per[c], dtype=float)
        r1, mrr = (rk == 1).astype(float), 1.0 / rk
        d = {"rank1": round(float(r1.mean()), 4) if len(rk) else None, "mrr": round(float(mrr.mean()), 4) if len(rk) else None}
        if c != "ice_stock" and len(rk):
            dr1, dmrr = r1 - (st == 1), mrr - 1.0 / st
            bs = [rng.integers(0, len(rk), len(rk)) for _ in range(boot)]
            d.update(d_rank1=round(float(dr1.mean()), 4), d_mrr=round(float(dmrr.mean()), 4),
                     d_rank1_ci90=[round(float(np.quantile([dr1[b].mean() for b in bs], q)), 4) for q in (0.05, 0.95)],
                     d_mrr_ci90=[round(float(np.quantile([dmrr[b].mean() for b in bs], q)), 4) for q in (0.05, 0.95)],
                     wins=int(((rk < st)).sum()), losses=int(((rk > st)).sum()),
                     verdict="PASS" if dr1.mean() >= 0.02 else "KILL")
        out["models"][c] = d
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "bank_ice_eval.json").write_text(json.dumps(out, indent=1) + "\n")
    kc.say(f"bank ICE-FT kill test: {json.dumps(out)}")
    return out




# --- list-level replay of e160 step 6 (board rule) ----------------------------------------------------------------
# Own implementation of the documented algorithm (no third-party code runs): e160 step 6 keeps rank 1 and re-sorts each
# same-formula group of ranks 2-25 by z(1 / (i + 2)) + sum_k lam_k * z(scorer_k) (z within the group, ddof 1, missing
# -> 0, a scorer counts when >= 2 members have a value; when >= 2 scorers count, fused values compared on a 1e-9
# grid; stable). Scorer sets / weights: ice+gl [ice, gl, v10, v9, cp, v11] 0.25 0.25 0.22 0.10 0.10 0.08; ice only
# 0.34 0.26 0.14 0.14 0.12; gl only the same with gl; neither [v10, v9, cp, v11] 0.48 0.22 0.16 0.14.

def _zg(vals):
    ok = [v is not None and math.isfinite(v) for v in vals]
    xs = [v for v, o in zip(vals, ok) if o]
    if len(xs) < 2:
        return [0.0] * len(vals)
    mu = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))
    if not sd > 0:
        return [0.0] * len(vals)
    return [(v - mu) / sd if o else 0.0 for v, o in zip(vals, ok)]


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _rerank_groups(smis, formulas, dicts, lams, tie_eps=1e-9, min_covered=2):
    n = len(smis)
    order = list(range(n))
    use = [(d, float(l)) for d, l in zip(dicts, lams) if d]
    if not n or not use:
        return order
    groups = {}
    for i in range(n):
        groups.setdefault(formulas[i], []).append(i)
    for idx in groups.values():
        if len(idx) < 2:
            continue
        cols = [([_num(d.get(smis[i])) for i in idx], lam) for d, lam in use]
        cols = [(v, lam, sum(x is not None for x in v)) for v, lam in cols]
        if not any(c >= max(2, min_covered) for _, _, c in cols):
            continue
        fused = _zg([1.0 / (i + 2) for i in idx])
        n_act = 0
        for v, lam, c in cols:
            if c >= 2:
                fused = [a + lam * b for a, b in zip(fused, _zg(v))]
                n_act += 1
        if n_act >= 2 and tie_eps > 0:
            fused = [round(x / tie_eps) for x in fused]
        new = [idx[k] for k in sorted(range(len(idx)), key=lambda k: (-fused[k], k))]
        for slot, src in zip(idx, new):
            order[slot] = src
    return order


def e160_input(state: dict, post: dict[str, list[str]], form: dict) -> dict[str, list[str]]:
    """Step 6's input top 25 (after Spectral-FC and the AN2 insert; not dumped by the bank run), rebuilt exactly:
    step 6 only permutes the members of a formula group among the group's own slots, and ``ice_cands_by_mid`` keeps
    every multi-member group in its pre-step-6 order. So each group's slots in the e160 output (``post``) are refilled
    in ice_cands order. Molecules without ICE candidates are untouched by step 6 (input = output)."""
    fm = _formula_fn(form)
    out = {}
    for mid, ic in state["ice_cands_by_mid"].items():
        top = list(post.get(mid, []))[:25]
        if not ic or len(top) < 3:
            out[mid] = top
            continue
        pos = {x: i for i, x in enumerate(ic)}
        groups = {}
        for i, x in enumerate(top):
            groups.setdefault(fm(x), []).append(i)
        new, ok = list(top), True
        for slots in groups.values():
            if len(slots) < 2:
                continue
            mem = [top[i] for i in slots]
            if any(x not in pos for x in mem):
                ok = False
                break
            for i, x in zip(slots, sorted(mem, key=pos.get)):
                new[i] = x
        out[mid] = new if ok else None
    return out


def _formula_fn(form: dict):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")

    def fm(x):
        if form.get(x) is None:
            m = Chem.MolFromSmiles(x) if x else None
            form[x] = rdMolDescriptors.CalcMolFormula(m) if m is not None else ""
        return form[x]
    return fm


def e160_replay(state: dict, ice: dict, inputs: dict[str, list[str]], form: dict) -> dict[str, list[str]]:
    """{mid: e160 step 6 output top 25} from step 6's input top 25 (``e160_input``) and the bank run's scorer dicts,
    with ``ice`` ({mid: {smiles: score}}) as the ICEBERG scorer."""
    fm = _formula_fn(form)
    sc = state["scorers"]
    out = {}
    for mid, top in inputs.items():
        if top is None:
            continue
        top = list(top)[:25]
        if not state["ice_cands_by_mid"].get(mid) or len(top) < 3:
            out[mid] = top
            continue
        i_d, g_d = ice.get(mid) or {}, sc["gl"].get(mid) or {}
        rest4 = [sc[k].get(mid) or {} for k in ("v10", "v9", "cp", "v11")]
        has_i = any(_num(v) is not None for v in i_d.values())
        has_g = any(_num(v) is not None for v in g_d.values())
        if has_i and has_g:
            dicts, lams = [i_d, g_d] + rest4, [0.25, 0.25, 0.22, 0.10, 0.10, 0.08]
        elif has_i or has_g:
            dicts, lams = [i_d if has_i else g_d] + rest4, [0.34, 0.26, 0.14, 0.14, 0.12]
        else:
            dicts, lams = rest4, [0.48, 0.22, 0.16, 0.14]
        rest = top[1:]
        o = _rerank_groups(rest, [fm(x) for x in rest], dicts, lams)
        out[mid] = [top[0]] + [rest[i] for i in o]
    return out


def transport(final: list[str], stock: list[str], ft: list[str]) -> list[str]:
    """Carry the ICE-FT reordering (stock replay -> fine-tuned replay, a permutation inside ranks 2-25) onto a later
    list: the moved items keep the slots they hold in ``final`` and take the fine-tuned relative order; final rank 1
    never moves (e160 locks it)."""
    if stock == ft:
        return list(final)
    moved = {x for i, (a, b) in enumerate(zip(stock, ft)) if a != b for x in (a, b)}
    slots = [i for i, x in enumerate(final) if x in moved and i > 0]
    if len(slots) < 2:
        return list(final)
    keep = {final[i] for i in slots}
    order = [x for x in ft if x in keep]
    if len(order) != len(slots):
        return list(final)
    new = list(final)
    for i, x in zip(slots, order):
        new[i] = x
    return new


BANK_V1_DIR = FETCH_DIR / "casmi26-0527-bank-v1_v1"


def bank_lists_eval(tag: str = "v1", n_boot: int = 5000, raw: Path | None = None, bank_dir: Path = BANK_V1_DIR,
                    data_dir: Path | None = None) -> dict:
    """Board-rule view of ICE-FT on the bank v1 lists. (1) e160 stage: step 6 replayed with stock ICE (must equal
    the run's own e160 output, submission_pre_strat.csv) and with the fine-tuned ICE; MRR@25 of the two, per split.
    (2) final lists: the fine-tuned reordering carried onto the fork's final lists (``transport``) and judged with
    eval_bank_all.judge (splits incl. npq) and W2's fixed bank v1 rule (eval_bank_hj.decide: delta >= +0.005, CI lower
    > 0, npq CI lower >= -0.005). Molecules the fine-tuned run did not reach keep stock ICE (counted)."""
    import pandas as pd
    import eval_bank_all as eb
    import eval_bank_hj as ebh
    data_dir = data_dir or DATA_DIR
    st = json.loads((bank_dir / "bank_e160_state.json").read_text())
    post = eb.ew.read_lists(bank_dir / "submission_pre_strat.csv")
    form: dict = {}
    inp = e160_input(st, post, form)
    stock = st["scorers"]["ice"]
    rep_s = e160_replay(st, stock, inp, form)
    n_eq = sum(1 for m, r in rep_s.items() if post.get(m, [])[:25] == r)
    n_in_diff = sum(1 for m, r in inp.items() if r is not None and r != post.get(m, [])[:25])
    df = pd.read_parquet(raw or FETCH_DIR / f"{BANK['slug']}_{tag}" / "iceft_bank_raw.parquet")
    out = {"replay": {"lists": len(rep_s), "stock_replay_equals_e160_output": n_eq, "step6_input_differs": n_in_diff},
           "models": {}}
    B = eb.load_bank(bank_dir, "v1")
    for col in [c for c in df.columns if c.startswith("ice_") and c != "ice_stock"]:
        ft, fallback = {}, 0
        for mid, g in df.groupby("molecule_id"):
            d = {x: _num(v) for x, v in zip(g.smiles, g[col])}
            if not any(v is not None for v in d.values()) and any(_num(v) is not None for v in (stock.get(str(mid)) or {}).values()):
                d, fallback = dict(stock.get(str(mid)) or {}), fallback + 1
            ft[str(mid)] = d
        rep_f = e160_replay(st, ft, inp, form)
        e160_new = {m: rep_f[m] + post[m][25:] for m in rep_f if m in post}
        e160_base = {m: post[m] for m in rep_f if m in post}
        stage = {}
        for split in ("all", "npq"):
            ms = [m for m in B.mids if B.in_split(m, split) and m in e160_base]
            import numpy as np
            d = np.array([eb.rr(B, e160_new[m], m) - eb.rr(B, e160_base[m], m) for m in ms])
            stage[split] = {"n": len(ms), "base_mrr": round(float(np.mean([eb.rr(B, e160_base[m], m) for m in ms])), 5),
                            "delta": round(float(d.mean()), 5), "ci90": [round(x, 5) for x in eb.boot_ci(d, n_boot)],
                            "changed": int(sum(e160_new[m] != e160_base[m] for m in ms)),
                            "improved": int((d > 1e-12).sum()), "worsened": int((d < -1e-12).sum())}
        final = {m: transport(B.lists[m], rep_s[m] + post[m][25:], e160_new[m]) for m in B.mids
                 if m in B.lists and m in rep_f and m in post}
        r = eb.judge(B, final, n_boot)
        out["models"][col] = {"fallback_to_stock": fallback, "e160_stage": stage,
                              "final": {k: r[k] for k in ("all", "npq", "weak", "nonweak", "ice_covered") if k in r},
                              "rule": ebh.decide(r)}
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "bank_lists_eval.json").write_text(json.dumps(out, indent=1) + "\n")
    kc.say(f"bank ICE-FT list-level: {json.dumps(out)}")
    return out

# --- NP / drug same-formula job (CPU) -----------------------------------------------------------------------------
# The bank v1 run is the drug bank (392 of 400 molecules enveda180, out of train); the test is NP-heavy, so ICE-FT is
# also measured on the NP bank (data/processed/bank_np: the 250 enveda-np-examples). Honest for odyssey: its prep
# excludes the NP250 guard keys at alias level (prep_t1v4_inputs.py docstring); for a fold-k checkpoint trained on
# train.parquet only identity fold k is. No fork lists exist for the NP bank, so the candidates follow W6's recipe
# (scripts/negl_bank_inputs.py): truth + same-formula PubChem decoys (most popular, most similar to the truth) +
# same-formula NP-tier decoys; covered positive spectra only. CPU kernel: no GPU, no lease, no "casmi" prefix
# (scripts/gpu_slots.py does not count it).
NPJOB = {"slug": "w8-iceft-np-cpu", "title": "W8 iceft np cpu", "chunk": 20,
         "datasets": {"np": f"{OWNER}/casmi-bank-np-v1", "drug": f"{OWNER}/casmi-bank-v1"},
         "phase_s": {"np": 4.0 * 3600, "drug": 8.0 * 3600},          # cumulative deadlines from the kernel start
         "recipe": {"np": dict(npop=10, nsim=20, nnp=10), "drug": dict(npop=5, nsim=10, nnp=0)}}
NP_BANKS = {"np": ROOT / "data" / "processed" / "bank_np", "drug": ROOT / "data" / "processed" / "bank"}
ICE_COV = ("[M+H]+", "[M+Na]+")


def np_cands():
    """{'<bank>:<mid>': [smiles sorted by metric key]} (the truth is one of them; nothing marks it) for every molecule
    with a covered positive spectrum, and the local table (bank, molecule_id, key, smiles, is_truth, source, mkey,
    fold, adducts)."""
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    import negl_bank_inputs as nbi                       # W6's decoy pickers (read only)
    from casmi.metric import mkey
    fold = {}
    if nbi.FOLDS.is_file():
        S = pd.read_parquet(nbi.FOLDS, columns=["inchikey14", "fold_identity"])
        fold = dict(zip(S.inchikey14.astype(str).str[:14], S.fold_identity.astype(int)))
    np_df = pd.read_parquet(nbi.NPDB, columns=["ik14", "smiles", "formula"])
    cands, rows = {}, []
    for bank, d in NP_BANKS.items():
        rc = NPJOB["recipe"][bank]
        te = pd.read_parquet(d / "bank_test.parquet", columns=["molecule_id", "adduct", "ionization_mode"])
        tr = pd.read_parquet(d / "bank_truth.parquet").set_index("molecule_id")
        cov = te[(te.ionization_mode.astype(str).str.lower() == "positive") & te.adduct.isin(ICE_COV)]
        for mid, g in cov.groupby("molecule_id", sort=True):
            t = tr.loc[mid]
            truth, formula, mass = str(t.smiles), str(t.formula), float(t.mono_mass)
            got = [(truth, mkey(truth), True, "truth")]
            seen = {got[0][1]}

            def add(smis, src):
                for x in smis:
                    k = mkey(x)
                    if k and k not in seen:
                        seen.add(k)
                        got.append((x, k, False, src))
            pc = nbi.same_formula_pubchem(formula, mass)
            pc = pc[pc.ik14 != str(t.ik14)]
            if len(pc):
                pc = pc.assign(sim=nbi._tanimoto(nbi._fp(truth), pc.smiles.tolist()))
                add(pc.sort_values(["pop", "ik14"], ascending=[False, True]).head(rc["npop"]).smiles, "pubchem_pop")
                add(pc.sort_values(["sim", "ik14"], ascending=[False, True]).head(rc["nsim"]).smiles, "pubchem_sim")
            if rc["nnp"]:
                nd = nbi.same_formula_np(np_df, formula)
                nd = nd[nd.ik14 != str(t.ik14)]
                if len(nd):
                    nd = nd.assign(sim=nbi._tanimoto(nbi._fp(truth), nd.smiles.tolist()))
                    add(nd.sort_values(["sim", "ik14"], ascending=[False, True]).head(rc["nnp"]).smiles, "np_sim")
            if len(got) < 2:
                continue
            key = f"{bank}:{mid}"
            got.sort(key=lambda x: (x[1], x[0]))
            cands[key] = [x[0] for x in got]
            ads = ",".join(sorted(set(g.adduct)))
            for x, k, is_t, src in got:
                rows.append(dict(bank=bank, molecule_id=str(mid), key=key, smiles=x, is_truth=is_t, source=src, mkey=k,
                                 fold=int(fold.get(str(t.ik14), -1)), adducts=ads))
    return cands, pd.DataFrame(rows)


NP_CELL = r"""
# ===== ours (W8 ICE-FT NP job, scripts/make_iceft.py): fine-tuned vs stock ICEBERG on same-formula candidate sets =====
# CPU only. Candidates (truth + same-formula decoys, sorted by metric key; nothing marks the truth) for every NP-bank
# (casmi-bank-np-v1) and drug-bank (casmi-bank-v1) molecule with a covered positive spectrum, NP first. Molecules go
# in chunks; each chunk is scored by STOCK, then by each fine-tuned model, so finished chunks are always paired.
import base64, hashlib, json, os, sys, tempfile, time, zlib
from pathlib import Path
import pandas as pd
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
TMP = Path(tempfile.gettempdir())
CKPTS = __CKPTS__
STOCK_SHA = '__STOCK_SHA__'
TEST_SHA = __TEST_SHA__
PHASE_S = __PHASE__
CHUNK = __CHUNK__
CANDS = json.loads(zlib.decompress(base64.b64decode('__CANDS__')))
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
tests = []
for b, (ds, h) in TEST_SHA.items():
    p = first([q for q in INP.rglob('bank_test.parquet') if ds in q.parts])
    assert sha(p) == h, (b, str(p))
    t = pd.read_parquet(p)
    t['molecule_id'] = b + ':' + t['molecule_id'].astype(str)
    tests.append(t)
test = pd.concat(tests, ignore_index=True)
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower() and (p.parent / 'ice_runner.py').is_file()]).parent
assert sha(ice_pkg / 'ckpt' / 'inten.pt') == STOCK_SHA
ckf = {}
for name, (fn, h) in CKPTS.items():
    ckf[name] = first(INP.rglob(fn))
    assert sha(ckf[name]) == h, (name, sha(ckf[name]))
print('[np-iceft] inputs', dict(ice_pkg=str(ice_pkg), ckpts={k: str(v) for k, v in ckf.items()}, cands=len(CANDS),
      rows=sum(map(len, CANDS.values()))), flush=True)
if str(ice_pkg) not in sys.path:
    sys.path.insert(0, str(ice_pkg))
import fuse as ice_fuse


def stage(pkg_dir, staging, inten, kaggle_input):                     # = e160 _v9_stage_ice_pkg + the ICE-FT ckpt swap
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg = Path(pkg_dir); stg = Path(staging)
    (stg / 'ckpt').mkdir(parents=True, exist_ok=True)
    whls = stg / 'wheels'; whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name not in ('wheels', 'ckpt'):
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    for entry in (pkg / 'ckpt').iterdir():
        if entry.name != 'inten.pt':
            (stg / 'ckpt' / entry.name).symlink_to(entry)
    (stg / 'ckpt' / 'inten.pt').symlink_to(inten)
    winfo = lambda p: parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w); has_rd |= (nm == 'rdkit')
    if has_rd:
        return ()
    for w in sorted(Path(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
        if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
            (whls / w.name).symlink_to(w)
            return ('--any-rdkit',)
    return ('--any-rdkit',)


STAGED = {}


def run(name, inten, items, budget, tag):
    t1 = time.time()
    if name not in STAGED:
        STAGED[name] = (TMP / f'stg_{name}', list(stage(ice_pkg, TMP / f'stg_{name}', inten, '/kaggle/input')))
    stg, xargs = STAGED[name]
    wd = TMP / 'np_work' / name / tag
    out = ice_fuse.run_ice(str(stg), items, workdir=str(wd), device='cpu', budget_s=budget,
                           site=str(TMP / 'ice_site'), extra_args=xargs, log=None)
    mp = wd / 'ice_out.json.meta.json'
    m = json.load(open(mp)) if mp.is_file() else {}
    m = {k: m.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds', 'pred_per_s', 'device')}
    m['wall_s'] = round(time.time() - t1, 1)
    print(f'[np-iceft] {tag} {name}: {m}', flush=True)
    return out, m


items = [it for it in ice_fuse.build_ice_input(test, CANDS, covered_only=True) if it['spectra']]
models = [('ice_stock', ice_pkg / 'ckpt' / 'inten.pt')] + list(ckf.items())
res = {n: {} for n, _ in models}
runs = []


def dump():
    rows = [dict(key=k, smiles=x, **{n: (res[n].get(k) or {}).get(x) for n in res}) for k, cs in CANDS.items() for x in cs]
    out = pd.DataFrame(rows)
    out.to_parquet(W / 'iceft_np_raw.parquet', index=False)
    meta = dict(items=len(items), rows=len(out), scored={n: int(out[n].notna().sum()) for n in res}, runs=runs,
                seconds=round(time.time() - T0, 1))
    json.dump(meta, open(W / 'iceft_np_meta.json', 'w'), indent=1, default=str)
    return meta


for bank in ('np', 'drug'):
    bitems = [it for it in items if it['mid'].startswith(bank + ':')]
    print(f'[np-iceft] {bank}: {len(bitems)} molecules, {sum(len(it["cands"]) for it in bitems)} candidates', flush=True)
    for i in range(0, len(bitems), CHUNK):
        if T0 + PHASE_S[bank] - time.time() < 300:
            print(f'[np-iceft] {bank}: phase deadline at chunk {i // CHUNK}', flush=True)
            break
        for name, ck in models:
            left = T0 + PHASE_S[bank] - time.time()
            if left < 120:
                break
            out, m = run(name, ck, bitems[i:i + CHUNK], left - 60, f'{bank}{i // CHUNK:03d}')
            res[name].update(out)
            runs.append(dict(model=name, bank=bank, chunk=i // CHUNK, **m))
        dump()
meta = dump()
print('[np-iceft] done', json.dumps({k: v for k, v in meta.items() if k != 'runs'}), flush=True)
assert all(v > 0 for v in meta['scored'].values()), meta['scored']
"""


def np_build(only: str | None = None, reuse: bool = True) -> dict:
    """``only``: 'np' or 'drug' keeps that bank's molecules only. ``reuse``: take data/processed/iceft/np_cands.parquet
    when it exists (the same candidates, sorted by metric key) instead of rebuilding them (about 10 min)."""
    import pandas as pd
    tp = DATA_DIR / "np_cands.parquet"
    if reuse and tp.is_file():
        table = pd.read_parquet(tp)
        cands = {k: g.sort_values(["mkey", "smiles"]).smiles.tolist() for k, g in table.groupby("key", sort=True)}
    else:
        cands, table = np_cands()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        table.to_parquet(tp, index=False)
    if only:
        cands = {k: v for k, v in cands.items() if k.startswith(only + ":")}
        table = table[table.bank == only]
    blob = base64.b64encode(zlib.compress(json.dumps(cands, separators=(",", ":")).encode(), 9)).decode()
    cks = {"ice_" + k: (CKPTS[k]["file"], CKPTS[k]["sha256"]) for k in bank_cks()}
    tsha = {b: (NPJOB["datasets"][b].split("/")[1], hashlib.sha256((d / "bank_test.parquet").read_bytes()).hexdigest())
            for b, d in NP_BANKS.items()}
    text = (NP_CELL.replace("__CKPTS__", repr(cks)).replace("__STOCK_SHA__", STOCK_INTEN_SHA)
            .replace("__TEST_SHA__", repr(tsha)).replace("__PHASE__", repr(NPJOB["phase_s"]))
            .replace("__CHUNK__", repr(NPJOB["chunk"])).replace("__CANDS__", blob))
    _check_text(text, "np_iceft")
    nb = {"cells": [_code(text, "w8-iceft-np")],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{NPJOB['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    st = table.groupby("bank").agg(molecules=("key", "nunique"), rows=("key", "size"))
    kc.say(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size / 1e6:.2f} MB; fine-tuned: {', '.join(bank_cks())}; "
           f"{st.to_dict('index')}; median candidates {table.groupby('key').size().groupby(lambda k: k.split(':')[0]).median().to_dict()})")
    return nb


def np_sources() -> tuple[list[str], list[str]]:
    datasets = list(NPJOB["datasets"].values()) + ["ahmedberatozer/casmi26-iceberg", kc.RDKIT_WHEEL_DATASET]
    kernels = []
    for k in bank_cks():
        (datasets if CKPTS[k]["kind"] == "dataset" else kernels).append(CKPTS[k]["src"])
    return datasets, kernels


def _rank_truth(scores, is_truth):
    """1 + members scoring above the truth + other members tied with it (ties count against the truth)."""
    t = scores[is_truth][0]
    o = scores[~is_truth]
    return int(1 + (o > t).sum() + (o == t).sum())


def np_eval(tag: str = "v1", boot: int = 2000, seed: int = 20261207, src: Path | None = None,
            data_dir: Path | None = None) -> dict:
    """Truth rank among its candidate set by ICEBERG alone, per model, on the members every model scored (truth
    included, >= 2 members). Subsets: NP (all honest for odyssey), NP identity fold 0, NP [M+H]+ only, NP with
    [M+Na]+, drug. Paired bootstrap over molecules of (ft - stock); PASS iff rank-1 rises by >= 0.02."""
    import numpy as np
    import pandas as pd
    data_dir = data_dir or DATA_DIR
    raw = pd.read_parquet(src or FETCH_DIR / f"{NPJOB['slug']}_{tag}" / "iceft_np_raw.parquet")
    loc = pd.read_parquet(data_dir / "np_cands.parquet")
    models = [c for c in raw.columns if c.startswith("ice_")]
    df = loc.merge(raw[["key", "smiles"] + models], on=["key", "smiles"], how="left")
    recs = []
    for key, g in df.groupby("key", sort=True):
        g = g[g[models].notna().all(axis=1)]
        if len(g) < 2 or not g.is_truth.any():
            continue
        it = g.is_truth.to_numpy()
        r = dict(key=key, bank=g.bank.iloc[0], fold=int(g.fold.iloc[0]), adducts=g.adducts.iloc[0], n=len(g))
        for c in models:
            r[c] = _rank_truth(g[c].to_numpy(dtype=float), it)
        recs.append(r)
    R = pd.DataFrame(recs)
    R.to_parquet(data_dir / "np_ice_ranks.parquet", index=False)
    subsets = {"np": R.bank == "np", "np_fold0": (R.bank == "np") & (R.fold == 0),
               "np_mh_only": (R.bank == "np") & (R.adducts == "[M+H]+"),
               "np_with_na": (R.bank == "np") & R.adducts.str.contains("Na", regex=False),
               "drug": R.bank == "drug"} if len(R) else {}
    rng = np.random.default_rng(seed)
    mrr = lambda rk: np.where(rk <= 25, 1.0 / rk, 0.0)
    out = {"n_scored_sets": len(R), "subsets": {}}
    for name, msk in subsets.items():
        S = R[msk]
        if not len(S):
            out["subsets"][name] = {"n": 0}
            continue
        n_mem = S.n.to_numpy()
        rand = float(np.mean([np.mean([1.0 / k for k in range(1, min(m, 25) + 1)]) * min(m, 25) / m for m in n_mem]))
        d = {"n": int(len(S)), "median_members": float(np.median(n_mem)), "random_mrr": round(rand, 4), "models": {}}
        st = S["ice_stock"].to_numpy(dtype=float)
        bs = [rng.integers(0, len(S), len(S)) for _ in range(boot)]
        for c in models:
            rk = S[c].to_numpy(dtype=float)
            e = {"rank1": round(float((rk == 1).mean()), 4), "mrr": round(float(mrr(rk).mean()), 4)}
            if c != "ice_stock":
                dr1, dm = (rk == 1).astype(float) - (st == 1), mrr(rk) - mrr(st)
                e.update(d_rank1=round(float(dr1.mean()), 4), d_mrr=round(float(dm.mean()), 4),
                         d_rank1_ci90=[round(float(np.quantile([dr1[b].mean() for b in bs], q)), 4) for q in (0.05, 0.95)],
                         d_mrr_ci90=[round(float(np.quantile([dm[b].mean() for b in bs], q)), 4) for q in (0.05, 0.95)],
                         wins=int((rk < st).sum()), losses=int((rk > st).sum()),
                         verdict="PASS" if dr1.mean() >= 0.02 else "KILL")
            d["models"][c] = e
        out["subsets"][name] = d
    (data_dir / "np_ice_eval.json").write_text(json.dumps(out, indent=1) + "\n")
    for name, d in out["subsets"].items():
        kc.say(f"np ICE-FT {name}: {json.dumps(d)}")
    return out

# --- main -------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "wait", "fetch", "check", "bank-notebook", "bank-push",
                                   "bank-after", "bank-wait", "bank-fetch", "bank-scores", "bank-eval",
                                   "bank-lists", "np-notebook", "np-push", "np-wait", "np-fetch", "np-eval"))
    p.add_argument("--arm", default="iceft", choices=tuple(ARMS))
    p.add_argument("--ck", default=DEFAULT_CK, choices=tuple(CKPTS))
    p.add_argument("--wait-slot", action="store_true", help="poll gpu_slots (every >= 180 s) until a slot is free")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--tag", default="v1")
    p.add_argument("--ref", default=None, help="reference output dir for the diff (default: the swap arm's v1 output)")
    p.add_argument("--yield-to", default="", help="push: first wait until these slugs (comma-separated) are pushed")
    p.add_argument("--yield-max-s", type=float, default=5 * 3600.0)
    p.add_argument("--only", default=None, choices=("np", "drug"), help="np-notebook / np-push: one bank only")
    p.add_argument("--poll-s", type=float, default=300.0, help="Kaggle status poll interval (>= 300 s since the 12-07 429 storm)")
    a = p.parse_args(argv)
    a.poll_s = max(300.0, a.poll_s)
    if a.cmd == "notebook":
        write(a.arm, a.ck)
        return 0
    if a.cmd == "bank-notebook":
        bank_build()
        return 0
    if a.cmd.startswith("np-"):
        # CPU kernel: no GPU lease, no slot wait (docs/AGENT_RULES.md "GPU budget": CPU preferred)
        if a.cmd == "np-notebook":
            np_build(a.only)
            return 0
        if a.cmd == "np-push":
            nb = np_build(a.only)
            datasets, kernels = np_sources()
            save(NPJOB["slug"], NPJOB["title"], nb, datasets, kernels, gpu=False)
            if not a.wait:
                return 0
            a.cmd = "np-wait"
        if a.cmd == "np-wait":
            st = wait(NPJOB["slug"], a.poll_s)
            if st != "COMPLETE" or not a.fetch:
                return 0 if st == "COMPLETE" else 1
            a.cmd = "np-fetch"
        if a.cmd == "np-fetch":
            fetch(NPJOB["slug"], FETCH_DIR / f"{NPJOB['slug']}_{a.tag}")
        np_eval(a.tag)
        return 0
    if a.cmd == "bank-scores":
        bank_scores(a.tag)
        return 0
    if a.cmd == "bank-eval":
        bank_eval()
        return 0
    if a.cmd == "bank-lists":
        bank_lists_eval(a.tag)
        return 0
    if a.cmd == "bank-after":
        # NO Kaggle API polling of bank-v1 (coordinator rule after the 12-07 429 storm): main runs the only poller and
        # fetcher; scripts/wait_bank_local.py waits on its log locally. Then re-exec bank-push in a fresh process (so a
        # checkpoint pinned in CKPTS meanwhile is picked up).
        import os
        import subprocess
        rc = subprocess.run([sys.executable, str(ROOT / "scripts" / "wait_bank_local.py"), "--every", "120",
                             "--max-h", "16"]).returncode
        kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} bank-v1 local wait rc={rc}")
        if rc != 0:
            kc.die(f"bank-v1 output not available (wait_bank_local rc={rc})")
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve()), "bank-push", "--wait-slot", "--wait",
                                  "--fetch", "--tag", a.tag, "--poll-s", str(a.poll_s)])
    bank = a.cmd.startswith("bank-")
    slug = BANK["slug"] if bank else ARMS[a.arm]["slug"]
    if a.cmd in ("push", "bank-push"):
        if bank:
            nb = bank_build()
            datasets, kernels = bank_sources()
            minutes = BANK["minutes"]
        else:
            nb = json.loads(write(a.arm, a.ck).read_text(encoding="utf-8"))
            datasets, kernels = sources(a.arm, a.ck)
            minutes = ARMS[a.arm]["minutes"]
        yield_to([s for s in a.yield_to.split(",") if s], a.yield_max_s)
        if a.wait_slot:
            wait_slot(a.poll_s)
        elif len(_busy()) >= 2:
            kc.die("both GPU slots are busy (use --wait-slot)")
        lease = _lease(slug, minutes)
        kc.say(f"lease {lease.relative_to(ROOT)}: {lease.read_text().strip()}")
        try:
            save(slug, BANK["title"] if bank else ARMS[a.arm]["title"], nb, datasets, kernels)
        except BaseException:
            lease.unlink(missing_ok=True)
            raise
        if not a.wait:
            return 0
        a.cmd = "bank-wait" if bank else "wait"
    if a.cmd in ("wait", "bank-wait"):
        st = wait(slug, a.poll_s)
        if st != "COMPLETE" or not a.fetch:
            return 0 if st == "COMPLETE" else 1
        a.cmd = "bank-fetch" if bank else "fetch"
    if a.cmd == "status":
        kc.say(f"{slug}: {kc.kernel_status(OWNER, slug)}")
        return 0
    if a.cmd == "bank-fetch":
        fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        bank_scores(a.tag)
        bank_eval()
        bank_lists_eval(a.tag)
        return 0
    ref = Path(a.ref) if a.ref else None
    if a.cmd == "fetch":
        dest = fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        return check(dest, ref or ensure_ref("v1"))
    if a.cmd == "check":
        return check(FETCH_DIR / f"{slug}_{a.tag}", ref or ref_dir("v1"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
