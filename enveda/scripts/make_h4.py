"""H4 variants: STACK-REF and STACK-F2-PB as src0 W19 fast commits (docs/H4_VARIANTS.md).

Arms (private, GPU T4, internet off; the fork's Docker image, its 23 datasets + np4ens, the fork's kernel source + the
GL-ft checkpoint's public training kernel, exactly H3's STACK sources)::

    stack-ref   casmi26-h4-stack-ref-src0   REF (casmi26-0527-swap-fix-src0-fast v1 = swap + bug-fix bundle, no NLC)
                                            + the same 6 inserted cells as H3's STACK-F2: GL-ft setup / audit /
                                            preflight, H1's KEEP1 cell + preflight, H3's MASS-TOP8 cell
    stack-f2pb  casmi26-h4-stack-f2pb-src0  H3's STACK-F2 with H1's KEEP1 cell and its preflight replaced by KEEP1-PB:
                                            the same Iter17 rule with TWO new scorers in the 55% half, np4ens and
                                            zjzdgrzh/casmi26-physbreak-isomer-v1 (each in its own child process)

Inputs are pinned by code sha256: REF as pushed (dist/kaggle/fast, ``1eb1deff``), H3's STACK-F2 as pushed
(dist/kaggle/stack, ``e90c699c``), snapshotted once into dist/kaggle/h4/parents/. The inserted cells are copied from
STACK-F2 as whole cell dicts and checked against their builders (make_fast.glft_cells, make_h1_keep1.keep1_text /
check_text, make_mt8.cell_source); H1's and H3's scripts are imported read-only, never edited.

STACK-REF order: ... GL-ft setup -> e160 -> GL-ft audit -> ... STRAT -> swap -> KEEP1 -> W10 dedup -> MT8 -> proof
(STACK-F2's order without the NLC cell). ``diff_report`` proves: every REF cell byte-identical (as a dict) and in
order; the inserted cells are STACK-F2's; STACK-REF = STACK-F2 minus the NLC cell, cell for cell; the metadata only
adds ``h4``; COMMIT_MODE reads as REF's; size under Kaggle's source limit.

Commands::

    python3 scripts/make_h4.py notebook|smoke --arm ARM|all
    python3 scripts/make_h4.py cpu-push --arm ARM ; python3 scripts/make_h4.py cpu-fetch --arm ARM --version-tag vN
    python3 scripts/make_h4.py push --arm ARM [--wait --fetch] [--requeue-s 480]
    python3 scripts/make_h4.py status|wait|fetch --arm ARM [--version-tag vN]

No pc_src_mask / src_mask, no NIST data, nothing third-party executed or imported locally.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import shutil
import sys
import tempfile
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mf  # noqa: E402
import make_h1_keep1 as h1  # noqa: E402  (read-only: its KEEP1 text is checked against the pinned STACK-F2 cells)
import make_mt8 as mm  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "h4"
PARENT_DIR = OUT_DIR / "parents"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "h4"
SOURCE_LIMIT = 1 << 20
MARGIN = 8192
NP4ENS_DS = "c0nn1e/casmi26-spectrum-scorer-np4ens"
PB_DS = "zjzdgrzh/casmi26-physbreak-isomer-v1"
GLFT = "ft0"

REF = {"slug": "casmi26-0527-swap-fix-src0-fast", "src": mf.OUT_DIR / "casmi26-0527-swap-fix-src0-fast.ipynb",
       "sha": "1eb1deff3445bd127974fcfc261c78ad63c21bb51cb48f8f5b9814a361d4bef0"}
STACK_F2 = {"slug": "casmi26-h3-stack-f2-src0", "src": ROOT / "dist" / "kaggle" / "stack" / "casmi26-h3-stack-f2-src0.ipynb",
            "sha": "e90c699ccfc133c1e484ca44200bb59d97b2409e362dc3ce8e689b1f82908313"}

KEEP1_ID, H1CHECK_ID = h1.KEEP1_ID, h1.CHECK_ID
GLFT_ID, GLFT_AUDIT_ID, GLFT_CHECK_ID = mf.GLFT_ID, mf.GLFT_AUDIT_ID, mf.GLFT_CHECK_ID
MT8_ID, PROOF_ID, DEDUP_ID, SWAP_ID, NLC_ID, E160_ID, GATE_ID = (mm.MT8_ID, mm.PROOF_ID, mf.DEDUP_ID, mf.SWAP_ID,
                                                                 mf.NLC_ID, mf.E160_ID, mf.GATE_ID)
STACK_IDS = (GLFT_ID, GLFT_AUDIT_ID, GLFT_CHECK_ID, H1CHECK_ID, KEEP1_ID, MT8_ID)

ARMS = {
    "stack-ref": {
        "slug": "casmi26-h4-stack-ref-src0", "title": "CASMI26 h4 stack ref src0",
        "cpu_slug": "h4-cpu-stack-ref", "cpu_title": "H4 cpu stack ref", "pb": False,
        "config": "swap_fix_1234_glft0_keep1np4_mt8_src0",
        "message": "REF + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 "
                   "locked in both late cells: 0527 swap + bug-fix bundle (no NLC), src0; fast commit (H4 stack-ref)"},
    "stack-f2pb": {
        "slug": "casmi26-h4-stack-f2pb-src0", "title": "CASMI26 h4 stack f2pb src0",
        "cpu_slug": "h4-cpu-stack-f2pb", "cpu_title": "H4 cpu stack f2pb", "pb": True,
        "config": "swap_fix_1234_nlc_glft0_keep1np4pb_mt8_src0",
        "message": "final 2 + GL-ft drop-in + KEEP1-PB ranks 2-25 fusion (np4ens + PhysBreak 0.5/0.5 + jnliang e160 4P) "
                   "+ MASS-TOP8, rank 1 locked: 0527 swap + bug-fix bundle + NLC, src0; fast commit (H4 stack-f2pb)"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}

# --- Task B: KEEP1-PB ------------------------------------------------------------------------------------------------
# zjzdgrzh/casmi26-physbreak-isomer-v1 v2 (CC0), reviewed statically (docs/H4_VARIANTS.md 3); sha256 = the dataset's
# own sha256.json = our download. Only the three files the scorer loads are pinned and checked on Kaggle.
PB_SHA = {"physbreak_v1_bundle.pt": "1a591163657077e4f012d4e44a786f0f240956410505ea15ef644fd10568f022",
          "physbreak_features.py": "78b62fb6372e888dd1950f657ab8e035c1f217878d9e2c08f4802c6c031f3777",
          "physbreak_model.py": "7184f0efe18c30c8db050657170490f15c617518194fc2e6190d48202d34d55b"}
PBK_ID, PBCHECK_ID = "h4-keep1pb", "h4-keep1pb-check"

PB_SCORER = r'''
# ours (H4 KEEP1-PB): PhysBreak scoring in its own process. argv: pb_dir jobs.json test.parquet out.json
# The set-transformer half of the bundle's published inference (train_physbreak.predict_physbreak_bundle): the mean
# logit of the 5 refit folds (st_folds_refit, trained by train_physbreak.py stage 2 on train.parquet) over the
# candidates PhysBreak can featurise. The bundle's other keys are not used: its lgb_folds_refit trees (436-450 per fold)
# come from no published training run (docs/H4_VARIANTS.md 3). Features: physbreak_features (timsTOF -1.5 ppm).
import _codecs, json, sys, time
import numpy as np
import pandas as pd
pb_dir, jobs_p, test_p, out_p = sys.argv[1:5]
sys.path.insert(0, pb_dir)
from pathlib import Path
import physbreak_features as pf
import physbreak_model as pm
assert all(Path(m.__file__).resolve().parent == Path(pb_dir).resolve() for m in (pf, pm)), 'PhysBreak modules shadowed'
import torch
try:
    from numpy._core import multiarray as _ma
except ImportError:   # numpy 1.x; the bundle was pickled under numpy 2
    from numpy.core import multiarray as _ma
    sys.modules.setdefault('numpy._core', np.core)
    sys.modules.setdefault('numpy._core.multiarray', _ma)
torch.serialization.add_safe_globals([_ma._reconstruct, np.ndarray, np.dtype, _codecs.encode]
                                     + [type(np.dtype(c)) for c in ('b1', 'i1', 'i2', 'i4', 'i8', 'u1', 'u2', 'u4',
                                                                    'u8', 'f2', 'f4', 'f8')])
ck = torch.load(str(Path(pb_dir) / 'physbreak_v1_bundle.pt'), map_location='cpu', weights_only=True)
assert ck['arch'] == 'PhysBreakIsomerNetV1' and int(ck['in_dim']) == pf.N_PHYS_FEATS == 64
dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
nets = []
for sd in ck['st_folds_refit']:
    net = pm.PhysBreakSetTransformer(in_dim=64, d_model=int(ck['d_model']), n_layers=int(ck['n_layers']),
                                     n_heads=int(ck['n_heads']), dropout=0.0)
    net.load_state_dict(sd, strict=True)
    nets.append(net.to(dev).eval())
assert len(nets) == 5, len(nets)
del ck
jobs = json.load(open(jobs_p))
cols = ['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode',
        'collision_energy_ev']
test = pd.read_parquet(test_p, columns=cols)
test['molecule_id'] = test['molecule_id'].astype(str)
test = test[test.molecule_id.isin(set(jobs))]
out, fail, cache, nspec, t0 = {}, {}, {}, 0, time.time()
for mid, g in sorted(test.groupby('molecule_id', sort=True), key=lambda t: t[0]):
    try:
        sp = []
        for r in g.itertuples(index=False):
            if r.ms2_mzs is None or len(r.ms2_mzs) == 0:
                continue
            ce = r.collision_energy_ev
            sp.append(dict(mzs=np.asarray(r.ms2_mzs, dtype=np.float64),
                           intensities=np.asarray(r.ms2_normalized_intensities, dtype=np.float64),
                           precursor_mz=float(r.precursor_mz), adduct=str(r.adduct), ionization_mode=str(r.ionization_mode),
                           collision_energy_ev=None if ce is None else [float(x) for x in np.atleast_1d(ce)]))
        f, v = pf.extract_slate_phys_features(sp, list(jobs[mid]), cand_cache=cache, tims_ppm_offset=-1.5)
        v = np.asarray(v, dtype=bool)
        if int(v.sum()) < 2:
            fail[mid] = 'fewer than 2 candidates featurised'
            continue
        nspec += len(sp)
        xt = torch.from_numpy(np.asarray(f, dtype=np.float32)[None]).to(dev)
        vt = torch.from_numpy(v[None]).to(dev)
        with torch.inference_mode():
            st = np.mean([n(xt, vt)[0].float().cpu().numpy().astype(np.float64) for n in nets], axis=0)
        out[mid] = [float(e) if (ok and np.isfinite(e)) else None for e, ok in zip(st, v)]
    except Exception as ex:   # one list's failure leaves that list without a PhysBreak column
        fail[mid] = f'{type(ex).__name__}: {str(ex)[:160]}'
json.dump({'scores': out, 'failed': len(fail), 'fail_sample': dict(sorted(fail.items())[:3]), 'spectra': nspec,
           'structures': len(cache), 'device': str(dev), 'seconds': round(time.time() - t0, 1)}, open(out_p, 'w'))
'''

KEEP1PB_CELL = r'''
# ===== ours (H4 KEEP1-PB, scripts/make_h4.py): compliant ranks 2-25 fusion, two new scorers, rank 1 locked =====
# H1's KEEP1 cell (the Iter17 rule: hybrid Z-RRF 0.75 z + 0.25 RRF_k4, w_log 0.31, library shield 0.80, KEEP1, jnliang
# e160 4P at alpha 0.45) with a second scorer next to np4ens in the 55% neural half: zjzdgrzh/casmi26-physbreak-isomer-v1
# (CC0; its 5 refit set-transformer folds, trained by its train_physbreak.py on train.parquet). As in Iter17, the neural
# half is the weighted mean of the scorers'
# z columns with the weights renormalised over the scorers that produced a column: np4ens 0.5, PhysBreak 0.5 (Iter17's
# tuned weights belong to its own 8 scorers; ours are untuned, so equal). The RRF runs over every column. Each scorer
# runs in its own child process. PhysBreak is fail-closed: an error, a timeout or a late start gives no PhysBreak
# column, and then every list equals H1's KEEP1 exactly. The whole cell is fail-closed in the scoring rerun.
import json as _h4k_json, math as _h4k_math, os as _h4k_os, shutil as _h4k_sh, subprocess as _h4k_sp
import sys as _h4k_sys, tempfile as _h4k_tf, time as _h4k_t, hashlib as _h4k_hl
from pathlib import Path as _h4k_P
import numpy as _h4k_np
import pandas as _h4k_pd

H4K_ON = True
H4K_ALPHA_JN, H4K_W_LOG, H4K_RRF_ALPHA, H4K_RRF_K, H4K_LIB_TAU, H4K_TOP = 0.45, 0.31, 0.25, 4.0, 0.80, 25
H4K_JN4 = (('v10', 0.48), ('v9', 0.22), ('cp', 0.16), ('v11', 0.14))
H4K_NEURAL_W = (('np4ens', 0.5), ('physbreak', 0.5))
H4K_START_MAX_H, H4K_END_H, H4K_TIMEOUT_S = 8.0, 8.6, 1500.0
H4K_PB_START_MAX_H, H4K_PB_TIMEOUT_S = 7.9, 1200.0
H4K_SHA = __SHA__
H4K_PB_SHA = __PBSHA__
H4K_SCORER = __SCORER__
H4K_PB_SCORER = __PBSCORER__

# bridge, as in the public cell: e160's exported member scores -> _E160_JN4_CACHE
if globals().get('_E160_JN4_CACHE') is None and isinstance(globals().get('_C2_E160_STATE'), dict):
    _h4k_s = globals()['_C2_E160_STATE']
    globals()['_E160_JN4_CACHE'] = {'v10': _h4k_s.get('_v10_out') or {}, 'v9': _h4k_s.get('_v9_out') or {},
                                    'cp': _h4k_s.get('_cp_out') or {}, 'v11': _h4k_s.get('_v11_out') or {}}


def _h4k_z(v, valid=None):
    v = _h4k_np.asarray(v, dtype=_h4k_np.float64)
    ok = _h4k_np.isfinite(v) if valid is None else (_h4k_np.isfinite(v) & _h4k_np.asarray(valid, dtype=bool))
    out = _h4k_np.zeros(len(v), dtype=_h4k_np.float64)
    if ok.sum() < 2:
        return out
    sd = float(v[ok].std())
    if sd < 1e-8:
        return out
    out[ok] = (v[ok] - float(v[ok].mean())) / sd
    return out


def _h4k_zdict(cands, d):
    if not d:
        return None
    vals = _h4k_np.full(len(cands), _h4k_np.nan)
    for i, s in enumerate(cands):
        try:
            f = float(d.get(s))
        except (TypeError, ValueError):
            continue
        if _h4k_math.isfinite(f):
            vals[i] = f
    ok = _h4k_np.isfinite(vals)
    if int(ok.sum()) < 2:
        return None
    sd = float(_h4k_np.std(vals[ok]))
    if sd < 1e-9:
        return None
    return _h4k_np.where(ok, (vals - float(_h4k_np.mean(vals[ok]))) / sd, 0.0)


def _h4k_rrf(mat, valid, k):
    K, M = mat.shape
    out = _h4k_np.zeros(K, dtype=_h4k_np.float64)
    for j in range(M):
        o = _h4k_np.argsort(-mat[:, j], kind='stable')
        rk = _h4k_np.empty(K, dtype=_h4k_np.float64)
        rk[o] = _h4k_np.arange(K, dtype=_h4k_np.float64)
        out += 1.0 / (k + rk)
    return _h4k_z(out, _h4k_np.asarray(valid, dtype=bool) & _h4k_np.isfinite(out))


def _h4k_raw(xs):
    return _h4k_np.array([_h4k_np.nan if (x is None or not _h4k_math.isfinite(float(x))) else float(x) for x in xs])


def _h4k_order(top, nps, pbs, jn):
    """KEEP1 order of ``top`` (rank 1 first, always). nps: np4ens scores (None = invalid candidate); pbs: PhysBreak
    scores or None; jn: {name: {smiles: score} or None}. With pbs None (or a PhysBreak column with under 2 distinct
    values) this is H1's _h1k_order exactly."""
    K = len(top)
    raw = _h4k_raw(nps)
    valid = _h4k_np.isfinite(raw)
    cols = [(_h4k_z(raw, valid), H4K_NEURAL_W[0][1])]
    if pbs is not None:
        rp = _h4k_raw(pbs)
        okp = _h4k_np.isfinite(rp) & valid
        if int(okp.sum()) >= 2 and float(rp[okp].std()) >= 1e-8:
            cols.append((_h4k_z(rp, okp), H4K_NEURAL_W[1][1]))
    comb = _h4k_np.zeros(K)
    for c, w in cols:
        comb += w * c
    sig_self = _h4k_z(comb / sum(w for _, w in cols), valid)
    jn_cols, jn_lin, jn_w = [], _h4k_np.zeros(K), 0.0
    for name, w in H4K_JN4:
        zj = _h4k_zdict(top, jn.get(name))
        if zj is not None:
            jn_cols.append(zj)
            jn_lin += w * zj
            jn_w += w
    if jn_w > 0.0 and H4K_ALPHA_JN > 0.0:
        lin = (1.0 - H4K_ALPHA_JN) * sig_self + H4K_ALPHA_JN * _h4k_z(jn_lin / jn_w, valid)
        mat = _h4k_np.stack([c for c, _ in cols] + jn_cols, axis=1)
    else:
        lin, mat = sig_self, _h4k_np.stack([c for c, _ in cols], axis=1)
    sig = _h4k_z(lin, valid)
    if H4K_RRF_ALPHA > 0.0:
        sig = _h4k_z((1.0 - H4K_RRF_ALPHA) * sig + H4K_RRF_ALPHA * _h4k_rrf(mat, valid, H4K_RRF_K), valid)
    sc = -_h4k_np.log1p(_h4k_np.arange(K, dtype=_h4k_np.float64)) + H4K_W_LOG * sig
    order = [0] + [1 + int(i) for i in _h4k_np.argsort(-sc[1:], kind='stable')]
    assert order[0] == 0 and sorted(order) == list(range(K))
    return order, len(jn_cols), len(cols)


def _h4k_libmax(work):
    lib = {}
    ev = _h4k_P(work) / 'frozen_candidate_evidence.parquet'
    if ev.is_file():
        e = _h4k_pd.read_parquet(ev, columns=['molecule_id', 'library_max'])
        for mid, val in e.groupby('molecule_id')['library_max'].max().items():
            if _h4k_np.isfinite(val):
                lib[str(mid)] = max(lib.get(str(mid), 0.0), float(val))
    aa = _h4k_P(work) / 'analog_audit.csv'
    if aa.is_file():
        a = _h4k_pd.read_csv(aa)
        if 'molecule_id' in a.columns and 'direct' in a.columns:
            for mid, val in zip(a['molecule_id'].astype(str), a['direct'].astype(float)):
                if _h4k_np.isfinite(val):
                    lib[mid] = max(lib.get(mid, 0.0), float(val))
    return lib, ev.is_file(), aa.is_file()


def _h4k_find(fname, parent, shas):
    hits = sorted((p for p in _h4k_P('/kaggle/input').rglob(fname) if p.parent.name == parent), key=lambda p: len(str(p)))
    assert hits, f'{parent} not mounted'
    b = hits[0].parent
    for name, sha in shas.items():
        h = _h4k_hl.sha256()
        with open(b / name, 'rb') as fh:
            for blk in iter(lambda: fh.read(1 << 22), b''):
                h.update(blk)
        assert h.hexdigest() == sha, (parent, 'sha256', name, h.hexdigest())
    return b


def _h4k_bundle():
    return _h4k_find('final_model.pt', 'casmi26-spectrum-scorer-np4ens', H4K_SHA)


def _h4k_pb_bundle():
    return _h4k_find('physbreak_v1_bundle.pt', 'casmi26-physbreak-isomer-v1', H4K_PB_SHA)


def _h4k_child(script, bundle, jobs, test_path, timeout, tag):
    with _h4k_tf.TemporaryDirectory(prefix=f'h4k_{tag}_') as td:
        tdp = _h4k_P(td)
        (tdp / 'scorer.py').write_text(script)
        (tdp / 'jobs.json').write_text(_h4k_json.dumps(jobs))
        env = dict(_h4k_os.environ)   # the main process's import path (RDKit, torch); the bundle goes first in the child
        env['PYTHONPATH'] = _h4k_os.pathsep.join([p for p in _h4k_sys.path if p and _h4k_os.path.isdir(p)]
                                                 + ([env['PYTHONPATH']] if env.get('PYTHONPATH') else []))
        r = _h4k_sp.run([_h4k_sys.executable, str(tdp / 'scorer.py'), str(bundle), str(tdp / 'jobs.json'),
                         str(test_path), str(tdp / 'out.json')], cwd=td, env=env, capture_output=True, text=True,
                        timeout=timeout)
        if r.returncode != 0:
            raise RuntimeError(f'{tag} scorer rc {r.returncode}: {r.stderr[-1500:]}')
        return _h4k_json.loads((tdp / 'out.json').read_text())


def _h4k_el():
    t0 = globals().get('NB_T0')
    return (_h4k_t.time() - float(t0)) / 3600.0 if isinstance(t0, (int, float)) else 0.0


def _h4k_run(work, sub_path, jn4, test_path, bundle, timeout, pb=None, pb_strict=False, write=True):
    t0 = _h4k_t.time()
    work, sub_path = _h4k_P(work), _h4k_P(sub_path)
    sub = _h4k_pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    assert list(sub.columns) == ['molecule_id', 'smiles'], list(sub.columns)
    test_ids = set(_h4k_pd.read_parquet(test_path, columns=['molecule_id']).molecule_id.astype(str))
    lib, has_ev, has_aa = _h4k_libmax(work)
    lists = {str(m): [t for t in s.split(';') if t] for m, s in zip(sub.molecule_id, sub.smiles)}
    active = [m for m, L in lists.items() if len(L) >= 3 and m in test_ids and lib.get(m, 0.0) < H4K_LIB_TAU]
    audit = dict(rule=dict(alpha_jn=H4K_ALPHA_JN, w_log=H4K_W_LOG, rrf_alpha=H4K_RRF_ALPHA, rrf_k=H4K_RRF_K,
                           lib_tau=H4K_LIB_TAU, top=H4K_TOP, neural_w=dict(H4K_NEURAL_W)), molecules=len(lists),
                 active=len(active), shielded=sum(1 for m in lists if lib.get(m, 0.0) >= H4K_LIB_TAU),
                 evidence_file=has_ev, analog_audit=has_aa, jn4_sizes={k: len((jn4 or {}).get(k) or {}) for k, _ in H4K_JN4})
    if not active:
        audit['status'] = 'no active lists: unchanged'
        return audit
    jobs = {m: lists[m][:H4K_TOP] for m in sorted(active)}
    res = _h4k_child(H4K_SCORER, bundle, jobs, test_path, timeout, 'np4ens')
    scores = res['scores']
    audit.update(scored=len(scores), bad_spectra=res['bad_spectra'], spectra=res['spectra'], device=res['device'],
                 invalid_cands=sum(1 for v in scores.values() for x in v if x is None),
                 score_s=round(_h4k_t.time() - t0, 1))
    pbs = {}
    if pb is None:
        audit['pb_status'] = 'not run (no bundle or late session)'
    else:
        el = _h4k_el()
        if el > H4K_PB_START_MAX_H:
            audit['pb_status'] = f'skipped: session {el:.2f} h > {H4K_PB_START_MAX_H} h'
        else:
            t1 = _h4k_t.time()
            try:
                pres = _h4k_child(H4K_PB_SCORER, pb[0], {m: jobs[m] for m in jobs if m in scores}, test_path,
                                  max(60.0, min(float(pb[1]), (H4K_END_H - el) * 3600.0)), 'physbreak')
                pbs = {m: v for m, v in pres['scores'].items() if m in jobs and len(v) == len(jobs[m])}
                audit.update(pb_status='scored', pb_scored=len(pbs), pb_failed=pres['failed'],
                             pb_fail_sample=pres['fail_sample'], pb_spectra=pres['spectra'],
                             pb_structures=pres['structures'], pb_device=pres['device'],
                             pb_invalid=sum(1 for v in pbs.values() for x in v if x is None),
                             pb_s=round(_h4k_t.time() - t1, 1))
            except Exception as ex:
                if pb_strict:
                    raise
                pbs = {}
                audit['pb_status'] = f'failed ({type(ex).__name__}: {str(ex)[:300]}): np4ens only, = H1 KEEP1'
    new, n_re, n_top5, n_jn, n_nc = [], 0, 0, {}, {}
    for m, s in zip(sub.molecule_id.astype(str), sub.smiles):
        L = lists[m]
        if m not in jobs or m not in scores:
            new.append(s)
            continue
        top = L[:H4K_TOP]
        assert len(scores[m]) == len(top)
        order, nj, nc = _h4k_order(top, scores[m], pbs.get(m), {k: ((jn4 or {}).get(k) or {}).get(m) for k, _ in H4K_JN4})
        n_jn[nj] = n_jn.get(nj, 0) + 1
        n_nc[nc] = n_nc.get(nc, 0) + 1
        re = [top[i] for i in order]
        if re != top:
            n_re += 1
            n_top5 += re[:5] != top[:5]
        new.append(';'.join(re + L[H4K_TOP:]))
    out = sub.copy()
    out['smiles'] = new
    for a, b in zip(sub.smiles, out.smiles):
        A, B = [t for t in a.split(';') if t], [t for t in b.split(';') if t]
        assert sorted(A) == sorted(B) and A[:1] == B[:1], 'KEEP1 / candidate set violated'
    assert out.molecule_id.tolist() == sub.molecule_id.tolist()
    audit.update(status='written' if write else 'dry', reranked=n_re, top5_changed=n_top5,
                 jn4_columns={str(k): v for k, v in sorted(n_jn.items())},
                 neural_columns={str(k): v for k, v in sorted(n_nc.items())}, seconds=round(_h4k_t.time() - t0, 1))
    if write:
        tmp = sub_path.with_name('submission.h4k.tmp.csv')
        out.to_csv(tmp, index=False)
        assert _h4k_pd.read_csv(tmp, dtype=str, keep_default_na=False).equals(out), 'CSV round trip'
        _h4k_sh.copyfile(sub_path, work / 'submission_pre_h4k.csv')
        _h4k_os.replace(tmp, sub_path)
        (work / 'h4k_audit.json').write_text(_h4k_json.dumps(audit, indent=1, default=str))
    return audit


def _h4k_main():
    work = _h4k_P(str(globals().get('ROOT', '/kaggle/working')))
    rerun = bool(globals().get('IS_RERUN'))
    el = _h4k_el()
    if el > H4K_START_MAX_H:
        print(f'[h4k] skipped: session {el:.2f} h > {H4K_START_MAX_H} h; submission.csv unchanged', flush=True)
        return
    timeout = max(60.0, min(H4K_TIMEOUT_S, (H4K_END_H - el) * 3600.0))
    try:
        comp = _h4k_P(str(globals().get('COMP', '/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra')))
        try:
            pb = (_h4k_pb_bundle(), H4K_PB_TIMEOUT_S)
        except Exception as ex:
            if not rerun:
                raise
            pb = None
            print(f'[h4k] PhysBreak bundle unusable ({type(ex).__name__}): np4ens only, = H1 KEEP1', flush=True)
        aud = _h4k_run(work, work / 'submission.csv', globals().get('_E160_JN4_CACHE'), comp / 'test.parquet',
                       _h4k_bundle(), timeout, pb=pb, pb_strict=not rerun)
        print('[h4k] ' + _h4k_json.dumps(aud, default=str), flush=True)
    except Exception as ex:
        import traceback
        traceback.print_exc()
        if not rerun:
            raise
        print(f'[h4k] failed in the scoring rerun ({type(ex).__name__}): submission.csv kept', flush=True)


if H4K_ON and not globals().get('H4K_SELFTEST'):
    _h4k_main()
'''

PBCHECK_CELL = r'''
# ===== ours (H4 KEEP1-PB, scripts/make_h4.py): KEEP1-PB preflight =====
# Fast commit only (inert when RUN_PIPELINE). As H1's KEEP1 preflight: the KEEP1-PB cell's exact text (embedded below
# as zlib + base64 to stay under Kaggle's source limit; sha256 checked here, equality asserted by the builder) is
# executed with H4K_SELFTEST set (definitions only), then its _h4k_run runs end to end on a synthetic submission of
# three visible test molecules in a temporary directory: np4ens and PhysBreak files and sha256, both child processes
# on the real test spectra, the two-scorer fusion, KEEP1 and the CSV round trip. Then a PhysBreak timing probe: 20
# test molecules x 25 distinct train.parquet structures (500 structures, no cache reuse) for the rerun estimate.
# Stage 0 goes first (official RDKit wheel as in the rerun). Any failure raises: the fast commit ends ERROR.
if not RUN_PIPELINE:
    import tempfile as _h4c_tf, json as _h4c_json, base64 as _h4c_b64, zlib as _h4c_zl, hashlib as _h4c_hl
    import time as _h4c_t
    materialise_sources()
    _h4c_src = _h4c_zl.decompress(_h4c_b64.b64decode(__B64__)).decode('utf-8')
    assert _h4c_hl.sha256(_h4c_src.encode('utf-8')).hexdigest() == __CELLSHA__, 'embedded KEEP1-PB text'
    _h4c_g = dict(globals())
    _h4c_g['H4K_SELFTEST'] = True
    _h4c_g.pop('_E160_JN4_CACHE', None)
    exec(compile(_h4c_src, 'h4-keep1pb', 'exec'), _h4c_g)
    _h4c_ids = sorted(set(pd.read_parquet(COMP / 'test.parquet', columns=['molecule_id']).molecule_id.astype(str)))
    _h4c_c = ['CCO', 'CC(=O)O', 'c1ccccc1O', 'CCN', 'OCC(O)CO', 'not_a_smiles', 'CC(C)O']
    _h4c_pb = _h4c_g['_h4k_pb_bundle']()
    with _h4c_tf.TemporaryDirectory(prefix='h4c_') as _h4c_td:
        _h4c_w = Path(_h4c_td)
        pd.DataFrame({'molecule_id': _h4c_ids[:3], 'smiles': ';'.join(_h4c_c)}).to_csv(_h4c_w / 'submission.csv',
                                                                                      index=False)
        _h4c_jn = {k: {m: {s: float(len(s) * (j + 1) % 7) for s in _h4c_c} for m in _h4c_ids[:3]} for j, (k, _) in
                   enumerate(_h4c_g['H4K_JN4'])}
        _h4c_a = _h4c_g['_h4k_run'](_h4c_w, _h4c_w / 'submission.csv', _h4c_jn, COMP / 'test.parquet',
                                    _h4c_g['_h4k_bundle'](), 900.0, pb=(_h4c_pb, 900.0), pb_strict=True)
        _h4c_s = pd.read_csv(_h4c_w / 'submission.csv', dtype=str, keep_default_na=False)
        assert _h4c_a['status'] == 'written' and _h4c_a['scored'] == 3 and _h4c_a['invalid_cands'] == 3, _h4c_a
        assert _h4c_a['pb_status'] == 'scored' and _h4c_a['pb_scored'] == 3 and _h4c_a['pb_invalid'] == 3, _h4c_a
        assert _h4c_a['neural_columns'] == {'2': 3}, _h4c_a
        assert all(x.split(';')[0] == 'CCO' and sorted(x.split(';')) == sorted(_h4c_c) for x in _h4c_s.smiles)
        assert (_h4c_w / 'submission_pre_h4k.csv').is_file() and (_h4c_w / 'h4k_audit.json').is_file()
    print('[h4] KEEP1-PB preflight ok: ' + _h4c_json.dumps(_h4c_a, default=str), flush=True)
    _h4c_u = sorted(set(pd.read_parquet(COMP / 'train.parquet', columns=['normalized_smiles'])
                        .normalized_smiles.dropna().astype(str)))
    _h4c_u = [_h4c_u[i * (len(_h4c_u) // 500)] for i in range(500)]
    _h4c_jobs = {m: _h4c_u[25 * i:25 * i + 25] for i, m in enumerate(_h4c_ids[:20])}
    _h4c_t0 = _h4c_t.time()
    _h4c_r = _h4c_g['_h4k_child'](_h4c_g['H4K_PB_SCORER'], _h4c_pb, _h4c_jobs, COMP / 'test.parquet', 900.0, 'physbreak')
    _h4c_dt = _h4c_t.time() - _h4c_t0
    assert len(_h4c_r['scores']) >= 15, {k: v for k, v in _h4c_r.items() if k != 'scores'}
    print(f'[h4] PhysBreak timing probe: {len(_h4c_r["scores"])} of 20 lists scored, {_h4c_r["structures"]} structures, '
          f'{_h4c_r["spectra"]} spectra, child {_h4c_dt:.1f} s wall ({_h4c_r["seconds"]} s scoring, device '
          f'{_h4c_r["device"]}); 400 lists ~ {_h4c_dt * 20:.0f} s; failed {_h4c_r["failed"]} {_h4c_r["fail_sample"]}',
          flush=True)
    del _h4c_g
'''


def _ids(nb: dict) -> list:
    return [c.get("id") for c in nb["cells"]]


def _code_sha(nb: dict) -> str:
    return mr.code_sha(nb)


def _pinned(spec: dict) -> dict:
    """A parent notebook as pushed: snapshotted once into dist/kaggle/h4/parents/, code sha256 pinned."""
    snap = PARENT_DIR / f"{spec['slug']}.ipynb"
    if not snap.is_file():
        nb = mf._load(spec["src"])
        assert _code_sha(nb) == spec["sha"], f"{spec['slug']}: code {_code_sha(nb)[:16]} != pinned {spec['sha'][:16]}"
        PARENT_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(spec["src"], snap)
    nb = mf._load(snap)
    assert _code_sha(nb) == spec["sha"], f"{snap.name}: code sha256 {_code_sha(nb)[:16]} != pinned"
    return nb


def ref_notebook() -> dict:
    nb = _pinned(REF)
    assert nb["metadata"]["w19_fast"]["slug"] == REF["slug"]
    return nb


def stack_f2() -> dict:
    nb = _pinned(STACK_F2)
    assert nb["metadata"]["h3_stack"]["slug"] == STACK_F2["slug"]
    return nb


def donor_cells() -> dict:
    """The 6 cells H1 and H3 inserted, as STACK-F2 carries them (whole dicts), checked against their builders."""
    by = mf._byid(stack_f2())
    out = {i: json.loads(json.dumps(by[i])) for i in STACK_IDS}
    setup, audit, check = mf.glft_cells(GLFT)
    assert out[GLFT_ID] == setup and out[GLFT_AUDIT_ID] == audit and out[GLFT_CHECK_ID] == check, "GL-ft cells"
    assert mf._src(out[KEEP1_ID]) == h1.keep1_text() and mf._src(out[H1CHECK_ID]) == h1.check_text(), "KEEP1 cells"
    assert mf._src(out[MT8_ID]) == mm.cell_source(), "MT8 cell"
    return out


# --- build -----------------------------------------------------------------------------------------------------------

def build_ref() -> dict:
    """REF + the same insertions as STACK-F2 at the same places (NLC absent in REF)."""
    out = json.loads(json.dumps(ref_notebook()))
    d = donor_cells()
    ids = _ids(out)
    assert not set(STACK_IDS) & set(ids) and NLC_ID not in ids
    assert ids[-3:] == [SWAP_ID, DEDUP_ID, PROOF_ID], ids[-3:]
    k = ids.index(E160_ID)
    out["cells"][k:k + 1] = [d[GLFT_ID], out["cells"][k], d[GLFT_AUDIT_ID]]
    g = _ids(out).index(GATE_ID)
    out["cells"][g:g] = [d[GLFT_CHECK_ID], d[H1CHECK_ID]]
    out["cells"].insert(_ids(out).index(SWAP_ID) + 1, d[KEEP1_ID])
    out["cells"].insert(_ids(out).index(PROOF_ID), d[MT8_ID])
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    out["metadata"]["h4"] = {
        "arm": "stack-ref", "slug": ARMS["stack-ref"]["slug"], "base": f"{REF['slug']} v1 (REF)",
        "base_code_sha256": REF["sha"], "donor": f"{STACK_F2['slug']} v1 (H3 STACK-F2)",
        "donor_code_sha256": STACK_F2["sha"], "inserted": list(STACK_IDS), "np4ens": f"{NP4ENS_DS} v5",
        "glft": {"ckpt": GLFT, **mf._ck(GLFT)},
        "order": "GL-ft setup -> e160 -> GL-ft audit ... STRAT -> swap -> KEEP1 -> W10 dedup -> MASS-TOP8 -> proof",
        "builder": "scripts/make_h4.py", "git": mr._git_commit()}
    return out


def _lint(text: str) -> None:
    for bad in ("—", "/home/", "/root/", "src_mask", "pc_src", "nist", "NIST"):
        assert bad not in text, bad


def pb_scorer_text() -> str:
    s = PB_SCORER.strip("\n") + "\n"
    compile(s, "h4k_pb_scorer", "exec")
    _lint(s)
    return s


def keep1pb_text() -> str:
    """The KEEP1-PB cell: np4ens's child script is H1's SCORER verbatim; PhysBreak's is ours (PB_SCORER)."""
    out = (KEEP1PB_CELL.replace("__SHA__", repr(h1.NP4ENS_SHA)).replace("__PBSHA__", repr(PB_SHA))
           .replace("__SCORER__", repr(h1.SCORER.strip("\n") + "\n")).replace("__PBSCORER__", repr(pb_scorer_text())))
    compile(out, PBK_ID, "exec")
    out = out.strip("\n") + "\n"
    _lint(out)
    return out


def _b64(text: str) -> str:
    blob = base64.b64encode(zlib.compress(text.encode("utf-8"), 9)).decode("ascii")
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == text
    return blob


def pbcheck_text() -> str:
    k = keep1pb_text()
    out = (PBCHECK_CELL.replace("__B64__", repr(_b64(k)))
           .replace("__CELLSHA__", repr(hashlib.sha256(k.encode("utf-8")).hexdigest())))
    compile(out, PBCHECK_ID, "exec")
    out = out.strip("\n") + "\n"
    _lint(out)
    return out


def embedded_keep1pb(check_src: str) -> str:
    """The KEEP1-PB text the preflight executes (decoded from its blob)."""
    (blob,) = [n.value for n in ast.walk(ast.parse(check_src)) if isinstance(n, ast.Constant)
               and isinstance(n.value, str) and len(n.value) > 2000]
    return zlib.decompress(base64.b64decode(blob)).decode("utf-8")


def build_pb() -> dict:
    """H3's STACK-F2 with H1's KEEP1 cell and its preflight replaced, in place, by KEEP1-PB and its preflight."""
    out = json.loads(json.dumps(stack_f2()))
    ids = _ids(out)
    assert ids.index(SWAP_ID) + 1 == ids.index(KEEP1_ID) == ids.index(DEDUP_ID) - 1
    assert ids.index(H1CHECK_ID) + 1 == ids.index(GATE_ID)
    out["cells"][ids.index(KEEP1_ID)] = mr._code(keep1pb_text(), PBK_ID)
    out["cells"][ids.index(H1CHECK_ID)] = mr._code(pbcheck_text(), PBCHECK_ID)
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    out["metadata"]["h4"] = {
        "arm": "stack-f2pb", "slug": ARMS["stack-f2pb"]["slug"], "base": f"{STACK_F2['slug']} v1 (H3 STACK-F2)",
        "base_code_sha256": STACK_F2["sha"], "replaced": {KEEP1_ID: PBK_ID, H1CHECK_ID: PBCHECK_ID},
        "np4ens": f"{NP4ENS_DS} v5", "physbreak": f"{PB_DS} v2",
        "neural_weights": {"np4ens": 0.5, "physbreak": 0.5},
        "keep1pb_sha16": hashlib.sha256(keep1pb_text().encode()).hexdigest()[:16],
        "order": "GL-ft setup -> e160 -> GL-ft audit ... STRAT -> NLC -> swap -> KEEP1-PB -> W10 dedup -> MASS-TOP8 -> "
                 "proof",
        "builder": "scripts/make_h4.py", "git": mr._git_commit()}
    return out


def build(arm: str) -> dict:
    if arm == "stack-ref":
        return build_ref()
    return build_pb()


def path_of(arm: str) -> Path:
    return OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"


def _size(nb: dict) -> int:
    return len(json.dumps(nb).encode())


def write(arm: str) -> Path:
    nb = build(arm)
    n = _size(nb)
    assert n < SOURCE_LIMIT - MARGIN, f"{arm}: {n} bytes, Kaggle's source limit is {SOURCE_LIMIT}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = path_of(arm)
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(p)}: {len(nb['cells'])} cells, code sha256 {_code_sha(nb)[:16]}, {n} bytes")
    return p


def notebook_of(arm: str) -> dict:
    p = path_of(arm)
    return mf._load(p) if p.is_file() else build(arm)


# --- structural proof ------------------------------------------------------------------------------------------------

def _bare_reads(nb: dict) -> list:
    return sorted(r.split(": ", 1)[1] for r in mf.commit_mode_reads(nb))


def diff_report_ref(nb: dict | None = None) -> dict:
    nb = nb if nb is not None else notebook_of("stack-ref")
    base, donor = ref_notebook(), stack_f2()
    ids, bid = _ids(nb), _ids(base)
    added = set(STACK_IDS)
    # every REF cell byte-identical (as a dict) and in order
    assert [c for c in nb["cells"] if c.get("id") not in added] == base["cells"], "a REF cell changed or moved"
    assert [i for i in ids if i not in added] == bid
    # placements (as in STACK-F2)
    assert ids.index(GLFT_ID) + 1 == ids.index(E160_ID) == ids.index(GLFT_AUDIT_ID) - 1
    assert ids.index(GLFT_CHECK_ID) + 1 == ids.index(H1CHECK_ID) == ids.index(GATE_ID) - 1
    assert ids[-5:] == [SWAP_ID, KEEP1_ID, DEDUP_ID, MT8_ID, PROOF_ID], ids[-5:]
    assert NLC_ID not in ids
    # the inserted cells are STACK-F2's, and STACK-REF = STACK-F2 minus the NLC cell, cell for cell (whole dicts)
    dby = mf._byid(donor)
    for c in nb["cells"]:
        if c.get("id") in added:
            assert c == dby[c.get("id")], c.get("id")
    assert nb["cells"] == [c for c in donor["cells"] if c.get("id") != NLC_ID], "STACK-REF != STACK-F2 minus NLC"
    donor_cells()   # builders agree with the copied cells
    for c in nb["cells"]:
        if c.get("id") in (GLFT_CHECK_ID, H1CHECK_ID):
            mf._gate_is_inert(mf._src(c))
    h1._keep1_guard_ok(mf._src(mf._byid(nb)[KEEP1_ID]))
    # metadata: REF's + h4 only
    md_b, md_n = dict(base["metadata"]), dict(nb["metadata"])
    assert set(md_n) - set(md_b) == {"h4"} and not set(md_b) - set(md_n)
    md_n.pop("h4")
    assert md_n == md_b, "notebook metadata: only h4 is added"
    assert _bare_reads(nb) == _bare_reads(base), "COMMIT_MODE readers changed"
    pre = [x for x in mf.fast_prefix(nb) if x[0] not in (GLFT_CHECK_ID, H1CHECK_ID)]
    assert pre == mf.fast_prefix(base), "fast prefix differs from REF's (preflights aside)"
    n = _size(nb)
    assert n < SOURCE_LIMIT - MARGIN, n
    return {"cells": len(nb["cells"]), "base_cells_equal": len(base["cells"]), "added": list(STACK_IDS), "bytes": n,
            "tail": ids[-5:], "fast_tail": ids[ids.index(GATE_ID) - 3:ids.index(GATE_ID) + 1],
            "base_code_sha16": REF["sha"][:16], "donor_code_sha16": STACK_F2["sha"][:16],
            "code_sha16": _code_sha(nb)[:16], "equals": "STACK-F2 minus nlc-rerank (cell dicts)"}


def _keep1pb_guard_ok(src: str) -> None:
    """The KEEP1-PB cell's only top-level statements that run anything: the bridge ``if`` and the final run guard."""
    tree = ast.parse(src)
    runs = [st for st in tree.body if not isinstance(st, (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef,
                                                          ast.Expr))]
    assert len(runs) == 2 and all(isinstance(st, ast.If) for st in runs), [ast.dump(s)[:80] for s in runs]
    assert all(not isinstance(st, ast.Expr) or isinstance(st.value, ast.Constant) for st in tree.body)
    assert ast.unparse(runs[-1].test) == "H4K_ON and (not globals().get('H4K_SELFTEST'))", ast.unparse(runs[-1].test)


def cell_globals() -> dict:
    """The KEEP1-PB cell's definitions (executed with H4K_SELFTEST: nothing runs). Our own code only."""
    g = {"H4K_SELFTEST": True}
    exec(compile(keep1pb_text(), PBK_ID, "exec"), g)  # noqa: S102 - our own generated cell
    return g


def diff_report_pb(nb: dict | None = None) -> dict:
    nb = nb if nb is not None else notebook_of("stack-f2pb")
    base = stack_f2()
    ids, bid = _ids(nb), _ids(base)
    swap = {KEEP1_ID: PBK_ID, H1CHECK_ID: PBCHECK_ID}
    assert ids == [swap.get(i, i) for i in bid], "cell order: STACK-F2 with the two KEEP1 cells replaced in place"
    for c, b in zip(nb["cells"], base["cells"]):
        cid = c.get("id")
        if cid == PBK_ID:
            assert mf._src(c) == keep1pb_text()
            _keep1pb_guard_ok(mf._src(c))
        elif cid == PBCHECK_ID:
            assert mf._src(c) == pbcheck_text()
            assert embedded_keep1pb(mf._src(c)) == keep1pb_text(), "preflight embeds another KEEP1-PB text"
            mf._gate_is_inert(mf._src(c))
        else:
            assert c == b, f"{cid} differs from STACK-F2"
    g = cell_globals()
    assert g["H4K_SCORER"] == h1.SCORER.strip("\n") + "\n" and g["H4K_SHA"] == h1.NP4ENS_SHA
    assert g["H4K_PB_SHA"] == PB_SHA and g["H4K_PB_SCORER"] == pb_scorer_text()
    md_b, md_n = dict(base["metadata"]), dict(nb["metadata"])
    assert set(md_n) - set(md_b) == {"h4"} and not set(md_b) - set(md_n)
    md_n.pop("h4")
    assert md_n == md_b, "notebook metadata: only h4 is added"
    assert _bare_reads(nb) == _bare_reads(base), "COMMIT_MODE readers changed"
    pre = [x for x in mf.fast_prefix(nb) if x[0] != PBCHECK_ID]
    assert pre == [x for x in mf.fast_prefix(base) if x[0] != H1CHECK_ID], "fast prefix differs (preflight aside)"
    n = _size(nb)
    assert n < SOURCE_LIMIT - MARGIN, n
    return {"cells": len(nb["cells"]), "replaced": swap, "bytes": n, "tail": ids[-5:],
            "fast_tail": ids[ids.index(GATE_ID) - 3:ids.index(GATE_ID) + 1], "base_code_sha16": STACK_F2["sha"][:16],
            "code_sha16": _code_sha(nb)[:16], "keep1pb_chars": len(keep1pb_text()),
            "check_chars": len(pbcheck_text())}


def diff_report(arm: str, nb: dict | None = None) -> dict:
    return diff_report_ref(nb) if arm == "stack-ref" else diff_report_pb(nb)


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"diff": diff_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    sample = ROOT / "data" / "raw" / "sample_submission.csv"
    if sample.is_file():
        with tempfile.TemporaryDirectory() as td:
            rep["gate_fast"] = mf.run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = mf.run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    return rep


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    """H3's STACK push body (the fork's 23 datasets + np4ens, the fork's kernel source + the GL-ft training kernel,
    the fork's Docker image; private, internet off); the PB arm adds the PhysBreak dataset."""
    a = ARMS[arm]
    nb = mf._load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    diff_report(arm, nb)
    _, meta = mr.fork_notebook()
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50 and slug in OWN
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    ds = list(meta["datasetDataSources"]) + [NP4ENS_DS] + ([PB_DS] if a["pb"] else [])
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": ds,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + [mf._ck(GLFT)["kernel"]],
            "modelDataSources": [], "categoryIds": [], "dockerImage": meta["dockerImage"]}
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    d = mf._save(_body(arm, own, cpu=True))
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mf._metadata(own, slug)
    return 0


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mf.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 10\n")
    d = mf._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mf._metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel every >= 120 s. A GPU run whose status stays '' / QUEUED past --requeue-s (480 s) is
    deleted (our slug only, status re-checked first: only '' or QUEUED) and pushed fresh, at most --max-requeue times."""
    slug = ARMS[arm]["cpu_slug" if cpu else "slug"]
    assert slug in OWN
    t0, t_q, last, n_req = time.time(), time.time(), None, 0
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)[:200]
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last, t_q = st, time.time()
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if not cpu:
                _unlease(slug)
            break
        if not cpu and st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue:
            if (kc.kernel_status(own, slug)[0] or "QUEUED") == "QUEUED":
                n_req += 1
                kc.say(f"  {slug} QUEUED for {time.time() - t_q:.0f} s: delete our own kernel + fresh push ({n_req})")
                kc.rpc("kernels.KernelsApiService", "DeleteKernel", {"userName": own, "kernelSlug": slug})
                _log_push(arm, slug, ver, False, {"deleted": True})
                time.sleep(20)
                d = mf._save(_body(arm, own, cpu=False))
                ver = d.get("versionNumber")
                _log_push(arm, slug, ver, False, {"requeue": n_req})
                kc.say(f"  re-pushed {d.get('ref')} version {ver}")
                t_q, last = time.time(), None
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(120.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, slug: str, tag: str) -> Path:
    assert slug in OWN
    saved = set(mf.OWN)
    try:
        mf.OWN.add(slug)
        dest = mf.fetch(own, slug, tag)
    finally:
        mf.OWN.clear()
        mf.OWN.update(saved)
    for ln in (dest / f"{slug}.log.txt").read_text().splitlines():
        if any(t in ln for t in ("[h1]", "[h4]", "[w19] GL-ft", "Traceback")):
            kc.say("  " + ln[:1500])
    if not slug.startswith("h4-cpu"):
        _unlease(slug)
    return dest


def pulled_code_sha(own: str, slug: str) -> str:
    """Code sha256 of the notebook Kaggle holds for our kernel (current version)."""
    assert slug in OWN or slug in (REF["slug"], STACK_F2["slug"])
    blob = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["blob"]["source"]
    return _code_sha(json.loads(blob))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait", "fetch",
                                   "status", "pulled"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.3)
    p.add_argument("--poll-s", type=float, default=150.0)
    p.add_argument("--requeue-s", type=float, default=480.0)
    p.add_argument("--max-requeue", type=int, default=2)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
    p.add_argument("--timeout", type=float, default=2 * 3600.0)
    p.add_argument("--version-tag", default="current")
    a = p.parse_args(argv)
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd == "notebook":
        for arm in arms:
            write(arm)
        return 0
    if a.cmd == "smoke":
        for arm in arms:
            kc.say(f"smoke OK {arm}: " + json.dumps(smoke(arm), default=str)[:3000])
        return 0
    own = kc.owner(a.owner)
    if a.cmd == "cpu-push":
        for arm in arms:
            cpu_push(arm, own)
        return 0
    if a.cmd == "status":
        for arm in arms:
            for s in (ARMS[arm]["cpu_slug"], ARMS[arm]["slug"]):
                try:
                    kc.say(f"{s}: {kc.kernel_status(own, s)}")
                except kc.KaggleError as exc:
                    kc.say(f"{s}: {exc}")
        return 0
    if len(arms) != 1:
        p.error(f"{a.cmd} needs one --arm")
    arm = arms[0]
    if a.cmd == "pulled":
        for s in (ARMS[arm]["slug"], ARMS[arm]["cpu_slug"]):
            try:
                kc.say(f"{s}: pulled code sha256 {pulled_code_sha(own, s)[:16]}; local {_code_sha(notebook_of(arm))[:16]}")
            except (kc.KaggleError, KeyError) as exc:
                kc.say(f"{s}: {exc}")
        return 0
    if a.cmd == "push":
        return push(arm, own, a)
    if a.cmd in ("cpu-wait", "wait"):
        return wait(arm, own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
