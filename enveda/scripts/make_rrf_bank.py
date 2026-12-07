"""W4 bank kernel: the patched 0.527 fork run on a labelled bank instead of the test.

``--bank np`` (kernel casmi26-0527-bank-np, a second run for NP-specific gates only, dataset casmi-bank-np-v1 from ``scripts/build_bank.py np``): the
250 enveda-np-examples (589 spectra in the test format) with their structures' spectra removed from train.parquet in
the kernel (the 265 InChIKey14 of bank_exclude_ik14.txt: 57,273 rows of every library), so every train-built library
misses them (class-2 simulation on Enveda timsTOF NPs). NPX (cell 22) and NPF (cell 23) still read the example
metadata (ingest_lib, InChIKey14, SMILES; no spectra) of the full file, as on the board; NPX's table holds a bank
answer only if it is a natural-product table entry. External libraries are not filtered (hits flagged in the
truth: ext_gnps_full 76, ext_knowledge_ext_ref 30; the latter are linked to train SIDs in the frozen pipeline's
external reference cache, so scripts/eval_arbiter_bank.py drops them by default).

``--bank v1`` (kernel casmi26-0527-bank-v1, dataset casmi-bank-v1; run FIRST, the honest judge):

The bank (400 out-of-train timsTOF molecules, 1,294 spectra, test schema; 392 are drug-like Enveda-180 Zenodo
structures, so bank numbers are an UPPER BOUND on the fork scorers' strength for NPs) answers what the board
cannot: in-list MRR and top-1 of v10 / v9 / CrossPhys / v11 / ICEBERG / GLACIER and of the two W4 families, the
fork's own MRR, and the gain of W4-a and of ungated RRF (scripts/eval_w4_bank.py, offline).

Built from the W4 arm notebook (scripts/make_rrf.py: cell 36 dump patch, RRF cell) with RRF_MODE='off', plus:

1. a setup cell before cell 2: copies the bank test / sample to /kaggle/working/bank-mass-spectra (train.parquet is a
   symlink to the competition's, as the frozen pipeline's own smoke_comp does), sets
   KAGGLE_IS_COMPETITION_RERUN=1 (every stage takes its scoring-rerun path: all 400 molecules, no smoke subset),
   BANK_COMP, CASMI_TEST_PATH, CASMI_SAMPLE_PATH, and redirects glob.glob / glob.iglob / Path.glob / Path.rglob
   results that are the competition's test.parquet or sample_submission.csv to the bank copies (cells 14-24 and
   36 search /kaggle/input themselves);
2. a cell after cell 2: COMP, TEST_SIGNATURE, IS_RERUN, RUN_PIPELINE, SHOW, SAMPLE_IDS from the bank;
3. cell 6 (pinned sources) repacked with the frozen 0.465 pipeline patched in two places, the only two that
   locate the test in that child process: cell 26 ``find('test.parquet' | 'sample_submission.csv')`` returns the
   BANK_COMP file, cell 28's preflight accepts BANK_COMP as the input directory. FROZEN_SHA256 follows;
4. cell 36 also writes w4_lists.json (the lists the scorers saw: top 25 incl. the AN2 analog, FC order, AN2) and
   exports sanpier's _C2_E160_STATE (scripts/make_swap.py ``add_swap``);
5. the deployed tail of casmi26-0527-nlc-swap after the proof cell (``stack_tail``): bank_lists_fork.csv snapshot,
   the NLC cell verbatim, bank_lists_nlc.csv snapshot, the swap cell (arm a, cap 15; one added line keeps every arm's
   full eligible list in _C2_BANK_ALL), then a dump cell (ours, read-only);
6. a per-cell timer (IPython pre/post_run_cell events, at the end of the setup cell): bank_stage_times.json.

Dump for the offline harness (all fetched by ``fetch``): the list of every stage (submission_pre_overlay / _pre_e160 /
_pre_strat / _pre_rrf.csv, bank_lists_fork / _nlc / _final.csv, submission_pre_nlc / _pre_c2probe.csv),
w4_scores.json + w4_icegl.json + bank_e160_state.json (the six scorer dicts, ICE candidates, top-25 lists, e160
audit), bank_dump.json (file hashes, per-molecule scorer coverage, library_max by source and as e160 uses it, the weak
group and NLC's weak gate, ionization modes, NLC state, swap summary, per-cell times), bank_swap_all.json (arms a, b,
c uncapped with margins), c2a_real_audit.json, nlc_report.json, the e160 / strat audits, frozen evidence and neural
features.

Push protocol (docs/AGENT_RULES.md GPU leases): ``push`` waits for ``--after-started SLUG`` to be RUNNING, then for a
free slot (scripts/gpu_slots.py), writes logs/gpu_lease/<slug>, and removes it when the kernel ends.

bank_truth.parquet is in the attached dataset; nothing in the notebook reads it (only the offline evaluation).
This kernel is never submitted and the bank is never attached to an arm kernel.

Commands::

    python scripts/make_rrf_bank.py notebook [--bank np|v1]
    python scripts/make_rrf_bank.py push [--bank np] [--after-started casmi26-0527-nlc-swap] [--wait --fetch]
    python scripts/make_rrf_bank.py wait [--bank np] --fetch
    python scripts/make_rrf_bank.py status | fetch [--bank np] [--version-tag v1]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import lzma
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_rrf as mr  # noqa: E402

ROOT = kc.ENV_ROOT
BANKS = {   # --bank: v1 (default: the honest judge, 400 molecules out of train and out of every fork library) or np
            # (the 250 enveda-np-examples, spectra removed in the kernel; scorers trained on them: NP-specific gates only)
    "np": {"slug": "casmi26-0527-bank-np", "title": "CASMI26 0527 bank np", "dataset": "ograhulrajkumar/casmi-bank-np-v1"},
    "v1": {"slug": "casmi26-0527-bank-v1", "title": "CASMI26 0527 bank v1", "dataset": "ograhulrajkumar/casmi-bank-v1"},
}
BANK = "v1"
SLUG, TITLE, BANK_DATASET = (BANKS[BANK][k] for k in ("slug", "title", "dataset"))


def use_bank(kind: str) -> None:
    global BANK, SLUG, TITLE, BANK_DATASET
    BANK = kind
    SLUG, TITLE, BANK_DATASET = (BANKS[kind][k] for k in ("slug", "title", "dataset"))
PINNED_INDEX = 6

BANK_SETUP = r'''
# ===== Ours (W4 bank) 1/2: this notebook runs on a labelled bank (casmi-bank-np-v1 / casmi-bank-v1), never on the test =====
# The bank test / sample go to /kaggle/working/bank-mass-spectra (train.parquet: a symlink to the competition's, as the frozen
# pipeline's smoke_comp). Every stage takes its scoring-rerun path (KAGGLE_IS_COMPETITION_RERUN=1). Searches of
# /kaggle/input that return the competition's test.parquet / sample_submission.csv return the bank copies instead
# (glob.glob, glob.iglob, Path.glob, Path.rglob in this process; the frozen pipeline child is patched in cell 6).
BANK_MODE = True
import os as _bk_os, glob as _bk_glob, pathlib as _bk_pl, shutil as _bk_sh
_bk_hits = sorted(_bk_glob.glob('/kaggle/input/**/bank_test.parquet', recursive=True), key=len)
assert _bk_hits, 'attach the bank dataset (casmi-bank-np-v1 or casmi-bank-v1)'
_BK_DIR = _bk_os.path.dirname(_bk_hits[0])
_BK_COMP_SRC = next(p for p in ('/kaggle/input/competitions/enveda-CASMI26-molecule-id-mass-spectra',
                                '/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra',
                                '/kaggle/input/enveda-casmi26-molecule-id-mass-spectra')
                    if _bk_os.path.isfile(p + '/train.parquet'))
BANK_COMP = '/kaggle/working/bank-mass-spectra'   # 'mass-spectra' in the name: every locator's sort key ranks it first
_bk_os.makedirs(BANK_COMP, exist_ok=True)
_bk_sh.copyfile(_BK_DIR + '/bank_test.parquet', BANK_COMP + '/test.parquet')
_bk_sh.copyfile(_BK_DIR + '/bank_sample_submission.csv', BANK_COMP + '/sample_submission.csv')
# NP bank (bank_exclude_ik14.txt in the bank dataset): the bank structures' spectra leave the library. Every train row
# whose InChIKey14 is listed (the bank structures and the train structures sharing their metric key) is dropped from
# a copy of train.parquet in /tmp/bank-train (outside the output); BANK_COMP/train.parquet points to it and searches
# that return the competition's train.parquet return it too. Every train-built library (the frozen pipeline's
# spectrum cache, the analog library, D-L1 anchors, UNIQ, VT parent spectra, E180X sets, the member keys) reads this
# copy. NPX / NPF read only (ingest_lib, inchikey14, smiles) of the full file (BANK_META_TRAIN, cells 22-23).
_BK_TRAIN_SRC = _BK_COMP_SRC + '/train.parquet'
_BK_EXCL = _BK_DIR + '/bank_exclude_ik14.txt'
BANK_NP = _bk_os.path.isfile(_BK_EXCL)
_BK_NAMES = ('test.parquet', 'sample_submission.csv') + (('train.parquet',) if BANK_NP else ())
_bk_train_info = {}
if BANK_NP:
    import collections as _bk_col, time as _bk_time
    import pyarrow as _bk_pa, pyarrow.compute as _bk_pc, pyarrow.parquet as _bk_pq
    _bk_t0 = _bk_time.time()
    _bk_x = sorted({_l.strip() for _l in open(_BK_EXCL) if _l.strip()})
    assert len(_bk_x) >= 250 and all(len(_k) == 14 for _k in _bk_x), len(_bk_x)
    _bk_dst = '/tmp/bank-train/train.parquet'
    _bk_os.makedirs('/tmp/bank-train', exist_ok=True)
    _bk_pf = _bk_pq.ParquetFile(_BK_TRAIN_SRC)
    _bk_vs = _bk_pa.array(_bk_x, type=_bk_pa.string())
    _bk_drop, _bk_nin, _bk_nout = _bk_col.Counter(), 0, 0
    with _bk_pq.ParquetWriter(_bk_dst + '.part', _bk_pf.schema_arrow, compression='zstd') as _bk_w:
        for _bk_i in range(_bk_pf.num_row_groups):
            _bk_tb = _bk_pf.read_row_group(_bk_i)
            _bk_m = _bk_pc.fill_null(_bk_pc.is_in(_bk_tb['inchikey14'], value_set=_bk_vs), False)
            _bk_drop.update(_bk_tb.filter(_bk_m)['ingest_lib'].to_pylist())
            _bk_keep = _bk_tb.filter(_bk_pc.invert(_bk_m))
            _bk_w.write_table(_bk_keep)
            _bk_nin += _bk_tb.num_rows
            _bk_nout += _bk_keep.num_rows
            del _bk_tb, _bk_keep, _bk_m
    _bk_os.replace(_bk_dst + '.part', _bk_dst)
    _bk_chk = _bk_pq.read_table(_bk_dst, columns=['inchikey14', 'ingest_lib'])
    assert _bk_chk.num_rows == _bk_nout == _bk_nin - sum(_bk_drop.values()) and _bk_nin == _bk_pf.metadata.num_rows
    assert not _bk_pc.any(_bk_pc.is_in(_bk_chk['inchikey14'], value_set=_bk_vs)).as_py(), 'bank structure left in train'
    assert _bk_drop.get('enveda-np-examples', 0) > 0 and _bk_pq.read_schema(_bk_dst) == _bk_pf.schema_arrow
    del _bk_chk
    if _bk_os.path.lexists(BANK_COMP + '/train.parquet'):
        _bk_os.remove(BANK_COMP + '/train.parquet')
    _bk_os.symlink(_bk_dst, BANK_COMP + '/train.parquet')
    _bk_os.environ.update(BANK_META_TRAIN=_BK_TRAIN_SRC, BANK_EXCLUDE_FILE=_BK_EXCL)
    _bk_train_info = {'rows_in': _bk_nin, 'rows_out': _bk_nout, 'dropped_by_lib': dict(_bk_drop),
                      'exclude_ik14': len(_bk_x), 'seconds': round(_bk_time.time() - _bk_t0, 1)}
elif not _bk_os.path.lexists(BANK_COMP + '/train.parquet'):
    _bk_os.symlink(_BK_TRAIN_SRC, BANK_COMP + '/train.parquet')
_bk_os.environ.update(KAGGLE_IS_COMPETITION_RERUN='1', BANK_COMP=BANK_COMP,
                      CASMI_TEST_PATH=BANK_COMP + '/test.parquet', CASMI_SAMPLE_PATH=BANK_COMP + '/sample_submission.csv')
_BK_MAP = {_bk_os.path.realpath(_BK_COMP_SRC + '/' + n): BANK_COMP + '/' + n for n in _BK_NAMES}
_BK_COUNT = {'redirected': 0}


def _bk_map(p):
    try:
        s = _bk_os.fspath(p)
        if not isinstance(s, str) or _bk_os.path.basename(s) not in _BK_NAMES:
            return p
        t = _BK_MAP.get(_bk_os.path.realpath(s))
    except Exception:
        return p
    if t is None:
        return p
    _BK_COUNT['redirected'] += 1
    return type(p)(t) if isinstance(p, _bk_pl.PurePath) else t


if not getattr(_bk_glob, '_bk_patched', False):
    _bk_glob_glob, _bk_glob_iglob = _bk_glob.glob, _bk_glob.iglob
    _bk_path_glob, _bk_path_rglob = _bk_pl.Path.glob, _bk_pl.Path.rglob

    def _bk_g(*a, **k):
        return [_bk_map(p) for p in _bk_glob_glob(*a, **k)]

    def _bk_ig(*a, **k):
        return (_bk_map(p) for p in _bk_glob_iglob(*a, **k))

    def _bk_pg(self, *a, **k):
        return (_bk_map(p) for p in _bk_path_glob(self, *a, **k))

    def _bk_prg(self, *a, **k):
        return (_bk_map(p) for p in _bk_path_rglob(self, *a, **k))

    _bk_glob.glob, _bk_glob.iglob = _bk_g, _bk_ig
    _bk_pl.Path.glob, _bk_pl.Path.rglob = _bk_pg, _bk_prg
    _bk_glob._bk_patched = True
# Other inputs hold files named test.parquet too (e.g. a replay panel); as in the fork, the cells' locators pick the
# first of sorted(hits, key=('mass-spectra' not in path, len(path))): that must now be the bank copy, and no hit may
# still be the competition's file.
_bk_key = lambda p: ('mass-spectra' not in str(p).lower(), len(str(p)))
_bk_check = {}
for _bk_n in _BK_NAMES:
    for _bk_how, _bk_hits in (('glob', _bk_glob.glob('/kaggle/input/**/' + _bk_n, recursive=True)),
                              ('rglob', _bk_pl.Path('/kaggle/input').rglob(_bk_n))):
        _bk_hits = [str(p) for p in _bk_hits if 'sample_submission' not in str(p).split('/')]
        assert _bk_hits and sorted(_bk_hits, key=_bk_key)[0] == BANK_COMP + '/' + _bk_n, (_bk_n, _bk_how, _bk_hits)
        assert not any(_bk_os.path.realpath(p) in _BK_MAP for p in _bk_hits), (_bk_n, _bk_how, _bk_hits)
        _bk_check[_bk_n + ' ' + _bk_how] = len(_bk_hits)
print('[bank] setup:', {'bank_dir': _BK_DIR, 'comp': BANK_COMP, 'np_bank': BANK_NP, 'hits': _bk_check,
                        'train': _bk_train_info or 'symlink to the competition file',
                        'bank_files': sorted(_bk_os.listdir(_BK_DIR))}, flush=True)
# Per-cell wall times (the stage runtimes of the bank run): IPython's pre/post_run_cell events, written to
# /kaggle/working/bank_stage_times.json as each cell ends, so the file survives a later failure.
try:
    import json as _bkt_json
    import time as _bkt_time
    _BK_TIMES = []

    def _bkt_label(src):
        for ln in (src or '').split('\n'):
            if ln.strip():
                return ln.strip()[:120]
        return ''

    def _bkt_pre(info=None):
        _BK_TIMES.append({'n': len(_BK_TIMES), 'label': _bkt_label(getattr(info, 'raw_cell', '')), 't0': _bkt_time.time()})

    def _bkt_post(result=None):
        if not _BK_TIMES or 't1' in _BK_TIMES[-1]:
            return
        _e = _BK_TIMES[-1]
        _e.update(t1=_bkt_time.time(), ok=bool(getattr(result, 'success', True)))
        _e['s'] = round(_e['t1'] - _e['t0'], 2)
        try:
            with open('/kaggle/working/bank_stage_times.json', 'w') as _bkt_fh:
                _bkt_json.dump(_BK_TIMES, _bkt_fh, indent=0)
        except Exception:  # noqa: BLE001
            pass

    get_ipython().events.register('pre_run_cell', _bkt_pre)   # noqa: F821
    get_ipython().events.register('post_run_cell', _bkt_post)   # noqa: F821
    print('[bank] per-cell timer on', flush=True)
except Exception as _bkt_e:  # noqa: BLE001
    print('[bank] per-cell timer off:', repr(_bkt_e), flush=True)
'''

BANK_OVERRIDE = r'''
# ===== Ours (W4 bank) 2/2: the bank replaces the test in what cell 2 derived from COMP =====
COMP = Path(BANK_COMP)
_ids = pd.read_parquet(COMP / 'test.parquet', columns=['spectrum_id']).spectrum_id.astype(str)
TEST_SIGNATURE = hashlib.md5(','.join(sorted(_ids)).encode()).hexdigest()
del _ids
assert TEST_SIGNATURE != '654e030e4173780e945252b4a5adf70b'
IS_RERUN, RUN_PIPELINE, SHOW = True, True, False
SAMPLE_IDS = pd.read_csv(COMP / 'sample_submission.csv', dtype=str).molecule_id.tolist()
MODE = 'Bank run (scoring-rerun path)'
print('[bank] COMP', COMP, '| molecules', len(SAMPLE_IDS), '| signature', TEST_SIGNATURE, flush=True)
'''

BANK_SNAP = r'''
# ===== Ours (bank): snapshot of the 25-lists after {stage} -> bank_lists_{tag}.csv =====
try:
    import shutil as _bks_sh
    _bks_sh.copyfile('/kaggle/working/submission.csv', '/kaggle/working/bank_lists_{tag}.csv')
    print('[bank] lists after {stage}: bank_lists_{tag}.csv', flush=True)
except Exception as _bks_e:  # noqa: BLE001
    print('[bank] snapshot {tag} failed:', repr(_bks_e), flush=True)
'''

BANK_DUMP = r'''
# ===== Ours (bank): the dump an offline harness needs, on the same lists =====
# bank_dump.json: the list file of every stage (sha256, rows), per-molecule ICE / GL / neural coverage, library_max
# (frozen evidence, neural features, LIB_MAX, and the max e160 uses), the weak group (cell 37) and NLC's weak gate,
# ionization modes, NLC's report, the swap audit files, per-cell times. bank_e160_state.json: the six scorer dicts,
# the ICE candidates and the top-25 lists the scorers saw, e160's audit (from _C2_E160_STATE). bank_swap_all.json:
# every arm's (a, b, c) eligible lists, uncapped, with margins. Reads only; never changes submission.csv.
import hashlib as _bkd_hl
import json as _bkd_json
import math as _bkd_math
import os as _bkd_os
import shutil as _bkd_sh
_bkd_w = '/kaggle/working'
_BKD = {'errors': {}}


def _bkd_plain(o):
    if isinstance(o, dict):
        return {str(k): _bkd_plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set, frozenset)):
        return [_bkd_plain(v) for v in (sorted(o, key=str) if isinstance(o, (set, frozenset)) else o)]
    if hasattr(o, 'item') and not isinstance(o, (str, bytes)):
        try:
            o = o.item()
        except Exception:  # noqa: BLE001
            return str(o)
    if isinstance(o, float):
        return None if _bkd_math.isnan(o) or _bkd_math.isinf(o) else o
    if o is None or isinstance(o, (bool, int, str)):
        return o
    return str(o)


def _bkd_try(key, fn):
    try:
        _BKD[key] = _bkd_plain(fn())
    except Exception as _e:  # noqa: BLE001
        _BKD['errors'][key] = repr(_e)[:400]


def _bkd_write(name, obj):
    with open(_bkd_os.path.join(_bkd_w, name), 'w') as _fh:
        _bkd_json.dump(_bkd_plain(obj), _fh)
    return name


def _bkd_files():
    _bkd_sh.copyfile(_bkd_w + '/submission.csv', _bkd_w + '/bank_lists_final.csv')
    out = {}
    for _n in ('submission_pre_overlay.csv', 'submission_pre_e160.csv', 'submission_pre_strat.csv',
               'submission_pre_rrf.csv', 'bank_lists_fork.csv', 'submission_pre_nlc.csv', 'bank_lists_nlc.csv',
               'submission_pre_c2probe.csv', 'bank_lists_final.csv', 'w4_lists.json', 'w4_scores.json',
               'w4_icegl.json', 'nlc_report.json', 'c2a_real_audit.json', 'bank_stage_times.json'):
        _p = _bkd_os.path.join(_bkd_w, _n)
        if _bkd_os.path.isfile(_p):
            _b = open(_p, 'rb').read()
            out[_n] = {'sha256': _bkd_hl.sha256(_b).hexdigest(), 'bytes': len(_b), 'lines': _b.count(b'\n')}
    out['all_submission_csv'] = sorted(n for n in _bkd_os.listdir(_bkd_w) if n.startswith('submission') and n.endswith('.csv'))
    out['all_audit_json'] = sorted(n for n in _bkd_os.listdir(_bkd_w) if n.endswith('_audit.json'))
    return out


_BKD_NAMES = {'v10': '_v10_out', 'v9': '_v9_out', 'cp': '_cp_out', 'v11': '_v11_out', 'ice': '_ice_out', 'gl': '_gl_out'}


def _bkd_state():
    S = globals().get('_C2_E160_STATE')
    if not isinstance(S, dict):
        raise RuntimeError('_C2_E160_STATE missing')
    _bkd_write('bank_e160_state.json', {'scorers': {k: S.get(v) for k, v in _BKD_NAMES.items()},
                                        'ice_cands_by_mid': S.get('_ice_cands_by_mid'),
                                        'top25_by_mid': S.get('_top25_by_mid'), 'audit': S.get('_audit'),
                                        'is_rerun': S.get('_is_rerun')})
    ids = [str(m) for m in pd.read_csv(_bkd_w + '/submission.csv', dtype=str).molecule_id]
    cov = {}
    for m in ids:
        cov[m] = {k: len((S.get(v) or {}).get(m) or {}) for k, v in _BKD_NAMES.items()}
    return {'file': 'bank_e160_state.json', 'n_scored_by_mid': cov,
            'covered': {k: sum(1 for m in ids if cov[m][k]) for k in _BKD_NAMES}}


def _bkd_libmax():
    out = {}
    ev = pd.read_parquet(_bkd_w + '/frozen_candidate_evidence.parquet', columns=['molecule_id', 'library_max'])
    out['frozen_evidence'] = ev.groupby('molecule_id').library_max.max().to_dict()
    _p = _bkd_w + '/neural_candidate_features.parquet'
    if _bkd_os.path.isfile(_p):
        nf = pd.read_parquet(_p)
        if {'molecule_id', 'library_max'} <= set(nf.columns):
            out['neural_features'] = nf.groupby('molecule_id').library_max.max().to_dict()
    LM = globals().get('LIB_MAX')
    if LM is not None:
        out['LIB_MAX'] = dict(LM.items()) if hasattr(LM, 'items') else str(type(LM))
    mx = {}
    for src in ('frozen_evidence', 'LIB_MAX'):
        for m, v in (out.get(src) or {}).items() if isinstance(out.get(src), dict) else ():
            try:
                v = float(v)
            except Exception:  # noqa: BLE001
                continue
            if v == v:
                mx[str(m)] = max(mx.get(str(m), v), v)
    out['max_e160'] = mx
    return out


def _bkd_weak():
    out = {}
    if callable(globals().get('_weak_group')):
        out['weak_group'] = sorted(_weak_group(_bkd_w))   # noqa: F821
    cap = globals().get('NLC_LM_CAP')
    st = globals().get('NLC_STATE')
    if cap is not None:
        ev = pd.read_parquet(_bkd_w + '/frozen_candidate_evidence.parquet', columns=['molecule_id', 'library_max'])
        lm = ev.groupby('molecule_id').library_max.max()
        out['nlc_weak'] = sorted(str(m) for m, v in lm.items() if v == v and float(v) < float(cap))
        out['nlc_lm_cap'] = cap
    out['nlc_state'] = st
    return out


def _bkd_modes():
    t = pd.read_parquet(str(COMP) + '/test.parquet', columns=['molecule_id', 'ionization_mode'])   # noqa: F821
    return t.groupby('molecule_id').ionization_mode.agg(lambda x: sorted(set(map(str, x)))).to_dict()


def _bkd_swap():
    allf = globals().get('_C2_BANK_ALL')
    if allf is not None:
        _bkd_write('bank_swap_all.json', allf)
    return {'arm': globals().get('C2_ARM'), 'cap': globals().get('C2_CAP'), 'lib_guard': globals().get('C2_LIB_GUARD'),
            'eligible': {a: len(v) for a, v in (allf or {}).items()},
            'file': 'bank_swap_all.json' if allf is not None else None,
            'audit_files': sorted(n for n in _bkd_os.listdir(_bkd_w) if n.startswith('c2') and n.endswith('.json'))}


_bkd_try('files', _bkd_files)
_bkd_try('scores', _bkd_state)
_bkd_try('library_max', _bkd_libmax)
_bkd_try('weak', _bkd_weak)
_bkd_try('ionization_modes', _bkd_modes)
_bkd_try('swap', _bkd_swap)
_bkd_try('times', lambda: {'NB_T0': globals().get('NB_T0'), 'cells': globals().get('_BK_TIMES')})
_bkd_try('bank', lambda: {'np_bank': globals().get('BANK_NP'), 'comp': globals().get('BANK_COMP'),
                          'train': globals().get('_bk_train_info'), 'is_rerun': globals().get('IS_RERUN')})
_bkd_write('bank_dump.json', _BKD)
print('[bank] dump:', _bkd_json.dumps({'files': sorted(k for k in (_BKD.get('files') or {}) if k.endswith(('.csv', '.json'))),
                                       'covered': (_BKD.get('scores') or {}).get('covered'),
                                       'eligible': (_BKD.get('swap') or {}).get('eligible'),
                                       'weak': len((_BKD.get('weak') or {}).get('weak_group') or []),
                                       'errors': _BKD['errors']}, default=str), flush=True)
'''

LISTS_ANCHOR = "        # 5. Run ICEBERG 2.1 + GLACIER (exact H1N1 proxy policy)"
LISTS_BLOCK = """\
        # ours (W4 bank dump): the lists the scorers saw (top 25 incl. the AN2 analog; FC order; AN2 choice)
        try:
            with open(str(_root / 'w4_lists.json'), 'w') as _w4_fh:
                _ig_json.dump({'top25': _top25_by_mid, 'fc': _fc_cands_by_mid,
                               'an2': {m: list(v) for m, v in _an2_chosen.items()}}, _w4_fh, default=str)
            print('[w4] w4_lists.json', len(_top25_by_mid), flush=True)
        except Exception as _w4_e:
            print('[w4] bank dump failed', repr(_w4_e), flush=True)

"""

FIND_ANCHOR = "def find(pattern):\n    hits = sorted(glob.glob(f'/kaggle/input/**/{pattern}', recursive=True), key=len)\n"
FIND_NEW = ("def find(pattern):\n"
            "    if os.environ.get('BANK_COMP') and pattern in ('test.parquet', 'sample_submission.csv', 'train.parquet'):   # ours: W4 bank\n"
            "        return os.path.join(os.environ['BANK_COMP'], pattern)\n"
            "    hits = sorted(glob.glob(f'/kaggle/input/**/{pattern}', recursive=True), key=len)\n")
PREFLIGHT_ANCHOR = "    assert comp in {f'/kaggle/input/{slug}', f'/kaggle/input/competitions/{slug}'}\n"
PREFLIGHT_NEW = ("    assert comp in {f'/kaggle/input/{slug}', f'/kaggle/input/competitions/{slug}'} or \\\n"
                 "        comp == os.path.realpath(os.environ.get('BANK_COMP') or '/nonexistent')   # ours: W4 bank\n")


NPX_INDEX, NPF_INDEX = 22, 23
NPX_PATCHES = (
    ("    tbl = pq.read_table(train_path, columns=['ingest_lib', 'inchikey14', 'normalized_smiles'])\n",
     "    tbl = pq.read_table(__import__('os').environ.get('BANK_META_TRAIN') or train_path, columns=['ingest_lib', 'inchikey14', 'normalized_smiles'])   # ours (NP bank): metadata of the full file\n"),
    ("    nat = nat[~nat['ik14'].isin(set(ex['inchikey14']))]\n",
     "    _bk_nat_all = set(nat['ik14'])   # ours (NP bank)\n    nat = nat[~nat['ik14'].isin(set(ex['inchikey14']))]\n"),
    ("    table = set(nat['ik14']) | set(ex['inchikey14'])\n",
     "    table = set(nat['ik14']) | set(ex['inchikey14'])\n"
     "    _bk_xf = __import__('os').environ.get('BANK_EXCLUDE_FILE')   # ours (NP bank): a bank answer is in the table only as a test answer would be\n"
     "    if _bk_xf:\n"
     "        _bk_x = {_l.strip() for _l in open(_bk_xf) if _l.strip()}\n"
     "        table = (table - _bk_x) | (_bk_x & _bk_nat_all)\n"),
)
NPF_PATCHES = (
    ('    tr = pq.read_table(train_path, columns=["ingest_lib", "inchikey14"]).to_pandas()\n',
     '    tr = pq.read_table(__import__("os").environ.get("BANK_META_TRAIN") or train_path, columns=["ingest_lib", "inchikey14"]).to_pandas()   # ours (NP bank): metadata of the full file\n'),
)


def patch_v66ag_cell(cell_src: str, patches, note: str) -> str:
    """Unpack a V66AG packed cell, apply exact one-time replacements (each a no-op unless the NP bank's env is set),
    repack."""
    _, body = _unpack_v66ag(cell_src)
    new = body
    for old, rep_ in patches:
        assert new.count(old) == 1, old[:60]
        new = new.replace(old, rep_)
    compile(new, "v66ag_np_patched", "exec")
    packed = base64.b85encode(lzma.compress(new.encode("utf-8"))).decode()
    h = hashlib.sha256(new.encode("utf-8")).hexdigest()
    first = cell_src.split("\n")[0]
    return (f"{first}\n# ours (NP bank): {note} (scripts/make_rrf_bank.py; unchanged behaviour without BANK_META_TRAIN).\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{packed}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{h}'\n"
            f"exec(compile(_v66ag_body, 'v66ag_source_cell_{first.split('cell ')[1].split(',')[0]}', 'exec'), globals())\n")


def bank_lists_patch(src: str) -> str:
    assert src.count(LISTS_ANCHOR) == 1, "lists anchor"
    return src.replace(LISTS_ANCHOR, LISTS_BLOCK + LISTS_ANCHOR)


def _unpack_v66ag(cell_src: str) -> tuple[str, str]:
    m = re.search(r"_v66ag_b64\.b85decode\('([^']+)'\)\)", cell_src)
    assert m, "not a v66ag packed cell"
    body = lzma.decompress(base64.b85decode(m.group(1))).decode("utf-8")
    h = re.search(r"hexdigest\(\) == '([0-9a-f]{64})'", cell_src).group(1)
    assert hashlib.sha256(body.encode("utf-8")).hexdigest() == h
    return m.group(1), body


def patch_frozen(fz: bytes) -> bytes:
    nb = json.loads(fz.decode("utf-8"))
    done = []
    for i, c in enumerate(nb["cells"]):
        if c.get("cell_type") != "code":
            continue
        s = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
        t = s
        if FIND_ANCHOR in t:
            assert t.count(FIND_ANCHOR) == 1
            t = t.replace(FIND_ANCHOR, FIND_NEW)
            done.append(("find", i))
        if PREFLIGHT_ANCHOR in t:
            assert t.count(PREFLIGHT_ANCHOR) == 1
            t = t.replace(PREFLIGHT_ANCHOR, PREFLIGHT_NEW)
            done.append(("preflight", i))
        if t != s:
            compile(t, f"frozen_cell_{i}", "exec")
            c["source"] = t.splitlines(keepends=True)
    assert sorted(k for k, _ in done) == ["find", "preflight"], done
    return json.dumps(nb).encode("utf-8")


def patch_pinned_cell(cell_src: str) -> str:
    _, body = _unpack_v66ag(cell_src)
    lines = body.split("\n")
    i_sha = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_SHA256 = '")]
    i_b64 = [j for j, ln in enumerate(lines) if ln.startswith("FROZEN_B64 = '")]
    assert len(i_sha) == 1 and len(i_b64) == 1
    old_sha = lines[i_sha[0]].split("'")[1]
    fz = base64.b64decode(lines[i_b64[0]].split("'")[1])
    assert hashlib.sha256(fz).hexdigest() == old_sha
    new_fz = patch_frozen(fz)
    new_sha = hashlib.sha256(new_fz).hexdigest()
    lines[i_sha[0]] = f"FROZEN_SHA256 = '{new_sha}'   # ours (W4 bank): frozen cells 26 + 28 patched; was {old_sha}"
    lines[i_b64[0]] = f"FROZEN_B64 = '{base64.b64encode(new_fz).decode()}'"
    new_body = "\n".join(lines)
    compile(new_body, "pinned_patched", "exec")
    packed = base64.b85encode(lzma.compress(new_body.encode("utf-8"))).decode()
    h = hashlib.sha256(new_body.encode("utf-8")).hexdigest()
    return ("# Upstream V66AG code cell 5, stored losslessly; ours (W4 bank): frozen pipeline cells 26 + 28 patched "
            "to read the bank (scripts/make_rrf_bank.py).\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{packed}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{h}'\n"
            "exec(compile(_v66ag_body, 'v66ag_source_cell_5', 'exec'), globals())\n")


def build() -> dict:
    fork, _ = mr.fork_notebook()
    nb = mr.build({"RRF_MODE": "off"}, fork)
    cells = nb["cells"]
    e160 = cells[mr.E160_INDEX]
    e160["source"] = mr.patch_e160_cell(mr._src(fork["cells"][mr.E160_INDEX]), extra=bank_lists_patch,
                                        extra_note=", w4_lists.json (bank)")
    pin = cells[PINNED_INDEX]
    assert "Pinned sources" in _unpack_v66ag(pin["source"])[1].split("\n")[0]
    pin["source"] = patch_pinned_cell(pin["source"])
    patched = [PINNED_INDEX, mr.E160_INDEX]
    if BANK == "np":
        for i, pt, note in ((NPX_INDEX, NPX_PATCHES, "NPX reads the example metadata of the full train.parquet and keeps "
                             "bank answers out of its table unless a natural product"),
                            (NPF_INDEX, NPF_PATCHES, "NPF reads the example metadata of the full train.parquet")):
            assert ("NPX" if i == NPX_INDEX else "NPF") in _unpack_v66ag(cells[i]["source"])[1].split("\n")[0]
            cells[i]["source"] = patch_v66ag_cell(cells[i]["source"], pt, note)
            patched.append(i)
    cells.insert(3, mr._code(BANK_OVERRIDE, "w4-bank-override"))   # after cell 2 (session)
    cells.insert(2, mr._code(BANK_SETUP, "w4-bank-setup"))         # before cell 2
    assert "NB_T0 = time.time()" in _unpack_v66ag(cells[3]["source"])[1]
    nb = stack_tail(nb)
    nb["metadata"]["w4_rrf"]["bank"] = {"bank": BANK, "dataset": BANK_DATASET,
                                        "inserted": ["w4-bank-setup (2)", "w4-bank-override (4)"],
                                        "appended": [c.get("id") for c in nb["cells"][-5:]],
                                        "patched_fork_cells": sorted(patched)}
    cells = nb["cells"]
    for c in cells:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    return nb


def stack_tail(nb: dict) -> dict:
    """The deployed stack's tail after the proof cell, as in casmi26-0527-nlc-swap: lists snapshot, the NLC cell
    (verbatim from the NLC notebook), snapshot, the swap cell (arm a, cap 15; plus the bank capture line; e160 export
    line added), then the dump cell."""
    import make_swap as ms
    nlc = json.loads(ms.NLC_NB.read_text(encoding="utf-8"))
    nlc_cell = [c for c in nlc["cells"] if c.get("id") == "nlc-rerank"]
    assert len(nlc_cell) == 1
    nb["cells"].append(mr._code(BANK_SNAP.format(stage="the fork (STRAT, RRF off, proof)", tag="fork"), "bank-snap-fork"))
    nb["cells"].append(mr._code(mr._src(nlc_cell[0]), "nlc-rerank"))
    nb["cells"].append(mr._code(BANK_SNAP.format(stage="NLC", tag="nlc"), "bank-snap-nlc"))
    nb = ms.add_swap(nb, bank=True)
    nb["cells"].append(mr._code(BANK_DUMP, "bank-dump"))
    return nb


def write() -> Path:
    nb = build()
    for c in nb["cells"]:
        if c.get("id", "").startswith(("w4-", "bank-")) and "—" in mr._src(c):
            kc.die("em-dash in an inserted cell")
    path = mr.OUT_DIR / f"{SLUG}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells, {path.stat().st_size / 1e6:.2f} MB")
    return path


def _body(own: str) -> tuple[dict, dict, list]:
    path = write()
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = mr.fork_notebook()
    datasets = list(meta["datasetDataSources"]) + [BANK_DATASET]
    assert TITLE.lower().replace(" ", "-") == SLUG
    body = {"slug": f"{own}/{SLUG}", "newTitle": TITLE, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": datasets,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body, meta, datasets


def push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    if kc.dataset_status(*BANK_DATASET.split("/")) != "READY":
        kc.die(f"{BANK_DATASET} not READY")
    body, meta, datasets = _body(own)
    import make_swap as ms
    if a.after_started:
        _after_started(own, a.after_started, a)
    ms._wait_slot(own, SLUG, a)
    ms._lease(SLUG, LEASE_MIN)
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')} ({len(datasets)} datasets)")
    if not a.wait:
        return 0
    return _wait_fetch(own, body, meta, ver, a)


LEASE_MIN = 540


def _after_started(own: str, slug: str, a: argparse.Namespace) -> None:
    """Wait (polling every >= 180 s) until ``slug`` has been pushed and left QUEUED (RUNNING or terminal)."""
    t0 = time.time()
    while True:
        try:
            st, _ = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st = f"not pushed ({str(exc)[:60]})"
        if st in ("RUNNING", "COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED"):
            kc.say(f"  {slug}: {st} - go")
            return
        if time.time() - t0 > a.retry_gpu_s:
            kc.die(f"{slug} not started after {a.retry_gpu_s:.0f} s")
        kc.say(f"  waiting for {slug} to start: {st or 'QUEUED'} ({time.time() - t0:.0f} s)")
        time.sleep(max(180.0, a.poll_s))


def _wait_fetch(own: str, body: dict, meta: dict, ver, a: argparse.Namespace) -> int:
    import make_swap as ms
    a.arm = "bank"
    st, ver = mr.wait_requeue(own, SLUG, body, a, ver, meta)
    if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
        ms._unlease(SLUG)
    kc.say(f"kernel {own}/{SLUG} v{ver}: {st}")
    if a.fetch and st == "COMPLETE":
        fetch(own, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission[^/]*\.csv|rrf_audit\.json|w4_[a-z]+\.json|[a-z0-9_]+_audit\.json|"
                  r"bank_[a-z0-9_]+\.(json|csv)|nlc_report\.json|c2[a-z0-9_]*\.(json|csv)|"
                  r"frozen_candidate_evidence\.parquet|neural_candidate_features\.parquet|execution_receipt\.json)$")


def fetch(own: str, tag: str) -> Path:
    import requests
    dest = mr.FETCH_DIR / f"{SLUG}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": own, "kernelSlug": SLUG, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if KEEP.match(name):
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{SLUG}.log.txt").write_text("\n".join(lines) + "\n")
    (dest / f"{SLUG}.log.json").write_text(log_text or "")     # raw: keeps each line's time (stage runtimes)
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[bank]", "[rrf]", "[w4]", "[strat]", "[e160", "[nlc]", "[c2")):
            kc.say("  " + line[:600])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "wait", "status", "fetch"))
    p.add_argument("--bank", choices=tuple(BANKS), default="v1")
    p.add_argument("--owner", default=None)
    p.add_argument("--retry-gpu-s", type=float, default=8 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--requeue-s", type=float, default=20 * 60.0)
    p.add_argument("--max-requeue", type=int, default=3)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--after-started", default="", help="push: first wait until this slug is RUNNING (or done)")
    p.add_argument("--yield-to", default="", help="comma-separated slugs that go first: wait until one is pushed")
    p.add_argument("--yield-max-s", type=float, default=3600.0, help="give up yielding after this long")
    p.add_argument("--yield-versions", default="", help="slug=N,...: wait until every slug has version >= N")
    p.add_argument("--yield-until", default="", help="UTC deadline for --yield-versions, e.g. 2026-12-07T16:00:00Z")
    a = p.parse_args(argv)
    use_bank(a.bank)
    if a.cmd == "notebook":
        write()
        return 0
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    if a.cmd == "wait":     # resume watching the pushed kernel (e.g. after a container restart); never pushes
        st, _ = kc.kernel_status(own, SLUG)
        kc.say(f"{own}/{SLUG}: status {st or 'QUEUED'} - waiting")
        body, meta, _ = _body(own)
        return _wait_fetch(own, body, meta, "current", a)
    if a.cmd == "status":
        kc.say(f"{own}/{SLUG}: {kc.kernel_status(own, SLUG)}")
        return 0
    fetch(own, a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
