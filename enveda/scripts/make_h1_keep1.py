"""H1 KEEP1: the compliant form of the public 0.532 step, on our src0 finals (docs/H1_532.md, docs/H2_INTEL.md 4B).

The public 0.532 cell (cosmorin Iter17) reorders ranks 2-25 of every non-library list (rank 1 locked) with a
hybrid Z-RRF of 8 neural checkpoints (55%) and jnliang's four cached e160 member scores (45%). The 8 checkpoints
have no training code (docs/H1_532.md section 2), so they are replaced here by ONE compliant scorer,
``c0nn1e/casmi26-spectrum-scorer-np4ens`` v5 (2-member ensemble of the sanpier kit model, natural products drawn
4x; training code in its ``training/``, train.parquet only). Everything else is Iter17's rule, re-implemented in
our own cell (no third-party fusion module is imported):

    neural  = z(np4ens)                                   (one column; weight 1.0 in place of the 8 weights)
    jn4     = z(0.48 z(v10) + 0.22 z(v9) + 0.16 z(cp) + 0.14 z(v11))    (e160's cached dicts, via _E160_JN4_CACHE)
    lin     = 0.55 neural + 0.45 jn4
    sig     = z(0.75 z(lin) + 0.25 z(RRF_k4 over the 5 columns))
    score   = -log1p(rank index) + 0.31 sig ; rank 1 kept, ranks 2-25 sorted by score (stable), 26+ untouched
    lists with library_max >= 0.80 (frozen_candidate_evidence.parquet, analog_audit.csv) and lists under 3
    candidates are not touched.

np4ens runs in a separate ``python -I`` process (its ``features.py`` has 26 adducts; the kit modules of the main
process are never shadowed), on the molecule's test spectra, and only for the top 25 of the active lists. The cell
is fail-closed in the scoring rerun (any error keeps submission.csv as the swap left it) and has a session guard.

Arms (W19 fast commits; private, GPU T4, internet off; the fork's 23 datasets + np4ens)::

    keep1-f2      casmi26-h1-keep1-f2-src0      final 2 (casmi26-0527-swap-fix-nlc-src0 v1) + KEEP1 after the swap
    keep1-noswap  casmi26-h1-keep1-noswap-src0  NOSWAP (casmi26-0527-fix-nlc-noswap-src0 v1) + KEEP1 after the
                                                (inert) swap cell

Order: STRAT -> NLC -> swap -> KEEP1 -> W10 dedup -> proof. A fast-commit-only preflight ``h1-keep1-check`` right
before the W19 gate verifies the np4ens files (sha256 = the dataset's own sha256.json) and runs the KEEP1 cell's
own code end to end on a synthetic submission of three visible test molecules (np4ens subprocess included).

Commands::

    python3 scripts/make_h1_keep1.py notebook|smoke [--arm ARM|all]
    python3 scripts/make_h1_keep1.py cpu-push --arm ARM|all
    python3 scripts/make_h1_keep1.py push --arm ARM
    python3 scripts/make_h1_keep1.py wait|cpu-wait|fetch|cpu-fetch|delete --arm ARM [--version-tag vN] [--cpu]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mfa  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "h1keep1"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "h1-keep1"
NP4ENS_DS = "c0nn1e/casmi26-spectrum-scorer-np4ens"
KEEP1_ID, CHECK_ID = "h1-keep1", "h1-keep1-check"
SWAP_ID, DEDUP_ID = "c2-swap", "w10-dedup"
SOURCE_LIMIT = 1 << 20
BASES = {
    "f2": {"nb": ROOT / "dist" / "kaggle" / "fast" / "casmi26-0527-swap-fix-nlc-src0.ipynb",
           "code_sha": "1dbedfc69b11d8db3506be1771c04488f8c9ff37c798506ae2fd17020ff05ba1",
           "name": "casmi26-0527-swap-fix-nlc-src0 v1 (final 2)"},
    "noswap": {"nb": ROOT / "dist" / "kaggle" / "noswap" / "casmi26-0527-fix-nlc-noswap-src0.ipynb",
               "code_sha": "13f607fb7488edb49598eae9aba2cb4e093d8ff052b83e790ace9052166c9c2f",
               "name": "casmi26-0527-fix-nlc-noswap-src0 v1 (NOSWAP)"},
}
ARMS = {
    "keep1-f2": {"base": "f2", "slug": "casmi26-h1-keep1-f2-src0", "title": "CASMI26 h1 keep1 f2 src0",
                 "cpu_slug": "h1-cpu-keep1-f2", "cpu_title": "H1 cpu keep1 f2", "config": "fix_1234_nlc_keep1np4_src0",
                 "message": "final 2 + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P, Iter17 rule, rank 1 locked): "
                            "0527 swap + bug-fix bundle + NLC, src0; fast commit (H1)"},
    "keep1-noswap": {"base": "noswap", "slug": "casmi26-h1-keep1-noswap-src0", "title": "CASMI26 h1 keep1 noswap src0",
                     "cpu_slug": "h1-cpu-keep1-noswap", "cpu_title": "H1 cpu keep1 noswap",
                     "config": "fix_1234_nlc_noswap_keep1np4_src0",
                     "message": "NOSWAP + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P, Iter17 rule, rank 1 "
                                "locked): 0527 + bug-fix bundle + NLC, sanpier swap OFF, src0; fast commit (H1)"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}

# np4ens v5 files the scorer loads; sha256 = the dataset's own sha256.json (code files checked against our static
# copies; final_model.pt checked on Kaggle by the preflight and by the cell)
NP4ENS_SHA = {"final_model.pt": "d9ded54447b4852d16f33a803d17b1b048c2a7fa2811681320eaf8da672447c5",
              "config.json": "da1bd04bb7749b9f1ca0399c8ec4a23686c1e20066d9c4d2d12048f16d78ac68",
              "model.py": "23136f3d57c0b88a9a22af98fb05e6f103ddaecc24101651cc3b0a6c55cf6d94",
              "features.py": "3ba87fc5e78827a5d804467d8a9ac53077faf32119f81f7a806cc24fd8f2864e",
              "inference.py": "a1f744cf2d038c3ee12f80cdf854943112a971704e68a9980e5e292e920d3f44"}

SCORER = r'''
# ours (H1 KEEP1): np4ens scoring in its own process. argv: bundle jobs.json test.parquet out.json
import json, sys
import numpy as np
import pandas as pd
bundle, jobs_p, test_p, out_p = sys.argv[1:5]
sys.path.insert(0, bundle)
from pathlib import Path
import features, inference, model
from features import peaks
from inference import Scorer
assert all(Path(m.__file__).resolve().parent == Path(bundle).resolve() for m in (features, inference, model)), \
    'np4ens kit modules shadowed'
sc = Scorer(bundle)
jobs = json.load(open(jobs_p))
cols = ['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode',
        'collision_energy_ev']
test = pd.read_parquet(test_p, columns=cols)
test['molecule_id'] = test['molecule_id'].astype(str)
test = test[test.molecule_id.isin(set(jobs))]
out, bad, nspec = {}, 0, 0
for mid, g in sorted(test.groupby('molecule_id', sort=True), key=lambda t: t[0]):
    spectra = []
    for r in g.itertuples(index=False):
        s = dict(mzs=r.ms2_mzs, intensities=r.ms2_normalized_intensities, precursor_mz=r.precursor_mz,
                 adduct=r.adduct, ionization_mode=r.ionization_mode, collision_energy=r.collision_energy_ev)
        try:
            peaks(s['mzs'], s['intensities'], s['precursor_mz'], sc.cfg['max_peaks'])
        except (ValueError, TypeError):
            bad += 1
            continue
        spectra.append(s)
    if not spectra:
        continue
    nspec += len(spectra)
    v = sc.score_candidates(spectra, list(jobs[mid]))
    out[mid] = [float(x) if np.isfinite(x) else None for x in v]
json.dump({'scores': out, 'bad_spectra': bad, 'spectra': nspec, 'device': str(sc.device)}, open(out_p, 'w'))
'''

KEEP1_CELL = r'''
# ===== ours (H1 KEEP1, scripts/make_h1_keep1.py): compliant ranks 2-25 fusion, rank 1 locked =====
# The rule of the public 0.532 cell (cosmorin Iter17: hybrid Z-RRF 0.75 z + 0.25 RRF_k4, w_log 0.31, library shield
# 0.80, KEEP1) with its 8 checkpoints (no training code) replaced by ONE scorer that ships its training code,
# c0nn1e/casmi26-spectrum-scorer-np4ens v5 (train.parquet only), next to jnliang's four cached e160 member scores
# (alpha 0.45). Own code; np4ens runs in its own process. Fail-closed in the scoring rerun.
import json as _h1k_json, math as _h1k_math, os as _h1k_os, shutil as _h1k_sh, subprocess as _h1k_sp
import sys as _h1k_sys, tempfile as _h1k_tf, time as _h1k_t, hashlib as _h1k_hl
from pathlib import Path as _h1k_P
import numpy as _h1k_np
import pandas as _h1k_pd

H1K_ON = True
H1K_ALPHA_JN, H1K_W_LOG, H1K_RRF_ALPHA, H1K_RRF_K, H1K_LIB_TAU, H1K_TOP = 0.45, 0.31, 0.25, 4.0, 0.80, 25
H1K_JN4 = (('v10', 0.48), ('v9', 0.22), ('cp', 0.16), ('v11', 0.14))
H1K_START_MAX_H, H1K_END_H, H1K_TIMEOUT_S = 8.0, 8.6, 1500.0
H1K_SHA = __SHA__
H1K_SCORER = __SCORER__

# bridge, as in the public cell: e160's exported member scores -> _E160_JN4_CACHE
if globals().get('_E160_JN4_CACHE') is None and isinstance(globals().get('_C2_E160_STATE'), dict):
    _h1k_s = globals()['_C2_E160_STATE']
    globals()['_E160_JN4_CACHE'] = {'v10': _h1k_s.get('_v10_out') or {}, 'v9': _h1k_s.get('_v9_out') or {},
                                    'cp': _h1k_s.get('_cp_out') or {}, 'v11': _h1k_s.get('_v11_out') or {}}


def _h1k_z(v, valid=None):
    v = _h1k_np.asarray(v, dtype=_h1k_np.float64)
    ok = _h1k_np.isfinite(v) if valid is None else (_h1k_np.isfinite(v) & _h1k_np.asarray(valid, dtype=bool))
    out = _h1k_np.zeros(len(v), dtype=_h1k_np.float64)
    if ok.sum() < 2:
        return out
    sd = float(v[ok].std())
    if sd < 1e-8:
        return out
    out[ok] = (v[ok] - float(v[ok].mean())) / sd
    return out


def _h1k_zdict(cands, d):
    if not d:
        return None
    vals = _h1k_np.full(len(cands), _h1k_np.nan)
    for i, s in enumerate(cands):
        try:
            f = float(d.get(s))
        except (TypeError, ValueError):
            continue
        if _h1k_math.isfinite(f):
            vals[i] = f
    ok = _h1k_np.isfinite(vals)
    if int(ok.sum()) < 2:
        return None
    sd = float(_h1k_np.std(vals[ok]))
    if sd < 1e-9:
        return None
    return _h1k_np.where(ok, (vals - float(_h1k_np.mean(vals[ok]))) / sd, 0.0)


def _h1k_rrf(mat, valid, k):
    K, M = mat.shape
    out = _h1k_np.zeros(K, dtype=_h1k_np.float64)
    for j in range(M):
        o = _h1k_np.argsort(-mat[:, j], kind='stable')
        rk = _h1k_np.empty(K, dtype=_h1k_np.float64)
        rk[o] = _h1k_np.arange(K, dtype=_h1k_np.float64)
        out += 1.0 / (k + rk)
    return _h1k_z(out, _h1k_np.asarray(valid, dtype=bool) & _h1k_np.isfinite(out))


def _h1k_order(top, nps, jn):
    """KEEP1 order of ``top`` (rank 1 first, always). nps: np4ens scores (None / -inf = invalid candidate);
    jn: {name: {smiles: score} or None}. Iter17's arithmetic with one neural column of weight 1."""
    K = len(top)
    raw = _h1k_np.array([_h1k_np.nan if (x is None or not _h1k_math.isfinite(float(x))) else float(x) for x in nps])
    valid = _h1k_np.isfinite(raw)
    col = _h1k_z(raw, valid)
    sig_self = _h1k_z(col, valid)
    jn_cols, jn_lin, jn_w = [], _h1k_np.zeros(K), 0.0
    for name, w in H1K_JN4:
        zj = _h1k_zdict(top, jn.get(name))
        if zj is not None:
            jn_cols.append(zj)
            jn_lin += w * zj
            jn_w += w
    if jn_w > 0.0 and H1K_ALPHA_JN > 0.0:
        lin = (1.0 - H1K_ALPHA_JN) * sig_self + H1K_ALPHA_JN * _h1k_z(jn_lin / jn_w, valid)
        mat = _h1k_np.stack([col] + jn_cols, axis=1)
    else:
        lin, mat = sig_self, _h1k_np.stack([col], axis=1)
    sig = _h1k_z(lin, valid)
    if H1K_RRF_ALPHA > 0.0:
        sig = _h1k_z((1.0 - H1K_RRF_ALPHA) * sig + H1K_RRF_ALPHA * _h1k_rrf(mat, valid, H1K_RRF_K), valid)
    sc = -_h1k_np.log1p(_h1k_np.arange(K, dtype=_h1k_np.float64)) + H1K_W_LOG * sig
    order = [0] + [1 + int(i) for i in _h1k_np.argsort(-sc[1:], kind='stable')]
    assert order[0] == 0 and sorted(order) == list(range(K))
    return order, len(jn_cols)


def _h1k_libmax(work):
    lib = {}
    ev = _h1k_P(work) / 'frozen_candidate_evidence.parquet'
    if ev.is_file():
        e = _h1k_pd.read_parquet(ev, columns=['molecule_id', 'library_max'])
        for mid, val in e.groupby('molecule_id')['library_max'].max().items():
            if _h1k_np.isfinite(val):
                lib[str(mid)] = max(lib.get(str(mid), 0.0), float(val))
    aa = _h1k_P(work) / 'analog_audit.csv'
    if aa.is_file():
        a = _h1k_pd.read_csv(aa)
        if 'molecule_id' in a.columns and 'direct' in a.columns:
            for mid, val in zip(a['molecule_id'].astype(str), a['direct'].astype(float)):
                if _h1k_np.isfinite(val):
                    lib[mid] = max(lib.get(mid, 0.0), float(val))
    return lib, ev.is_file(), aa.is_file()


def _h1k_bundle():
    hits = sorted((p for p in _h1k_P('/kaggle/input').rglob('final_model.pt')
                   if p.parent.name == 'casmi26-spectrum-scorer-np4ens'), key=lambda p: len(str(p)))
    assert hits, 'np4ens bundle not mounted'
    b = hits[0].parent
    for name, sha in H1K_SHA.items():
        h = _h1k_hl.sha256()
        with open(b / name, 'rb') as fh:
            for blk in iter(lambda: fh.read(1 << 22), b''):
                h.update(blk)
        assert h.hexdigest() == sha, ('np4ens sha256', name, h.hexdigest())
    return b


def _h1k_score(bundle, jobs, test_path, timeout):
    with _h1k_tf.TemporaryDirectory(prefix='h1k_') as td:
        tdp = _h1k_P(td)
        (tdp / 'h1k_scorer.py').write_text(H1K_SCORER)
        (tdp / 'jobs.json').write_text(_h1k_json.dumps(jobs))
        env = dict(_h1k_os.environ)   # the main process's import path (RDKit, torch); np4ens goes first in the child
        env['PYTHONPATH'] = _h1k_os.pathsep.join([p for p in _h1k_sys.path if p and _h1k_os.path.isdir(p)]
                                                 + ([env['PYTHONPATH']] if env.get('PYTHONPATH') else []))
        r = _h1k_sp.run([_h1k_sys.executable, str(tdp / 'h1k_scorer.py'), str(bundle), str(tdp / 'jobs.json'),
                         str(test_path), str(tdp / 'out.json')], cwd=td, env=env, capture_output=True, text=True,
                        timeout=timeout)
        if r.returncode != 0:
            raise RuntimeError(f'np4ens scorer rc {r.returncode}: {r.stderr[-1500:]}')
        return _h1k_json.loads((tdp / 'out.json').read_text())


def _h1k_run(work, sub_path, jn4, test_path, bundle, timeout, write=True):
    t0 = _h1k_t.time()
    work, sub_path = _h1k_P(work), _h1k_P(sub_path)
    sub = _h1k_pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    assert list(sub.columns) == ['molecule_id', 'smiles'], list(sub.columns)
    test_ids = set(_h1k_pd.read_parquet(test_path, columns=['molecule_id']).molecule_id.astype(str))
    lib, has_ev, has_aa = _h1k_libmax(work)
    lists = {str(m): [t for t in s.split(';') if t] for m, s in zip(sub.molecule_id, sub.smiles)}
    active = [m for m, L in lists.items() if len(L) >= 3 and m in test_ids and lib.get(m, 0.0) < H1K_LIB_TAU]
    audit = dict(rule=dict(alpha_jn=H1K_ALPHA_JN, w_log=H1K_W_LOG, rrf_alpha=H1K_RRF_ALPHA, rrf_k=H1K_RRF_K,
                           lib_tau=H1K_LIB_TAU, top=H1K_TOP), molecules=len(lists), active=len(active),
                 shielded=sum(1 for m in lists if lib.get(m, 0.0) >= H1K_LIB_TAU), evidence_file=has_ev,
                 analog_audit=has_aa, jn4_sizes={k: len((jn4 or {}).get(k) or {}) for k, _ in H1K_JN4})
    if not active:
        audit['status'] = 'no active lists: unchanged'
        return audit
    jobs = {m: lists[m][:H1K_TOP] for m in sorted(active)}
    res = _h1k_score(bundle, jobs, test_path, timeout)
    scores = res['scores']
    audit.update(scored=len(scores), bad_spectra=res['bad_spectra'], spectra=res['spectra'], device=res['device'],
                 invalid_cands=sum(1 for v in scores.values() for x in v if x is None),
                 score_s=round(_h1k_t.time() - t0, 1))
    new, n_re, n_top5, n_jn = [], 0, 0, {}
    for m, s in zip(sub.molecule_id.astype(str), sub.smiles):
        L = lists[m]
        if m not in jobs or m not in scores:
            new.append(s)
            continue
        top = L[:H1K_TOP]
        assert len(scores[m]) == len(top)
        order, nj = _h1k_order(top, scores[m], {k: ((jn4 or {}).get(k) or {}).get(m) for k, _ in H1K_JN4})
        n_jn[nj] = n_jn.get(nj, 0) + 1
        re = [top[i] for i in order]
        if re != top:
            n_re += 1
            n_top5 += re[:5] != top[:5]
        new.append(';'.join(re + L[H1K_TOP:]))
    out = sub.copy()
    out['smiles'] = new
    for a, b in zip(sub.smiles, out.smiles):
        A, B = [t for t in a.split(';') if t], [t for t in b.split(';') if t]
        assert sorted(A) == sorted(B) and A[:1] == B[:1], 'KEEP1 / candidate set violated'
    assert out.molecule_id.tolist() == sub.molecule_id.tolist()
    audit.update(status='written' if write else 'dry', reranked=n_re, top5_changed=n_top5,
                 jn4_columns={str(k): v for k, v in sorted(n_jn.items())}, seconds=round(_h1k_t.time() - t0, 1))
    if write:
        tmp = sub_path.with_name('submission.h1k.tmp.csv')
        out.to_csv(tmp, index=False)
        assert _h1k_pd.read_csv(tmp, dtype=str, keep_default_na=False).equals(out), 'CSV round trip'
        _h1k_sh.copyfile(sub_path, work / 'submission_pre_h1k.csv')
        _h1k_os.replace(tmp, sub_path)
        (work / 'h1k_audit.json').write_text(_h1k_json.dumps(audit, indent=1, default=str))
    return audit


def _h1k_main():
    work = _h1k_P(str(globals().get('ROOT', '/kaggle/working')))
    rerun = bool(globals().get('IS_RERUN'))
    t0 = globals().get('NB_T0')
    el = (_h1k_t.time() - float(t0)) / 3600.0 if isinstance(t0, (int, float)) else 0.0
    if el > H1K_START_MAX_H:
        print(f'[h1k] skipped: session {el:.2f} h > {H1K_START_MAX_H} h; submission.csv unchanged', flush=True)
        return
    timeout = max(60.0, min(H1K_TIMEOUT_S, (H1K_END_H - el) * 3600.0))
    try:
        comp = _h1k_P(str(globals().get('COMP', '/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra')))
        aud = _h1k_run(work, work / 'submission.csv', globals().get('_E160_JN4_CACHE'), comp / 'test.parquet',
                       _h1k_bundle(), timeout)
        print('[h1k] ' + _h1k_json.dumps(aud, default=str), flush=True)
    except Exception as ex:
        import traceback
        traceback.print_exc()
        if not rerun:
            raise
        print(f'[h1k] failed in the scoring rerun ({type(ex).__name__}): submission.csv kept', flush=True)


if H1K_ON and not globals().get('H1K_SELFTEST'):
    _h1k_main()
'''

CHECK_CELL = r'''
# ===== ours (H1 KEEP1, scripts/make_h1_keep1.py): KEEP1 preflight =====
# Fast commit only (inert when RUN_PIPELINE: the scoring rerun and a smoke commit skip it). The gate in the next
# cell skips every later cell in a fast commit, so the KEEP1 cell first runs in the scoring rerun. Here its exact
# text (embedded below, asserted equal by the builder) is executed with H1K_SELFTEST set, so it only defines; then
# its own _h1k_run runs end to end on a synthetic submission of three visible test molecules in a temporary
# directory: np4ens files and sha256, the np4ens subprocess on the real test spectra, the fusion, KEEP1 and the CSV
# round trip. Stage 0 (materialise_sources, which the gate runs next anyway) goes first, so the official RDKit wheel
# is installed as in the rerun. Any failure raises: the fast commit ends ERROR. The working files are not touched.
if not RUN_PIPELINE:
    import tempfile as _h1c_tf, json as _h1c_json
    materialise_sources()
    _h1c_g = dict(globals())
    _h1c_g['H1K_SELFTEST'] = True
    _h1c_g.pop('_E160_JN4_CACHE', None)
    exec(compile(__KEEP1__, 'h1-keep1', 'exec'), _h1c_g)
    _h1c_ids = sorted(set(pd.read_parquet(COMP / 'test.parquet', columns=['molecule_id']).molecule_id.astype(str)))[:3]
    _h1c_c = ['CCO', 'CC(=O)O', 'c1ccccc1O', 'CCN', 'OCC(O)CO', 'not_a_smiles', 'CC(C)O']
    with _h1c_tf.TemporaryDirectory(prefix='h1c_') as _h1c_td:
        _h1c_w = Path(_h1c_td)
        pd.DataFrame({'molecule_id': _h1c_ids, 'smiles': ';'.join(_h1c_c)}).to_csv(_h1c_w / 'submission.csv', index=False)
        _h1c_jn = {k: {m: {s: float(len(s) * (j + 1) % 7) for s in _h1c_c} for m in _h1c_ids} for j, (k, _) in
                   enumerate(_h1c_g['H1K_JN4'])}
        _h1c_a = _h1c_g['_h1k_run'](_h1c_w, _h1c_w / 'submission.csv', _h1c_jn, COMP / 'test.parquet',
                                    _h1c_g['_h1k_bundle'](), 900.0)
        _h1c_s = pd.read_csv(_h1c_w / 'submission.csv', dtype=str, keep_default_na=False)
        assert _h1c_a['status'] == 'written' and _h1c_a['scored'] == 3 and _h1c_a['invalid_cands'] == 3, _h1c_a
        assert all(x.split(';')[0] == 'CCO' and sorted(x.split(';')) == sorted(_h1c_c) for x in _h1c_s.smiles)
        assert (_h1c_w / 'submission_pre_h1k.csv').is_file() and (_h1c_w / 'h1k_audit.json').is_file()
    print('[h1] KEEP1 preflight ok: ' + _h1c_json.dumps(_h1c_a, default=str), flush=True)
    del _h1c_g
'''


def _src(c: dict) -> str:
    return mr._src(c)


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def keep1_text() -> str:
    out = KEEP1_CELL.replace("__SHA__", repr(NP4ENS_SHA)).replace("__SCORER__", repr(SCORER.strip("\n") + "\n"))
    compile(out, KEEP1_ID, "exec")
    return out.strip("\n") + "\n"


def check_text() -> str:
    out = CHECK_CELL.replace("__KEEP1__", repr(keep1_text()))
    compile(out, CHECK_ID, "exec")
    return out.strip("\n") + "\n"


def base_notebook(base: str) -> dict:
    b = BASES[base]
    nb = _load(b["nb"])
    assert mr.code_sha(nb) == b["code_sha"], f"{base}: code sha256 {mr.code_sha(nb)[:16]} != pinned"
    return nb


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb = json.loads(json.dumps(base_notebook(a["base"])))
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.index(SWAP_ID) + 1 == ids.index(DEDUP_ID), "swap -> dedup order"
    nb["cells"].insert(ids.index(SWAP_ID) + 1, mr._code(keep1_text(), KEEP1_ID))
    ids = [c.get("id") for c in nb["cells"]]
    nb["cells"].insert(ids.index(mfa.GATE_ID), mr._code(check_text(), CHECK_ID))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    ids = [c.get("id") for c in nb["cells"]]
    nb["metadata"]["h1_keep1"] = {"arm": arm, "slug": a["slug"], "base": BASES[a["base"]]["name"],
                                  "base_code_sha256": BASES[a["base"]]["code_sha"], "np4ens": f"{NP4ENS_DS} v5",
                                  "keep1_sha16": hashlib.sha256(keep1_text().encode()).hexdigest()[:16],
                                  "keep1_index": ids.index(KEEP1_ID), "check_index": ids.index(CHECK_ID),
                                  "git": mr._git_commit()}
    return nb


def write(arm: str) -> Path:
    nb = build(arm)
    for t in (KEEP1_CELL, CHECK_CELL, SCORER):
        for bad in ("—", "/home/", "/root/", "src_mask", "pc_src"):
            assert bad not in t, bad
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - 8192, f"{arm}: {n} bytes, Kaggle's source limit is {SOURCE_LIMIT}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(path)}: {len(nb['cells'])} cells, KEEP1 at {nb['metadata']['h1_keep1']['keep1_index']}, "
           f"preflight at {nb['metadata']['h1_keep1']['check_index']}, code sha256 {mr.code_sha(nb)[:16]}, {n} bytes")
    return path


def notebook_of(arm: str) -> dict:
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    return _load(path) if path.is_file() else build(arm)


# --- structural proof ------------------------------------------------------------------------------------------------

def _keep1_guard_ok(src: str) -> None:
    """The KEEP1 cell's only top-level statements that run anything: the bridge ``if`` and the final run guard."""
    tree = ast.parse(src)
    runs = [st for st in tree.body if not isinstance(st, (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef,
                                                          ast.Expr))]
    assert len(runs) == 2 and all(isinstance(st, ast.If) for st in runs), [ast.dump(s)[:80] for s in runs]
    assert all(not isinstance(st, ast.Expr) or isinstance(st.value, ast.Constant) for st in tree.body)
    assert ast.unparse(runs[-1].test) == "H1K_ON and (not globals().get('H1K_SELFTEST'))", ast.unparse(runs[-1].test)


def diff_report(arm: str, nb: dict | None = None) -> dict:
    nb = nb if nb is not None else notebook_of(arm)
    base = base_notebook(ARMS[arm]["base"])
    bb = {c.get("id"): c for c in base["cells"]}
    ids = [c.get("id") for c in nb["cells"]]
    assert [i for i in ids if i not in (KEEP1_ID, CHECK_ID)] == [c.get("id") for c in base["cells"]]
    assert ids.index(SWAP_ID) + 1 == ids.index(KEEP1_ID) == ids.index(DEDUP_ID) - 1
    assert ids.index(CHECK_ID) + 1 == ids.index(mfa.GATE_ID)
    for c in nb["cells"]:
        cid = c.get("id")
        if cid == KEEP1_ID:
            assert _src(c) == keep1_text()
            _keep1_guard_ok(_src(c))
        elif cid == CHECK_ID:
            assert _src(c) == check_text()
            mfa._gate_is_inert(_src(c))
        else:
            assert c == bb[cid], f"{cid} differs from the base"
    bare = lambda n: sorted(r.split(": ", 1)[1] for r in mfa.commit_mode_reads(n))  # noqa: E731 (layer names shift)
    reads = bare(nb)
    assert reads == bare(base), "COMMIT_MODE readers changed"
    return {"cells": len(nb["cells"]), "added": [KEEP1_ID, CHECK_ID], "keep1_index": ids.index(KEEP1_ID),
            "check_index": ids.index(CHECK_ID), "base_cells_equal": len(base["cells"]),
            "code_sha16": mr.code_sha(nb)[:16]}


def cell_globals() -> dict:
    """The KEEP1 cell's definitions (executed with H1K_SELFTEST: nothing runs). Our own code only."""
    g = {"H1K_SELFTEST": True}
    exec(compile(keep1_text(), KEEP1_ID, "exec"), g)
    return g


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"diff": diff_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    pre = [x for x in mfa.fast_prefix(nb) if x[0] != CHECK_ID]
    assert pre == mfa.fast_prefix(base_notebook(ARMS[arm]["base"])), "fast prefix differs from the base"
    rep["fast_prefix"] = f"{len(pre)} cells = base, + {CHECK_ID}"
    return rep


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    a = ARMS[arm]
    nb = _load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    diff_report(arm, nb)
    _, meta = mr.fork_notebook()
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50 and slug in OWN
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]) + [NP4ENS_DS],
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [], "categoryIds": [],
            "dockerImage": meta["dockerImage"]}
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    d = mfa._save(_body(arm, own, cpu=True))
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mfa._metadata(own, slug)
    return 0


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mfa.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    a.retry_gpu_s = getattr(a, "retry_gpu_s", 3600.0)
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 15\n")
    d = mfa._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mfa._metadata(own, slug)
    return 0


def delete_own(own: str, slug: str) -> None:
    assert slug in OWN, slug
    kc.rpc("kernels.KernelsApiService", "DeleteKernel", {"userName": own, "kernelSlug": slug})
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass
    kc.say(f"deleted own kernel {own}/{slug}")


def status(own: str, slug: str) -> tuple[str, str]:
    assert slug in OWN
    return kc.kernel_status(own, slug)


def fetch(own: str, slug: str, tag: str) -> Path:
    assert slug in OWN
    mfa.OWN.add(slug)   # make_fast.fetch refuses slugs it does not know; ours are checked above
    dest = mfa.fetch(own, slug, tag)
    for ln in (dest / f"{slug}.log.txt").read_text().splitlines():
        if "[h1]" in ln or "Traceback" in ln:
            kc.say("  " + ln[:1500])
    if not slug.startswith("h1-cpu"):
        try:
            (LEASE_DIR / slug).unlink()
        except FileNotFoundError:
            pass
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "cpu-push", "push", "status", "fetch", "cpu-fetch", "delete"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--owner", default=None)
    p.add_argument("--min-gpu-h", type=float, default=0.25)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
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
                    kc.say(f"{s}: {status(own, s)}")
                except kc.KaggleError as exc:
                    kc.say(f"{s}: {exc}")
        return 0
    if len(arms) != 1:
        p.error(f"{a.cmd} needs one --arm")
    arm = arms[0]
    if a.cmd == "push":
        return push(arm, own, a)
    if a.cmd == "delete":
        delete_own(own, ARMS[arm]["cpu_slug" if a.cpu else "slug"])
        return 0
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
