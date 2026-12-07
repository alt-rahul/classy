# ===== Ours (W2 HJ-RRF): two public fold-honest learned scorers + reciprocal-rank fusion over the final lists =====
# Source: scripts/hj_cell.py, inlined verbatim into the notebook by scripts/make_hjrrf.py (settings above, call below).
#
# The rank-3 team's recipe (docs/FABLE_INTEL_1207.md 3.1): final order by
#     s = W_BASE/(K + base_pos) + W_dreams/(K + r_dreams) + W_fwd/(K + r_fwd),   K = 10,
# ungated, rank 1 included. The two learned scorers are hukumjailer's public kernel outputs (trainers public in the
# same kernels, train.parquet only, no NIST rows; docs/W2_HJ_RRF.md):
#   dreams: DreaMS + 4-layer GINE dual encoder, fold 0 and fold 1 models ('dg0', 'dg1'); score per candidate =
#           mean over the molecule's spectra of cos(z_spec, z_mol) / temperature + fp_weight * fp-head agreement
#           (their phase-4 ranking score);
#   fwd:    all-adduct forward MS/MS simulator (fragment + neutral-loss grids), fold 0 and fold 1 ('fw0', 'fw1');
#           score = mean over spectra of the 0.5 * (0.7 entropy + 0.3 cosine) fragment + neutral-loss similarity.
# The inference code below follows hukumjailer's run_phase4_oof.py (score_dreams_gine_pool, score_forward_ms2_pool);
# their model classes are imported from the mounted kernel outputs after a sha256 check of every source file.
#
# Per list and family: z of each model's scores over the list's candidates, family score = mean of the available z,
# ranked 1..m (ties by base order), unscored candidates at the median rank (m + 1) / 2; a family with fewer than 2
# scored candidates is inactive (constant term). Rank-1 policies:
#   'free'  : sort by s (the recipe, ungated);
#   'agree' : ranks 2..n sorted by s; the leader changes only when s's new leader is first in BOTH active families;
#   'mlock' : 'free', but rank 1 is kept (ranks 2..n by s) where the fork's top-1 margin >= a threshold: with
#             HJ_MLOCK_Q (quantile mode, preferred) the q-quantile of the margins of the lists eligible in THIS run,
#             computed at runtime (q 0.5: the upper half locked); else the absolute HJ_MLOCK_THR. Margin = mean over
#             the fork's six e160 scorers (sanpier's _C2_E160_STATE export: v10, v9, cp, v11, ice, gl) of
#             z(rank 1) - z(rank 2) within the list (0 where no scorer scores both). Needs that export; else fails
#             closed. submission_hj_mlock.csv is written whenever the export and a threshold or quantile exist.
# External families (HJ_EXT_MODELS: model key -> (scorer name, output tag), scorer passed as ext_scorers=): the
# GLACIER-ft family 'glft' = W1's _w1_glft_score (scripts/make_glft.py glft_scorer_cell, a separate notebook cell: the
# fork's own gl_runner.py via gl_fuse.run_gl with --ckpt, checkpoints glacier_timstof.pt fold 0 -> 'gf0' and
# glacier_timstof_fold1.pt fold 1 -> 'gf1', family = mean z of both as for dg0 + dg1). Run after the in-process
# models, under its own deadline (HJ_EXT_BUDGET_S, never past HJ_SESSION_END_S). Families in HJ_OPTIONAL_FAMILIES
# have no cover floor: a scorer that is missing, raises or runs out of time in the scoring rerun only drops its
# models, so each list falls back to the other families (DreaMS-only); in the commit run it raises (exercise).
# Union lock (HJ_MLOCK_V109, default off): 'mlock' also keeps rank 1 where the fork's v10 AND v9 both score the
# list's rank 1 highest among its candidates (ties to the earlier position; a scorer with < 2 scored candidates does
# not agree); the quantile is unchanged (still over every eligible list's margin).
# Groups: 'lib' (library_max >= HJ_LIB_TAU) never touched, unless HJ_LIB_TAIL (default off): then a library list of
# 2-25 entries keeps its rank 1 and gets ranks 2..n by s (every policy; scored with the other lists, outside the
# cover, margin and quantile computations); every other list (weak included) follows the policy.
# Fail-closed: any exception, missing model or spectra, budget or session guard keeps submission.csv byte for byte.
# The commit run (12 smoke lists, all library hits) lifts the library guard when HJ_COMMIT_EXERCISE so the whole
# path runs, and raises on any failure; the scoring rerun never raises and never exercises.
import hashlib as _hj_hashlib
import json as _hj_json
import math as _hj_math
import os as _hj_os
import shutil as _hj_shutil
import sys as _hj_sys
import time as _hj_time

HJ_DEFAULTS = {
    'HJ_MODE': 'free',
    'HJ_K': 10.0,
    'HJ_W_BASE': 1.0,
    'HJ_W': {'dreams': 1.0, 'fwd': 1.0},
    'HJ_FAMILIES': (('dreams', ('dg0', 'dg1')), ('fwd', ('fw0', 'fw1'))),
    'HJ_MODEL_DIRS': {'dg0': 'dreams_gine_scorer', 'dg1': 'dreams_gine_fold1_scorer',
                      'fw0': 'forward_ms2_fold0_scorer', 'fw1': 'forward_ms2_fold1_scorer'},
    'HJ_MIN_FAMILY_COVER': 0.5,
    'HJ_LIB_TAU': 0.825,
    'HJ_MAX_SPECTRA': 6,
    'HJ_POS_MZ_SHIFT': 0.0,
    'HJ_BUDGET_S': 1800.0,
    'HJ_SESSION_END_S': 8.6 * 3600,
    'HJ_COMMIT_EXERCISE': True,
    'HJ_DEVICE': 'auto',
    'HJ_MLOCK_THR': None,
    'HJ_MLOCK_Q': None,
    'HJ_EXT_MODELS': {'gf0': ('glft', 'gl_ft0'), 'gf1': ('glft', 'gl_ft')},
    'HJ_OPTIONAL_FAMILIES': ('glft',),
    'HJ_EXT_BUDGET_S': 1500.0,
    'HJ_LIB_TAIL': False,
    'HJ_MLOCK_V109': False,
}
_HJ_FORK_KEYS = {'v10': '_v10_out', 'v9': '_v9_out', 'cp': '_cp_out', 'v11': '_v11_out', 'ice': '_ice_out',
                 'gl': '_gl_out'}
# sha256 of the hukumjailer sources read for this cell (kernel outputs casmi26-dreams-gine-fold0 v2 / fold1 v4,
# casmi26-forward-ms2-alladduct-fold0 v4 / fold1 v3); config.json per model directory.
_HJ_CODE_PINS = {
    'dreams_backbone.py': 'dc71d73817ee64a7d1a66ba9fd2af5820d23a3066570bc2ca74ae5b4195937cd',
    'dreams_gine_model.py': '7101916432bf10280b5958621fc837013ab49e6e002bc4a127d4cbbd814ee6df',
    'gine_encoder.py': '8847b056af5c926828ea1c1b12ad3cbf45184524f782e23d157be3ef70c66500',
    'forward_ms2_model.py': 'fe9f099afaea877629e40d3c13e4e11376148072783af5565fb35844b3980a1f',
}
_HJ_CFG_PINS = {
    'dg0': 'fe3e9964b25f9084617b490145b1341134b40297aa0757ea8f549ee8a0f86211',
    'dg1': '00e0d738d58cb44eefb5e57c7495ac604c0293cfdf6dabb2f82dc14175e296a1',
    'fw0': 'da5b5c390e6e72295417a72695e09dc5d7f82e9272308840182ead2fb58507b8',
    'fw1': '4ffc809c22a1f146894f7e66b97cb0234689002b638bb655af43c81a8fe5416c',
}
_HJ_DREAMS_ADDUCTS = [
    "[M+H]+", "[M-H]-", "[M+Na]+", "[M+CH2O2-H]-", "[M+NH4]+", "[M+K]+",
    "[M+Cl]-", "[M-H2O+H]+", "[M-2H2O+H]+", "[M]+", "[M]-", "[2M+H]+",
    "[2M-H]-", "[M+CH3OH+H]+", "[M+FA-H]-", "[M+Ac-H]-", "unknown",
]


class _HJFail(Exception):
    """A fail-closed condition (the lists stay as they are)."""


def _hj_num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if _hj_math.isfinite(x) else None


def _hj_sha_file(path):
    h = _hj_hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# --- fusion (pure python; tested offline) --------------------------------------------------------------------

def _hj_zscores(cands, d):
    """z of each candidate's score within the list (population sd), None where missing; all None when fewer than
    2 finite scores or sd < 1e-9."""
    d = d if isinstance(d, dict) else {}
    vals = [_hj_num(d.get(s)) for s in cands]
    ok = [v for v in vals if v is not None]
    if len(ok) < 2:
        return [None] * len(cands)
    mu = sum(ok) / len(ok)
    sd = _hj_math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok))
    if sd < 1e-9:
        return [None] * len(cands)
    return [None if v is None else (v - mu) / sd for v in vals]


def _hj_family_ranks(cands, dicts):
    """Ranks 1..m by the mean available z (ties by base order), the unscored at (m + 1) / 2; None if m < 2."""
    zs = [_hj_zscores(cands, d) for d in dicts]
    fam = []
    for i in range(len(cands)):
        v = [z[i] for z in zs if z[i] is not None]
        fam.append(sum(v) / len(v) if v else None)
    have = sorted((i for i in range(len(cands)) if fam[i] is not None), key=lambda i: (-fam[i], i))
    m = len(have)
    if m < 2:
        return None
    ranks = [(m + 1) / 2.0] * len(cands)
    for r, i in enumerate(have, 1):
        ranks[i] = float(r)
    return ranks


def _hj_fuse(n, fam_ranks, fam_w, k, w_base):
    """s_i = w_base/(k + pos_i) + sum over active families of w_f/(k + r_f,i), pos 1-based."""
    s = [w_base / (k + i + 1) for i in range(n)]
    for ranks, w in zip(fam_ranks, fam_w):
        if ranks is None:
            continue
        for i in range(n):
            s[i] += w / (k + ranks[i])
    return s


def _hj_orders(n, fam_ranks, fam_w, k, w_base):
    """(order_free, order_agree): indices into the base list. 'agree' keeps rank 1 unless the free order's new
    leader is ranked first by every family and every family is active."""
    s = _hj_fuse(n, fam_ranks, fam_w, k, w_base)
    free = sorted(range(n), key=lambda i: (-s[i], i))
    c = free[0]
    ok = (c != 0 and len(fam_ranks) > 0 and all(r is not None for r in fam_ranks)
          and all(r[c] == 1.0 for r in fam_ranks))
    lead = c if ok else 0
    agree = [lead] + sorted((i for i in range(n) if i != lead), key=lambda i: (-s[i], i))
    return free, agree


def _hj_fork_margin(cands, mid, fork_scores):
    """Mean over the fork's scorers of z(rank 1) - z(rank 2) within the list; 0.0 when no scorer scores both."""
    if len(cands) < 2:
        return float('inf')
    gaps = []
    for nm in sorted(fork_scores or {}):
        z = _hj_zscores(cands, ((fork_scores or {}).get(nm) or {}).get(mid))
        if z[0] is not None and z[1] is not None:
            gaps.append(z[0] - z[1])
    return sum(gaps) / len(gaps) if gaps else 0.0


def _hj_v109_agree(cands, mid, fork_scores):
    """True when the fork's v10 and v9 both score the list's rank 1 highest (ties: the earlier position); a scorer
    with fewer than 2 scored candidates does not agree. Shared with scripts/eval_stack_hj.py."""
    for nm in ('v10', 'v9'):
        d = ((fork_scores or {}).get(nm) or {}).get(mid) or {}
        v = [(x, -i) for i, c in enumerate(cands) if (x := _hj_num(d.get(c))) is not None]
        if len(v) < 2 or max(v)[1] != 0:
            return False
    return True


def _hj_quantile(vals, q):
    """q-quantile of the finite values, linear interpolation (numpy's default); None when empty. Shared with
    scripts/eval_bank_hj.py."""
    v = sorted(x for x in vals if x is not None and _hj_math.isfinite(x))
    if not v:
        return None
    pos = min(1.0, max(0.0, float(q))) * (len(v) - 1)
    lo = int(_hj_math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (pos - lo) * (v[hi] - v[lo])


def _hj_fork_scores(state):
    """The six e160 scorer dicts (molecule_id -> {smiles: score}) from sanpier's export, or None."""
    if not isinstance(state, dict):
        return None
    out = {k: state.get(v) for k, v in _HJ_FORK_KEYS.items() if isinstance(state.get(v), dict) and state.get(v)}
    return out or None


def _hj_list(cands, mid, scores, families, fam_w, k, w_base):
    """Both reorderings of one list. scores: model -> molecule_id -> {smiles: score}."""
    fam_ranks = [_hj_family_ranks(cands, [(scores.get(nm) or {}).get(mid) for nm in names]) for _, names in families]
    active = sum(r is not None for r in fam_ranks)
    info = {'active': active}
    if active == 0 or len(cands) < 2:
        return list(cands), list(cands), info
    free, agree = _hj_orders(len(cands), fam_ranks, fam_w, k, w_base)
    info['free_from'] = free[0] + 1
    info['agree_from'] = agree[0] + 1
    return [cands[i] for i in free], [cands[i] for i in agree], info


# --- hukumjailer scorers (run inside the Kaggle kernel only) ---------------------------------------------------

def _hj_model_dirs(cfg, input_root='/kaggle/input'):
    """model key -> directory holding final_model.pt with the pinned config.json and pinned sources."""
    import glob as _g
    out = {}
    for key, dname in sorted(cfg['HJ_MODEL_DIRS'].items()):
        hits = []
        for depth in range(0, 5):
            pat = _hj_os.path.join(input_root, *(['*'] * depth), dname, 'final_model.pt')
            hits.extend(_g.glob(pat))
        for p in sorted(set(hits), key=lambda x: (0 if 'hukumjailer' in x else 1, len(x), x)):
            d = _hj_os.path.dirname(p)
            cj = _hj_os.path.join(d, 'config.json')
            if not _hj_os.path.isfile(cj) or _hj_sha_file(cj) != _HJ_CFG_PINS[key]:
                continue
            bad = [f for f, h in _HJ_CODE_PINS.items()
                   if _hj_os.path.isfile(_hj_os.path.join(d, f)) and _hj_sha_file(_hj_os.path.join(d, f)) != h]
            if bad:
                continue
            out[key] = d
            break
    return out


def _hj_needed_modules(dirs):
    """The model sources the found models need: gine_encoder always, the DreaMS pair for 'dg*', forward-MS2 for 'fw*'."""
    need = ['gine_encoder']
    if any(str(k).startswith('dg') for k in dirs):
        need += ['dreams_backbone', 'dreams_gine_model']
    if any(str(k).startswith('fw') for k in dirs):
        need += ['forward_ms2_model']
    return need


def _hj_import(dirs, work):
    """Copy the pinned sources the models in ``dirs`` need into work/hj_code and import them (_hj_needed_modules).
    Fails closed if any is missing, mismatched or shadowed by a different module."""
    import importlib
    code = _hj_os.path.join(work, 'hj_code')
    _hj_os.makedirs(code, exist_ok=True)
    need = _hj_needed_modules(dirs)
    for fname, h in _HJ_CODE_PINS.items():
        if fname[:-3] not in need:
            continue
        src = next((_hj_os.path.join(d, fname) for _, d in sorted(dirs.items())
                    if _hj_os.path.isfile(_hj_os.path.join(d, fname))), None)
        if src is None:
            raise _HJFail(f'source {fname} not found in the model directories')
        dst = _hj_os.path.join(code, fname)
        _hj_shutil.copyfile(src, dst)
        if _hj_sha_file(dst) != h:
            raise _HJFail(f'source {fname} sha256 mismatch')
    mods = {}
    _hj_sys.path.insert(0, code)
    try:
        for name in need:
            m0 = _hj_sys.modules.get(name)
            if m0 is not None:   # imported before (an earlier call): reuse only if it is the pinned source
                f0 = getattr(m0, '__file__', '') or ''
                if not (f0 and _hj_os.path.isfile(f0) and _hj_sha_file(f0) == _HJ_CODE_PINS[name + '.py']):
                    raise _HJFail(f'module name {name} already taken by {f0 or "?"}')
                mods[name] = m0
                continue
            mods[name] = importlib.import_module(name)
    finally:
        while code in _hj_sys.path:
            _hj_sys.path.remove(code)
    return mods


def _hj_parse_ce(ce):
    try:
        if hasattr(ce, '__len__') and not isinstance(ce, (str, bytes)):
            arr = [float(v) for v in ce if v is not None and _hj_math.isfinite(float(v))]
            return float(sum(arr) / len(arr)) if arr else 0.0
        v = float(ce)
        return v if (_hj_math.isfinite(v) and v > 0) else 0.0
    except (TypeError, ValueError):
        return 0.0


def _hj_query_spectra(test_path, mids, cfg):
    """molecule_id -> up to HJ_MAX_SPECTRA spectrum dicts (highest base peak first), from the test file."""
    import numpy as np
    import pandas as pd
    cols = ['molecule_id', 'spectrum_id', 'ms2_mzs', 'ms2_normalized_intensities', 'base_peak_intensity', 'adduct',
            'ionization_mode', 'instrument_type', 'precursor_mz', 'collision_energy_ev']
    te = pd.read_parquet(test_path, columns=cols)
    te = te[te.molecule_id.astype(str).isin(set(mids))].copy()
    te['_bp'] = pd.to_numeric(te.base_peak_intensity, errors='coerce').fillna(0.0)
    te = te.sort_values(['molecule_id', '_bp', 'spectrum_id'], ascending=[True, False, True], kind='mergesort')
    shift = float(cfg['HJ_POS_MZ_SHIFT'])
    out = {}
    for r in te.itertuples(index=False):
        mid = str(r.molecule_id)
        lst = out.setdefault(mid, [])
        if len(lst) >= int(cfg['HJ_MAX_SPECTRA']):
            continue
        pmz = _hj_num(r.precursor_mz)
        if pmz is None or pmz <= 50.0:
            continue
        is_pos = str(r.ionization_mode).strip().lower() in ('positive', 'pos', '+', '1')
        mz = np.asarray(r.ms2_mzs, dtype=np.float64)
        if is_pos and shift:
            mz = mz + shift
        lst.append({'mz': mz, 'it': np.asarray(r.ms2_normalized_intensities, dtype=np.float64), 'prec': pmz,
                    'adduct': str(r.adduct).strip(), 'is_pos': is_pos, 'ce_scalar': _hj_parse_ce(r.collision_energy_ev),
                    'is_timstof': 1.0 if 'tims' in str(r.instrument_type).lower() else 0.0})
    return {m: v for m, v in out.items() if v}


def _hj_featurize(uniq, ge):
    """hukumjailer's build_shared_mol_featurization: 4,263-dim count multi-FP + 2D GINE graph per SMILES."""
    import numpy as np
    from rdkit import Chem, RDLogger
    from rdkit.Chem import MACCSkeys, rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    g_m2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    g_m3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=1024)
    g_rk = rdFingerprintGenerator.GetRDKitFPGenerator(maxPath=6, fpSize=1024)
    n = len(uniq)
    fp = np.zeros((n, 4263), dtype=np.uint8)
    graphs = [None] * n
    smi_to_i = {}
    for i, s in enumerate(uniq):
        try:
            m = Chem.MolFromSmiles(s)
            if m is None:
                continue
            fp[i, :2048] = np.clip(g_m2.GetCountFingerprintAsNumPy(m), 0, 255).astype(np.uint8)
            fp[i, 2048:3072] = np.clip(g_m3.GetCountFingerprintAsNumPy(m), 0, 255).astype(np.uint8)
            fp[i, 3072:4096] = g_rk.GetFingerprintAsNumPy(m).astype(np.uint8)
            mc = np.frombuffer(MACCSkeys.GenMACCSKeys(m).ToBitString().encode('ascii'), dtype=np.uint8) - 48
            fp[i, 4096:4263] = mc[:167]
            graphs[i] = ge.smiles_to_graph_arrays(s)
            smi_to_i[s] = i
        except Exception:  # noqa: BLE001 - an unparseable candidate stays unscored
            continue
    return fp, graphs, smi_to_i


def _hj_dreams_peaks(mzs, its, prec, n_peaks, prec_intens):
    """hukumjailer's encode_dreams_peaks (mz_shift 0: the hidden test is electron-mass corrected)."""
    import numpy as np
    mz = np.asarray(mzs, dtype=np.float32).reshape(-1)
    it = np.asarray(its, dtype=np.float32).reshape(-1)
    ok = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0)
    mz, it = mz[ok], it[ok]
    if len(mz) < 3:
        return None
    if len(mz) > n_peaks:
        ix = np.argpartition(-it, n_peaks)[:n_peaks]
        ix = ix[np.argsort(mz[ix])]
        mz, it = mz[ix], it[ix]
    else:
        ix = np.argsort(mz)
        mz, it = mz[ix], it[ix]
    pmz = max(float(prec), 1.0)
    mz = np.clip(mz, 1e-3, 2000.0)
    it_n = np.clip(it / max(float(it.max()), 1e-12), 0.0, 1.0)
    out = np.zeros((n_peaks + 1, 2), dtype=np.float32)
    out[0, 0] = min(pmz, 2000.0)
    out[0, 1] = float(prec_intens)
    out[1:1 + len(mz), 0] = mz
    out[1:1 + len(mz), 1] = it_n
    return out


def _hj_load(model_cls, d, cfg_m, device, torch):
    net = model_cls(cfg_m).to(device)
    ck = torch.load(_hj_os.path.join(d, 'final_model.pt'), map_location=device, weights_only=True)
    sd = ck['state_dict'] if isinstance(ck, dict) and 'state_dict' in ck else ck
    net.load_state_dict({k: (v.float() if v.is_floating_point() else v) for k, v in sd.items()}, strict=True)
    net.eval()
    return net, ck


def _hj_score_dreams(d, mods, lists, specs, feats, device, deadline):
    """mid -> {smiles: c_mol / temperature + fp_score_weight * c_aux}, averaged over the molecule's spectra."""
    import numpy as np
    import torch
    fp, graphs, smi_to_i = feats
    ge, dgm = mods['gine_encoder'], mods['dreams_gine_model']
    cfg_m = _hj_json.load(open(_hj_os.path.join(d, 'config.json')))
    net, ck = _hj_load(dgm.DreaMSGINEDualEncoder, d, cfg_m, device, torch)
    dim = int(cfg_m['embedding'])
    amp = device.type == 'cuda'
    idx_all = sorted(smi_to_i.values())
    Z = np.zeros((len(fp), dim), dtype=np.float32)
    with torch.inference_mode():
        for st in range(0, len(idx_all), 256):
            if _hj_time.time() > deadline:
                raise _HJFail('budget (dreams molecules)')
            ch = idx_all[st:st + 256]
            ft = torch.as_tensor(fp[ch], device=device, dtype=torch.float32)
            gb = ge.pack_graph_batch([graphs[i] for i in ch], device)
            with torch.amp.autocast('cuda', dtype=torch.float16, enabled=amp):
                zm, _, _ = net.encode_molecules_parts(ft, graph_batch=gb)
            Z[ch] = zm.float().cpu().numpy()
    n_pk, p_int = int(cfg_m.get('n_peaks', 60)), float(cfg_m.get('prec_intens', 1.1))
    nbits, temp = float(cfg_m['fp_bits']), float(cfg_m.get('temperature', 0.07))
    fpw = float(cfg_m.get('fp_score_weight', 0.036))
    adid = {a: i for i, a in enumerate(_HJ_DREAMS_ADDUCTS[:-1])}
    out = {}
    with torch.inference_mode():
        for mid, cands in sorted(lists.items()):
            if _hj_time.time() > deadline:
                raise _HJFail('budget (dreams spectra)')
            xs, ms, ads = [], [], []
            for sp in specs.get(mid, []):
                arr = _hj_dreams_peaks(sp['mz'], sp['it'], sp['prec'], n_pk, p_int)
                if arr is None:
                    continue
                cev = float(min(max(sp['ce_scalar'], 0.0), 500.0))
                xs.append(arr)
                ms.append(np.array([float(arr[0, 0]) / 1000.0, cev / 100.0, 1.0 if sp['is_pos'] else -1.0,
                                    sp['is_timstof']], dtype=np.float32))
                ads.append(adid.get(sp['adduct'], len(_HJ_DREAMS_ADDUCTS) - 1))
            vs = [s for s in dict.fromkeys(cands) if s in smi_to_i]
            if not xs or not vs:
                continue
            xt = torch.as_tensor(np.stack(xs), device=device, dtype=torch.float32)
            mt = torch.as_tensor(np.stack(ms), device=device, dtype=torch.float32)
            at = torch.as_tensor(ads, device=device, dtype=torch.long)
            with torch.amp.autocast('cuda', dtype=torch.float16, enabled=amp):
                zs, pl = net.encode_spectra(xt, mt, at)
            zs_np, pl_np = zs.float().cpu().numpy(), pl.float().cpu().numpy()
            idx = [smi_to_i[s] for s in vs]
            c_mol = (zs_np @ Z[idx].T).mean(axis=0)
            fb = (fp[idx] > 0).astype(np.float32)
            c_aux = (pl_np @ fb.T).mean(axis=0) / nbits
            sc = c_mol / temp + fpw * c_aux
            out[mid] = {s: float(sc[j]) for j, s in enumerate(vs) if _hj_math.isfinite(float(sc[j]))}
    del net, ck
    return out


def _hj_score_fwd(d, mods, lists, specs, feats, device, deadline):
    """mid -> {smiles: mean over spectra of 0.5*(0.7 ent + 0.3 cos)_frag + 0.5*(0.7 ent + 0.3 cos)_nl}."""
    import numpy as np
    import torch
    fp, graphs, smi_to_i = feats
    ge, fms2 = mods['gine_encoder'], mods['forward_ms2_model']
    ck = torch.load(_hj_os.path.join(d, 'final_model.pt'), map_location=device, weights_only=True)
    cfg_m = ck.get('cfg') if isinstance(ck, dict) and isinstance(ck.get('cfg'), dict) else \
        _hj_json.load(open(_hj_os.path.join(d, 'config.json')))
    del ck
    net, ck = _hj_load(fms2.ForwardMS2DualGridGINE, d, cfg_m, device, torch)
    amp = device.type == 'cuda'
    idx_all = sorted(smi_to_i.values())
    Z = np.zeros((len(fp), int(cfg_m.get('mol_dim', 512))), dtype=np.float32)
    with torch.inference_mode():
        for st in range(0, len(idx_all), 256):
            if _hj_time.time() > deadline:
                raise _HJFail('budget (fwd molecules)')
            ch = idx_all[st:st + 256]
            ft = torch.as_tensor(fp[ch], device=device, dtype=torch.float32)
            gb = ge.pack_graph_batch([graphs[i] for i in ch], device)
            with torch.amp.autocast('cuda', dtype=torch.float16, enabled=amp):
                Z[ch] = net.encode_molecules(ft, gb).float().cpu().numpy()
    out = {}
    with torch.inference_mode():
        for mid, cands in sorted(lists.items()):
            if _hj_time.time() > deadline:
                raise _HJFail('budget (fwd spectra)')
            vs = [s for s in dict.fromkeys(cands) if s in smi_to_i]
            if not vs:
                continue
            zm = torch.as_tensor(Z[[smi_to_i[s] for s in vs]], device=device, dtype=torch.float32)
            C = len(vs)
            acc, n_used = np.zeros(C, dtype=np.float64), 0
            for sp in specs.get(mid, []):
                pmz = float(sp['prec'])
                enc = fms2.encode_sparse_dual_grid(sp['mz'], sp['it'], pmz)
                if enc is None:
                    continue
                fi, fpp, nli, nlp = enc
                pf = fms2.scatter_sparse_to_dense(torch.as_tensor(fi, device=device).unsqueeze(0),
                                                  torch.as_tensor(fpp, device=device).unsqueeze(0)).expand(C, -1)
                pnl = fms2.scatter_sparse_to_dense(torch.as_tensor(nli, device=device).unsqueeze(0),
                                                   torch.as_tensor(nlp, device=device).unsqueeze(0)).expand(C, -1)
                ad_id = fms2.ADID_FWD.get(sp['adduct'], len(fms2.ADDUCTS_FWD) - 1)
                cev = float(min(max(sp['ce_scalar'] if sp['ce_scalar'] > 0 else 30.0, 0.0), 200.0))
                cond = [1.0 if sp['is_pos'] else -1.0, cev / 100.0, float(sp['is_timstof']), pmz / 1000.0]
                ad_t = torch.full((C,), ad_id, device=device, dtype=torch.long)
                cm_t = torch.tensor(cond, device=device, dtype=torch.float32).unsqueeze(0).expand(C, -1)
                pm_t = torch.full((C,), pmz, device=device, dtype=torch.float32)
                with torch.amp.autocast('cuda', dtype=torch.float16, enabled=amp):
                    lq_f, lq_nl = net.predict_from_mol_emb(zm, ad_t, cm_t, pm_t)
                ef, cf = fms2.spectral_entropy_and_cos_sim(pf, lq_f)
                enl, cnl = fms2.spectral_entropy_and_cos_sim(pnl, lq_nl)
                acc += (0.5 * (0.7 * ef + 0.3 * cf) + 0.5 * (0.7 * enl + 0.3 * cnl)).float().cpu().numpy()
                n_used += 1
            if n_used:
                acc /= n_used
                out[mid] = {s: float(acc[j]) for j, s in enumerate(vs) if _hj_math.isfinite(float(acc[j]))}
    del net, ck
    return out


def _hj_score(lists, test_path, cfg, deadline, work, st):
    """Score every list with every model found. Returns model -> molecule_id -> {smiles: score}."""
    import torch
    used = {str(nm) for _, names in cfg['HJ_FAMILIES'] for nm in names}   # only the models a family uses
    dirs = {k: d for k, d in _hj_model_dirs(cfg).items() if k in used}
    st['model_dirs'] = dirs
    if not dirs:
        raise _HJFail('no hukumjailer model directory found under /kaggle/input')
    mods = _hj_import(dirs, work)
    specs = _hj_query_spectra(test_path, list(lists), cfg)
    st['n_lists_with_spectra'] = sum(1 for m in lists if m in specs)
    uniq = sorted({s for c in lists.values() for s in c})
    t_f = _hj_time.time()
    feats = _hj_featurize(uniq, mods['gine_encoder'])
    st['n_smiles'], st['n_smiles_ok'], st['featurize_s'] = len(uniq), len(feats[2]), round(_hj_time.time() - t_f, 1)
    want = cfg['HJ_DEVICE']
    dev = torch.device('cuda:0' if (want in ('auto', 'cuda') and torch.cuda.is_available()) else 'cpu')
    st['device'] = str(dev)
    fns = {'dg': _hj_score_dreams, 'fw': _hj_score_fwd}
    scores, errs, secs = {}, {}, {}
    for key, d in sorted(dirs.items()):
        t_m = _hj_time.time()
        fn = fns[key[:2]]
        try:
            scores[key] = fn(d, mods, lists, specs, feats, dev, deadline)
        except _HJFail:
            raise
        except Exception as e:  # noqa: BLE001 - one retry on CPU (e.g. CUDA out of memory), then drop the model
            errs[key] = f'{type(e).__name__}: {str(e)[:200]}'
            if dev.type == 'cuda':
                try:
                    torch.cuda.empty_cache()
                    scores[key] = fn(d, mods, lists, specs, feats, torch.device('cpu'), deadline)
                    errs[key] += ' (CPU retry ok)'
                except _HJFail:
                    raise
                except Exception as e2:  # noqa: BLE001
                    errs[key] += f' | CPU retry: {type(e2).__name__}: {str(e2)[:200]}'
        secs[key] = round(_hj_time.time() - t_m, 1)
        if dev.type == 'cuda':
            torch.cuda.empty_cache()
    st['model_errors'], st['model_seconds'] = errs, secs
    st['scored_lists'] = {k: len(v) for k, v in scores.items()}
    return scores


def _hj_ext_device(cfg, st):
    """Device string for an external scorer: the in-process models' device when known, else HJ_DEVICE / CUDA."""
    d = str(st.get('device') or '')
    if d:
        return 'cuda' if d.startswith('cuda') else 'cpu'
    want = cfg['HJ_DEVICE']
    if want == 'cpu':
        return 'cpu'
    try:
        import torch
        return 'cuda' if torch.cuda.is_available() else 'cpu'
    except Exception:  # noqa: BLE001
        return 'cpu'


def _hj_score_ext(ext_keys, lists, test_path, cfg, deadline, work, st, ext_scorers, nb_t0, is_rerun):
    """Models scored by an external scorer (HJ_EXT_MODELS: key -> (scorer name, output tag)), e.g. GLACIER-ft:
    scorer(cands_by_mid, test_df, root=, budget_s= (per checkpoint), device=, nb_t0=, is_rerun=, which=tags) ->
    {tag: {molecule_id: {smiles: score | None}}, 'meta': {...}}. Own deadline: min(the cell deadline,
    NB_T0 + HJ_SESSION_END_S), HJ_EXT_BUDGET_S at most, 300 s per checkpoint kept for the runner's kill grace.
    Rerun: any failure drops these models (st['ext'] says why); commit run: raises _HJFail."""
    by = {}
    for key in sorted(ext_keys):
        name, tag = cfg['HJ_EXT_MODELS'][key]
        by.setdefault(str(name), []).append((key, str(tag)))
    out, info = {}, {}
    st['ext'] = info

    def fail(rec, msg):
        rec['status'] = msg
        if not is_rerun:
            raise _HJFail(f'external scorer: {msg}')

    for name, pairs in sorted(by.items()):
        rec = info[name] = {'models': [k for k, _ in pairs], 'tags': [t for _, t in pairs]}
        fn = (ext_scorers or {}).get(name)
        if not callable(fn):
            fail(rec, f'skipped: no scorer {name!r}')
            continue
        end = float(deadline)
        if isinstance(nb_t0, (int, float)):
            end = min(end, float(nb_t0) + float(cfg['HJ_SESSION_END_S']))
        n = len(pairs)
        total = min(float(cfg['HJ_EXT_BUDGET_S']), end - _hj_time.time() - 300.0 * n - 60.0)
        rec['budget_s'] = round(total, 1)
        if total < 60.0 * n:
            fail(rec, 'skipped: no time left')
            continue
        t1 = _hj_time.time()
        try:
            import pandas as pd
            test_df = pd.read_parquet(str(test_path))
            r = fn({str(m): list(c) for m, c in lists.items()}, test_df, root=str(work), budget_s=total / n,
                   device=_hj_ext_device(cfg, st), nb_t0=nb_t0, is_rerun=bool(is_rerun),
                   which=tuple(t for _, t in pairs))
            if not isinstance(r, dict):
                raise TypeError(f'scorer returned {type(r).__name__}')
        except _HJFail:
            raise
        except Exception as e:  # noqa: BLE001 - optional family: dropped in the rerun
            rec['seconds'] = round(_hj_time.time() - t1, 1)
            fail(rec, f'failed: {type(e).__name__}: {str(e)[:300]}')
            continue
        rec['seconds'] = round(_hj_time.time() - t1, 1)
        rec['meta'] = r.get('meta')
        got = {}
        for key, tag in pairs:
            d = r.get(tag)
            if not isinstance(d, dict):
                continue
            sc = {}
            for m, dd in d.items():
                if str(m) in lists and isinstance(dd, dict):
                    v = {str(s): float(x) for s, x in dd.items() if _hj_num(x) is not None}
                    if v:
                        sc[str(m)] = v
            out[key] = sc
            got[key] = sum(1 for v in sc.values() if len(v) >= 2)
        rec['scored_lists'] = got
        rec['status'] = 'ok' if any(got.values()) else 'ok: nothing scored'
    return out


# --- driver --------------------------------------------------------------------------------------------------

def _hj_library_max(work, extra=None):
    import pandas as pd
    p = _hj_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if not _hj_os.path.isfile(p):
        raise _HJFail('frozen_candidate_evidence.parquet missing (no library_max)')
    ev = pd.read_parquet(p, columns=['molecule_id', 'library_max'])
    lm = {str(m): float(v) for m, v in ev.groupby('molecule_id').library_max.max().items()}
    if isinstance(extra, dict):
        for m, v in extra.items():
            x = _hj_num(v)
            if x is not None:
                lm[str(m)] = max(lm.get(str(m), 0.0), x)
    return lm


def _hj_sha(path):
    return _hj_sha_file(path)


def _hj_check(sub, res, touched, name):
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id), f'{name}: rows'
    for j, (m0, a, b) in enumerate(zip(sub.molecule_id, sub.smiles, res.smiles)):
        if j not in touched:
            assert a == b, f'{name} {m0}: untouched list changed'
            continue
        la, lb = [t for t in a.split(';') if t], b.split(';')
        assert sorted(la) == sorted(lb), f'{name} {m0}: not a permutation'
        assert 2 <= len(lb) <= 25 and all(lb), f'{name} {m0}: bad list'


def _hj_apply(cfg, work, is_rerun, lib_extra, nb_t0, test_path, st, fork_state=None, ext_scorers=None):
    import pandas as pd
    t0 = _hj_time.time()
    mode = cfg['HJ_MODE']
    if mode not in ('free', 'agree', 'mlock', 'off'):
        raise ValueError(f'HJ_MODE {mode!r}')
    fork_scores = _hj_fork_scores(fork_state)
    thr = _hj_num(cfg.get('HJ_MLOCK_THR'))
    q_lock = _hj_num(cfg.get('HJ_MLOCK_Q'))
    if q_lock is not None and not 0.0 <= q_lock <= 1.0:
        raise ValueError(f'HJ_MLOCK_Q {q_lock!r}')
    st['fork_scorers'] = sorted(fork_scores) if fork_scores else []
    has_lock = fork_scores is not None and (thr is not None or q_lock is not None)
    if mode == 'mlock' and not has_lock:
        raise _HJFail('mlock needs the e160 export (_C2_E160_STATE) and HJ_MLOCK_Q or HJ_MLOCK_THR')
    pols = ('free', 'agree') + (('mlock',) if has_lock else ())
    sub_path = _hj_os.path.join(work, 'submission.csv')
    st['sha_before'] = _hj_sha(sub_path)
    _hj_shutil.copyfile(sub_path, _hj_os.path.join(work, 'submission_pre_hj.csv'))
    if mode == 'off':
        st['status'] = 'off'
        return
    if isinstance(nb_t0, (int, float)) and _hj_time.time() - float(nb_t0) > float(cfg['HJ_SESSION_END_S']):
        raise _HJFail('session guard')
    deadline = t0 + float(cfg['HJ_BUDGET_S'])
    if isinstance(nb_t0, (int, float)):
        deadline = min(deadline, float(nb_t0) + float(cfg['HJ_SESSION_END_S']) + 600.0)
    if not test_path or not _hj_os.path.isfile(str(test_path)):
        raise _HJFail(f'test file not found ({test_path})')
    lm = _hj_library_max(work, lib_extra)
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    if list(sub.columns[:2]) != ['molecule_id', 'smiles']:
        raise _HJFail(f'unexpected columns {list(sub.columns)}')
    exercise = bool(cfg['HJ_COMMIT_EXERCISE']) and not is_rerun
    st.update(exercise=exercise, rerun=bool(is_rerun))
    tau = float(cfg['HJ_LIB_TAU'])
    rows = []
    for mid, raw in zip(sub.molecule_id.astype(str), sub.smiles):
        cands = [t for t in str(raw).split(';') if t]
        grp = 'lib' if lm.get(mid, 0.0) >= tau else 'open'
        go = (grp == 'open' or exercise) and 2 <= len(cands) <= 25
        rows.append((mid, raw, cands, grp, go))
    lists = {mid: cands for mid, _, cands, _, go in rows if go}
    st['n_eligible'] = len(lists)
    st['n_lib'] = sum(1 for r in rows if r[3] == 'lib')
    tail = {}
    if bool(cfg.get('HJ_LIB_TAIL')) and not exercise:   # the commit's exercise already covers the library lists
        tail = {mid: cands for mid, _, cands, grp, go in rows if grp == 'lib' and not go and 2 <= len(cands) <= 25}
        st['lib_tail'] = {'lists': len(tail)}
    if not lists:
        st['status'] = 'applied: no eligible list (file kept)'
        st['sha_after'] = st['sha_before']
        return
    to_score = dict(lists, **tail) if tail else lists
    scores = _hj_score(to_score, test_path, cfg, deadline, work, st)
    ext_m = cfg.get('HJ_EXT_MODELS') or {}
    ext_keys = sorted({str(nm) for _, names in cfg['HJ_FAMILIES'] for nm in names if str(nm) in ext_m})
    if ext_keys:
        scores = dict(scores)
        scores.update(_hj_score_ext(ext_keys, to_score, test_path, cfg, deadline, work, st, ext_scorers, nb_t0,
                                    is_rerun))
    try:
        with open(_hj_os.path.join(work, 'hj_scores.json'), 'w') as fh:
            _hj_json.dump(scores, fh)
    except Exception as e:  # noqa: BLE001
        st['dump_error'] = repr(e)
    fams = tuple((str(a), tuple(b)) for a, b in cfg['HJ_FAMILIES'])
    for fam, names in fams:
        cov = sum(1 for m in lists if any((scores.get(nm) or {}).get(m) for nm in names)) / max(1, len(lists))
        st[f'cover_{fam}'] = round(cov, 3)
        if fam not in tuple(cfg.get('HJ_OPTIONAL_FAMILIES') or ()) and cov < float(cfg['HJ_MIN_FAMILY_COVER']):
            raise _HJFail(f'family {fam} covers {cov:.2f} of the eligible lists')
    fam_w = [float(cfg['HJ_W'].get(f, 1.0)) for f, _ in fams]
    k, w_base = float(cfg['HJ_K']), float(cfg['HJ_W_BASE'])
    new = {nm: [] for nm in pols}
    touched = {nm: set() for nm in pols}
    cnt, moves, n_locked, n_v109 = {}, [], 0, 0
    margins = {}
    v109 = bool(cfg.get('HJ_MLOCK_V109'))
    if 'mlock' in pols:
        margins = {m: _hj_fork_margin(c, m, fork_scores) for m, c in lists.items()}
        if q_lock is not None:
            thr = _hj_quantile(margins.values(), q_lock)
            if thr is None:
                raise _HJFail('no finite fork margin for the quantile lock')
        st['mlock'] = {'q': q_lock, 'thr': round(thr, 6), 'margin_quantiles': [
            None if (x := _hj_quantile(margins.values(), qq)) is None else round(x, 4) for qq in (0.1, 0.25, 0.5, 0.75, 0.9)]}

    def bump(key):
        cnt[key] = cnt.get(key, 0) + 1

    for j, (mid, raw, cands, grp, go) in enumerate(rows):
        if mid in tail:   # HJ_LIB_TAIL: rank 1 kept, ranks 2..n by s, whatever the policy
            free, _, _ = _hj_list(cands, mid, scores, fams, fam_w, k, w_base)
            out = [cands[0]] + [t for t in free if t != cands[0]]
            if out != cands:
                bump('lib_tail_reordered')
                for nm in pols:
                    touched[nm].add(j)
            for nm in pols:
                new[nm].append(';'.join(out) if out != cands else raw)
            continue
        if not go or mid not in lists:
            for nm in pols:
                new[nm].append(raw)
            continue
        free, agree, info = _hj_list(cands, mid, scores, fams, fam_w, k, w_base)
        outs = {'free': free, 'agree': agree}
        if 'mlock' in pols:
            locked = margins[mid] >= thr
            if not locked and v109 and _hj_v109_agree(cands, mid, fork_scores):
                locked = True
                n_v109 += 1
            n_locked += locked
            outs['mlock'] = [cands[0]] + [t for t in free if t != cands[0]] if locked else free
        bump(f'active{info["active"]}')
        for nm in pols:
            out = outs[nm]
            if out != cands:
                touched[nm].add(j)
                bump(f'reordered_{nm}')
            if out[0] != cands[0]:
                bump(f'r1_changed_{nm}')
            new[nm].append(';'.join(out) if out != cands else raw)
        if free[0] != cands[0]:
            moves.append({'molecule_id': mid, 'from_pos': info.get('free_from'), 'agree': agree[0] == free[0]})
    res = {}
    for nm in pols:
        r = sub.copy()
        r['smiles'] = new[nm]
        _hj_check(sub, r, touched[nm], nm)
        res[nm] = r
        r.to_csv(_hj_os.path.join(work, f'submission_hj_{nm}.csv'), index=False)
    st['counts'] = cnt
    st['r1_changed'] = {nm: cnt.get(f'r1_changed_{nm}', 0) for nm in pols}
    st['reordered'] = {nm: cnt.get(f'reordered_{nm}', 0) for nm in pols}
    if 'mlock' in pols:
        st['mlock']['locked'] = n_locked
        if v109:
            st['mlock']['v109_only'] = n_v109
    if tail:
        st['lib_tail']['reordered'] = cnt.get('lib_tail_reordered', 0)
    st['r1_from_pos'] = sorted(m['from_pos'] for m in moves)
    st['leader_moves'] = moves[:60]
    if not touched[mode]:
        st['status'] = 'applied: nothing to reorder (file kept)'
        st['sha_after'] = st['sha_before']
        return
    tmp = sub_path + '.hj_tmp'
    res[mode].to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert chk.equals(res[mode]), 'round trip'
    _hj_os.replace(tmp, sub_path)
    st['sha_after'] = _hj_sha(sub_path)
    st['status'] = 'applied'


def _hj_run(cfg, work='/kaggle/working', is_rerun=True, lib_extra=None, nb_t0=None, test_path=None, fork_state=None,
            ext_scorers=None):
    """Fail-closed driver. Returns the state dict (also written to hj_audit.json and printed)."""
    cfg = dict(HJ_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'mode': cfg.get('HJ_MODE'), 'K': cfg.get('HJ_K'), 'W': cfg.get('HJ_W'),
          'W_BASE': cfg.get('HJ_W_BASE')}
    t0 = _hj_time.time()
    sub_path = _hj_os.path.join(work, 'submission.csv')
    snap, err = None, None
    try:
        with open(sub_path, 'rb') as fh:
            snap = fh.read()
        _hj_apply(cfg, work, is_rerun, lib_extra, nb_t0, test_path, st, fork_state, ext_scorers)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {e}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.hj_restore', 'wb') as fh:
                        fh.write(snap)
                    _hj_os.replace(sub_path + '.hj_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)
        try:
            if _hj_os.path.exists(sub_path + '.hj_tmp'):
                _hj_os.remove(sub_path + '.hj_tmp')
        except OSError:
            pass
    st['seconds'] = round(_hj_time.time() - t0, 2)
    try:
        with open(_hj_os.path.join(work, 'hj_audit.json'), 'w', encoding='utf-8') as fh:
            _hj_json.dump(st, fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['audit_error'] = repr(e)
    print('[hj]', _hj_json.dumps({kk: v for kk, v in st.items() if kk not in ('leader_moves', 'model_dirs')},
                                 default=str), flush=True)
    if st.get('leader_moves'):
        print('[hj] leader moves:', _hj_json.dumps(st['leader_moves'], default=str)[:2500], flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[hj] commit run failed ({st['status']}); submission.csv kept") from err
    return st
