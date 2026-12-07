"""T1: test-anchored generation. The 0.527 fork plus edit products of a networked, confidently
identified test neighbour in the fork's weak-evidence lists.

Novel test molecules (class 3) are often congeners of other test molecules (docs/FABLE_CLASS3_IDEAS.md
section 2). The appended cell

1. finds the fork's weak group exactly as the fork's STRAT cell does (``_weak_group`` on
   ``submission_pre_strat.csv``: positive-only spectra, best library match < 0.825, no external-library
   rank-1 change). Weak molecules are the queries; every other molecule with a list is an anchor, with
   the fork's rank-1 SMILES (and ranks 2..T1_ANCHOR_K) as its identity;
2. builds the test-test network: two molecules are linked when their neutral-mass difference equals the
   delta of one of our 107 edit rules (``casmi.va.va_rules``, zero included) within T1_DELTA_TOL and the
   best modified cosine between two of their spectra of the same ion family is >= T1_COS with >= T1_MIN_MATCH
   matched peaks;
3. for each weak molecule B linked to an anchor A: the one-edit products of A's structure
   (``casmi.va.seed_products``, our dataset ``casmi-code`` imported as ``casmi_t1``) whose exact mass is in
   B's window T1_WIN_PPM, minus every structure already in B's list (ik14);
4. ranks them by fragment evidence (``casmi.fragments``: MetFrag-lite score of the product against B's
   spectra, and against B's peaks that the modified cosine matched only with the precursor shift, which
   localise the edit), the rule's NP rate and the number of anchors that propose the product;
5. puts the best product at rank T1_POS (2); rank 1 only under T1_R1 (off unless the mock passes the gate);
6. validates the result (same ids and order, 1 to 25 entries, rank 1 unchanged outside fired rank-1
   decisions) and replaces submission.csv atomically; any exception, a T1_BUDGET_S overrun (against the
   cell start) or a failed check keeps the fork's file byte for byte.

Commit run (visible test: 12 smoke molecules with real lists, all library-matched, no weak molecule):
with T1_COMMIT_EXERCISE the cell treats the smoke molecules as queries too (forced partner and widened
window when no real edge exists), runs every step and writes ``t1_anchor_exercise.csv`` and the decisions,
but never submission.csv. The scoring rerun never exercises.

Offline kill check (``mock``): the 250 enveda-np-examples as a test-like set, every molecule in turn the
class-3 query, anchors oracle (true structures) or pipeline (R8 rank-1 per world, anchor when outside the
weak group of that world). Writes ``data/processed/t1_anchor/mock.json``.

Commands::

    python scripts/make_t1_anchor.py mock [--spectra all|val]
    python scripts/make_t1_anchor.py notebook
    python scripts/make_t1_anchor.py push [--wait --fetch --retry-gpu-s 7200]
    python scripts/make_t1_anchor.py status | fetch
    python scripts/make_t1_anchor.py local --work DIR --comp DIR [--rerun]

Kernel ``ograhulrajkumar/casmi26-0527-t1anchor`` (private, GPU T4, internet off, the fork's Docker image and
data sources plus ``casmi-code``). Never submits. Patterns copied from scripts/make_va_insert.py (not edited).
"""

from __future__ import annotations

import argparse
import json
import os
import pprint
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
from make_fork_merge import _code, _git_commit, _src, code_sha  # noqa: E402

from casmi import paths  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "t1_anchor"
MOCK_DIR = paths.PROCESSED / "t1_anchor"
FORK_OWNER = "ograhulrajkumar"
FORK_SLUG = "casmi26-kozykappa-0527-fork"
FORK_CODE_SHA = "b1f4fd08ffe2e0d1"     # code cells of kozykappa 0.527 v36 (as scripts/make_va_insert.py)
SLUG = "casmi26-0527-t1anchor"
TITLE = "CASMI26 0527 T1anchor"
CODE_DATASET = "casmi-code"

DEFAULT_CFG = {
    "T1_ON": True,
    "T1_POS": 2,                   # rank of the inserted product (1-based)
    "T1_R1": None,                 # rank-1 rule {'cos': c, 'gap': g, 'strict': True} or None (rank T1_POS only)
    "T1_ANCHOR_K": 1,              # anchor identity: the fork's ranks 1..K
    "T1_COS": 0.7,                 # modified cosine edge threshold
    "T1_MIN_MATCH": 4,             # matched peaks for a cosine to count
    "T1_MZ_TOL": 0.01,             # peak matching tolerance (Da)
    "T1_MIN_REL": 0.01,            # peaks below this share of the base peak are dropped
    "T1_TOP_PEAKS": 60,            # peaks kept per spectrum (by intensity)
    "T1_DELTA_TOL": 0.006,         # neutral-mass difference vs rule delta (Da) ...
    "T1_DELTA_PPM": 12.0,          # ... or this many ppm of the heavier molecule, whichever is larger
    "T1_WIN_PPM": (-10.0, 10.0),   # product window on (M_query - M_product) / M_product, ppm
    "T1_SEED_S": 8.0,              # time limit of one anchor structure's enumeration
    "T1_W": {"prior": 1.0, "fa": 0.3, "fsh": 0.3, "nsrc": 0.3},   # ranking weights (z-scores within the window)
    "T1_NONWEAK_POS": None,        # None: weak queries only; k: non-weak molecules are queries too, product at rank k
    "T1_BUDGET_S": 1200,           # hard time budget of the cell (against the cell start)
    "T1_SESSION_END_S": 8.9 * 3600,  # skip when the session has run longer (Kaggle limit 9 h)
    "T1_COMMIT_EXERCISE": True,    # commit run: smoke molecules as queries too, nothing written to submission.csv
    "T1_CODE_DATASET": CODE_DATASET,
    "T1_OWNER": FORK_OWNER,
    "T1_TMP": "/tmp/t1anchor",
}


# ======================================================================================
# 1. the appended cell (also the library of the offline mock)
# ======================================================================================

T1_CELL = r'''
# ===== Ours (T1 anchor): test-anchored generation in the weak group (runs last, fail closed) =====
# Queries = the fork's STRAT 'weak' molecules (positive only, library max < 0.825, no ExtLib rank-1 change).
# Anchors = every other listed molecule, identity = the fork's rank 1 (ranks 1..T1_ANCHOR_K).
# Edge = neutral-mass difference equal to one of our 107 edit-rule deltas + modified cosine >= T1_COS.
# Candidates = one-edit products of the anchor structure in the query's mass window, not already listed,
# ranked by fragment evidence (all peaks and the shifted peaks), best one at rank T1_POS.
# Any exception, a budget overrun or a failed check keeps the fork's submission.csv.
import os as _t1_os, sys as _t1_sys, json as _t1_json, time as _t1_time, math as _t1_math, traceback as _t1_tb
_T1_T0 = _t1_time.time()
_T1_WORK = _t1_os.environ.get('T1_WORK_DIR', '/kaggle/working')
_T1_INPUT = _t1_os.environ.get('T1_INPUT_DIR', '/kaggle/input')
T1_STATE = {'status': 'not started'}
_T1_FAMILY = {'[M+H]+': 'pH', '[M+NH4]+': 'pH', '[M-H2O+H]+': 'pH', '[M-2H2O+H]+': 'pH', '[M+Na]+': 'pNa',
              '[M+K]+': 'pK', '[M-H]-': 'nH', '[M+CH2O2-H]-': 'nH', '[M-H2O-H]-': 'nH', '[M+Cl]-': 'nCl'}


class _T1Budget(Exception):
    pass


def _t1_check_time():
    if _t1_time.time() - _T1_T0 > float(T1_BUDGET_S):
        raise _T1Budget(f'budget {T1_BUDGET_S} s exceeded')


def _t1_is_rerun():
    return bool(_t1_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))


def _t1_comp():
    comp = globals().get('COMP')
    if comp is not None and _t1_os.path.isfile(_t1_os.path.join(str(comp), 'test.parquet')):
        return str(comp)
    for dp, dn, fn in _t1_os.walk(_T1_INPUT):
        if 'test.parquet' in fn and 'sample_submission.csv' in fn:
            return dp
        if dp[len(_T1_INPUT):].count(_t1_os.sep) >= 3:
            dn[:] = []
    raise FileNotFoundError('competition data not found')


def _t1_find(slug, marker):
    """Mount directory of an attached dataset that holds ``marker`` (any Kaggle mount layout)."""
    for d in (_t1_os.path.join(_T1_INPUT, slug), _t1_os.path.join(_T1_INPUT, 'datasets', T1_OWNER, slug)):
        if _t1_os.path.exists(_t1_os.path.join(d, marker)):
            return d
    hits = []
    for dp, dn, fn in _t1_os.walk(_T1_INPUT, followlinks=True):
        depth = dp[len(_T1_INPUT):].count(_t1_os.sep)
        if _t1_os.path.basename(dp).lower() == slug.lower() and _t1_os.path.exists(_t1_os.path.join(dp, marker)):
            hits.append(dp)
        if depth >= 4:
            dn[:] = []
        dn.sort()
    if not hits:
        raise FileNotFoundError(f'dataset {slug} not attached')
    return sorted(hits, key=lambda p: (len(p), p))[0]


def _t1_pkg():
    """Our casmi modules (dataset casmi-code), imported as package 'casmi_t1' from a private copy:
    the fork has its own package named 'casmi' on sys.path."""
    pkg = globals().get('T1_PKG')
    if pkg is not None:
        return pkg
    import importlib, shutil
    src = _t1_os.path.join(_t1_find(T1_CODE_DATASET, _t1_os.path.join('casmi', 'va.py')), 'casmi')
    root = _t1_os.path.join(T1_TMP, 'pkg')
    dst = _t1_os.path.join(root, 'casmi_t1')
    if not _t1_os.path.isfile(_t1_os.path.join(dst, 'va.py')):
        _t1_os.makedirs(root, exist_ok=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
    if root not in _t1_sys.path:
        _t1_sys.path.insert(0, root)
    pkg = {n: importlib.import_module('casmi_t1.' + n) for n in ('config', 'va', 'fragments')}
    globals()['T1_PKG'] = pkg
    return pkg


def _t1_weak(work, sub_path, comp, lib_tau=0.825):
    """The fork's _weak_group, on the submission file STRAT classified; also library_max per molecule."""
    import pandas as pd
    ev, pre, pu, bv = (_t1_os.path.join(work, n) for n in ('frozen_candidate_evidence.parquet', 'submission_pre_apex_extlib.csv',
                                                           'submission_pre_uniq.csv', 'submission_before_vt.csv'))
    if not _t1_os.path.exists(ev):     # the fork's STRAT fails without it (no weak group): none here either
        return set(), {}, False, _t1_os.path.exists(pre)
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    test = pd.read_parquet(_t1_os.path.join(comp, 'test.parquet'), columns=['molecule_id', 'ionization_mode'])
    lm = pd.read_parquet(ev, columns=['molecule_id', 'library_max']).groupby('molecule_id').library_max.max().to_dict()
    rd = lambda p: dict(pd.read_csv(p, dtype=str, keep_default_na=False).iloc[:, :2].values) if _t1_os.path.exists(p) else {}
    pr, cur, ref = rd(pre), rd(pu), rd(bv)
    po = test.assign(p=test.ionization_mode.astype(str).str.lower().str.startswith('pos')).groupby('molecule_id').p.all().to_dict()
    r1 = lambda s: s.split(';')[0]
    weak = set()
    for m, x in zip(sub.molecule_id, sub.smiles):
        x0 = ref.get(m, x)
        if not lm.get(m, 0.0) >= lib_tau and r1(pr.get(m, x0)) == r1(cur.get(m, x0)) and bool(po.get(m, False)):
            weak.add(str(m))
    return weak, {str(k): float(v) for k, v in lm.items()}, True, bool(pr)


def _t1_spectra(test):
    """molecule_id -> spectra [{fam, M, mz, w (unit sqrt intensities), raw: (mz, int, precursor, adduct, mode)}]
    and molecule_id -> neutral mass (median over its spectra of the ten test adducts)."""
    import numpy as np
    spec, masses = {}, {}
    for r in test.itertuples(index=False):
        a = _T1_ADDUCTS.get(str(r.adduct))
        if a is None:
            continue
        mult, shift, chg = a
        pmz = float(r.precursor_mz)
        M = (pmz * abs(chg) - shift) / mult
        mz0 = np.asarray(r.ms2_mzs, dtype=np.float64)
        it0 = np.asarray(r.ms2_normalized_intensities, dtype=np.float64)
        if mz0.shape != it0.shape:
            continue
        ok = np.isfinite(mz0) & np.isfinite(it0) & (it0 > 0) & (mz0 < pmz - 1.5)
        mz, it = mz0[ok], it0[ok]
        if len(it):
            k = it >= float(T1_MIN_REL) * it.max()
            mz, it = mz[k], it[k]
        if len(it) > int(T1_TOP_PEAKS):
            k = np.sort(np.argsort(-it, kind='mergesort')[:int(T1_TOP_PEAKS)])
            mz, it = mz[k], it[k]
        o = np.argsort(mz, kind='mergesort')
        mz, it = mz[o], it[o]
        w = np.sqrt(it)
        n = float(np.linalg.norm(w))
        m = str(r.molecule_id)
        spec.setdefault(m, []).append({'fam': _T1_FAMILY.get(str(r.adduct)), 'M': M, 'mz': mz, 'w': w / n if n > 0 else w,
                                       'raw': (mz0, it0, pmz, str(r.adduct), str(getattr(r, 'ionization_mode', '')))})
        masses.setdefault(m, []).append(M)
    return spec, {m: float(np.median(v)) for m, v in masses.items()}


def _t1_modcos(a, b, shift):
    """Modified cosine of spectra a, b (greedy one-to-one matching, peaks equal or shifted by ``shift``):
    (cosine, matched pairs [(i in a, j in b, shifted)])."""
    import numpy as np
    tol = float(T1_MZ_TOL)
    if not len(a['mz']) or not len(b['mz']):
        return 0.0, []
    cand = []
    for kind, sh in ((0, 0.0), (1, float(shift))):
        if kind and abs(sh) <= tol:
            continue
        ii, jj = np.nonzero(np.abs(a['mz'][:, None] + sh - b['mz'][None, :]) <= tol)
        v = a['w'][ii] * b['w'][jj]
        cand.extend(zip((-v).tolist(), ii.tolist(), jj.tolist(), [kind] * len(ii)))
    cand.sort()
    ua, ub, s, pairs = set(), set(), 0.0, []
    for v, i, j, kind in cand:
        if i in ua or j in ub:
            continue
        ua.add(i); ub.add(j); s -= v
        pairs.append((i, j, kind))
    return s, pairs


def _t1_deltas():
    """Distinct absolute neutral-mass deltas of our edit rules (0 included)."""
    import numpy as np
    return np.unique(np.round(np.abs(np.asarray(T1_RULE_DELTA, dtype=np.float64)), 5))


def _t1_edges(spec, masses, left, right, force=False):
    """Edges between molecules in ``left`` and ``right`` (a pair once, both orders allowed):
    {(a, b): {'cos', 'n', 'dm', 'sa', 'sb', 'pairs'}} with a < b, cos >= T1_COS, an edit-like mass delta.
    ``force`` (commit exercise only): every pair, any delta, the best cosine even below T1_COS."""
    import numpy as np
    D = _t1_deltas()
    L = sorted(m for m in set(left) if m in spec and m in masses)
    R = sorted(m for m in set(right) if m in spec and m in masses)
    if not L or not R:
        return {}
    ML = np.array([masses[m] for m in L])
    MR = np.array([masses[m] for m in R])
    dm = np.abs(MR[None, :] - ML[:, None])
    tol = np.maximum(float(T1_DELTA_TOL), float(T1_DELTA_PPM) * 1e-6 * np.maximum(ML[:, None], MR[None, :]))
    ok = np.zeros(dm.shape, dtype=bool)
    for d in D:
        ok |= np.abs(dm - d) <= tol
    if force:
        ok[:] = True
    out = {}
    for i, j in zip(*np.nonzero(ok)):
        a, b = L[i], R[j]
        if a == b:
            continue
        a, b = min(a, b), max(a, b)
        if (a, b) in out:
            continue
        best = (0.0, 0, None, None, [])
        for ia, sa in enumerate(spec[a]):
            for ib, sb in enumerate(spec[b]):
                if sa['fam'] is None or sa['fam'] != sb['fam']:
                    continue
                c, pairs = _t1_modcos(sa, sb, sb['M'] - sa['M'])
                if len(pairs) < int(T1_MIN_MATCH):
                    continue
                if c > best[0]:
                    best = (c, len(pairs), ia, ib, pairs)
        if best[2] is None or (best[0] < float(T1_COS) and not force):
            continue
        out[(a, b)] = {'cos': float(best[0]), 'n': int(best[1]), 'dm': float(masses[b] - masses[a]),
                       'sa': best[2], 'sb': best[3], 'pairs': best[4]}
    return out


def _t1_shifted(spec, edges, q, a):
    """Query q's peaks that the best spectrum pair of edge (a, q) matched only with the precursor shift:
    (mz, intensity, precursor, adduct, mode) of that spectrum, or None."""
    import numpy as np
    e = edges.get((min(a, q), max(a, q)))
    if e is None:
        return None
    qi = 'sb' if q > a else 'sa'
    idx = sorted(j if q > a else i for i, j, kind in e['pairs'] if kind == 1)
    if not idx:
        return None
    s = spec[q][e[qi]]
    w = s['w'][idx]
    return (s['mz'][idx], w * w, s['raw'][2], s['raw'][3], s['raw'][4])


_t1_prod_cache = {}


def _t1_products(pkg, smi):
    """One-edit products of one structure: [(ik14, smiles, mass, rule codes)]."""
    if smi not in _t1_prod_cache:
        try:
            p, _, _ = pkg['va'].seed_products(smi, time_limit_s=float(T1_SEED_S))
            res = [(x[0], x[1], float(x[3]), tuple(int(c) for c in str(x[6]).split(';') if c != '')) for x in p]
        except Exception:
            res = []
        _t1_prod_cache[smi] = res
    return _t1_prod_cache[smi]


def _t1_candidates(pkg, Mq, sources, forbid, win=None):
    """Products of the sources' structures in the query window (ppm of (Mq - M) / M), ik14 not in ``forbid``.
    sources: [{'anchor', 'smiles', 'arank', 'cos', 'shifted'}]. -> {ik14: candidate dict}."""
    lo, hi = win or T1_WIN_PPM
    rate = T1_RULE_NP
    cands = {}
    for si, s in enumerate(sources):
        for ik, smi, mass, codes in _t1_products(pkg, s['smiles']):
            ppm = (Mq - mass) / mass * 1e6
            if not lo <= ppm <= hi or ik in forbid:
                continue
            c = cands.get(ik)
            if c is None:
                c = cands[ik] = {'ik14': ik, 'smiles': smi, 'mass': mass, 'ppm': ppm, 'src': [], 'anchors': set(),
                                 'cos': 0.0, 'arank': 99, 'prior': 0.0, 'rules': set()}
            c['src'].append(si)
            c['anchors'].add(s['anchor'])
            c['cos'] = max(c['cos'], float(s['cos']))
            c['arank'] = min(c['arank'], int(s['arank']))
            c['rules'].update(codes)
            c['prior'] = max([c['prior']] + [float(rate[k]) for k in codes if 0 <= k < len(rate)])
    return cands


def _t1_frag_cfg(pkg):
    cfg = globals().get('_T1_FRAG_CFG')
    if cfg is None:
        cfg = globals()['_T1_FRAG_CFG'] = pkg['config'].Config(frag_cache_dir='none')
    return cfg


_t1_frag_cache = {}


def _t1_score(pkg, cands, q_items, sources):
    """Features and ranking score of every candidate; returns the candidates best first."""
    import numpy as np
    fr = pkg['fragments']
    cfg = _t1_frag_cfg(pkg)
    C = sorted(cands.values(), key=lambda c: c['ik14'])
    if not C:
        return []
    for c in C:
        if c['smiles'] not in _t1_frag_cache:
            try:
                _t1_frag_cache[c['smiles']] = fr.fragment_list(c['smiles'], cfg)
            except Exception:
                _t1_frag_cache[c['smiles']] = None
    frags = [_t1_frag_cache[c['smiles']] for c in C]
    fa = fr.score_candidates(fr.prepare_query(q_items, cfg), frags, cfg)[:, 0] if q_items else np.full(len(C), np.nan)
    fsh = np.zeros(len(C))
    for si, s in enumerate(sources):
        if s.get('shifted') is None:
            continue
        rows = [k for k, c in enumerate(C) if si in c['src']]
        if not rows:
            continue
        mz, it, pmz, add, mode = s['shifted']
        qs = fr.prepare_query([(mz, it, pmz, add, mode)], cfg, cleaned=True)
        v = fr.score_candidates(qs, [frags[k] for k in rows], cfg)[:, 0]
        for k, x in zip(rows, v):
            if np.isfinite(x):
                fsh[k] = max(fsh[k], float(x))
    fa = np.where(np.isfinite(fa), fa, 0.0)
    nsrc = np.array([float(len(c['anchors'])) for c in C])
    prior = np.array([c['prior'] for c in C])

    def z(x):
        x = np.asarray(x, dtype=np.float64)
        sd = x.std()
        return (x - x.mean()) / sd if sd > 1e-12 else np.zeros(len(x))

    W = T1_W
    score = (float(W.get('fa', 0)) * z(fa) + float(W.get('fsh', 0)) * z(fsh) + float(W.get('prior', 0)) * z(prior)
             + float(W.get('nsrc', 0)) * z(np.log(nsrc)))
    for k, c in enumerate(C):
        c.update(fa=float(fa[k]), fsh=float(fsh[k]), nsrc=int(nsrc[k]), score=float(score[k]))
    return sorted(C, key=lambda c: (-c['score'], c['arank'], c['ik14']))


def _t1_query_items(spec, q):
    return [s['raw'] for s in spec.get(q, [])]


def _t1_propose(pkg, spec, masses, edges, q, anchors, forbid, win=None):
    """Ranked candidates for query q from its anchored neighbours. anchors: {id: [(smiles, rank), ...]}."""
    sources = []
    for (a, b), e in sorted(edges.items()):
        if q not in (a, b):
            continue
        o = b if a == q else a
        if o not in anchors:
            continue
        sh = _t1_shifted(spec, edges, q, o)
        for smi, rk in anchors[o]:
            sources.append({'anchor': o, 'smiles': smi, 'arank': rk, 'cos': e['cos'], 'shifted': sh})
    if not sources:
        return [], 0
    cands = _t1_candidates(pkg, masses[q], sources, forbid, win)
    return _t1_score(pkg, cands, _t1_query_items(spec, q), sources), len(sources)


def _t1_r1_fires(ranked, strict):
    r = T1_R1
    if not r or not ranked:
        return False
    top = ranked[0]
    gap = top['score'] - ranked[1]['score'] if len(ranked) > 1 else 99.0
    return bool(top['cos'] >= float(r.get('cos', 1.0)) and gap >= float(r.get('gap', 99.0))
                and (strict or not r.get('strict', True)))


_t1_key_cache = {}


def _t1_ik14(smi):
    if smi not in _t1_key_cache:
        k = None
        try:
            from rdkit import Chem, RDLogger
            RDLogger.DisableLog('rdApp.*')
            mol = Chem.MolFromSmiles(smi)
            k = Chem.MolToInchiKey(mol)[:14] if mol is not None else None
        except Exception:
            k = None
        _t1_key_cache[smi] = k or ('smiles', smi)
    return _t1_key_cache[smi]


def _t1_place(lst, smi, ik, pos):
    """Our structure at rank pos (1-based), the fork's entries in order around it, one per ik14, 25 kept."""
    keys = [_t1_ik14(s) for s in lst]
    if ik in keys[:pos]:
        return list(lst), 'already_above'
    how = 'inserted'
    if ik in keys:
        smi, how = lst[keys.index(ik)], 'moved'
    rest = [s for s, k in zip(lst, keys) if k != ik]
    out = rest[:pos - 1] + [smi] + rest[pos - 1:]
    return out[:25], how


def _t1_decide(pkg, spec, masses, lists, queries, anchors, lm, exercise=False):
    """Decisions for the queries: [{molecule_id, action, pos, smiles, ik14, ...}] (nothing is written)."""
    edges = _t1_edges(spec, masses, queries, list(anchors))
    forced = False
    T1_STATE['edges'] = len(edges)
    T1_STATE['queries_on_edge'] = len({m for k in edges for m in k if m in set(queries)})
    dec = []
    for q in sorted(queries):
        _t1_check_time()
        if q not in masses:
            continue
        own = {o: v for o, v in anchors.items() if o != q}
        forbid = set(_t1_ik14(s) for s in lists.get(q, []))
        ranked, n_src = _t1_propose(pkg, spec, masses, edges, q, own, forbid)
        if not n_src:
            continue
        rec = {'molecule_id': q, 'mass': round(masses[q], 5), 'n_sources': n_src, 'n_window': len(ranked)}
        if not ranked:
            rec['action'] = 'no_product'
            dec.append(rec)
            continue
        top = ranked[0]
        strict = any(lm.get(a, 0.0) >= 0.825 for a in top['anchors'])
        weakq = q not in anchors or exercise
        r1 = weakq and _t1_r1_fires(ranked, strict)
        pos = 1 if r1 else (int(T1_POS) if weakq else int(T1_NONWEAK_POS))
        rec.update(action=f'rank{pos}' + ('' if weakq else '_nonweak'), pos=pos, smiles=top['smiles'],
                   ik14=top['ik14'], anchors=sorted(top['anchors']), cos=round(top['cos'], 4), ppm=round(top['ppm'], 2),
                   fa=round(top['fa'], 4), fsh=round(top['fsh'], 4), score=round(top['score'], 3),
                   gap=round(top['score'] - ranked[1]['score'], 3) if len(ranked) > 1 else None, strict=strict)
        dec.append(rec)
    if exercise and not any('smiles' in d for d in dec):
        # commit exercise only: no real edge or product, so pair each query with its best-cosine listed partner
        forced = True
        T1_STATE['forced'] = True
        real = sorted((m for m in queries if len(lists.get(m, [])) > 1), key=lambda m: (-len(lists[m]), m))[:12]
        real = real or sorted(queries)[:12]
        ra = {o: v for o, v in anchors.items() if len(lists.get(o, [])) > 1} or anchors
        fe = _t1_edges(spec, masses, real, list(ra), force=True)
        for q in real:
            _t1_check_time()
            best = sorted(((v['cos'], k) for k, v in fe.items() if q in k), reverse=True)[:1]
            if not best or q not in masses:
                continue
            k = best[0][1]
            ranked, n_src = _t1_propose(pkg, spec, masses, {k: fe[k]}, q, {o: v for o, v in anchors.items() if o != q},
                                        set(_t1_ik14(s) for s in lists.get(q, [])), win=(-1e9, 1e9))
            if ranked:
                ranked = sorted(ranked, key=lambda c: (abs(c['mass'] - masses[q]), c['ik14']))[:5]
                top = ranked[0]
                dec.append({'molecule_id': q, 'mass': round(masses[q], 5), 'n_sources': n_src, 'n_window': len(ranked),
                            'action': f'rank{int(T1_POS)}', 'pos': int(T1_POS), 'smiles': top['smiles'], 'ik14': top['ik14'],
                            'anchors': sorted(top['anchors']), 'cos': round(top['cos'], 4), 'forced': True})
    return dec, edges, forced


def _t1_run():
    import numpy as np
    import pandas as pd
    st = T1_STATE
    if not T1_ON:
        st['status'] = 'disabled'
        return
    t_sess = float(globals().get('NB_T0', _T1_T0))
    if _t1_time.time() - t_sess > float(T1_SESSION_END_S):
        st['status'] = 'skipped: session time'
        return
    rerun = _t1_is_rerun()
    exercise = bool(T1_COMMIT_EXERCISE) and not rerun
    work, comp = _T1_WORK, _t1_comp()
    sub_path = _t1_os.path.join(work, 'submission.csv')
    before = open(sub_path, 'rb').read()
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    strat_sub = _t1_os.path.join(work, 'submission_pre_strat.csv')
    weak, lm, have_ev, have_ext = _t1_weak(work, strat_sub if _t1_os.path.isfile(strat_sub) else sub_path, comp)
    st.update(rerun=rerun, exercise=exercise, molecules=len(sub), weak=len(weak), evidence=have_ev, extlib_file=have_ext)
    fwg = globals().get('_weak_group')
    if callable(fwg):
        try:
            fw = fwg(work)
            st['fork_weak_group'] = {'n': len(fw), 'same_as_ours': set(map(str, fw)) == weak}
        except Exception as exc:
            st['fork_weak_group'] = repr(exc)[:200]
    ids = [str(m) for m in sub.molecule_id]
    lists = {m: [t for t in x.split(';') if t] for m, x in zip(ids, sub.smiles)}
    K = max(1, int(T1_ANCHOR_K))
    anchors = {m: [(s, k + 1) for k, s in enumerate(lists[m][:K])] for m in ids if lists[m] and m not in weak}
    queries = [m for m in ids if lists[m] and m in weak]
    if exercise or T1_NONWEAK_POS:
        queries = sorted(set(queries) | set(anchors))
    st.update(anchors=len(anchors), queries=len(queries))
    if not queries or not anchors:
        st['status'] = 'no query or no anchor: fork submission kept'
        return
    test = pd.read_parquet(_t1_os.path.join(comp, 'test.parquet'), columns=['molecule_id', 'adduct', 'ionization_mode',
                                                                             'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities'])
    spec, masses = _t1_spectra(test)
    pkg = _t1_pkg()
    _t1_check_time()
    dec, edges, forced = _t1_decide(pkg, spec, masses, lists, queries, anchors, lm, exercise=exercise)
    _t1_check_time()
    new, acts, rep = dict(lists), {}, set()
    for d in dec:
        if 'smiles' not in d:
            acts[d['action']] = acts.get(d['action'], 0) + 1
            continue
        m = d['molecule_id']
        out, how = _t1_place(lists[m], d['smiles'], d['ik14'], int(d['pos']))
        d['how'] = how
        new[m] = out
        if int(d['pos']) == 1 and out[0] != lists[m][0]:
            rep.add(m)
        acts[d['action'] + '_' + how] = acts.get(d['action'] + '_' + how, 0) + 1
    st['actions'] = acts
    st['cos_of_inserted'] = [d.get('cos') for d in dec if 'smiles' in d][:50]
    changed = [m for m in ids if new[m] != lists[m]]
    st['changed'] = len(changed)
    res = pd.DataFrame({'molecule_id': sub.molecule_id, 'smiles': [';'.join(new[m]) for m in ids]})
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id), 'ids / order'
    for m in ids:
        L = new[m]
        assert 1 <= len(L) <= 25 or not lists[m], f'list length {m}'
        assert all(s and ';' not in s and ',' not in s for s in L), f'bad entry {m}'
        if m not in rep and lists[m]:
            assert L[0] == lists[m][0], f'rank 1 changed {m}'
        if not exercise and not T1_NONWEAK_POS:
            assert m in weak or L == lists[m], f'non-weak list changed {m}'
    st['rank1_changed'] = sum(1 for m in ids if lists[m] and new[m][0] != lists[m][0])
    assert open(sub_path, 'rb').read() == before, 'submission.csv changed while the cell ran'
    with open(_t1_os.path.join(work, 't1_anchor_decisions.json'), 'w') as fh:
        _t1_json.dump(dec, fh, default=str)
    if exercise:
        res.to_csv(_t1_os.path.join(work, 't1_anchor_exercise.csv'), index=False)
        st['status'] = 'exercised: fork submission kept' + (' (forced pairs)' if forced else '')
        return
    if not changed:
        st['status'] = 'no list changed: fork submission kept'
        return
    _t1_check_time()
    tmp = sub_path + '.t1_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert list(chk.molecule_id) == list(sub.molecule_id) and list(chk.smiles) == list(res.smiles), 'staged file differs'
    with open(_t1_os.path.join(work, 'submission_pre_t1.csv'), 'wb') as fh:
        fh.write(before)
    _t1_os.replace(tmp, sub_path)
    st['status'] = 'applied'


if not globals().get('T1_LIBRARY_ONLY'):
    try:
        _t1_run()
    except Exception as _t1_exc:
        T1_STATE['status'] = 'failed: fork submission kept'
        T1_STATE['error'] = _t1_tb.format_exc()[-2000:]
        _t1_tb.print_exc()
        try:
            _t1_t = _t1_os.path.join(_T1_WORK, 'submission.csv.t1_tmp')
            if _t1_os.path.exists(_t1_t):
                _t1_os.remove(_t1_t)
        except Exception:
            pass
    T1_STATE['seconds'] = round(_t1_time.time() - _T1_T0, 1)
    T1_STATE['config'] = {'pos': T1_POS, 'nonweak_pos': T1_NONWEAK_POS, 'r1': T1_R1, 'anchor_k': T1_ANCHOR_K, 'cos': T1_COS,
                          'win_ppm': list(T1_WIN_PPM), 'w': T1_W}
    try:
        with open(_t1_os.path.join(_T1_WORK, 't1_anchor_report.json'), 'w') as _t1_fh:
            _t1_json.dump(T1_STATE, _t1_fh, indent=1, default=str)
    except Exception:
        _t1_tb.print_exc()
    print('[t1-anchor]', _t1_json.dumps({k: T1_STATE.get(k) for k in ('status', 'rerun', 'exercise', 'molecules', 'weak',
          'fork_weak_group', 'anchors', 'queries', 'edges', 'queries_on_edge', 'forced', 'actions', 'changed', 'rank1_changed',
          'seconds', 'error')}, default=str)[:3000], flush=True)
'''


def _adduct_table() -> dict[str, tuple[int, float, int]]:
    from casmi.adducts import TEST_ADDUCTS

    return {k: (int(v.multiplier), float(v.shift), int(v.charge)) for k, v in TEST_ADDUCTS.items()}


def rule_tables() -> tuple[list[float], list[float]]:
    """Signed neutral-mass delta of each of the 107 VA rules and its NP rate (how often the rule maps a
    known natural product onto another one; VA build statistics)."""
    from casmi import va
    from casmi.adducts import element_mass
    from casmi.formula import ELEMENTS

    em = np.array([element_mass(e) for e in ELEMENTS])
    delta = [round(float(np.dot(np.asarray(r.delta, float), em)), 6) for r in va.va_rules()]
    rate = [round(float(x), 5) for x in va.VATier(va.va_dir()).rule_np_rate()]
    assert len(rate) == len(delta), (len(rate), len(delta))
    return delta, rate


def cell_source(cfg: dict, library_only: bool = False) -> str:
    """The appended cell: settings header (generated) + ``T1_CELL``."""
    delta, rate = rule_tables()
    head = [
        "# ===== Ours (T1 anchor): settings (generated by scripts/make_t1_anchor.py; edit here only) =====",
        f"# git {os.environ.get('T1_GIT_TAG') or _git_commit()}",
    ]
    for k, v in cfg.items():
        head.append(f"{k} = {v!r}")
    head.append(f"T1_RULE_DELTA = {delta!r}")
    head.append(f"T1_RULE_NP = {rate!r}")
    head.append(f"_T1_ADDUCTS = {pprint.pformat(_adduct_table(), sort_dicts=False, width=110)}")
    if library_only:
        head.append("T1_LIBRARY_ONLY = True")
    return "\n".join(head) + "\n" + T1_CELL.strip("\n") + "\n"


def library(cfg: dict | None = None) -> dict:
    """The cell's functions in a namespace, with our local casmi modules as the package (offline use)."""
    from casmi import config, fragments, va

    g: dict = {"__name__": "t1_library", "T1_PKG": {"config": config, "va": va, "fragments": fragments}}
    exec(compile(cell_source(dict(DEFAULT_CFG, **(cfg or {})), library_only=True), "t1_cell", "exec"), g)  # noqa: S102
    return g


# ======================================================================================
# 2. offline kill check on the np-examples mock
# ======================================================================================

def _log():
    from casmi.log import get_logger
    return get_logger("make_t1_anchor")


def mock_inputs(variant: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """M1: the 250 enveda-np-examples (valpack NP-TIMS) and their spectra in the test.parquet schema
    ('all': the 1,184 train spectra; 'val': the 599 valpack query spectra)."""
    m = pd.read_parquet(paths.PROCESSED / "va" / "valpack" / "molecules.parquet")
    m = m[m["set"] == "NP-TIMS"].reset_index(drop=True)
    cols = ["molecule_id", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"]
    if variant == "val":
        q = pd.read_parquet(paths.PROCESSED / "va" / "valpack" / "queries_np_tims.parquet", columns=cols)
    else:
        s = pd.read_parquet(paths.PROCESSED / "train" / "spectra" / "spectra_enveda-np-examples.parquet",
                            columns=["inchikey14"] + cols[1:])
        k2m = dict(zip(m["ik14"], m["molecule_id"]))
        s["molecule_id"] = s["inchikey14"].map(k2m)
        assert s["molecule_id"].notna().all(), "np-examples spectrum without a valpack molecule"
        q = s[cols]
    return m, q.sort_values(["molecule_id"], kind="mergesort").reset_index(drop=True)


def _pipeline_lists(cell: str, k: int = 3) -> tuple[dict[str, list[str]], dict[str, float], dict[str, bool]]:
    """R8 val predictions in one world: molecule -> top-k SMILES, library confidence (max lib_cos_max over the
    candidates), rank-1 correct."""
    v = pd.read_parquet(paths.PROCESSED / "ranker" / f"val_preds_{cell}.parquet")
    v = v[v["set"] == "NP-TIMS"].sort_values(["molecule_id", "rank"], kind="mergesort")
    top = {m: g["smiles"].astype(str).tolist()[:k] for m, g in v.groupby("molecule_id", sort=True)}
    ok = {m: bool(g["is_truth"].iloc[0]) for m, g in v.groupby("molecule_id", sort=True)}
    F = pd.read_parquet(paths.PROCESSED / "features" / "fast" / f"np_tims__{cell}.parquet",
                        columns=["molecule_id", "lib_cos_max"])
    conf = F.groupby("molecule_id")["lib_cos_max"].max().fillna(0.0).to_dict()
    return top, {m: float(conf.get(m, 0.0)) for m in top}, ok


def _tanimoto(m: pd.DataFrame) -> np.ndarray:
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator

    RDLogger.DisableLog("rdApp.*")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in m["smiles"]]
    return np.array([DataStructs.BulkTanimotoSimilarity(f, fps) for f in fps])


ORDERS = {   # ranking variants evaluated on the mock (weights of z-scores within the window)
    "fa": {"fa": 1.0},
    "fsh": {"fsh": 1.0, "fa": 0.01},
    "fa+fsh": {"fa": 1.0, "fsh": 1.0},
    "fa+fsh+prior": {"fa": 1.0, "fsh": 1.0, "prior": 0.5},
    "prior": {"prior": 1.0, "fa": 0.01},
    "fa+fsh+nsrc": {"fa": 1.0, "fsh": 1.0, "nsrc": 0.5},
    "prior+frag+nsrc": {"prior": 1.0, "fa": 0.3, "fsh": 0.3, "nsrc": 0.3},    # the cell's default T1_W
}


def _rank_rows(rows: pd.DataFrame, w: dict) -> pd.DataFrame:
    """Per (mode, query): candidates ordered by the weighted z-score sum (ties by ik14); adds 'r', 'score', 'gap'."""
    def z(x):
        sd = x.std(ddof=0)
        return (x - x.mean()) / sd if sd > 1e-12 else x * 0.0

    out = []
    for _, g in rows.groupby(["mode", "q"], sort=True):
        s = sum(float(w.get(k, 0.0)) * z(g[k] if k != "nsrc" else np.log(g[k])) for k in ("fa", "fsh", "prior", "nsrc"))
        g = g.assign(score=s).sort_values(["score", "arank", "ik14"], ascending=[False, True, True], kind="mergesort")
        g["r"] = np.arange(1, len(g) + 1)
        sc = g["score"].to_numpy()
        g["gap"] = (sc[0] - sc[1]) if len(sc) > 1 else 99.0
        out.append(g)
    return pd.concat(out, ignore_index=True) if out else rows.assign(r=[], score=[], gap=[])


def _metrics(ranked: pd.DataFrame, n_all: int, weak_ids: set, mode: str) -> dict:
    g = ranked[ranked["mode"] == mode]
    per = g.groupby("q").agg(n=("ik14", "size"), cos=("cos", "max"))
    tr = g[g["truth"]].groupby("q")["r"].min()
    per["truth_r"] = tr.reindex(per.index).fillna(0).astype(int)
    per["weak"] = [q in weak_ids for q in per.index]
    res = {}
    for name, sel, denom in (("all", per, n_all), ("weak", per[per["weak"]], n_all)):
        t = sel["truth_r"]
        res[name] = {"queries_with_window": int(len(sel)), "reach": round(float((t > 0).sum()) / denom, 4),
                     "H1": round(float((t == 1).sum()) / denom, 4), "H3": round(float(((t > 0) & (t <= 3)).sum()) / denom, 4),
                     "H1_random": round(float(np.where(t > 0, 1.0 / sel["n"].clip(lower=1), 0.0).sum()) / denom, 4),
                     "window_median": float(sel["n"].median()) if len(sel) else 0.0,
                     "window_median_hits": float(sel.loc[t > 0, "n"].median()) if (t > 0).any() else 0.0,
                     "top1_given_reach": round(float((t == 1).sum()) / max(1, int((t > 0).sum())), 3)}
    return res


def mock(a: argparse.Namespace) -> int:
    log = _log()
    t0 = time.time()
    MOCK_DIR.mkdir(parents=True, exist_ok=True)
    m, q = mock_inputs(a.spectra)
    ids = m["molecule_id"].astype(str).tolist()
    truth = {str(r.molecule_id): set(str(r.ik14_group).split(";")) | {str(r.ik14), str(r.truth_ik14)}
             for r in m.itertuples(index=False)}
    smi = dict(zip(m["molecule_id"].astype(str), m["smiles"].astype(str)))
    pos_only = q.assign(p=q["ionization_mode"].astype(str).str.lower().str.startswith("pos")).groupby("molecule_id")["p"].all()
    weak_ids = {str(k) for k, v in pos_only.items() if v}
    has_neg = {str(k) for k, v in pos_only.items() if not v}
    L = library()
    spec, masses = L["_t1_spectra"](q)
    err = np.array([(masses[i] - mm) / mm * 1e6 for i, mm in zip(ids, m["mono_mass"]) if i in masses])
    log.info("M1 %s: %d molecules, %d spectra, positive-only %d; neutral-mass error ppm p5/50/95 %s", a.spectra, len(ids),
             len(q), len(weak_ids), np.round(np.percentile(err, [5, 50, 95]), 2).tolist())
    edges = L["_t1_edges"](spec, masses, ids, ids)
    T = _tanimoto(m)
    ix = {k: i for i, k in enumerate(ids)}
    tan = np.array([T[ix[a_], ix[b_]] for a_, b_ in edges]) if edges else np.zeros(0)
    deg: dict[str, int] = {}
    for a_, b_ in edges:
        deg[a_] = deg.get(a_, 0) + 1
        deg[b_] = deg.get(b_, 0) + 1
    net = {"edges": len(edges), "precision_tan>=0.45": round(float((tan >= 0.45).mean()), 3) if len(tan) else None,
           "median_tanimoto": round(float(np.median(tan)), 3) if len(tan) else None,
           "molecules_on_edge": len(deg), "share_on_edge": round(len(deg) / len(ids), 4),
           "edges_per_molecule_mean": round(2 * len(edges) / len(ids), 3),
           "degree_hist": {str(k): int(v) for k, v in sorted(pd.Series(list(deg.values())).value_counts().items())},
           "weak_on_edge": len([x for x in deg if x in weak_ids]),
           "by_cos": {}}
    for c in (0.6, 0.7, 0.8, 0.9):
        e = [k for k, v in edges.items() if v["cos"] >= c]
        tt = np.array([T[ix[x], ix[y]] for x, y in e]) if e else np.zeros(0)
        net["by_cos"][str(c)] = {"edges": len(e), "precision": round(float((tt >= 0.45).mean()), 3) if len(tt) else None}
    log.info("network %s", net)

    # anchor worlds: oracle, R8 in C1 / C2-NP, and the test class mix
    top1, conf1, ok1 = _pipeline_lists("C1")
    top2, conf2, ok2 = _pipeline_lists("C2-NP")

    strict: dict[str, set] = {}

    def anchors_for(name: str, world: dict[str, str], k: int) -> dict[str, list[tuple[str, int]]]:
        out, st = {}, set()
        for mid in ids:
            w = world[mid]
            if w == "oracle":
                out[mid] = [(smi[mid], 1)]
                st.add(mid)
                continue
            lst, conf = (top1, conf1) if w == "C1" else (top2, conf2)
            cand = lst.get(mid, [])
            if w == "C3":     # novel in this world: its list holds no correct structure
                cand = [s for s in cand if L["_t1_ik14"](s) not in truth[mid]]
            if not cand or not (conf.get(mid, 0.0) >= 0.825 or mid in has_neg):
                continue      # in the weak group of its world: not an anchor
            out[mid] = [(s, r + 1) for r, s in enumerate(cand[:k])]
            if conf.get(mid, 0.0) >= 0.825:
                st.add(mid)
        strict[name] = st
        return out

    modes: dict[str, dict] = {"oracle": anchors_for("oracle", {i: "oracle" for i in ids}, 1),
                              "pipe_C1": anchors_for("pipe_C1", {i: "C1" for i in ids}, 1),
                              "pipe_C2": anchors_for("pipe_C2", {i: "C2" for i in ids}, 1),
                              "pipe_C1_k3": anchors_for("pipe_C1_k3", {i: "C1" for i in ids}, 3)}
    rng = np.random.default_rng(20261207)
    for s in range(a.mix_draws):
        w = rng.choice(["C1", "C2", "C3"], size=len(ids), p=[0.16, 0.38, 0.46])
        modes[f"pipe_mix{s}"] = anchors_for(f"pipe_mix{s}", dict(zip(ids, w)), 1)
    pkg = L["T1_PKG"]
    rows = []
    for mode, anc in modes.items():
        n_fire_src = 0
        for qid in ids:
            own = {o: v for o, v in anc.items() if o != qid}
            ranked, n_src = L["_t1_propose"](pkg, spec, masses, edges, qid, own, set())
            n_fire_src += bool(n_src)
            for c in ranked:
                rows.append({"mode": mode, "q": qid, "ik14": c["ik14"], "truth": c["ik14"] in truth[qid],
                             "fa": c["fa"], "fsh": c["fsh"], "prior": c["prior"], "nsrc": c["nsrc"], "cos": c["cos"],
                             "arank": c["arank"], "ppm": c["ppm"],
                             "strict": any(x in strict[mode] for x in c["anchors"])})
        log.info("mode %s: anchors %d, queries with a source %d, rows so far %d (%.0f s)", mode, len(anc), n_fire_src,
                 len(rows), time.time() - t0)
    R = pd.DataFrame(rows)
    R.to_parquet(MOCK_DIR / f"mock_rows_{a.spectra}.parquet", index=False)
    out: dict = {"built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git": _git_commit(),
                 "spectra": a.spectra, "n_molecules": len(ids), "n_spectra": int(len(q)),
                 "positive_only": len(weak_ids), "mass_err_ppm_p5_50_95": np.round(np.percentile(err, [5, 50, 95]), 2).tolist(),
                 "network": net, "anchors": {k: len(v) for k, v in modes.items()}, "orders": {}}
    tppm = R[R["truth"]]["ppm"]
    out["truth_ppm_p1_50_99"] = np.round(np.percentile(tppm, [1, 50, 99]), 2).tolist() if len(tppm) else None
    mixes = [k for k in modes if k.startswith("pipe_mix")]
    for oname, w in ORDERS.items():
        rk = _rank_rows(R, w)
        res = {mode: _metrics(rk, len(ids), weak_ids, mode) for mode in modes if not mode.startswith("pipe_mix")}
        mx = [_metrics(rk, len(ids), weak_ids, mm) for mm in mixes]
        res["pipe_mix_mean"] = {grp: {k: round(float(np.mean([x[grp][k] for x in mx])), 4) for k in mx[0][grp]}
                                for grp in ("all", "weak")} if mx else {}
        out["orders"][oname] = res
        log.info("order %s: oracle %s | mix %s", oname, res["oracle"], res.get("pipe_mix_mean"))
    # rank-1 rule on the chosen order: precision and firing share over all molecules (pipeline mix, weak queries)
    best = a.order
    rk = _rank_rows(R, ORDERS[best])
    top = rk[rk["r"] == 1]
    r1 = []
    for c in (0.7, 0.8, 0.85, 0.9, 0.95):
        for gap in (0.0, 0.5, 1.0, 1.5, 2.0):
            rec = {"cos": c, "gap": gap}
            for grp, modes_ in (("mix", mixes), ("C1", ["pipe_C1"]), ("oracle", ["oracle"])):
                fire, hit = [], []
                for mm in modes_:
                    t = top[(top["mode"] == mm) & (top["cos"] >= c) & (top["gap"] >= gap) & top["strict"]
                            & top["q"].isin(weak_ids)]
                    fire.append(len(t) / len(ids))
                    hit.append(float(t["truth"].mean()) if len(t) else 0.0)
                rec[f"{grp}_fire"] = round(float(np.mean(fire)), 4)
                rec[f"{grp}_P1"] = round(float(np.mean(hit)), 3)
            r1.append(rec)
    out["rank1_rule"] = r1
    ok_r1 = [r for r in r1 if r["mix_P1"] >= 0.45 and r["mix_fire"] >= 0.03]
    out["rank1_gate"] = ok_r1[0] if ok_r1 else None
    o = out["orders"][best]
    out["kill_check"] = {
        "order": best,
        "oracle_H3_all": o["oracle"]["all"]["H3"], "oracle_H3_weak": o["oracle"]["weak"]["H3"],
        "oracle_pass(H3>=0.04)": o["oracle"]["all"]["H3"] >= 0.04,
        "pipe_mix_H1_weak": o["pipe_mix_mean"]["weak"]["H1"], "pipe_mix_H1_all": o["pipe_mix_mean"]["all"]["H1"],
        "pipe_C1_H1_weak": o["pipe_C1"]["weak"]["H1"], "pipe_C2_H1_weak": o["pipe_C2"]["weak"]["H1"],
        "pipeline_pass(H1>=0.015, mix, weak queries)": o["pipe_mix_mean"]["weak"]["H1"] >= 0.015,
    }
    out["seconds"] = round(time.time() - t0, 1)
    (MOCK_DIR / f"mock_{a.spectra}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    log.info("kill check %s", out["kill_check"])
    log.info("rank-1 gate %s", out["rank1_gate"])
    log.info("wrote %s in %.0f s", MOCK_DIR / f"mock_{a.spectra}.json", time.time() - t0)
    return 0


# ======================================================================================
# 3. notebook, Kaggle
# ======================================================================================

def fork_notebook(refresh: bool = False) -> tuple[dict, dict]:
    """Our fork's source and metadata (pulled once, cached under dist/kaggle/t1_anchor/)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_p, meta_p = OUT_DIR / "fork.ipynb", OUT_DIR / "fork.meta.json"
    if refresh or not nb_p.is_file() or not meta_p.is_file():
        d = kc.get_v1("kernels/pull", {"userName": FORK_OWNER, "kernelSlug": FORK_SLUG})
        nb_p.write_text(json.dumps(json.loads(d["blob"]["source"]), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        meta_p.write_text(json.dumps(d["metadata"], indent=1) + "\n")
    nb = json.loads(nb_p.read_text(encoding="utf-8"))
    meta = json.loads(meta_p.read_text())
    h = code_sha(nb)
    if not h.startswith(FORK_CODE_SHA):
        kc.die(f"fork code sha256 {h[:16]} != expected {FORK_CODE_SHA} (fork changed?)")
    return nb, meta


def _cfg(a: argparse.Namespace) -> dict:
    cfg = dict(DEFAULT_CFG)
    if getattr(a, "pos", None):
        cfg["T1_POS"] = int(a.pos)
    if getattr(a, "nonweak_pos", None):
        cfg["T1_NONWEAK_POS"] = int(a.nonweak_pos)
    if getattr(a, "no_exercise", False):
        cfg["T1_COMMIT_EXERCISE"] = False
    return cfg


def build(cfg: dict, commit_mode: str | None = None) -> dict:
    """The fork's cells unchanged plus our cell (``commit_mode`` as in scripts/make_va_insert.py)."""
    nb, _ = fork_notebook()
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    edited = []
    if commit_mode is not None:
        assert commit_mode in ("fast", "smoke"), commit_mode
        line0 = "COMMIT_MODE = 'smoke'         #"
        hits = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and line0 in c["source"]]
        assert len(hits) == 1 and out["cells"][hits[0]]["source"].count(line0) == 1, hits
        line1 = f"COMMIT_MODE = '{commit_mode}'".ljust(len(line0) - 1) + "#"
        if line1 != line0:
            out["cells"][hits[0]]["source"] = out["cells"][hits[0]]["source"].replace(line0, line1)
            edited = hits
    cell = _code(cell_source(cfg))
    cell["id"] = "t1-anchor"
    out["cells"].append(cell)
    for i, c in enumerate(out["cells"]):
        c.setdefault("metadata", {})
        c["id"] = c.get("id") or f"c{i:02d}"
    out.setdefault("metadata", {})["t1_anchor"] = {
        "fork": f"{FORK_OWNER}/{FORK_SLUG}", "fork_code_sha256": code_sha(nb), "fork_cells": len(nb["cells"]),
        "appended": 1, "edited_fork_cells": edited, "commit_mode": commit_mode or "fork default (smoke)",
        "git": _git_commit()}
    n = len(nb["cells"])
    same = [_src(a) == _src(b) for a, b in zip(out["cells"][:n], nb["cells"])]
    assert [i for i, ok in enumerate(same) if not ok] == edited
    if not edited:
        assert code_sha({"cells": out["cells"][:n]}) == code_sha(nb)
    return out


def write(a: argparse.Namespace) -> tuple[Path, dict]:
    cfg = _cfg(a)
    nb = build(cfg, getattr(a, "commit_mode", None))
    src = _src(nb["cells"][-1])
    for bad in ("/home/", "/root/"):
        if bad in src:
            kc.die(f"appended cell would contain a local path ({bad})")
    if "\u2014" in src:
        kc.die("appended cell contains an em-dash")
    compile(src, "t1_anchor_cell", "exec")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{a.slug}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = nb["metadata"]["t1_anchor"]
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells (fork + 1; edited fork cells "
           f"{md['edited_fork_cells']}, COMMIT_MODE {md['commit_mode']}), config "
           f"{ {k: cfg[k] for k in ('T1_POS', 'T1_R1', 'T1_ANCHOR_K', 'T1_COS', 'T1_WIN_PPM', 'T1_W')} }")
    return path, cfg


def push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    path, cfg = write(a)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = fork_notebook()
    if kc.dataset_status(own, CODE_DATASET) != "READY":
        kc.die(f"dataset {own}/{CODE_DATASET} is not READY")
    datasets = list(meta["datasetDataSources"])
    if f"{own}/{CODE_DATASET}" not in datasets:
        datasets.append(f"{own}/{CODE_DATASET}")
    title = TITLE + a.slug[len(SLUG):].replace("-", " ") if a.slug.startswith(SLUG) else a.slug
    body = {"slug": f"{own}/{a.slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": datasets,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    t_try = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        busy = "session count" in str(problems.get("error", "")).lower()
        if busy and time.time() - t_try < a.retry_gpu_s:
            kc.say(f"  {problems['error']} - retry in {a.retry_every_s:.0f} s ({time.time() - t_try:.0f} s waited)")
            time.sleep(a.retry_every_s)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')} (session {d.get('kernelSessionId')})")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": a.slug, "version": ver, "session": d.get("kernelSessionId"),
                             "cfg": {k: cfg[k] for k in ("T1_POS", "T1_R1", "T1_ANCHOR_K", "T1_COS", "T1_WIN_PPM", "T1_W")},
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, default=str) + "\n")
    kc.say(f"  {len(datasets)} datasets, kernel sources {meta['kernelDataSources']}, GPU {body['machineShape']}, "
           f"docker {'pinned to the fork' if 'dockerImage' in body else 'default'}")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": a.slug})["metadata"]
        kc.say(f"  kernel metadata: docker {pm.get('dockerImage')}, private {pm.get('isPrivate')}, "
               f"internet {pm.get('enableInternet')}, machine {pm.get('machineShape')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    t0 = time.time()
    st = kc.wait_kernel(own, a.slug, timeout_s=a.timeout, poll_s=120)
    kc.say(f"kernel {own}/{a.slug} v{ver}: {st} after {time.time() - t0:.0f} s")
    if a.fetch:
        fetch(own, f"v{ver}", a.slug)
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, tag: str, slug: str = SLUG) -> Path:
    import re

    import requests

    dest = ROOT / "dist" / "kaggle" / "output" / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    keep = re.compile(r"^(submission[^/]*\.csv|t1_anchor_[a-z]+\.(json|csv)|000-v66ag-proof\.json)$")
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
            if not keep.match(name):
                continue
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / name).write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if "[t1-anchor]" in line or "[strat]" in line:
            kc.say("  " + line[:1500])
    return dest


def local(a: argparse.Namespace) -> int:
    """Run the appended cell on a local stand-in of /kaggle/working (T1_WORK_DIR), our local casmi as the package."""
    from casmi import config, fragments, va

    cfg = _cfg(a)
    src = cell_source(cfg)
    os.environ["T1_WORK_DIR"] = str(Path(a.work).resolve())
    os.environ["T1_INPUT_DIR"] = str(Path(a.input).resolve()) if a.input else str(Path(a.work).resolve())
    g: dict = {"__name__": "__main__", "IS_RERUN": bool(a.rerun), "NB_T0": time.time(), "COMP": Path(a.comp),
               "T1_PKG": {"config": config, "va": va, "fragments": fragments}}
    exec(compile(src, "t1_anchor_cell", "exec"), g)  # noqa: S102 - our own generated cell
    return 0 if str(g["T1_STATE"].get("status", "")).startswith(("applied", "no ", "exercised")) else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("mock", "notebook", "push", "status", "fetch", "local", "pull-fork", "cancel"))
    p.add_argument("--spectra", default="all", choices=("all", "val"), help="mock: np-examples spectra used")
    p.add_argument("--order", default="prior+frag+nsrc", choices=sorted(ORDERS), help="mock: ranking order for the rank-1 rule")
    p.add_argument("--mix-draws", type=int, default=10)
    p.add_argument("--session", type=int, default=None)
    p.add_argument("--owner", default=None)
    p.add_argument("--slug", default=SLUG)
    p.add_argument("--pos", type=int, default=None)
    p.add_argument("--nonweak-pos", type=int, default=None, help="also non-weak molecules, product at this rank")
    p.add_argument("--no-exercise", action="store_true")
    p.add_argument("--commit-mode", default=None, choices=("fast", "smoke"))
    p.add_argument("--retry-gpu-s", type=float, default=0.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--timeout", type=float, default=9.5 * 3600)
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--work", default=None)
    p.add_argument("--input", default=None)
    p.add_argument("--comp", default=None)
    p.add_argument("--rerun", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "mock":
        return mock(a)
    if a.cmd == "cancel":
        if not a.session:
            kc.die("cancel needs --session (see dist/kaggle/t1_anchor/pushes.jsonl)")
        kc.say(str(kc.rpc("kernels.KernelsApiService", "CancelKernelSession", {"kernelSessionId": a.session})))
        return 0
    if a.cmd == "pull-fork":
        fork_notebook(refresh=True)
        return 0
    if a.cmd == "notebook":
        write(a)
        return 0
    if a.cmd == "push":
        return push(a)
    if a.cmd == "status":
        own = kc.owner(a.owner)
        st, msg = kc.kernel_status(own, a.slug)
        kc.say(f"{own}/{a.slug}: {st} {msg}")
        return 0
    if a.cmd == "fetch":
        fetch(kc.owner(a.owner), a.version_tag, a.slug)
        return 0
    if not a.work or not a.comp:
        kc.die("local needs --work and --comp")
    return local(a)


if __name__ == "__main__":
    sys.exit(main())
