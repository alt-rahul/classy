"""W1 GL-ft: the fine-tuned GLACIER checkpoint as a drop-in for the fork's e160 cell (docs/W1_GLACIER_FT.md).

Checkpoint: kernel output ``hukumjailer/casmi26-timstof-glacier-fold0`` (public, v7),
``timstof_glacier_fold1/glacier_timstof_fold1.pt`` (60,522,099 bytes, sha256 pinned below). GLACIER (MIT, MassSpecGym
pretraining) fine-tuned by the notebook's own trainer ``train_timstof_glacier.py`` on 858,867 positive train.parquet
spectra (identity fold 1 held out; the trainer asserts zero ``ingest_lib`` rows containing "nist"). Checked offline with
``torch.load(weights_only=True)``: the same 41 hyper_parameters and the same 264 state_dict tensors (names, shapes,
dtypes) as the stock ``ahmedberatozer/casmi26-glacier`` ``ckpt/glacier.pt``; 185 tensors differ.

Arm ``glft`` (kernel casmi26-0527-swap-glft): the swap arm's notebook as pushed (pulled from Kaggle, code sha256
pinned) plus

1. one cell right before the e160 cell: wraps ``gl_fuse.run_gl`` so that both e160 call sites pass
   ``--ckpt <fine-tuned file>`` to ``gl_runner.py`` (its own CLI option, used by ``load_model``). Fail-closed: a missing
   file, another sha256, other hyper_parameters or state_dict shapes leave run_gl stock (the commit run raises then);
2. one cell right after the e160 cell: writes ``glft_audit.json`` (the setup state and the GLACIER runner meta).

Nothing else changes; the GLACIER scores feed e160 step 6 (ranks 2-25, rank 1 locked) and the swap cell's state
export. The fine-tuned model has the same architecture, so the runtime is that of the stock run.

Bank job (kernel casmi26-glft-bank, GPU, a few minutes): GLACIER stock and fine-tuned scores of every candidate of
the bank v1 kernel's final lists (``casmi26-0527-bank-v1`` output ``bank_lists_final.csv``, sha256-pinned to main's
local fetch; ``casmi-bank-v1`` spectra), the pool's input policy, written to ``glft_bank_raw.parquet``; ``bank-scores`` adds the metric keys locally and writes
``data/processed/glft/bank_gl_scores.parquet``.

Commands::

    python scripts/make_glft.py notebook
    python scripts/make_glft.py push [--wait-slot] [--wait --fetch]
    python scripts/make_glft.py status | wait [--fetch] | fetch [--tag v1] | check [--tag v1]
    python scripts/make_glft.py bank-notebook | bank-push [--wait-slot] [--wait] | bank-fetch | bank-scores

Private kernels, GPU T4, internet off, the fork's Docker image. Never submits. GPU leases per docs/AGENT_RULES.md.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "glft"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "w1-glft"
OWNER = "ograhulrajkumar"

SWAP_SLUG = "casmi26-0527-swap"
SWAP_CODE_SHA = "596f4f3d6b4ee64b"          # casmi26-0527-swap v1 as pushed 2026-12-07 14:17 UTC
E160_VAR = "_E160_CELL35_Z"
# Checkpoints (downloaded, hashed and compared with ckpt/glacier.pt via torch.load(weights_only=True) on 12-07)
CKPTS = {
    "ft": {"kernel": "hukumjailer/casmi26-timstof-glacier-fold0", "file": "glacier_timstof_fold1.pt",
           "sha256": "6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb"},
    "pn": {"kernel": "hukumjailer/casmi26-glacier-posneg-fold0", "file": "glacier_posneg_fold0.pt",
           "sha256": "c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528"},
    # fold-0 twin of "ft" (kernel v2, run 12-04; same trainer, val_fold 0): with "ft" it is the pool's gl_timstof
    # channel (hukumjailer phase-4: fold-k checkpoint on fold-k queries)
    "ft0": {"kernel": "hukumjailer/casmi26-timstof-glacier-fold0-np", "file": "glacier_timstof.pt",
            "sha256": "72b891f88ffba5bb781ff91522dc63288bea2298d4916fd57879ed410e894d63"},
}

ARMS = {"glall": {"slug": "casmi26-0527-swap-glall", "title": "CASMI26 0527 swap glall", "minutes": 60, "ckpt": "pn",
                  "mode": "all"},
        "glft": {"slug": "casmi26-0527-swap-glft", "title": "CASMI26 0527 swap glft", "minutes": 60, "ckpt": "ft",
                 "mode": "dropin"},
        "glpn": {"slug": "casmi26-0527-swap-glpn", "title": "CASMI26 0527 swap glpn", "minutes": 60, "ckpt": "pn",
                 "mode": "dropin"}}
# GPU budget (docs/AGENT_RULES.md, 12-07 15:35): bank scoring jobs under 20 min -> stock vs GL-ALL only, capped passes
# 12-07 18:00: GL-ALL killed by the NP gate (section 10 of the doc); W2 wants GLACIER-ft (timsTOF fold-1 file) + stock
# 12-07 21:00: bank landed, CPU sessions contended -> only the two timsTOF files W2 / W5 wait on (stock dropped for speed)
BANK = {"slug": "casmi26-glft-bank", "title": "CASMI26 glft bank", "minutes": 20, "passes": ("gl_ft0", "gl_ft"),
        "pass_budget_s": 360, "policy": "pool", "e160_extra": False, "bank_kernel": f"{OWNER}/casmi26-0527-bank-v1", "bank_dataset": f"{OWNER}/casmi-bank-v1"}

KEEP = re.compile(r"^(submission\.csv|submission_pre_(e160|strat|overlay|c2a?)\.csv|c2_real_dryrun\.csv|"
                  r"c2a?_real_audit\.json|glft_audit\.json|glall_(swap5_)?audit\.json|e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json|"
                  r"gl_work/gl_out\.json(\.meta\.json)?|ice_work/ice_out\.json\.meta\.json|glft_bank_[a-z_]+\.(parquet|json))$")


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def code_sha(nb: dict) -> str:
    return hashlib.sha256("".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code").encode()).hexdigest()


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


# --- the arm --------------------------------------------------------------------------------------------------

GLFT_CELL = r'''
# ===== ours (W1 GL-ft): fine-tuned GLACIER checkpoint for the e160 cell (scripts/make_glft.py) =====
# File: kernel output __KERNEL__, __FILE__ = GLACIER (MIT, MassSpecGym)
# fine-tuned on train.parquet spectra (no NIST rows) by that notebook's own trainer. Same 41
# hyper_parameters and 264 state_dict tensors as ckpt/glacier.pt. This cell wraps gl_fuse.run_gl so that both e160
# call sites pass '--ckpt <file>' to gl_runner.py. Fail-closed: missing file, other sha256, other hyper_parameters or
# tensor shapes -> run_gl stays stock (the commit run raises, the scoring rerun goes on with stock GLACIER).
GLFT_ON = True
GLFT_FILE = '__FILE__'
GLFT_SHA256 = '__SHA__'
GLFT_STATE = {'status': 'init'}


def _glft_setup():
    import hashlib, sys
    from pathlib import Path
    st = GLFT_STATE
    inp = Path('/kaggle/input')
    hits = sorted(inp.rglob(GLFT_FILE), key=lambda p: len(str(p)))
    gl_hits = sorted([p for p in inp.rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))
    if not hits or not gl_hits:
        st['status'] = f'skipped: {len(hits)} checkpoint(s), {len(gl_hits)} runner(s)'
        return
    ck, pkg = hits[0], gl_hits[0].parent                       # pkg = the e160 cell's _gl_pkg (same rule)
    h = hashlib.sha256()
    with open(ck, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 22), b''):
            h.update(b)
    st.update(ckpt=str(ck), pkg=str(pkg), sha256=h.hexdigest())
    if h.hexdigest() != GLFT_SHA256:
        st['status'] = 'skipped: sha256 mismatch'
        return
    import torch
    a = torch.load(str(pkg / 'ckpt' / 'glacier.pt'), map_location='cpu', weights_only=True)
    b = torch.load(str(ck), map_location='cpu', weights_only=True)
    hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    shp = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
    same_hp, same_sd = hp(a) == hp(b), shp(a) == shp(b)
    n_chg = sum(1 for k, v in a['state_dict'].items() if not torch.equal(v, b['state_dict'][k])) if same_sd else -1
    st.update(same_hp=same_hp, same_tensors=same_sd, n_tensors=len(b['state_dict']), n_changed=n_chg)
    del a, b
    if not (same_hp and same_sd and n_chg > 0):
        st['status'] = 'skipped: checkpoint does not match the stock architecture'
        return
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))
    import gl_fuse
    if getattr(gl_fuse, '_glft_orig', None) is None:
        gl_fuse._glft_orig = gl_fuse.run_gl
    _orig = gl_fuse._glft_orig

    def run_gl(pkg_dir, items, *args, extra_args=(), **kw):
        st['calls'] = st.get('calls', 0) + 1
        print(f'[glft] run_gl call {st["calls"]}: {len(items)} molecules, --ckpt {ck}', flush=True)
        return _orig(pkg_dir, items, *args, extra_args=list(extra_args) + ['--ckpt', str(ck)], **kw)

    gl_fuse.run_gl = run_gl
    st.update(status='applied', gl_fuse=str(getattr(gl_fuse, '__file__', '')))


if GLFT_ON:
    try:
        _glft_setup()
    except Exception as _glft_e:
        GLFT_STATE['status'] = f'error: {_glft_e!r}'
    print('[glft] setup', GLFT_STATE, flush=True)
    if GLFT_STATE.get('status') != 'applied':
        import os as _glft_os
        if not (bool(_glft_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))):
            raise RuntimeError(f"[glft] not applied in the commit run: {GLFT_STATE.get('status')}")
'''

GLFT_POST = r'''
# ===== ours (W1 GL-ft): audit of the fine-tuned GLACIER run (reads files only; lists unchanged) =====
try:
    import json as _glft_json, os as _glft_os2
    _glft_w = str(globals().get('ROOT', '/kaggle/working'))
    _glft_m = _glft_os2.path.join(_glft_w, 'gl_work', 'gl_out.json.meta.json')
    _glft_meta = _glft_json.load(open(_glft_m)) if _glft_os2.path.isfile(_glft_m) else {}
    _glft_a = dict(setup=GLFT_STATE, gl_meta={k: _glft_meta.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds', 'pred_per_s', 't_load')})
    _glft_json.dump(_glft_a, open(_glft_os2.path.join(_glft_w, 'glft_audit.json'), 'w'), indent=1, default=str)
    print('[glft] audit', _glft_json.dumps(_glft_a, default=str), flush=True)
except Exception as _glft_e2:
    print('[glft] audit failed', repr(_glft_e2), flush=True)
'''


# --- GL-ALL: GLACIER-PosNeg on every test adduct, patched into cell 36 (patch_gl) -------------------------------

# Module-level code inserted into the e160 source right before ``def _run_e143():`` (and exec'd by the bank job). Its
# own imports only, so it runs in either context.
GLALL_HELPERS = r'''
# ===== ours (W1 GL-ALL; scripts/make_glft.py patch_gl) =====
# GLACIER-PosNeg: kernel output hukumjailer/casmi26-glacier-posneg-fold0, glacier_posneg_fold0.pt = stock GLACIER (MIT,
# MassSpecGym) fine-tuned by that notebook's train_glacier_posneg.py on train.parquet over the 10 test adducts (no NIST
# rows; identity fold 0 held out). Run through gl_runner.py --ckpt on every spectrum whose adduct the trainer's
# ADDUCT_MAP knows (both polarities; copied below), instead of the H1N1 [M+H]+ policy; positive spectra get the
# trainer's -0.000548 Da shift. The runner is staged with ONE change: is_covered() accepts exactly those adducts.
# Lists with no ICE and no H1N1 GLACIER spectrum before (newly covered) are fused in step 6 with
# GL .30, V10 .34, V9 .15, CP (V7 CrossPhys) .11, V11 .10, rank 1 locked, as the other branches.
# Any setup failure (file, sha256, hyper_parameters, tensor shapes, runner anchors) or an all-null run -> the stock
# H1N1 path, unchanged.
_GLALL_ON = True
_GLALL_FILE = '__FILE__'
_GLALL_SHA256 = '__SHA__'
_GLALL_ELECTRON = 0.000548579909                     # = train_glacier_posneg.py ELECTRON_MASS
_GLALL_MAP = {                                        # = train_glacier_posneg.py ADDUCT_MAP
    '[M-H]-': '[M-H]-', '[M+Cl]-': '[M+Cl]-', '[M-H2O-H]-': '[M-H2O-H]-', '[M-H-H2O]-': '[M-H2O-H]-',
    '[M+CHO2]-': '[M+CHO2]-', '[M+CH2O2-H]-': '[M+CHO2]-', '[M+FA-H]-': '[M+CHO2]-', '[M+HCOO]-': '[M+CHO2]-',
    '[M+Na]+': '[M+Na]+', '[M+K]+': '[M+K]+', '[M+H]+': '[M+H]+', '[M+NH4]+': '[M+NH4]+',
    '[M-H2O+H]+': '[M-H2O+H]+', '[M+H-H2O]+': '[M-H2O+H]+', '[M-2H2O+H]+': '[M-H4O2+H]+',
    '[M-H4O2+H]+': '[M-H4O2+H]+', '[M+H-2H2O]+': '[M-H4O2+H]+'}
_GLALL_NEG = frozenset(('[M-H]-', '[M+Cl]-', '[M-H2O-H]-', '[M+CHO2]-'))   # = trainer NEG_ADDUCTS (no shift)
_GLALL_LAMS_NEW = (0.30, 0.34, 0.15, 0.11, 0.10)    # GL, V10, V9, CP (V7 CrossPhys), V11
_GLALL_RUNNER_COV = "COV = ('[M+H]+', '[M+Na]+')\n"
_GLALL_RUNNER_OLD = "    return bool(pos and sp.get('adduct') in COV)\n"
_GLALL_RUNNER_NEW = "    return bool(sp.get('adduct') in GLALL_COV)  # ours (W1 GL-ALL): the PosNeg trainer's adducts, both polarities\n"
_GLALL = {'status': 'init', 'prev': frozenset(), 'new': frozenset()}


def _glall_setup(gl_pkg, root):
    import hashlib, shutil
    from pathlib import Path
    st = _GLALL
    if st['status'] != 'init':
        return st['status'] == 'applied'
    try:
        if not _GLALL_ON:
            raise RuntimeError('off')
        hits = sorted(Path('/kaggle/input').rglob(_GLALL_FILE), key=lambda p: len(str(p)))
        if not hits:
            raise FileNotFoundError(_GLALL_FILE)
        ck, pkg = hits[0], Path(str(gl_pkg))
        h = hashlib.sha256()
        with open(ck, 'rb') as fh:
            for b in iter(lambda: fh.read(1 << 22), b''):
                h.update(b)
        if h.hexdigest() != _GLALL_SHA256:
            raise ValueError('sha256 ' + h.hexdigest()[:16])
        import torch
        a = torch.load(str(pkg / 'ckpt' / 'glacier.pt'), map_location='cpu', weights_only=True)
        b = torch.load(str(ck), map_location='cpu', weights_only=True)
        hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
        shp = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
        same = hp(a) == hp(b) and shp(a) == shp(b)
        del a, b
        if not same:
            raise ValueError('hyper_parameters or tensor shapes differ from ckpt/glacier.pt')
        txt = (pkg / 'gl_runner.py').read_text()
        if txt.count(_GLALL_RUNNER_OLD) != 1 or txt.count(_GLALL_RUNNER_COV) != 1:
            raise ValueError('gl_runner.py anchors not found')
        cov = sorted(set(_GLALL_MAP.values()))
        txt = txt.replace(_GLALL_RUNNER_OLD, _GLALL_RUNNER_NEW).replace(
            _GLALL_RUNNER_COV, _GLALL_RUNNER_COV + 'GLALL_COV = frozenset(' + repr(cov) + ')\n')
        compile(txt, 'gl_runner_glall.py', 'exec')
        stg = Path(str(root)) / 'glall_pkg'
        shutil.rmtree(stg, ignore_errors=True)
        stg.mkdir(parents=True)
        for e in pkg.iterdir():
            if e.name != 'gl_runner.py':
                (stg / e.name).symlink_to(e, target_is_directory=e.is_dir())
        (stg / 'gl_runner.py').write_text(txt)
        st.update(status='applied', ckpt=str(ck), pkg=str(stg), sha256=h.hexdigest())
    except Exception as e:
        st['status'] = ('fallback: ' + repr(e))[:300]
    print('[glall] setup', {k: v for k, v in st.items() if k in ('status', 'ckpt', 'pkg')}, flush=True)
    return st['status'] == 'applied'


def _glall_passthrough(items_all):
    """Runner items -> the same molecules with every spectrum of a mapped adduct (mapped name; positive: m/z and
    precursor - 0.000548 Da, as the trainer did for its positive Enveda spectra); unmapped adducts dropped."""
    out = []
    for ia in items_all:
        sp = []
        for s in ia.get('spectra') or []:
            ad = _GLALL_MAP.get(str(s.get('adduct') or '').strip())
            if ad is None:
                continue
            s2 = dict(s, adduct=ad)
            if ad not in _GLALL_NEG:
                s2['mz'] = [float(m) - _GLALL_ELECTRON for m in (s.get('mz') or [])]
                s2['prec'] = float(s['prec']) - _GLALL_ELECTRON
            sp.append(s2)
        out.append(dict(ia, spectra=sp))
    return out


def _glall_items(gl_items_h1n1, items_all, audit, gl_pkg, root):
    """Called in step 5 after the stock H1N1 items are built: the GL-ALL items (lists with H1N1 GLACIER spectra
    first, so a binding budget costs the new lists first) or, on any setup failure, the H1N1 items unchanged."""
    prev = frozenset(it['mid'] for it in gl_items_h1n1 if it.get('spectra'))
    _GLALL['h1n1_items'] = gl_items_h1n1
    if not _glall_setup(gl_pkg, root):
        audit['glall'] = {'status': _GLALL['status']}
        return gl_items_h1n1
    allx = _glall_passthrough(items_all)
    first = [it for it in allx if it['mid'] in prev]
    rest = [it for it in allx if it['mid'] not in prev]
    new = frozenset(it['mid'] for it in rest if it['spectra'])
    _GLALL.update(prev=prev, new=new)
    audit['glall'] = {'status': 'applied', 'mols_prev': len(prev), 'mols_new': len(new),
                      'spectra': sum(len(it['spectra']) for it in allx),
                      'spectra_neg': sum(1 for it in allx for s in it['spectra'] if s['adduct'] in _GLALL_NEG)}
    return first + rest


def _glall_run_gl(fn, pkg_dir, items, *args, extra_args=(), budget_s=240.0, **kw):
    """Replaces the two e160 calls of gl_fuse.run_gl. GL-ALL applied: staged runner + --ckpt PosNeg, budget re-derived
    from NB_T0 at call time exactly as the cell derives _bgt (rerun only); an all-null result falls back to the stock
    H1N1 run (budget again from NB_T0). Not applied: the stock call, unchanged."""
    import os, time
    if _GLALL.get('status') != 'applied':
        return fn(pkg_dir, items, *args, extra_args=extra_args, budget_s=budget_s, **kw)
    rerun = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))
    nb_t0 = globals().get('NB_T0', None)

    def _bgt(b):
        if rerun and isinstance(nb_t0, (int, float)):
            left = 8.75 * 3600.0 - (time.time() - float(nb_t0)) - 300.0
            return min(float(b), max(120.0, (left - 360.0) * 0.45))
        return float(b)
    b1 = _bgt(budget_s)
    t0 = time.time()
    out = fn(_GLALL['pkg'], items, *args, extra_args=list(extra_args) + ['--ckpt', _GLALL['ckpt']], budget_s=b1, **kw)
    scored = {m for m, d in (out or {}).items() if isinstance(d, dict) and any(v is not None for v in d.values())}
    _GLALL.update(budget_s=round(b1, 1), seconds=round(time.time() - t0, 1), n_scored=len(scored),
                  n_scored_new=len(scored & _GLALL['new']), n_scored_prev=len(scored & _GLALL['prev']))
    if not scored and any(it.get('spectra') for it in items):
        _GLALL['status'] = 'fallback: GL-ALL run scored nothing'
        _GLALL['new'] = frozenset()
        print('[glall] run scored nothing -> stock H1N1 GLACIER run', flush=True)
        return fn(pkg_dir, _GLALL.get('h1n1_items', items), *args, extra_args=extra_args, budget_s=_bgt(budget_s), **kw)
    print('[glall] run', {k: _GLALL.get(k) for k in ('budget_s', 'seconds', 'n_scored', 'n_scored_prev', 'n_scored_new')}, flush=True)
    return out
'''

# exact anchors in the packed e160 source (sha256 767b33c3bba141b2 after the swap's export line); each must occur once
GLALL_A_DEF = "\ndef _run_e143():\n"
GLALL_A_ITEMS = "            _gl_items, _audit['gl_h1n1'] = _fw_gl_items_h1n1(_items, _items_all)\n"
GLALL_R_ITEMS = GLALL_A_ITEMS + (
    "            _gl_items = _glall_items(_gl_items, _items_all, _audit, _gl_pkg, _root)  # ours (W1 GL-ALL)\n")
GLALL_A_RUN = "_gl_fuse.run_gl("                     # twice (sites at cell lines 784 and 789)
GLALL_R_RUN = "_glall_run_gl(_gl_fuse.run_gl, "
GLALL_A_STEP6 = "            elif _has_g:\n"
GLALL_R_STEP6 = (
    "            elif _has_g and _mid in _GLALL.get('new', ()):  # ours (W1 GL-ALL): newly covered list, no ICE\n"
    "                _sdicts, _lams = [_gd, _v10d, _v9d, _cd, _v11d], list(_GLALL_LAMS_NEW); "
    "_audit['n_glall_fused'] = _audit.get('n_glall_fused', 0) + 1\n" + GLALL_A_STEP6)
GLALL_A_FINALLY = "    finally:\n        globals()['_C2_E160_STATE'] = "
GLALL_R_FINALLY = (
    "    finally:\n"
    "        if _GLALL.get('new') and isinstance(locals().get('_gl_out'), dict):  # ours (W1 GL-ALL): the swap state sees\n"
    "            _GLALL['gl_out_full'] = _gl_out                                    # the stock GLACIER coverage (5-of-5 rule\n"
    "            _gl_out = {_k: _v for _k, _v in _gl_out.items() if _k not in _GLALL['new']}  # in the cell after the swap)\n"
    "        globals()['_C2_E160_STATE'] = ")

GLALL_POST = r'''
# ===== ours (W1 GL-ALL): audit of the GLACIER-PosNeg step (reads state only; lists unchanged) =====
try:
    import json as _glall_json, os as _glall_os
    _glall_w = str(globals().get('ROOT', '/kaggle/working'))
    _glall_m = _glall_os.path.join(_glall_w, 'gl_work', 'gl_out.json.meta.json')
    _glall_meta = _glall_json.load(open(_glall_m)) if _glall_os.path.isfile(_glall_m) else {}
    _glall_a = dict(state={k: (len(v) if isinstance(v, (set, frozenset, dict, list)) else v) for k, v in _GLALL.items()},
                    e160={k: (_C2_E160_STATE.get('_audit') or {}).get(k) for k in ('status', 'n_ice_scored', 'n_gl_scored', 'n_pos_fused', 'n_neg_fused', 'n_glall_fused', 'n_5p_reranked', 'glall')} if isinstance(globals().get('_C2_E160_STATE'), dict) else None,
                    gl_meta={k: _glall_meta.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds', 'pred_per_s', 't_load')})
    _glall_json.dump(_glall_a, open(_glall_os.path.join(_glall_w, 'glall_audit.json'), 'w'), indent=1, default=str)
    print('[glall] audit', _glall_json.dumps(_glall_a, default=str), flush=True)
except Exception as _glall_e:
    print('[glall] audit failed', repr(_glall_e), flush=True)
if not (bool(__import__('os').getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))):
    assert _GLALL.get('status') == 'applied' and (_GLALL.get('n_scored') or 0) >= 1, ('[glall] not applied in the commit run', _GLALL.get('status'))
'''

GLALL_SWAP5 = r'''
# ===== ours (W1 GL-ALL): swap arm a on newly GLACIER-covered lists needs GLACIER to agree too (5 of 5) =====
# The swap cell above saw those lists as ICE-blind (stock coverage) and fired on 4 of 4 jnliang scorers. Here a fired
# list that GL-ALL newly covers keeps its swap only if GLACIER-PosNeg also scores the challenger above the old leader
# (both finite); otherwise its pre-swap list (submission_pre_c2probe.csv) comes back. Commit run: dry run, log only.
GLALL_SWAP5 = True


def _glall_swap5(work='/kaggle/working'):
    import json, math, os
    import pandas as pd
    rerun = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))
    st = globals().get('_GLALL') or {}
    new, gl = st.get('new') or frozenset(), st.get('gl_out_full') or {}
    ap = os.path.join(work, 'c2a_real_audit.json')
    res = dict(rerun=rerun, new_lists=len(new))
    if not new or not os.path.isfile(ap):
        res['status'] = 'nothing to check'
    else:
        audit = json.load(open(ap))
        fired = audit.get('fired') or []
        fin = lambda x: isinstance(x, (int, float)) and math.isfinite(x)
        veto = []
        for e in fired:
            if e['mid'] in new:
                d = gl.get(e['mid']) or {}
                a, b = d.get(e['chal']), d.get(e['lead'])
                if not (fin(a) and fin(b) and a > b):
                    veto.append(e['mid'])
        res.update(fired=len(fired), fired_new=sum(e['mid'] in new for e in fired), vetoed=len(veto), veto=veto,
                   written=audit.get('written'))
        pre = os.path.join(work, 'submission_pre_c2probe.csv')
        if rerun and veto and audit.get('written') and os.path.isfile(pre):
            sp = os.path.join(work, 'submission.csv')
            sub = pd.read_csv(sp, dtype=str, keep_default_na=False)
            old = dict(pd.read_csv(pre, dtype=str, keep_default_na=False).iloc[:, :2].values)
            vs = set(veto)
            out = [old[m] if m in vs else x for m, x in zip(sub.molecule_id.astype(str), sub.smiles)]
            n = sum(a != b for a, b in zip(out, sub.smiles))
            assert n == len(vs), (n, len(vs))
            sub.assign(smiles=out).to_csv(sp + '.glall_tmp', index=False)
            os.replace(sp + '.glall_tmp', sp)
            res['status'] = f'reverted {n}'
        else:
            res['status'] = 'dry run' if not rerun else 'no change'
    json.dump(res, open(os.path.join(work, 'glall_swap5_audit.json'), 'w'), indent=1, default=str)
    print('[glall] swap 5-of-5', json.dumps(res, default=str), flush=True)


if GLALL_SWAP5:
    try:
        _glall_swap5(str(globals().get('ROOT', '/kaggle/working')))
    except Exception:
        import traceback as _glall_tb
        _glall_tb.print_exc()
        if not (bool(__import__('os').getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))):
            raise
        print('[glall] swap 5-of-5 failed: submission.csv as the swap left it', flush=True)
'''


def glall_helpers(ckpt: str = "pn") -> str:
    ck = CKPTS[ckpt]
    return GLALL_HELPERS.replace("__FILE__", ck["file"]).replace("__SHA__", ck["sha256"])


def unpack_e160(cell_src: str) -> str:
    m = re.search(rf"^{E160_VAR} = '([A-Za-z0-9+/=]+)'$", cell_src, re.M)
    assert m, "e160 blob not found"
    return zlib.decompress(base64.b64decode(m.group(1))).decode("utf-8")


def repack_e160(cell_src: str, new_src: str, note: str) -> str:
    compile(new_src, "e160_patched", "exec")
    blob = base64.b64encode(zlib.compress(new_src.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == new_src
    lines = cell_src.split("\n")
    i = [j for j, ln in enumerate(lines) if ln.startswith(f"{E160_VAR} = '")]
    assert len(i) == 1
    lines[i[0]] = f"{E160_VAR} = '{blob}'"
    lines.insert(1, note)
    return "\n".join(lines)


def patch_e160_source(src: str, ckpt: str = "pn") -> str:
    """GL-ALL source patch of the e160 cell (anchors asserted; run_ice and everything else untouched)."""
    assert "_GLALL_ON" not in src, "already patched"
    for a, n in ((GLALL_A_DEF, 1), (GLALL_A_ITEMS, 1), (GLALL_A_RUN, 2), (GLALL_A_STEP6, 1)):
        assert src.count(a) == n, (a, src.count(a))
    out = src.replace(GLALL_A_DEF, "\n" + glall_helpers(ckpt).strip("\n") + "\n\n" + GLALL_A_DEF, 1)
    out = out.replace(GLALL_A_ITEMS, GLALL_R_ITEMS).replace(GLALL_A_RUN, GLALL_R_RUN).replace(GLALL_A_STEP6, GLALL_R_STEP6)
    if src.count(GLALL_A_FINALLY) == 1:              # the swap's export line is there: give it the stock coverage
        out = out.replace(GLALL_A_FINALLY, GLALL_R_FINALLY)
    compile(out, "e160_glall", "exec")
    return out


def patch_gl(nb: dict, ckpt: str = "pn") -> dict:
    """GL-ALL patch of a fork-lineage notebook (returns a new notebook; W8 composes FT-PAIR from it).

    1. cell 36 (the packed e160 cell): GLACIER-PosNeg on every mapped adduct (``patch_e160_source``); its
       ``_ice_fuse.run_ice(`` calls are not touched, so a run_ice patch can be applied on top (unpack again);
    2. a cell right after it: ``glall_audit.json``;
    3. if the swap cell (id ``c2-swap`` / ``def _c2_run(``) is present: a cell right after it with the 5-of-5 rule.
    Needs the checkpoint's kernel source (``CKPTS[ckpt]['kernel']``) in the kernel's kernelDataSources."""
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        c["source"] = _src(c)
    idx = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and f"{E160_VAR} = '" in c["source"]]
    assert len(idx) == 1, idx
    i = idx[0]
    cell = out["cells"][i]
    src = unpack_e160(cell["source"])
    new_src = patch_e160_source(src, ckpt)
    h0, h1 = (hashlib.sha256(x.encode()).hexdigest()[:16] for x in (src, new_src))
    cell["source"] = repack_e160(cell["source"], new_src,
                                 f"# ours (W1 GL-ALL): packed source = the previous one (sha256 {h0}) plus the GL-ALL patch "
                                 f"(GLACIER-PosNeg {CKPTS[ckpt]['file']} on every mapped adduct; sha256 {h1}; "
                                 f"scripts/make_glft.py patch_gl)")
    for t in (GLALL_POST, GLALL_SWAP5, glall_helpers(ckpt)):
        compile(t, "glall", "exec")
        for bad in ("/home/", "/root/", chr(0x2014)):
            assert bad not in t, bad
    out["cells"].insert(i + 1, _code(GLALL_POST, "w1-glall-audit"))
    sw = [j for j, c in enumerate(out["cells"]) if c["cell_type"] == "code" and
          (c.get("id") == "c2-swap" or "def _c2_run(" in c["source"])]
    if sw:
        assert len(sw) == 1, sw
        out["cells"].insert(sw[0] + 1, _code(GLALL_SWAP5, "w1-glall-swap5"))
    out.setdefault("metadata", {})["w1_glall"] = {"ckpt": f"{CKPTS[ckpt]['kernel']} {CKPTS[ckpt]['file']} sha256 "
                                                          f"{CKPTS[ckpt]['sha256']}", "e160_src_sha256": [h0, h1],
                                                  "swap5_cell": bool(sw)}
    return out


def swap_notebook(refresh: bool = False) -> tuple[dict, dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_p, meta_p = OUT_DIR / "swap_base.ipynb", OUT_DIR / "swap_base.meta.json"
    if refresh or not nb_p.is_file() or not meta_p.is_file():
        d = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": SWAP_SLUG})
        nb_p.write_text(json.dumps(json.loads(d["blob"]["source"]), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        meta_p.write_text(json.dumps(d["metadata"], indent=1) + "\n")
    nb, meta = json.loads(nb_p.read_text(encoding="utf-8")), json.loads(meta_p.read_text())
    if not code_sha(nb).startswith(SWAP_CODE_SHA):
        kc.die(f"swap code sha256 {code_sha(nb)[:16]} != {SWAP_CODE_SHA} (swap notebook changed: rebuild on purpose)")
    return nb, meta


def build(arm: str) -> dict:
    nb, _ = swap_notebook()
    if ARMS[arm]["mode"] == "all":
        return build_all(nb, ARMS[arm]["ckpt"])
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    idx = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and f"{E160_VAR} = '" in _src(c)]
    assert len(idx) == 1, idx
    i = idx[0]
    ck = CKPTS[ARMS[arm]["ckpt"]]
    sha = ck["sha256"]
    cell = GLFT_CELL.replace("__SHA__", sha).replace("__FILE__", ck["file"]).replace("__KERNEL__", ck["kernel"])
    for t in (cell, GLFT_POST):
        compile(t, "glft", "exec")
        for bad in ("/home/", "/root/", chr(0x2014)):
            assert bad not in t, bad
    out["cells"].insert(i + 1, _code(GLFT_POST, "w1-glft-audit"))
    out["cells"].insert(i, _code(cell, "w1-glft"))
    rest = out["cells"][:i] + out["cells"][i + 1:i + 2] + out["cells"][i + 3:]
    assert [_src(c) for c in rest] == [_src(c) for c in nb["cells"]], "only the two inserted cells may differ"
    out.setdefault("metadata", {})["w1_glft"] = {
        "base": f"{OWNER}/{SWAP_SLUG} (code sha256 {code_sha(nb)[:16]})", "inserted": [i, i + 2],
        "ckpt": f"{ck['kernel']} {ck['file']} sha256 {sha}"}
    return out


def build_all(nb: dict, ckpt: str) -> dict:
    """GL-ALL arm: patch_gl on the pulled swap notebook; checks that only the e160 cell changed and two cells were
    inserted (audit after e160, 5-of-5 rule after the swap cell)."""
    out = patch_gl(nb, ckpt)
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
    ids = [c.get("id") for c in out["cells"]]
    assert ids.count("w1-glall-audit") == 1 and ids.count("w1-glall-swap5") == 1, ids
    kept = [c for c in out["cells"] if c.get("id") not in ("w1-glall-audit", "w1-glall-swap5")]
    assert len(kept) == len(nb["cells"])
    diff = [i for i, (a, b) in enumerate(zip(kept, nb["cells"])) if _src(a) != _src(b)]
    assert len(diff) == 1 and E160_VAR in _src(nb["cells"][diff[0]]), diff
    i = diff[0]
    assert ids.index("w1-glall-audit") == i + 1 and ids[ids.index("w1-glall-swap5") - 1] == "c2-swap", ids
    new_src = unpack_e160(_src(out["cells"][i]))
    old_src = unpack_e160(_src(nb["cells"][i]))
    assert new_src == patch_e160_source(old_src, ckpt)
    out["metadata"]["w1_glall"]["base"] = f"{OWNER}/{SWAP_SLUG} (code sha256 {code_sha(nb)[:16]})"
    return out


def write(arm: str) -> Path:
    nb = build(arm)
    p = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}: {len(nb['cells'])} cells, code sha256 {code_sha(nb)[:16]}, "
           f"{p.stat().st_size / 1e6:.2f} MB")
    return p


# --- Kaggle plumbing --------------------------------------------------------------------------------------------

def _busy() -> dict:
    import gpu_slots
    return gpu_slots.busy_kernels(kc.owner())


def wait_slot(poll_s: float = 180.0, max_s: float = 8 * 3600.0) -> None:
    t0 = time.time()
    while True:
        b = _busy()
        if len(b) < 2:
            kc.say(f"GPU slot free ({b})")
            return
        if time.time() - t0 > max_s:
            kc.die(f"no free GPU slot after {max_s:.0f} s: {b}")
        kc.say(f"  slots busy {b} - check again in {poll_s:.0f} s ({time.time() - t0:.0f} s waited)")
        time.sleep(max(poll_s, 180.0))


def _lease(slug: str, minutes: int) -> Path:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    p = LEASE_DIR / slug
    p.write_text(f"{AGENT} {time.strftime('%H:%M', time.gmtime())} {minutes}\n")
    return p


def save(slug: str, title: str, nb: dict, meta: dict, kernels: list[str], datasets: list[str] | None = None,
         gpu: bool = True) -> dict:
    body = {"slug": f"{OWNER}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": gpu, "enableTpu": False,
            "enableInternet": False,
            "datasetDataSources": list(datasets if datasets is not None else meta["datasetDataSources"]),
            "competitionDataSources": list(meta.get("competitionDataSources") or [kc.COMPETITION]),
            "kernelDataSources": kernels, "modelDataSources": [], "categoryIds": [],
            "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if not gpu:
        body.pop("machineShape")
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
    problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                       "invalidKernelSources") if d.get(k)}
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": slug, "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kernels": kernels}) + "\n")
    pm = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": slug})["metadata"]
    kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU {pm.get('enableGpu')} "
           f"{pm.get('machineShape')}, docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, "
           f"{len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
    assert pm.get("isPrivate") is True and pm.get("enableInternet") is False
    return d


def wait(slug: str, poll_s: float = 300.0, timeout_s: float = 10 * 3600.0) -> str:
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(OWNER, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} kernel {slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            lease = LEASE_DIR / slug
            if lease.is_file() and lease.read_text().startswith(AGENT):
                lease.unlink()
                kc.say(f"  lease {lease.name} removed")
            return st
        if time.time() - t0 > timeout_s:
            kc.die(f"kernel {slug} still {st} after {timeout_s:.0f} s")
        time.sleep(max(poll_s, 180.0))


def wait_out(slug: str, done: re.Pattern, poll_s: float = 300.0, timeout_s: float = 6 * 3600.0) -> str:
    """Wait for a CPU kernel without status polling (12-07 18:00 429 storm on GetKernelSessionStatus): one no-retry
    ListKernelSessionOutput call every poll_s (>= 300 s); COMPLETE once a file matching ``done`` is listed. Every
    fourth poll also one no-retry status call, so an ERROR / cancel is still seen. A 429 just skips that poll."""
    t0, k, last = time.time(), 0, None
    while time.time() - t0 < timeout_s:
        st = None
        try:
            token = ""
            for _ in range(5):                                       # up to 5 pages, stop at the first non-200
                body = {"userName": OWNER, "kernelSlug": slug, "pageSize": 200, **({"pageToken": token} if token else {})}
                r = kc.session().post(f"{kc.API}/kernels.KernelsApiService/ListKernelSessionOutput", json=body, timeout=60)
                if r.status_code != 200:
                    break
                d = r.json()
                if any(done.match(f.get("fileName") or "") for f in (d.get("files") or [])):
                    st = "COMPLETE"
                    break
                token = d.get("nextPageToken") or ""
                if not token:
                    break
            if st is None and k % 4 == 3:
                r = kc.session().post(f"{kc.API}/kernels.KernelsApiService/GetKernelSessionStatus",
                                      json={"userName": OWNER, "kernelSlug": slug}, timeout=60)
                if r.status_code == 200:
                    st = str(r.json().get("status", "")) or None
        except Exception as exc:                                     # transient: skip this poll
            kc.say(f"  {slug}: poll failed {exc!r}"[:200])
        k += 1
        if st and st != last:
            kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} kernel {slug}: {st} after {time.time() - t0:.0f} s")
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            return st
        time.sleep(max(poll_s, 300.0))
    kc.say(f"  kernel {slug}: no result after {timeout_s:.0f} s")
    return "TIMEOUT"


def fetch(slug: str, dest: Path, keep: re.Pattern = KEEP) -> Path:
    import requests
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": OWNER, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if not keep.match(name) or ".." in Path(name).parts:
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
        if line.startswith(("[glft]", "[glall]", "[c2a]", "[strat]", "[e160")):
            kc.say("  " + line[:600])
    return dest


# --- validation and the diff against the plain swap arm ----------------------------------------------------------

def _lists(p: Path) -> dict:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(x).split(";") if t] for m, x in zip(df.molecule_id, df.smiles)}


def check(dest: Path, ref: Path | None) -> int:
    import pandas as pd
    ok = True
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    raw = pd.read_csv(sub, dtype=str)
    nan = int(raw.isna().sum().sum())
    df = raw.fillna("")
    n_g = df["smiles"].map(lambda x: len([t for t in x.split(";") if t]))
    ids = set(pd.read_csv(ROOT / "data" / "raw" / "sample_submission.csv", dtype=str).molecule_id)
    shape = dict(rows=len(df), unique_ids=int(df.molecule_id.nunique()), ids_eq_sample=set(df.molecule_id) == ids,
                 guesses_min=int(n_g.min()), guesses_max=int(n_g.max()), nan=nan,
                 columns=list(df.columns))
    good = (shape["rows"] == 400 and shape["unique_ids"] == 400 and shape["ids_eq_sample"] and shape["guesses_min"] >= 1
            and shape["guesses_max"] <= 25 and nan == 0 and shape["columns"] == ["molecule_id", "smiles"])
    kc.say(f"validation {shape} -> {'OK' if good else 'FAIL'}")
    ok &= good
    aud, aud_all = dest / "glft_audit.json", dest / "glall_audit.json"
    if aud_all.is_file():
        a = json.loads(aud_all.read_text())
        st = a.get("state") or {}
        kc.say(f"glall_audit: status {st.get('status')}, prev {st.get('prev')}, new {st.get('new')}, n_scored "
               f"{st.get('n_scored')} (prev {st.get('n_scored_prev')}, new {st.get('n_scored_new')}), budget "
               f"{st.get('budget_s')} s, GL {st.get('seconds')} s, e160 {a.get('e160')}, gl_meta {a.get('gl_meta')}")
        ok &= st.get("status") == "applied" and (st.get("n_scored") or 0) >= 1
        s5 = dest / "glall_swap5_audit.json"
        kc.say(f"glall_swap5_audit: {json.loads(s5.read_text()) if s5.is_file() else 'missing'}")
    elif aud.is_file():
        a = json.loads(aud.read_text())
        kc.say(f"glft_audit: setup {a.get('setup', {}).get('status')}, calls {a.get('setup', {}).get('calls')}, "
               f"n_changed {a.get('setup', {}).get('n_changed')}, gl_meta {a.get('gl_meta')}")
        ok &= a.get("setup", {}).get("status") == "applied" and a.get("setup", {}).get("calls", 0) >= 1
    else:
        kc.say("FAIL: no glft_audit.json / glall_audit.json")
        ok = False
    for p in sorted(dest.glob("e160_*_audit.json")):
        e = json.loads(p.read_text())
        kc.say(f"{p.name}: " + ", ".join(f"{k} {e.get(k)}" for k in ("status", "n_ice_scored", "n_gl_scored",
                                                                       "n_5p_reranked", "n_pos_fused", "n_neg_fused")))
    if ref is not None and (ref / "submission.csv").is_file():
        A, B = _lists(sub), _lists(ref / "submission.csv")
        common = sorted(set(A) & set(B))
        r1 = sum(A[m][:1] != B[m][:1] for m in common)
        t5 = sum(A[m][:5] != B[m][:5] for m in common)
        t5set = sum(set(A[m][:5]) != set(B[m][:5]) for m in common)
        anyd = sum(A[m] != B[m] for m in common)
        real = sum(len(B[m]) > 1 for m in common)
        kc.say(f"diff vs {ref.name}: {len(common)} lists ({real} with more than one guess): rank 1 differs {r1}, "
               f"top-5 order differs {t5}, top-5 set differs {t5set}, any change {anyd}")
        ga, gb = dest / "gl_work" / "gl_out.json", ref / "gl_work" / "gl_out.json"
        if ga.is_file() and gb.is_file():
            fa, fb = json.loads(ga.read_text()), json.loads(gb.read_text())
            import numpy as np
            pairs = [(fa[m][s], fb[m][s]) for m in fa if m in fb for s in fa[m]
                     if s in fb[m] and fa[m][s] is not None and fb[m][s] is not None]
            if pairs:
                x = np.array(pairs, dtype=float)
                kc.say(f"GLACIER ft vs stock on the same candidates: {len(x)} pairs, identical {int((x[:, 0] == x[:, 1]).sum())}, "
                       f"mean ft {x[:, 0].mean():.4f} stock {x[:, 1].mean():.4f}, corr {np.corrcoef(x[:, 0], x[:, 1])[0, 1]:.3f}")
    else:
        kc.say(f"no reference output for the diff ({ref})")
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


# --- bank job ---------------------------------------------------------------------------------------------------

BANK_CELL = r'''
# ===== ours (W1 GL bank job, scripts/make_glft.py): GLACIER stock vs GL-ALL scores on the bank's lists =====
# Inputs: casmi-bank-v1 (bank_test.parquet, test schema), the bank kernel output (bank_lists_final.csv or
# submission.csv = the final 25-lists on the bank; bank_e160_state.json = the e160 candidate groups its step 6 fused),
# the GLACIER / ICEBERG packages and the PosNeg checkpoint. Candidates = final list + e160 groups. Passes (BANK_PASSES):
# gl_stock = stock ckpt/glacier.pt on the e160 cell's H1N1 inputs (as every fork run today); gl_all = the GL-ALL arm
# (PosNeg, every mapped adduct of both polarities, positive m/z - 0.000548 Da, staged runner; the helper code below is
# the arm's own, scripts/make_glft.py GLALL_HELPERS); optional gl_pn / gl_ft = --ckpt drop-ins on H1N1 inputs.
# Each pass is capped at PASS_BUDGET_S (GPU budget: the whole job under 20 min). No truth is read here.
import hashlib, json, math, os, sys, time
from pathlib import Path
import pandas as pd
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
CKPTS = __CKPTS__
BANK_PASSES = __PASSES__
PASS_BUDGET_S = __BUDGET__
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
test_p = first(INP.rglob('bank_test.parquet'))
_bk = [p for p in INP.rglob('*.csv') if '__BANK_SLUG__' in str(p) and p.name in ('bank_lists_final.csv', 'submission.csv')]
sub_p = first([p for p in _bk if p.name == 'bank_lists_final.csv'] or _bk)
LISTS_SHA = __LISTS_SHA__                                # sha256 of main's local copy of bank_lists_final.csv (bank v1)
_lh = hashlib.sha256(open(sub_p, 'rb').read()).hexdigest()
print('[bank-glft] lists', sub_p, _lh, flush=True)
assert sub_p.name == 'bank_lists_final.csv' and (LISTS_SHA is None or _lh == LISTS_SHA), ('bank lists differ from bank v1', str(sub_p), _lh)
_st = [p for p in INP.rglob('bank_e160_state.json') if '__BANK_SLUG__' in str(p)]
e160_groups = {str(k): list(v) for k, v in (json.load(open(first(_st))).get('ice_cands_by_mid') or {}).items()} if _st else {}
gl_pkg = first([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()]).parent
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()]).parent
ckf = {}
for name, (fn, sha) in CKPTS.items():
    if name not in BANK_PASSES and not (name == 'gl_pn' and 'gl_all' in BANK_PASSES):
        continue
    ckf[name] = first(INP.rglob(fn))
    h = hashlib.sha256(open(ckf[name], 'rb').read()).hexdigest()
    assert h == sha, (name, h)
print('[bank-glft] inputs', dict(test=str(test_p), sub=str(sub_p), e160_state=[str(p) for p in _st][:1], e160_groups=len(e160_groups), gl_pkg=str(gl_pkg), ice_pkg=str(ice_pkg), ckpts={k: str(v) for k, v in ckf.items()}, passes=BANK_PASSES), flush=True)
for p in (str(gl_pkg), str(ice_pkg)):
    if p not in sys.path:
        sys.path.insert(0, p)
import gl_fuse, fuse as ice_fuse
__GLALL_HELPERS__

FW_PROTON, FW_NH4, FW_H2O, FW_CUT = 1.007276, 18.033823, 18.010565, 1.5   # = e160 cell


def keep_below(sp, cut):
    k = [(float(m), float(i)) for m, i in zip(sp.get('mz') or [], sp.get('it') or []) if float(m) < cut]
    if not k or not any(i > 0 for _, i in k):
        return None
    return [m for m, _ in k], [i for _, i in k]


def proxy(sp):                                                          # = e160 _fw_proxy
    if not isinstance(sp, dict) or sp.get('mode') != 'positive':
        return None
    try:
        prec = float(sp['prec'])
    except Exception:
        return None
    if not math.isfinite(prec):
        return None
    ad = sp.get('adduct')
    if ad == '[M+NH4]+':
        M = prec - FW_NH4; cut = M + FW_PROTON - FW_CUT
    elif ad == '[M-H2O+H]+':
        M = prec + FW_H2O - FW_PROTON; cut = prec - FW_CUT
    else:
        return None
    k = keep_below(sp, cut)
    if k is None:
        return None
    out = dict(sp); out.update(mz=k[0], it=k[1], prec=M + FW_PROTON, adduct='[M+H]+', mode='positive')
    return out


def h1n1(items_cov, items_all):                                         # = e160 _fw_gl_items_h1n1
    out = []
    for ic, ia in zip(items_cov, items_all):
        assert ic['mid'] == ia['mid']
        sp = list(ic['spectra'])
        real_h = [s for s in ia['spectra'] if s.get('mode') == 'positive' and s.get('adduct') == '[M+H]+']
        prox = [p for p in (proxy(s) for s in ia['spectra']) if p is not None]
        out.append(dict(ic, spectra=real_h if real_h else prox))
    return out


def stage(pkg_dir, staging, kaggle_input):                              # = e160 _v9_stage_ice_pkg
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg = Path(pkg_dir); stg = Path(staging)
    whls = stg / 'wheels'; whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name != 'wheels':
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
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


test = pd.read_parquet(test_p)
sub = pd.read_csv(sub_p, dtype=str, keep_default_na=False)
lists = {str(m): list(dict.fromkeys(t for t in str(x).split(';') if t))[:25] for m, x in zip(sub.molecule_id, sub.smiles)}
lists = {m: c for m, c in lists.items() if c}
assert len(lists) == __NLISTS__ and set(lists) <= set(test.molecule_id.astype(str)), (len(lists), 'list ids not in bank_test')
final_rank = {m: {s: r for r, s in enumerate(c, 1)} for m, c in lists.items()}
e160_rank = {m: {s: r for r, s in enumerate(c, 1)} for m, c in e160_groups.items()}
if __E160_EXTRA__:
    lists = {m: list(dict.fromkeys(c + [s for s in e160_groups.get(m, []) if s])) for m, c in lists.items()}
PART, NPARTS = __PART__, __NPARTS__                    # CPU variant: molecules split into NPARTS kernels
lists = {m: c for i, (m, c) in enumerate(sorted(lists.items())) if i % NPARTS == PART}
items_cov = ice_fuse.build_ice_input(test, lists, covered_only=True)
items_all = ice_fuse.build_ice_input(test, lists, covered_only=False)
gl_items = h1n1(items_cov, items_all)


def pool_spectra(g, ia):                       # the phase-4 pool's GLACIER-ft input: real [M+H]+, else proxies + [M+Na]+
    pos = [s for s in ia['spectra'] if s.get('mode') == 'positive']
    if any(s.get('adduct') == '[M+H]+' for s in pos):
        return g['spectra']
    return g['spectra'] + [s for s in pos if s.get('adduct') == '[M+Na]+']


if '__POLICY__' == 'pool':
    gl_items = [dict(g, spectra=pool_spectra(g, ia)) for g, ia in zip(gl_items, items_all)]
nspec = {it['mid']: len(it['spectra']) for it in gl_items}
print('[bank-glft] molecules', len(lists), 'candidates', sum(map(len, lists.values())), 'with GL spectra',
      sum(1 for v in nspec.values() if v), flush=True)
stg = W / 'gl_stage'
xargs = list(stage(ice_pkg, stg, '/kaggle/input'))
dev = '__DEVICE__'
res = {}
if 'gl_all' in BANK_PASSES:
    assert _glall_setup(gl_pkg, W), _GLALL['status']
all_items = _glall_passthrough(items_all)
nspec_all = {it['mid']: len(it['spectra']) for it in all_items}
prev = {m for m, n in nspec.items() if n}
all_items = [it for it in all_items if it['mid'] not in prev] + [it for it in all_items if it['mid'] in prev]  # new lists first
for name in BANK_PASSES:
    t1 = time.time()
    if name == 'gl_all':
        pkg, items, extra = _GLALL['pkg'], all_items, ['--ckpt', _GLALL['ckpt']]
    else:
        pkg, items, extra = str(gl_pkg), gl_items, ([] if name == 'gl_stock' else ['--ckpt', str(ckf[name])])
    res[name] = gl_fuse.run_gl(pkg, items, workdir=str(W / name), device=dev, budget_s=float(PASS_BUDGET_S),
                               site=str(W / 'ice_site'), wheels=str(stg / 'wheels'), extra_args=xargs + extra)
    print(f'[bank-glft] {name}: {sum(1 for v in res[name].values() if any(x is not None for x in v.values()))} molecules scored in {time.time() - t1:.0f} s', flush=True)
raw_ad = {it['mid']: ';'.join(sorted({str(s.get('adduct')) for s in it['spectra']})) for it in items_all}
raw_md = {it['mid']: ';'.join(sorted({str(s.get('mode')) for s in it['spectra']})) for it in items_all}
rows = []
for m, cands in lists.items():
    for s in cands:
        rows.append(dict(molecule_id=m, rank=final_rank[m].get(s), e160_rank=e160_rank.get(m, {}).get(s), smiles=s,
                         n_gl_spectra=nspec.get(m, 0), n_all_spectra=nspec_all.get(m, 0),
                         adducts=raw_ad.get(m, ''), modes=raw_md.get(m, ''),
                         **{n: (res[n].get(m) or {}).get(s) for n in res}))
out = pd.DataFrame(rows)
out.to_parquet(W / 'glft_bank_raw.parquet', index=False)
meta = {}
for name in res:
    mp = W / name / 'gl_out.json.meta.json'
    meta[name] = {k: v for k, v in (json.load(open(mp)) if mp.is_file() else {}).items() if k not in ('log_tail', 'errors')}
meta.update(rows=len(out), scored={n: int(out[n].notna().sum()) for n in res}, seconds=round(time.time() - T0, 1))
json.dump(meta, open(W / 'glft_bank_meta.json', 'w'), indent=1, default=str)
print('[bank-glft] done', json.dumps(meta, default=str), flush=True)
assert all(v > 0 for n, v in meta['scored'].items() if n == 'gl_all' or any(nspec.values())), meta['scored']
'''


# 12-07 21:00 (main): one CPU session only -> one part with every molecule
BANK_CPU = {"slug": "w1-glbank-cpu-p{part}", "title": "W1 glbank cpu p{part}", "nparts": 1, "pass_budget_s": 4.5 * 3600}
# 12-08 (W15, P4R through NP-JUDGE, docs/FABLE_COMPUTE_1208.md 3.1 step 3): the same cell on the bank-np run's lists,
# stock GLACIER and both timsTOF folds on the same inputs, CPU only; own kernels (W1's are not touched)
BANKNP = {"slug": "w15-glbanknp-cpu-p{part}", "title": "W15 glbanknp cpu p{part}", "nparts": 2,
          "pass_budget_s": 3.5 * 3600, "passes": ("gl_stock", "gl_ft0", "gl_ft"), "n_lists": 222,   # 3 passes < 12 h
          "bank_kernel": f"{OWNER}/casmi26-0527-bank-np", "bank_dataset": f"{OWNER}/casmi-bank-np-v1",
          "lists": FETCH_DIR / "casmi26-0527-bank-np_v1" / "bank_lists_final.csv",
          "out": ROOT / "data" / "processed" / "glft" / "banknp"}


def bank_build(part: int | None = None, np_lists: Path | None = None) -> dict:
    """GPU job (part None) or CPU part ``part`` of BANK_CPU['nparts'] (no GPU quota; same cell, device cpu).
    ``np_lists``: a CPU part of BANKNP instead, pinned to that bank-np bank_lists_final.csv (sha256)."""
    cpu = part is not None
    cfg = BANK_CPU if np_lists is None else BANKNP
    assert np_lists is None or (cpu and np_lists.is_file()), np_lists
    text = BANK_CELL.replace("__CKPTS__", repr({"gl_" + k: (v["file"], v["sha256"]) for k, v in CKPTS.items()}))
    text = text.replace("__PASSES__", repr(tuple(BANK["passes"] if np_lists is None else BANKNP["passes"]))).replace(
        "__BUDGET__", repr(cfg["pass_budget_s"] if cpu else BANK["pass_budget_s"]))
    text = text.replace("__DEVICE__", "cpu" if cpu else "cuda").replace("__PART__", str(part or 0)).replace(
        "__NPARTS__", str(cfg["nparts"] if cpu else 1))
    lf = FETCH_DIR / "casmi26-0527-bank-v1_v1" / "bank_lists_final.csv"      # main's fetch of the bank v1 kernel
    lf = lf if np_lists is None else np_lists
    text = text.replace("__LISTS_SHA__", repr(hashlib.sha256(lf.read_bytes()).hexdigest() if lf.is_file() else None))
    text = text.replace("__NLISTS__", str(400 if np_lists is None else BANKNP["n_lists"]))
    bank_kernel = BANK["bank_kernel"] if np_lists is None else BANKNP["bank_kernel"]
    text = text.replace("__BANK_SLUG__", bank_kernel.split("/")[1]).replace("__POLICY__", BANK["policy"]).replace(
        "__E160_EXTRA__", repr(bool(BANK["e160_extra"])))
    text = text.replace("__GLALL_HELPERS__", glall_helpers("pn").strip("\n"))
    compile(text, "bank_glft", "exec")
    for bad in ("/home/", "/root/", chr(0x2014)):
        assert bad not in text, bad
    nb = {"cells": [_code(text, "w1-glft-bank")], "metadata": {"kernelspec": {"display_name": "Python 3",
                                                                                "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    p = OUT_DIR / f"{cfg['slug'].format(part=part) if cpu else BANK['slug']}.ipynb"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}")
    return nb


def bank_scores(tag: str = "v1", np_bank: bool = False) -> Path:
    """Local post-processing: metric keys (casmi.metric.mkey = tautomer-canonical InChIKey-14, as the metric) and
    plain ik14 for every row of glft_bank_raw.parquet. ``np_bank``: the BANKNP parts, written under BANKNP['out']."""
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import ik14, mkey
    srcs = [FETCH_DIR / f"{BANK['slug']}_{tag}" / "glft_bank_raw.parquet"]
    if np_bank or not srcs[0].is_file():                            # the CPU parts
        cfg = BANKNP if np_bank else BANK_CPU
        srcs = [FETCH_DIR / f"{cfg['slug'].format(part=i)}_{tag}" / "glft_bank_raw.parquet"
                for i in range(cfg["nparts"])]
    missing = [str(x) for x in srcs if not x.is_file()]
    if missing:
        kc.die(f"missing {missing}")
    df = pd.concat([pd.read_parquet(x) for x in srcs], ignore_index=True)
    assert not df.duplicated(["molecule_id", "smiles"]).any()
    df["metric_key"] = [mkey(s) for s in df.smiles]
    df["ik14"] = [ik14(s) for s in df.smiles]
    dest = (BANKNP["out"] if np_bank else ROOT / "data" / "processed" / "glft") / "bank_gl_scores.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if {"gl_ft0", "gl_ft"} <= set(df.columns):                       # both timsTOF folds: their mean where both scored
        df["gl_ft_mean"] = df[["gl_ft0", "gl_ft"]].mean(axis=1, skipna=False)
    sc = [c for c in ("gl_stock", "gl_ft0", "gl_ft", "gl_ft_mean", "gl_all", "gl_pn") if c in df.columns]
    cols = ["molecule_id", "rank", "e160_rank", "smiles", "metric_key", "ik14"] + sc + [
        "n_gl_spectra", "n_all_spectra", "adducts", "modes"]
    df[cols].to_parquet(dest, index=False)
    kc.say(f"wrote {dest.relative_to(ROOT)}: {len(df)} rows, {df.molecule_id.nunique()} molecules, scored "
           + ", ".join(f"{c} {int(df[c].notna().sum())}" for c in sc)
           + f", no key {int(df.metric_key.isna().sum())}")
    pol = "pool inputs ([M+H]+, else H1N1 proxies + [M+Na]+)" if BANK.get("policy") == "pool" else "H1N1 inputs"
    src_ck = {"gl_ft": f"glacier_timstof_fold1.pt sha256 6bc19582 (hukumjailer/casmi26-timstof-glacier-fold0 v7), {pol}",
              "gl_ft0": f"glacier_timstof.pt sha256 72b891f8 (hukumjailer/casmi26-timstof-glacier-fold0-np v2), {pol}",
              "gl_ft_mean": f"mean of glacier_timstof.pt and glacier_timstof_fold1.pt, {pol}",
              "gl_stock": f"stock ckpt/glacier.pt (ahmedberatozer/casmi26-glacier), {pol}",
              "gl_pn": "glacier_posneg_fold0.pt, H1N1 inputs", "gl_all": "glacier_posneg_fold0.pt, GL-ALL inputs"}
    for c in sc:                                                    # W5 --ext format: molecule_id, mkey, score
        w5 = (df[df[c].notna() & df.metric_key.notna()].rename(columns={"metric_key": "mkey", c: "score"})
              .groupby(["molecule_id", "mkey"], as_index=False).score.max())
        w5.to_parquet(dest.parent / f"glbank_{c}.parquet", index=False)
        kc.say(f"  W5 format: {(dest.parent / f'glbank_{c}.parquet').relative_to(ROOT)} {len(w5)} rows, {w5.molecule_id.nunique()} molecules "
               f"({src_ck.get(c, c)})")
    return dest


# --- GLACIER-ft scorer for other cells (W2's HJ cell, board arm casmi26-0527-swap-dreams-glft) -----------------
# Self-contained source executed in a private namespace (no notebook globals touched except the one entry point).
GLFT_SCORER_SRC = r'''
"""W1 GLACIER-ft scorer (scripts/make_glft.py GLFT_SCORER_SRC). glft_score(cands_by_mid, test_df, ...) ->
{'gl_ft0': {mid: {smiles: score | None}}, 'gl_ft': {...}, 'gl_ft_mean': {...}, 'meta': {...}}.
Checkpoints = the phase-4 pool's gl_timstof channel: glacier_timstof.pt (fold 0, kernel output
hukumjailer/casmi26-timstof-glacier-fold0-np) and glacier_timstof_fold1.pt (fold 1, hukumjailer/casmi26-timstof-glacier-
fold0); each is checked (sha256, stock hyper_parameters and tensor shapes, weights_only) and skipped on mismatch.
Scored by the fork's own gl_runner.py (--ckpt) through gl_fuse.run_gl. Inputs per molecule (the pool's policy): its
positive [M+H]+ spectra, else the e160 H1N1 proxies of [M+NH4]+ / [M-H2O+H]+ plus its [M+Na]+ spectra; negative-only
molecules get nothing (None). Budget per checkpoint from NB_T0 in the rerun."""
import hashlib, json, math, os, sys, time
from pathlib import Path

CKPTS = {'gl_ft0': ('glacier_timstof.pt', '72b891f88ffba5bb781ff91522dc63288bea2298d4916fd57879ed410e894d63'),
         'gl_ft': ('glacier_timstof_fold1.pt', '6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb')}
INP = Path('/kaggle/input')
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
__H1N1__
__STAGE__


def _check(ck, pkg):
    h = hashlib.sha256()
    with open(ck, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 22), b''):
            h.update(b)
    import torch
    a = torch.load(str(Path(pkg) / 'ckpt' / 'glacier.pt'), map_location='cpu', weights_only=True)
    b = torch.load(str(ck), map_location='cpu', weights_only=True)
    hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    shp = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
    return h.hexdigest(), hp(a) == hp(b) and shp(a) == shp(b)


def pool_items(test_df, cands_by_mid, ice_fuse):
    cov = ice_fuse.build_ice_input(test_df, cands_by_mid, covered_only=True)
    allx = ice_fuse.build_ice_input(test_df, cands_by_mid, covered_only=False)
    out = []
    for g, ia in zip(h1n1(cov, allx), allx):
        pos = [s for s in ia['spectra'] if s.get('mode') == 'positive']
        sp = g['spectra'] if any(s.get('adduct') == '[M+H]+' for s in pos) else g['spectra'] + [s for s in pos if s.get('adduct') == '[M+Na]+']
        out.append(dict(g, spectra=sp))
    return out


def glft_score(cands_by_mid, test_df, root='/kaggle/working', budget_s=900.0, device='cuda', nb_t0=None, is_rerun=False,
               which=('gl_ft0', 'gl_ft')):
    t0 = time.time()
    root = Path(root)
    gl_pkg = first([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()]).parent
    ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()]).parent
    for p in (str(gl_pkg), str(ice_pkg)):
        if p not in sys.path:
            sys.path.insert(0, p)
    import gl_fuse, fuse as ice_fuse
    meta = {'ckpts': {}}
    use = {}
    for tag in which:
        fn, sha = CKPTS[tag]
        hits = sorted(INP.rglob(fn), key=lambda p: len(str(p)))
        if not hits:
            meta['ckpts'][tag] = 'missing'
            continue
        h, same = _check(hits[0], gl_pkg)
        meta['ckpts'][tag] = dict(path=str(hits[0]), sha_ok=h == sha, arch_ok=same)
        if h == sha and same:
            use[tag] = str(hits[0])
    items = pool_items(test_df, {str(k): list(v) for k, v in cands_by_mid.items() if v}, ice_fuse)
    meta.update(molecules=len(items), with_spectra=sum(1 for it in items if it['spectra']),
                cands=sum(len(it['cands']) for it in items))
    site = root / 'ice_site'
    if (site / '.ice_site_ok').is_file():
        wheels, xargs = str(Path(ice_pkg) / 'wheels'), []
    else:
        stg = root / 'w1_glft_stage'
        if not (stg / 'wheels').is_dir():
            stg.mkdir(parents=True, exist_ok=True)
            meta['xargs'] = list(stage(ice_pkg, stg, '/kaggle/input'))
            (stg / 'xargs.json').write_text(json.dumps(meta['xargs']))
        wheels, xargs = str(stg / 'wheels'), json.loads((stg / 'xargs.json').read_text())
    out = {}
    for i, (tag, ck) in enumerate(use.items()):
        b = float(budget_s)
        if is_rerun and isinstance(nb_t0, (int, float)):
            left = 8.75 * 3600.0 - (time.time() - float(nb_t0)) - 300.0
            b = min(b, max(60.0, (left - 600.0) * 0.4 / (len(use) - i)))
        t1 = time.time()
        out[tag] = gl_fuse.run_gl(str(gl_pkg), [it for it in items if it['spectra']], workdir=str(root / f'w1_{tag}_work'),
                                  device=device, budget_s=b, site=str(site), wheels=wheels, extra_args=list(xargs) + ['--ckpt', ck])
        mp = root / f'w1_{tag}_work' / 'gl_out.json.meta.json'
        m = json.load(open(mp)) if mp.is_file() else {}
        meta[tag] = dict(budget_s=round(b, 1), seconds=round(time.time() - t1, 1),
                         **{k: m.get(k) for k in ('status', 'n_mols_scored', 'n_scored', 'pred_per_s', 't_load', 'n_pred')})
    tags = [t for t in which if t in out]
    if len(tags) > 1:
        mean = {}
        for mid in set().union(*(out[t].keys() for t in tags)):
            d = {}
            for s in set().union(*((out[t].get(mid) or {}).keys() for t in tags)):
                v = [(out[t].get(mid) or {}).get(s) for t in tags]
                v = [x for x in v if isinstance(x, (int, float)) and math.isfinite(x)]
                d[s] = sum(v) / len(v) if v else None
            mean[mid] = d
        out['gl_ft_mean'] = mean
    meta['seconds'] = round(time.time() - t0, 1)
    out['meta'] = meta
    print('[w1-glft] scored', json.dumps(meta, default=str), flush=True)
    return out
'''


def glft_scorer_cell() -> str:
    """Cell text for another builder: defines ``_w1_glft_score`` (= glft_score above) in the notebook, nothing else."""
    h1 = re.search(r"\nFW_PROTON, FW_NH4, FW_H2O, FW_CUT = .*?\n(?=\ndef stage\()", BANK_CELL, re.S)
    st = re.search(r"\ndef stage\(pkg_dir, staging, kaggle_input\):.*?\n    return \('--any-rdkit',\)\n", BANK_CELL, re.S)
    assert h1 and st
    src = GLFT_SCORER_SRC.replace("__H1N1__", h1.group(0).strip("\n")).replace("__STAGE__", st.group(0).strip("\n"))
    compile(src, "w1_glft", "exec")
    for bad in ("/home/", "/root/", chr(0x2014), "__H1N1__", "__STAGE__"):
        assert bad not in src, bad
    return ("# ===== ours (W1): GLACIER-ft scorer, scripts/make_glft.py glft_scorer_cell(); defines _w1_glft_score only =====\n"
            "# needs kernel sources hukumjailer/casmi26-timstof-glacier-fold0-np and hukumjailer/casmi26-timstof-glacier-fold0\n"
            f"_W1_GLFT_SRC = {src!r}\n"
            "_W1_GLFT_NS = {'__name__': 'w1_glft'}\n"
            "exec(compile(_W1_GLFT_SRC, 'w1_glft', 'exec'), _W1_GLFT_NS)\n"
            "_w1_glft_score = _W1_GLFT_NS['glft_score']\n")


# --- GL-ALL gate check (coordinator 12-07): truth among same-formula decoys, stock GLACIER vs GL-ALL -------------
# Same candidate method as W6 (scripts/negl_bank_inputs.py helpers: truth + 15 most popular + 25 most similar PubChem
# isomers, + 10 most similar NP-tier isomers on the NP bank); positive spectra by adduct group ('h' = [M+H]+,
# 'nak' = [M+Na]+ / [M+K]+); negative-mode numbers come from W6's run (data/processed/negl). CPU kernels (no GPU
# quota; no "casmi" prefix, so gpu_slots.py does not count them).
GATE = {"dataset": "casmi-w1-glgate", "parts": ("np", "drug1", "drug2", "drug3"), "budget_s": 4.5 * 3600.0}
GATE_IN = ROOT / "data" / "processed" / "glft" / "gate_inputs"
GATE_OUT = ROOT / "data" / "processed" / "glft"
GATE_GROUPS = {"h": ("[M+H]+",), "nak": ("[M+Na]+", "[M+K]+")}


def _gate_slug(part: str) -> tuple[str, str]:
    return f"w1-glgate-cpu-{part}", f"W1 glgate cpu {part}"


def gate_inputs(npop: int = 15, nsim: int = 25, nnp: int = 10) -> dict:
    import math as _m
    import pandas as pd
    import negl_bank_inputs as nbi                  # W6's decoy helpers (read-only reuse)
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import mkey
    t0 = time.time()
    GATE_IN.mkdir(parents=True, exist_ok=True)
    fold = {}
    if nbi.FOLDS.is_file():
        S = pd.read_parquet(nbi.FOLDS, columns=["inchikey14", "fold_identity"])
        fold = dict(zip(S.inchikey14.astype(str).str[:14], S.fold_identity.astype(int)))
    np_df = pd.read_parquet(nbi.NPDB, columns=["ik14", "smiles", "formula"])
    fl = lambda x: [float(v) for v in x] if x is not None else []
    sx = lambda x: None if x is None or (isinstance(x, float) and _m.isnan(x)) else str(x)
    parts, rows, stats = {p: [] for p in GATE["parts"]}, [], {}
    for bank, d in nbi.BANKS.items():
        te = pd.read_parquet(d / "bank_test.parquet")
        tr = pd.read_parquet(d / "bank_truth.parquet").set_index("molecule_id")
        st = dict(molecules=0, items=0, cands=0, pairs=0)
        for i, (mid, g) in enumerate(te.groupby("molecule_id", sort=True)):
            gs = {}
            for name, ads in GATE_GROUPS.items():
                sp = [dict(mz=fl(r.ms2_mzs), it=fl(r.ms2_normalized_intensities), prec=float(r.precursor_mz),
                           adduct=str(r.adduct).strip(), mode="positive", instrument=sx(r.instrument_type),
                           ce_ev=fl(r.collision_energy_ev) if r.collision_energy_ev is not None else None,
                           ce_orig=sx(r.collision_energy_orig), ce_units=sx(r.collision_energy_orig_units))
                      for r in g.itertuples(index=False)
                      if str(r.ionization_mode).lower() == "positive" and str(r.adduct).strip() in ads]
                if sp:
                    gs[name] = sp
            if not gs:
                continue
            t = tr.loc[mid]
            truth, formula, mass = str(t.smiles), str(t.formula), float(t.mono_mass)
            cands, seen = [(truth, True, "truth")], {mkey(truth)}
            pc = nbi.same_formula_pubchem(formula, mass)
            pc = pc[pc.ik14 != str(t.ik14)]
            if len(pc):
                pc = pc.assign(sim=nbi._tanimoto(nbi._fp(truth), pc.smiles.tolist()))
                pick = pd.concat([pc.sort_values(["pop", "ik14"], ascending=[False, True]).head(npop).assign(src="pubchem_pop"),
                                  pc.sort_values(["sim", "ik14"], ascending=[False, True]).head(nsim).assign(src="pubchem_sim")])
                for s, src in zip(pick.smiles, pick.src):
                    k = mkey(s)
                    if k and k not in seen:
                        seen.add(k)
                        cands.append((s, False, src))
            if bank == "banknp" and nnp > 0:
                nd = nbi.same_formula_np(np_df, formula)
                nd = nd[nd.ik14 != str(t.ik14)]
                if len(nd):
                    nd = nd.assign(sim=nbi._tanimoto(nbi._fp(truth), nd.smiles.tolist())).sort_values(
                        ["sim", "ik14"], ascending=[False, True]).head(nnp)
                    for s in nd.smiles:
                        k = mkey(s)
                        if k and k not in seen:
                            seen.add(k)
                            cands.append((s, False, "np_sim"))
            part = "np" if bank == "banknp" else f"drug{i % 3 + 1}"
            for name, sp in gs.items():
                parts[part].append(dict(mid=f"{bank}:{mid}:{name}", spectra=sp, cands=[c[0] for c in cands]))
                st["items"] += 1
                st["pairs"] += len(sp) * len(cands)
            f = fold.get(str(t.ik14), -1)
            for s, is_t, src in cands:
                rows.append(dict(bank=bank, molecule_id=mid, smiles=s, is_truth=bool(is_t), source=src, mkey=mkey(s),
                                 fold=int(f), groups=";".join(sorted(gs))))
            st["molecules"] += 1
            st["cands"] += len(cands)
        stats[bank] = st
        kc.say(f"{bank} {st} {time.time() - t0:.0f} s")
    for p, its in parts.items():
        (GATE_IN / f"gate_items_{p}.json").write_text(json.dumps(its))
    pd.DataFrame(rows).to_parquet(GATE_IN / "gate_cands.parquet", index=False)
    man = dict(stats=stats, npop=npop, nsim=nsim, nnp=nnp, groups=GATE_GROUPS, method="W6 negl_bank_inputs decoys",
               parts={p: dict(items=len(v), pairs=sum(len(x["spectra"]) * len(x["cands"]) for x in v)) for p, v in parts.items()},
               sha256={p: hashlib.sha256((GATE_IN / f"gate_items_{p}.json").read_bytes()).hexdigest() for p in parts},
               seconds=round(time.time() - t0, 1))
    (GATE_IN / "gate_items_manifest.json").write_text(json.dumps(man, indent=1))
    kc.say(json.dumps(man))
    return man


GATE_CELL = r'''
# ===== ours (W1 GL-ALL gate check, scripts/make_glft.py): stock GLACIER vs GL-ALL on bank truth + same-formula decoys =====
# Items: private dataset casmi-w1-glgate (gate_items_<part>.json: positive spectra of one adduct group per item,
# candidates = truth + W6's same-formula decoys; the scorer never sees which row is the truth). Two passes on CPU:
# gl_stock = the stock runner and ckpt/glacier.pt on the spectra as given; gl_all = the GL-ALL arm (PosNeg checkpoint,
# staged runner, positive m/z - 0.000548 Da; the helper code below is the arm's own). Raw scores to JSON.
import hashlib, json, math, os, sys, time
from pathlib import Path
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
PART, BUDGET = '__PART__', __BUDGET__
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
items_p = first(INP.rglob(f'gate_items_{PART}.json'))
gl_pkg = first([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()]).parent
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()]).parent
for p in (str(gl_pkg), str(ice_pkg)):
    if p not in sys.path:
        sys.path.insert(0, p)
import gl_fuse
__GLALL_HELPERS__
__STAGE__
items = json.load(open(items_p))
print('[glgate] part', PART, 'items', len(items), 'cands', sum(len(i['cands']) for i in items), 'pkg', gl_pkg, flush=True)
stg = W / 'gl_stage'
xargs = list(stage(ice_pkg, stg, '/kaggle/input'))
assert _glall_setup(gl_pkg, W), _GLALL['status']
meta = {}
for name in ('gl_all', 'gl_stock'):
    t1 = time.time()
    if name == 'gl_all':
        pkg, its, extra = _GLALL['pkg'], _glall_passthrough(items), ['--ckpt', _GLALL['ckpt']]
    else:
        pkg, its, extra = str(gl_pkg), items, []
    out = gl_fuse.run_gl(pkg, its, workdir=str(W / name), device='cpu', budget_s=float(BUDGET), site=str(W / 'ice_site'),
                         wheels=str(stg / 'wheels'), extra_args=xargs + extra)
    json.dump(out, open(W / f'glgate_{PART}_{name}.json', 'w'))
    mp = W / name / 'gl_out.json.meta.json'
    meta[name] = {k: v for k, v in (json.load(open(mp)) if mp.is_file() else {}).items() if k not in ('log_tail', 'errors')}
    meta[name]['scored_items'] = sum(1 for v in out.values() if any(x is not None for x in v.values()))
    print(f'[glgate] {name}: {meta[name]["scored_items"]} of {len(items)} items scored in {time.time() - t1:.0f} s', flush=True)
meta.update(part=PART, items=len(items), glall=_GLALL.get('status'), seconds=round(time.time() - T0, 1))
json.dump(meta, open(W / f'glgate_{PART}_meta.json', 'w'), indent=1, default=str)
print('[glgate] done', json.dumps(meta, default=str), flush=True)
'''


def gate_build(part: str) -> dict:
    m = re.search(r"\ndef stage\(pkg_dir, staging, kaggle_input\):.*?\n    return \('--any-rdkit',\)\n", BANK_CELL, re.S)
    assert m, "stage() not found in BANK_CELL"
    text = (GATE_CELL.replace("__PART__", part).replace("__BUDGET__", repr(GATE["budget_s"]))
            .replace("__GLALL_HELPERS__", glall_helpers("pn").strip("\n")).replace("__STAGE__", m.group(0).strip("\n")))
    compile(text, "glgate", "exec")
    for bad in ("/home/", "/root/", chr(0x2014), "__PART__", "__STAGE__"):
        assert bad not in text, bad
    nb = {"cells": [_code(text, "w1-glgate")], "metadata": {"kernelspec": {"display_name": "Python 3",
                                                                             "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    slug, _ = _gate_slug(part)
    (OUT_DIR / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return nb


def gate_publish(message: str) -> int:
    import subprocess
    cmd = [sys.executable, str(ROOT / "scripts" / "kaggle_publish.py"), "--name", GATE["dataset"]]
    for p in GATE["parts"]:
        cmd += ["--src", str(GATE_IN / f"gate_items_{p}.json")]
    cmd += ["--src", str(GATE_IN / "gate_items_manifest.json"), "--message", message]
    return subprocess.run(cmd).returncode


def gate_push(parts: list[str]) -> None:
    _, meta = swap_notebook()
    for part in parts:
        slug, title = _gate_slug(part)
        nb = gate_build(part)
        body = {"slug": f"{OWNER}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
                "kernelType": "notebook", "isPrivate": True, "enableGpu": False, "enableTpu": False,
                "enableInternet": False, "datasetDataSources": [f"{OWNER}/{GATE['dataset']}", "ahmedberatozer/casmi26-glacier",
                                                                "ahmedberatozer/casmi26-iceberg", "metric/rdkit-2026-3-3-wheel"],
                "competitionDataSources": [], "kernelDataSources": [CKPTS["pn"]["kernel"]], "modelDataSources": [],
                "categoryIds": []}
        if meta.get("dockerImage"):
            body["dockerImage"] = meta["dockerImage"]
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidDatasetSources", "invalidKernelSources") if d.get(k)}
        if problems:
            kc.die(f"SaveKernel {slug}: {problems}")
        pm = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": slug})["metadata"]
        assert pm.get("isPrivate") is True and pm.get("enableInternet") is False and pm.get("enableGpu") is False, pm
        kc.say(f"pushed {slug} version {d.get('versionNumber')} (CPU, private)")
        with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"slug": slug, "version": d.get("versionNumber"), "cpu": True,
                                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def gate_report(tag: str = "v1") -> dict:
    """Rank of the truth among its candidates per bank subset, adduct group and scorer (W6's rule: rank = 1 + number
    of other keys scoring >= the truth; MRR counts ranks <= 25), plus the paired difference GL-ALL - stock."""
    import pandas as pd
    cands = pd.read_parquet(GATE_IN / "gate_cands.parquet")
    rows = []
    for part in GATE["parts"]:
        src = FETCH_DIR / f"{_gate_slug(part)[0]}_{tag}"
        for name in ("gl_all", "gl_stock"):
            f = src / f"glgate_{part}_{name}.json"
            if not f.is_file():
                kc.say(f"missing {f}")
                continue
            for key, d in json.loads(f.read_text()).items():
                bank, mid, grp = key.split(":")
                for smi, v in (d or {}).items():
                    if v is not None and float(v) == float(v):
                        rows.append((bank, mid, grp, smi, name, float(v)))
    sc = pd.DataFrame(rows, columns=["bank", "molecule_id", "group", "smiles", "scorer", "score"])
    df = cands.merge(sc, on=["bank", "molecule_id", "smiles"], how="inner")
    df.to_parquet(GATE_OUT / "glgate_scores.parquet", index=False)
    for (bank, grp, scorer), g in df.groupby(["bank", "group", "scorer"]):    # W5 --ext format (molecule_id, mkey, score)
        for tagx, sub in (("", g), ("_honest", g[g.fold == 0] if bank == "banknp" else None)):
            if sub is None or sub.empty:
                continue
            (sub.groupby(["molecule_id", "mkey"], as_index=False).score.max()
             .to_parquet(GATE_OUT / f"glgate_{bank}_{grp}_{scorer}{tagx}.parquet", index=False))
    per = []
    for (bank, mid, grp, scorer), g in df.groupby(["bank", "molecule_id", "group", "scorer"]):
        t = g[g.is_truth]
        if t.empty:
            continue
        ts = t.score.max()
        others = g[~g.is_truth].groupby("mkey").score.max()
        r = 1 + int((others >= ts).sum())
        n = len(others) + 1
        per.append(dict(bank=bank, molecule_id=mid, group=grp, scorer=scorer, rank=r, n=n, fold=int(t.fold.iloc[0]),
                        rr=(1.0 / r if r <= 25 else 0.0), top1=int(r == 1),
                        rand=sum(1.0 / i for i in range(1, min(n, 25) + 1)) / n))
    P = pd.DataFrame(per)
    P.to_parquet(GATE_OUT / "glgate_ranks.parquet", index=False)
    subsets = {"drug (all honest)": (P.bank == "bank"), "NP fold 0 (honest)": (P.bank == "banknp") & (P.fold == 0),
               "NP all": (P.bank == "banknp")}
    rep = {"tag": tag, "rows": len(df), "table": []}
    for sname, m in subsets.items():
        for grp in ("h", "nak"):
            sub = P[m & (P.group == grp)]
            if sub.empty:
                continue
            piv = sub.pivot_table(index="molecule_id", columns="scorer", values="rr")
            both = piv.dropna()
            line = dict(subset=sname, group={"h": "[M+H]+", "nak": "Na / K"}[grp])
            for scorer in ("gl_stock", "gl_all"):
                s = sub[(sub.scorer == scorer) & sub.molecule_id.isin(both.index)]
                line[scorer] = dict(n=len(s), mrr=round(s.rr.mean(), 4), top1=round(s.top1.mean(), 4))
            line["rand_mrr"] = round(sub[sub.molecule_id.isin(both.index)].drop_duplicates("molecule_id").rand.mean(), 4)
            if len(both):
                dlt = both["gl_all"] - both["gl_stock"]
                line["paired"] = dict(n=len(both), d_mrr=round(dlt.mean(), 4),
                                      se=round(float(dlt.std(ddof=1) / max(1, len(both)) ** 0.5) if len(both) > 1 else 0.0, 4),
                                      better=int((dlt > 1e-12).sum()), worse=int((dlt < -1e-12).sum()))
            rep["table"].append(line)
    negp = GATE_OUT.parent / "negl" / "bank_gl_posneg_report.json"
    if negp.is_file():
        w6 = json.loads(negp.read_text())
        rep["w6_negative"] = {k: w6.get(k) for k in ("glacier_posneg_fold0/bank/honest", "glacier_posneg_fold0/banknp/honest",
                                                      "glacier_posneg_fold0/banknp/all")}
    (GATE_OUT / "glgate_report.json").write_text(json.dumps(rep, indent=1, default=str))
    for line in rep["table"]:
        kc.say(json.dumps(line))
    return rep


# --- GLACIER-ft gate (coordinator 12-07 18:00): timsTOF fine-tunes vs stock on the gate's honest [M+H]+ sets -------
# Each fold-k file is honest on NP identity fold k (its trainer's val_fold) and on the drug bank (out of train.parquet).
GATE_FT = {"budget_s": 4.5 * 3600.0, "drug_parts": ("drug1",),
           "arms": {"ft0": {"tag": "gl_ft0", "fold": 0}, "ft": {"tag": "gl_ft", "fold": 1}}}

GATE_FT_CELL = r'''
# ===== ours (W1 GLACIER-ft gate, scripts/make_glft.py): timsTOF fine-tune vs stock GLACIER, truth + same-formula decoys =====
# Items: private dataset casmi-w1-glgate (the GL-ALL gate's items), [M+H]+ items only: the NP bank items of this
# checkpoint's held-out identity fold and the drug bank items (out of train.parquet), so every scored item is honest.
# Engine: the stock runner on the spectra as given plus --ckpt <fine-tuned file> (stock scores come from the GL-ALL gate).
import hashlib, json, sys, time
from pathlib import Path
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
TAG, CKF, CKSHA, BUDGET = '__TAG__', '__CKF__', '__CKSHA__', __BUDGET__
SEL = __SEL__
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
gl_pkg = first([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()]).parent
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()]).parent
for p in (str(gl_pkg), str(ice_pkg)):
    if p not in sys.path:
        sys.path.insert(0, p)
import gl_fuse
__STAGE__
ck = first(INP.rglob(CKF))
assert hashlib.sha256(open(ck, 'rb').read()).hexdigest() == CKSHA, ck
stg = W / 'gl_stage'
xargs = list(stage(ice_pkg, stg, '/kaggle/input'))
meta = {'tag': TAG, 'ckpt': str(ck), 'sha256': CKSHA}
for part, mids in SEL.items():
    keep = None if mids is None else set(mids)
    items = [i for i in json.load(open(first(INP.rglob(f'gate_items_{part}.json'))))
             if i['mid'].endswith(':h') and (keep is None or i['mid'] in keep)]
    t1 = time.time()
    out = gl_fuse.run_gl(str(gl_pkg), items, workdir=str(W / f'{TAG}_{part}'), device='cpu', budget_s=float(BUDGET),
                         site=str(W / 'ice_site'), wheels=str(stg / 'wheels'), extra_args=xargs + ['--ckpt', str(ck)])
    json.dump(out, open(W / f'glgateft_{part}_{TAG}.json', 'w'))
    mp = W / f'{TAG}_{part}' / 'gl_out.json.meta.json'
    m = {k: v for k, v in (json.load(open(mp)) if mp.is_file() else {}).items() if k not in ('log_tail', 'errors')}
    m.update(items=len(items), scored_items=sum(1 for v in out.values() if any(x is not None for x in v.values())),
             seconds=round(time.time() - t1, 1))
    meta[part] = m
    print(f'[glgateft] {TAG} {part}: {m["scored_items"]} of {len(items)} items scored in {m["seconds"]:.0f} s', flush=True)
    assert m['scored_items'] > 0, part
meta['seconds'] = round(time.time() - T0, 1)
json.dump(meta, open(W / f'glgateft_{TAG}_meta.json', 'w'), indent=1, default=str)
print('[glgateft] done', json.dumps(meta, default=str), flush=True)
'''


def _gate_ft_slug(arm: str) -> tuple[str, str]:
    return f"w1-glgate-{arm}-cpu", f"W1 glgate {arm} cpu"


def gate_ft_build(arm: str) -> dict:
    import pandas as pd
    spec, ck = GATE_FT["arms"][arm], CKPTS[arm]
    c = pd.read_parquet(GATE_IN / "gate_cands.parquet", columns=["bank", "molecule_id", "is_truth", "fold"])
    np_mids = sorted(f"banknp:{m}:h" for m in c[c.is_truth & (c.bank == "banknp") & (c.fold == spec["fold"])].molecule_id.unique())
    sel = {"np": np_mids}
    sel.update({p: None for p in GATE_FT["drug_parts"]})
    m = re.search(r"\ndef stage\(pkg_dir, staging, kaggle_input\):.*?\n    return \('--any-rdkit',\)\n", BANK_CELL, re.S)
    assert m, "stage() not found in BANK_CELL"
    text = (GATE_FT_CELL.replace("__TAG__", spec["tag"]).replace("__CKF__", ck["file"]).replace("__CKSHA__", ck["sha256"])
            .replace("__BUDGET__", repr(GATE_FT["budget_s"])).replace("__SEL__", repr(sel))
            .replace("__STAGE__", m.group(0).strip("\n")))
    compile(text, "glgateft", "exec")
    for bad in ("/home/", "/root/", chr(0x2014), "__TAG__", "__STAGE__", "__SEL__"):
        assert bad not in text, bad
    nb = {"cells": [_code(text, "w1-glgateft")], "metadata": {"kernelspec": {"display_name": "Python 3",
                                                                               "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    slug, _ = _gate_ft_slug(arm)
    (OUT_DIR / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {slug}.ipynb: {spec['tag']} ({ck['file']}), NP fold {spec['fold']} items {len(np_mids)}, "
           f"drug parts {GATE_FT['drug_parts']}")
    return nb


def gate_ft_push(arms: list[str]) -> None:
    """CPU kernels (no GPU quota, no lease), private, no internet."""
    _, meta = swap_notebook()
    for arm in arms:
        slug, title = _gate_ft_slug(arm)
        save(slug, title, gate_ft_build(arm), meta, [CKPTS[arm]["kernel"]],
             [f"{OWNER}/{GATE['dataset']}", "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
              "metric/rdkit-2026-3-3-wheel"], gpu=False)


def gate_ft_report(tag: str = "v1") -> dict:
    """Paired test per honest subset: fine-tuned file vs stock GLACIER (stock scores from the GL-ALL gate), W6's rank
    rule. Writes glgateft_report.json and glgateft_ranks.parquet, plus W5 files glgate_<bank>_h_<gl_ft0|gl_ft>_honest."""
    import pandas as pd
    cands = pd.read_parquet(GATE_IN / "gate_cands.parquet")
    rows = []

    def load(f: Path, scorer: str) -> None:
        if not f.is_file():
            kc.say(f"missing {f}")
            return
        for key, d in json.loads(f.read_text()).items():
            bank, mid, grp = key.split(":")
            if grp != "h":
                continue
            for smi, v in (d or {}).items():
                if v is not None and float(v) == float(v):
                    rows.append((bank, mid, grp, smi, scorer, float(v)))

    for part in GATE["parts"]:
        load(FETCH_DIR / f"{_gate_slug(part)[0]}_v1" / f"glgate_{part}_gl_stock.json", "gl_stock")
    for arm, spec in GATE_FT["arms"].items():
        src = FETCH_DIR / f"{_gate_ft_slug(arm)[0]}_{tag}"
        for part in ("np",) + tuple(GATE_FT["drug_parts"]):
            load(src / f"glgateft_{part}_{spec['tag']}.json", spec["tag"])
    sc = pd.DataFrame(rows, columns=["bank", "molecule_id", "group", "smiles", "scorer", "score"])
    df = cands.merge(sc, on=["bank", "molecule_id", "smiles"], how="inner")
    per = []
    for (bank, mid, scorer), g in df.groupby(["bank", "molecule_id", "scorer"]):
        t = g[g.is_truth]
        if t.empty:
            continue
        others = g[~g.is_truth].groupby("mkey").score.max()
        r = 1 + int((others >= t.score.max()).sum())
        per.append(dict(bank=bank, molecule_id=mid, scorer=scorer, rank=r, n=len(others) + 1, fold=int(t.fold.iloc[0]),
                        rr=(1.0 / r if r <= 25 else 0.0), top1=int(r == 1)))
    P = pd.DataFrame(per)
    P.to_parquet(GATE_OUT / "glgateft_ranks.parquet", index=False)
    rep = {"tag": tag, "table": []}
    for arm, spec in GATE_FT["arms"].items():
        ft = spec["tag"]
        ft_rows = df[df.scorer == ft]
        for bank, fold in (("banknp", spec["fold"]), ("bank", -1)):
            sub = P[(P.bank == bank) & (P.fold == fold) & P.scorer.isin(["gl_stock", ft])]
            piv = sub.pivot_table(index="molecule_id", columns="scorer", values="rr").dropna()
            t1 = sub.pivot_table(index="molecule_id", columns="scorer", values="top1").loc[piv.index] if len(piv) else None
            if piv.empty or ft not in piv:
                continue
            dlt = piv[ft] - piv["gl_stock"]
            line = dict(checkpoint=f"{CKPTS[arm]['file']} ({ft})",
                        subset=("NP identity fold %d (honest)" % fold) if bank == "banknp" else "drug bank " + "+".join(GATE_FT["drug_parts"]) + " (honest, out of train)",
                        group="[M+H]+", n=len(piv),
                        gl_stock=dict(mrr=round(piv["gl_stock"].mean(), 4), top1=round(t1["gl_stock"].mean(), 4)),
                        ft=dict(mrr=round(piv[ft].mean(), 4), top1=round(t1[ft].mean(), 4)),
                        paired=dict(d_mrr=round(dlt.mean(), 4), se=round(float(dlt.std(ddof=1) / len(dlt) ** 0.5), 4) if len(dlt) > 1 else 0.0,
                                    d_top1=round(float((t1[ft] - t1["gl_stock"]).mean()), 4),
                                    better=int((dlt > 1e-12).sum()), worse=int((dlt < -1e-12).sum())))
            rep["table"].append(line)
            w5 = ft_rows[(ft_rows.bank == bank) & (ft_rows.fold == fold) & ft_rows.mkey.notna()]
            (w5.groupby(["molecule_id", "mkey"], as_index=False).score.max()
             .to_parquet(GATE_OUT / f"glgate_{bank}_h_{ft}_honest.parquet", index=False))
    (GATE_OUT / "glgateft_report.json").write_text(json.dumps(rep, indent=1, default=str))
    for line in rep["table"]:
        kc.say(json.dumps(line))
    return rep


# --- main -------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "wait", "fetch", "check",
                                   "bank-notebook", "bank-push", "bank-wait", "bank-fetch", "bank-scores",
                                   "gate-inputs", "gate-publish", "gate-notebook", "gate-push", "gate-wait", "gate-report",
                                   "bank-cpu-notebook", "bank-cpu-push", "bank-cpu-wait",
                                   "banknp-cpu-notebook", "banknp-cpu-push", "banknp-cpu-wait", "banknp-scores",
                                   "gate-ft-notebook", "gate-ft-push", "gate-ft-wait", "gate-ft-report"))
    p.add_argument("--ft-arms", default="ft0,ft")
    p.add_argument("--bank-parts", default="0,1,2", help="bank-cpu-push: which CPU parts to push")
    p.add_argument("--lists", type=Path, default=BANKNP["lists"],
                   help="banknp-*: the bank-np run's bank_lists_final.csv (its sha256 is pinned in the cell)")
    p.add_argument("--parts", default=",".join(GATE["parts"]))
    p.add_argument("--message", default="W1 GL-ALL gate items")
    p.add_argument("--wait-slot", action="store_true", help="poll gpu_slots (every 180 s) until a slot is free")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--tag", default="v1")
    p.add_argument("--arm", default="glft", choices=tuple(ARMS))
    p.add_argument("--ref", default=None, help="reference output dir for the diff (default: own fetch of the swap arm)")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    parts = [x for x in a.parts.split(",") if x]
    if a.cmd == "gate-inputs":
        gate_inputs()
        return 0
    if a.cmd == "gate-publish":
        return gate_publish(a.message)
    if a.cmd == "gate-notebook":
        for part in parts:
            gate_build(part)
        return 0
    if a.cmd == "gate-push":
        gate_push(parts)
        return 0
    if a.cmd == "gate-wait":
        bad = 0
        for part in parts:
            slug = _gate_slug(part)[0]
            st = wait_out(slug, re.compile(r"^glgate_[a-z0-9]+_meta\.json$"))
            if st == "COMPLETE":
                fetch(slug, FETCH_DIR / f"{slug}_{a.tag}", re.compile(r"^glgate_[a-z0-9_]+\.json$"))
            bad += st != "COMPLETE"
        if not bad:
            gate_report(a.tag)
        return 1 if bad else 0
    if a.cmd == "gate-report":
        gate_report(a.tag)
        return 0
    ft_arms = [x for x in a.ft_arms.split(",") if x]
    if a.cmd == "gate-ft-notebook":
        for arm in ft_arms:
            gate_ft_build(arm)
        return 0
    if a.cmd == "gate-ft-push":
        gate_ft_push(ft_arms)
        return 0
    if a.cmd == "gate-ft-wait":
        bad = 0
        for arm in ft_arms:
            slug = _gate_ft_slug(arm)[0]
            st = wait_out(slug, re.compile(r"^glgateft_[a-z0-9_]+_meta\.json$"))
            if st == "COMPLETE":
                fetch(slug, FETCH_DIR / f"{slug}_{a.tag}", re.compile(r"^glgateft_[a-z0-9_]+\.json$"))
            bad += st != "COMPLETE"
        if not bad:
            gate_ft_report(a.tag)
        return 1 if bad else 0
    if a.cmd == "gate-ft-report":
        gate_ft_report(a.tag)
        return 0
    if a.cmd == "bank-cpu-notebook":
        for i in range(BANK_CPU["nparts"]):
            bank_build(i)
        return 0
    if a.cmd == "bank-cpu-push":                                    # CPU parts: no GPU quota, no lease
        _, meta = swap_notebook()
        kernels = [BANK["bank_kernel"]] + [v["kernel"] for k, v in CKPTS.items()
                                           if "gl_" + k in BANK["passes"] or (k == "pn" and "gl_all" in BANK["passes"])]
        datasets = [BANK["bank_dataset"], "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
                    "metric/rdkit-2026-3-3-wheel"]
        for i in [int(x) for x in a.bank_parts.split(",") if x]:
            assert 0 <= i < BANK_CPU["nparts"], i
            slug, title = BANK_CPU["slug"].format(part=i), BANK_CPU["title"].format(part=i)
            save(slug, title, bank_build(i), meta, kernels, datasets, gpu=False)
        return 0
    if a.cmd == "bank-cpu-wait":
        bad = 0
        for i in range(BANK_CPU["nparts"]):
            slug = BANK_CPU["slug"].format(part=i)
            st = wait_out(slug, re.compile(r"^glft_bank_raw\.parquet$"))
            if st == "COMPLETE":
                fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
            bad += st != "COMPLETE"
        if not bad:
            bank_scores(a.tag)
        return 1 if bad else 0
    if a.cmd == "banknp-cpu-notebook":
        for i in range(BANKNP["nparts"]):
            bank_build(i, np_lists=a.lists)
        return 0
    if a.cmd == "banknp-cpu-push":                                  # W15: CPU parts on the bank-np lists, no lease
        _, meta = swap_notebook()
        kernels = [BANKNP["bank_kernel"]] + [v["kernel"] for k, v in CKPTS.items() if "gl_" + k in BANKNP["passes"]]
        datasets = [BANKNP["bank_dataset"], "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
                    "metric/rdkit-2026-3-3-wheel"]
        for i in [int(x) for x in a.bank_parts.split(",") if x]:
            assert 0 <= i < BANKNP["nparts"], i
            slug, title = BANKNP["slug"].format(part=i), BANKNP["title"].format(part=i)
            save(slug, title, bank_build(i, np_lists=a.lists), meta, kernels, datasets, gpu=False)
        return 0
    if a.cmd == "banknp-cpu-wait":
        bad = 0
        for i in range(BANKNP["nparts"]):
            slug = BANKNP["slug"].format(part=i)
            st = wait_out(slug, re.compile(r"^glft_bank_raw\.parquet$"))
            if st == "COMPLETE":
                fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
            bad += st != "COMPLETE"
        if not bad:
            bank_scores(a.tag, np_bank=True)
        return 1 if bad else 0
    if a.cmd == "banknp-scores":
        bank_scores(a.tag, np_bank=True)
        return 0
    if a.cmd == "bank-notebook":
        bank_build()
        return 0
    if a.cmd == "bank-scores":
        bank_scores(a.tag)
        return 0
    arm = ARMS[a.arm]
    slug = BANK["slug"] if a.cmd.startswith("bank-") else arm["slug"]
    if a.cmd in ("push", "bank-push"):
        if a.cmd == "push":
            nb = json.loads(write(a.arm).read_text(encoding="utf-8"))
            _, meta = swap_notebook()
            kernels = list(meta.get("kernelDataSources") or []) + [CKPTS[arm["ckpt"]]["kernel"]]
            datasets = None
        else:
            nb = bank_build()
            _, meta = swap_notebook()
            kernels = [BANK["bank_kernel"]] + [v["kernel"] for k, v in CKPTS.items()
                                               if "gl_" + k in BANK["passes"] or (k == "pn" and "gl_all" in BANK["passes"])]
            datasets = [BANK["bank_dataset"], "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
                        "metric/rdkit-2026-3-3-wheel"]
        if a.wait_slot:
            wait_slot()
        elif len(_busy()) >= 2:
            kc.die("both GPU slots are busy (use --wait-slot)")
        lease = _lease(slug, BANK["minutes"] if a.cmd == "bank-push" else arm["minutes"])
        kc.say(f"lease {lease.relative_to(ROOT)}: {lease.read_text().strip()}")
        try:
            title = BANK["title"] if a.cmd == "bank-push" else arm["title"]
            save(slug, title, nb, meta, kernels, datasets)
        except BaseException:
            lease.unlink(missing_ok=True)
            raise
        if not a.wait:
            return 0
        a.cmd = "bank-wait" if a.cmd == "bank-push" else "wait"
    if a.cmd == "bank-wait":                                         # no status polling (429 storm): output listing
        st = wait_out(slug, re.compile(r"^glft_bank_raw\.parquet$"), timeout_s=2 * 3600.0)
        lease = LEASE_DIR / slug
        if st != "TIMEOUT" and lease.is_file() and lease.read_text().startswith(AGENT):
            lease.unlink()
            kc.say(f"  lease {lease.name} removed")
        if st != "COMPLETE" or not a.fetch:
            return 0 if st == "COMPLETE" else 1
        a.cmd = "bank-fetch"
    if a.cmd in ("wait", "bank-wait"):
        st = wait(slug)
        if st != "COMPLETE" or not a.fetch:
            return 0 if st == "COMPLETE" else 1
        a.cmd = "bank-fetch" if a.cmd == "bank-wait" else "fetch"
    if a.cmd == "status":
        kc.say(str(kc.kernel_status(OWNER, slug)))
        return 0
    if a.cmd == "bank-fetch":
        fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        bank_scores(a.tag)
        return 0
    if a.cmd == "fetch":
        dest = fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        ref = Path(a.ref) if a.ref else OUT_DIR / "ref" / f"{SWAP_SLUG}_{a.tag}"
        if not a.ref and not (ref / "submission.csv").is_file():
            st, _ = kc.kernel_status(OWNER, SWAP_SLUG)
            if st == "COMPLETE":
                fetch(SWAP_SLUG, ref)
        return check(dest, ref)
    if a.cmd == "check":
        ref = Path(a.ref) if a.ref else OUT_DIR / "ref" / f"{SWAP_SLUG}_{a.tag}"
        return check(FETCH_DIR / f"{slug}_{a.tag}", ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
