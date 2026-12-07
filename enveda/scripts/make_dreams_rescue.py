"""W13 DREAMS-RESCUE: hukumjailer's fold-honest DreaMS-GINE as a rescue source for truths the 0.527 fork loses.

Docs: docs/W13_DREAMS_RESCUE.md. Third-party code (hukumjailer's model sources) runs only inside our private Kaggle
kernels, through W2's scripts/hj_cell.py (inlined verbatim, sha256-pinned sources); nothing third-party runs here.

Window kernel (CPU, no GPU lease; slug outside the casmi* prefix)::

    w13-dreams-window-v1   bank v1 (ograhulrajkumar/casmi-bank-v1, 400 out-of-train timsTOF molecules)
    w13-dreams-window-np   bank np (ograhulrajkumar/casmi-bank-np-v1, the 250 enveda-np-examples; panel keys are
                           excluded from both DreaMS-GINE fold fits, so both folds are honest on it)
    w13-dreams-window-both both banks in one session (v1 first, then np; the account has 5 batch CPU sessions)

For every bank molecule: target neutral mass T = median over its spectra of the neutral mass from precursor m/z and
adduct (the fork's PubChem / pool window target), corrected target Tc = T * (1 - 1.5e-6) (the timsTOF offset with the
sign W10 fixed). Window = the fork's structure databases around both: the Engine-1 candidate pool (casmi26-v2-pool,
710,701 structures: train + COCONUT) and the PubChem tier (105.9 M rows + the 36,303-row delta + the 11,177-row
growth supplement), mass in [Tc - 10 ppm, T + 10 ppm]; the LOTUS / NPAtlas knowledge table (153,964 rows) in
[Tc - 15 ppm, T + 15 ppm] (the fork's LOTUS fill width). Candidates are deduplicated on their database key
(InChIKey14; the pool's scorer key), sources kept as bits. Every candidate is scored by DreaMS-GINE fold 0 and fold 1
(hj_cell._hj_score_dreams: mean over the molecule's spectra of cos / temperature + fp_weight * fp agreement), CPU.

Output (/kaggle/working): w13_window_scores.parquet (molecule_id, smiles, mkey = database InChIKey14, src bits
1 pool / 2 NP table / 4 PubChem / 8 delta / 16 growth, np_bits (1 COCONUT, 2 LOTUS, 4 NPAtlas), ppm_u = ppm vs T,
ppm_c = ppm vs Tc, score_f0, score_f1, score_mean = mean of the two folds, bank), w13_targets.parquet,
w13_window_audit.json. The kernel stops itself before W13_END_S and writes what it has.

Commands::

    python scripts/make_dreams_rescue.py notebook --bank v1 [--max-mols 4]
    python scripts/make_dreams_rescue.py push --bank v1 [--max-mols 4] [--wait --fetch]
    python scripts/make_dreams_rescue.py status|fetch --bank v1 [--version-tag v2]
    python scripts/make_dreams_rescue.py fetch-extra --kernel casmi26-0527-bank-v1 --version-tag v1   # pre-cut pools
"""

from __future__ import annotations

import argparse
import json
import pprint
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402


RETRIES_429 = 2   # the waiter sets 0: one call per poll, no 429 retry burst


def _retrying_429(fn, what, retries=2):
    """kc._retrying, but an HTTP 429 waits 300 s before the next try (the project's 429 rule, 12-07 storm)."""
    import requests
    for attempt in range(retries + 1):
        try:
            r = fn()
        except (requests.ConnectionError, requests.Timeout) as exc:
            if attempt == retries:
                raise kc.KaggleError(f"{what}: {type(exc).__name__}: {exc}") from None
            delay = 30.0
        else:
            if r.status_code not in (429, 500, 502, 503, 504) or attempt == retries or (
                    r.status_code == 429 and attempt >= RETRIES_429):
                return r
            delay = 300.0 if r.status_code == 429 else 30.0
        kc.say(f"  {what}: retry in {delay:.0f} s")
        time.sleep(delay)
    raise AssertionError("unreachable")


kc._retrying = _retrying_429

ROOT = kc.ENV_ROOT
HERE = Path(__file__).resolve().parent
CELL_FILE = HERE / "hj_cell.py"
OUT_DIR = ROOT / "dist" / "kaggle" / "dreams_rescue"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
OWNER = "ograhulrajkumar"
HJ_KERNELS = ["hukumjailer/casmi26-dreams-gine-fold0", "hukumjailer/casmi26-dreams-gine-fold1",
              "hukumjailer/casmi26-forward-ms2-alladduct-fold0", "hukumjailer/casmi26-forward-ms2-alladduct-fold1"]
DB_DATASETS = ["metric/rdkit-2026-3-3-wheel", "dmitriigluzdov/casmi26-pubchem-popularity-prior",
               "dmitriigluzdov/casmi26-natural-product-knowledge-table",
               "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets"]
BANKS = {
    "v1": {"slug": "w13-dreams-window-v1", "title": "w13 dreams window v1", "dataset": f"{OWNER}/casmi-bank-v1"},
    "np": {"slug": "w13-dreams-window-np", "title": "w13 dreams window np", "dataset": f"{OWNER}/casmi-bank-np-v1"},
    "both": {"slug": "w13-dreams-window-both", "title": "w13 dreams window both", "dataset": None},
}
BANK_TAGS = {"v1": "v1", "np": "np", "both": "v1,np"}
W13_DEFAULTS = {
    "W13_PPM": 10.0,             # pool + PubChem window half-width (the fork's Engine-1 / PubChem window)
    "W13_PPM_NP": 15.0,          # LOTUS / NPAtlas knowledge table half-width (the fork's LOTUS fill)
    "W13_SCALE": 1.0 + (-1.5) * 1e-6,   # corrected timsTOF scale (W10: the sign the fork's cell 16 got wrong)
    "W13_MAX_MOLS": 0,           # 0 = every bank molecule; > 0 = test run on the first N (hash order)
    "W13_SHARD": "0/1",          # "i/n": molecules i, i+n, i+2n, ... of the hash order (continuation runs)
    "W13_BANKS": "v1",           # bank tags in processing order ("v1", "np" or "v1,np")
    "W13_END_S": 10.75 * 3600,   # stop starting chunks so that the session ends well under Kaggle's 12 h
    "W13_CHUNK": 60000,          # candidates per scoring chunk
    "W13_WORKERS": 4,            # featurisation processes
}

RDKIT_CELL = """\
import glob, os, subprocess, sys, time
NB_T0 = time.time()
tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
whls = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in os.path.basename(w)]
if whls:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whls[0]], check=True)
from rdkit import rdBase; print('RDKit', rdBase.rdkitVersion, flush=True)
"""

DRIVER = r'''
# ===== Ours (W13): DreaMS-GINE scores of every structure-database window candidate of every bank molecule =====
import glob as _wg, hashlib as _wh, json as _wj, math as _wm, os as _wo, time as _wt
import multiprocessing as _wmp
from pathlib import Path as _WP
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import torch
torch.set_num_threads(4)
WK = _WP('/kaggle/working')
PARTS = WK / 'w13_parts'
PARTS.mkdir(parents=True, exist_ok=True)
AUD = {'cfg': {k: globals()[k] for k in sorted(globals()) if k.startswith('W13_')}, 'errors': [], 'chunks': []}


def _w13_find(pattern, contains=None):
    hits = sorted(_wg.glob('/kaggle/input/**/' + pattern, recursive=True), key=len)
    if contains:
        hits = [h for h in hits if contains in h]
    if not hits:
        raise FileNotFoundError(pattern)
    return _WP(hits[0])


_W13_TPS = {}
for _h in sorted(_wg.glob('/kaggle/input/**/bank_test.parquet', recursive=True), key=len):
    _W13_TPS.setdefault('np' if 'bank-np' in _h else 'v1', _h)
_W13_ORDER = [b for b in str(W13_BANKS).split(',') if b in _W13_TPS]
if not _W13_ORDER:
    raise FileNotFoundError('bank_test.parquet for ' + str(W13_BANKS))
_w13_tes = []
for _b in _W13_ORDER:
    _x = pd.read_parquet(_W13_TPS[_b])
    _x['molecule_id'] = _x.molecule_id.astype(str)
    _x['_bank'] = _b
    _w13_tes.append(_x)
_w13_te = pd.concat(_w13_tes, ignore_index=True)
assert _w13_te.groupby('molecule_id')._bank.nunique().max() == 1, 'molecule ids shared between banks'
BANK_OF = dict(zip(_w13_te.molecule_id, _w13_te._bank))
TEST_P = _WP('/tmp/w13_bank_test.parquet')
_w13_te.drop(columns=['_bank']).to_parquet(TEST_P, index=False)
del _w13_tes, _w13_te
PC_DIR = _w13_find('casmi26-pubchem-tier/pc_mass.npy').parent
POP = _w13_find('pc_ik14.npy').parent
POOL_P = _w13_find('casmi26-v2-pool/pool_meta.parquet')
NPT_P = _w13_find('natural_products.parquet', contains='knowledge')
print('[w13] inputs', {'test': {b: _W13_TPS[b] for b in _W13_ORDER}, 'pc': str(PC_DIR), 'pop': str(POP), 'pool': str(POOL_P),
                       'np_table': str(NPT_P)}, flush=True)

# --- targets (our adduct table: casmi.adducts.TEST_ADDUCTS, multiplier, shift with electron mass, charge) ------
_W13_ADD = {'[M+H]+': (1, 1.007276452091, 1), '[M+NH4]+': (1, 18.033825548091, 1),
            '[M-H2O+H]+': (1, -17.003288231909, 1), '[M-2H2O+H]+': (1, -35.013852915909, 1),
            '[M+Na]+': (1, 22.989220700091, 1), '[M+K]+': (1, 38.963158100091, 1),
            '[M-H]-': (1, -1.007276452091, -1), '[M-H2O-H]-': (1, -19.017841136091, -1),
            '[M+CH2O2-H]-': (1, 44.998202851909, -1), '[M+Cl]-': (1, 34.969401259909, -1)}
te = pd.read_parquet(TEST_P, columns=['molecule_id', 'precursor_mz', 'adduct'])
te['nm'] = [((float(p) * abs(_W13_ADD[a][2]) - _W13_ADD[a][1]) / _W13_ADD[a][0]) if a in _W13_ADD else float('nan')
            for p, a in zip(te.precursor_mz, te.adduct.astype(str).str.strip())]
TG = te[np.isfinite(te.nm)].groupby('molecule_id').nm.median()
_wsi, _wsn = (int(x) for x in str(W13_SHARD).split('/'))
MIDS = []
for _b in _W13_ORDER:   # per bank: hash order, shard, test-run cap
    _mb = sorted((m for m in TG.index.astype(str) if BANK_OF.get(m) == _b), key=lambda m: _wh.md5(m.encode()).hexdigest())
    _mb = _mb[_wsi::_wsn]
    MIDS += _mb[:int(W13_MAX_MOLS)] if int(W13_MAX_MOLS) > 0 else _mb
print('[w13] molecules', len(MIDS), 'of', te.molecule_id.nunique(), flush=True)

# --- the fork's structure databases ------------------------------------------------------------------------
pc_mass = np.load(PC_DIR / 'pc_mass.npy', mmap_mode='r')
pc_off = np.load(PC_DIR / 'pc_off.npy', mmap_mode='r')
pc_buf = np.load(PC_DIR / 'pc_smiles.npy', mmap_mode='r')
pc_ik = np.load(POP / 'pc_ik14.npy', mmap_mode='r')
pc_npb = np.load(POP / 'pc_np.npy', mmap_mode='r')
assert len(pc_mass) == len(pc_ik) == len(pc_npb) == len(pc_off) - 1, 'PubChem tier arrays not aligned'
SUPP = {}
for _n, _bit in (('delta', 8), ('growth', 16)):
    try:
        SUPP[_n] = dict(bit=_bit, mass=np.load(POP / f'{_n}_pc_mass.npy'), off=np.load(POP / f'{_n}_pc_off.npy'),
                        buf=np.load(POP / f'{_n}_pc_smiles.npy'), ik=np.load(POP / f'{_n}_pc_ik14.npy'),
                        npb=np.load(POP / f'{_n}_pc_np.npy'))
        assert len(SUPP[_n]['mass']) == len(SUPP[_n]['ik']) == len(SUPP[_n]['off']) - 1
        assert np.all(np.diff(SUPP[_n]['mass']) >= 0)
    except Exception as _e:  # noqa: BLE001
        AUD['errors'].append(f'supplement {_n}: {_e!r}')
        SUPP.pop(_n, None)
_ps = pq.read_schema(POOL_P)
print('[w13] pool_meta schema', [(f.name, str(f.type)) for f in _ps], flush=True)
_pcols = _ps.names
_psmi = next((c for c in ('smiles', 'SMILES', 'canonical_smiles', 'smi', 'smiles_canonical') if c in _pcols),
             next((c for c in _pcols if 'smi' in c.lower()), None))
POOL = None
if _psmi is not None and 'mass' in _pcols and 'key' in _pcols:
    POOL = pd.read_parquet(POOL_P, columns=['key', 'mass', _psmi]).rename(columns={_psmi: 'smiles'})
    try:
        _pnp = np.load(POP / 'pool_np.npy')
        POOL['npb'] = _pnp if len(_pnp) == len(POOL) else 0
    except Exception:  # noqa: BLE001
        POOL['npb'] = 0
    POOL_MASS = POOL.mass.to_numpy(np.float64)
    assert np.all(np.diff(POOL_MASS) >= 0), 'pool not mass-sorted'
else:
    AUD['errors'].append(f'pool_meta: no smiles / mass / key column in {_pcols}')
_ns = pq.read_schema(NPT_P).names
print('[w13] natural_products columns', _ns, flush=True)
_nmass = next((c for c in ('exact_mass', 'monoisotopic_mass', 'mono_mass', 'mass', 'exactmass') if c in _ns), None)
NPT = pd.read_parquet(NPT_P, columns=['ik14', 'smiles'] + ([_nmass] if _nmass else [])).dropna(subset=['ik14', 'smiles'])
NPT = NPT.drop_duplicates('ik14')
if _nmass:
    NPT['mass'] = NPT[_nmass].astype(np.float64)
else:
    from rdkit import Chem as _WC
    from rdkit.Chem.Descriptors import ExactMolWt as _WEM

    def _w13_em(s):
        try:
            m = _WC.MolFromSmiles(s)
            return float(_WEM(m)) if m is not None else float('nan')
        except Exception:  # noqa: BLE001
            return float('nan')
    NPT['mass'] = [_w13_em(s) for s in NPT.smiles.astype(str)]
NPT = NPT[np.isfinite(NPT.mass)].sort_values('mass', kind='mergesort').reset_index(drop=True)
NPT_MASS = NPT.mass.to_numpy(np.float64)
print('[w13] DB sizes', {'pubchem': len(pc_mass), **{k: len(v['mass']) for k, v in SUPP.items()},
                         'pool': None if POOL is None else len(POOL), 'np_table': len(NPT),
                         'np_mass_from': _nmass or 'rdkit'}, flush=True)


def _w13_ab(arr, lo, hi):
    return int(np.searchsorted(arr, lo, 'left')), int(np.searchsorted(arr, hi, 'right'))


def _w13_decode(off, buf, a, b):
    if b <= a:
        return []
    o = np.asarray(off[a:b + 1]).astype(np.int64)
    raw = bytes(np.asarray(buf[o[0]:o[-1]]))
    return [raw[o[i] - o[0]:o[i + 1] - o[0]].decode('ascii', 'replace') for i in range(b - a)]


def _w13_window(mid):
    """key -> [smiles, mass, src bits, np bits]; preference pool, NP table, PubChem, delta, growth."""
    T = float(TG[mid])
    Tc = T * float(W13_SCALE)
    lo, hi = min(T, Tc) * (1 - W13_PPM * 1e-6), max(T, Tc) * (1 + W13_PPM * 1e-6)
    lon, hin = min(T, Tc) * (1 - W13_PPM_NP * 1e-6), max(T, Tc) * (1 + W13_PPM_NP * 1e-6)
    out, cnt = {}, {}

    def add(key, smi, mass, bit, npb):
        if not key or not smi:
            return
        r = out.get(key)
        if r is None:
            out[key] = [smi, float(mass), bit, int(npb)]
        else:
            r[2] |= bit
            r[3] |= int(npb)
    if POOL is not None:
        a, b = _w13_ab(POOL_MASS, lo, hi)
        cnt['pool'] = b - a
        sub = POOL.iloc[a:b]
        for k, s, m, nb in zip(sub.key.astype(str), sub.smiles.astype(str), sub.mass, sub.npb):
            add(k, s, m, 1, nb)
    a, b = _w13_ab(NPT_MASS, lon, hin)
    cnt['np_table'] = b - a
    sub = NPT.iloc[a:b]
    for k, s, m in zip(sub.ik14.astype(str), sub.smiles.astype(str), sub.mass):
        add(k, s, m, 2, 2)
    a, b = _w13_ab(pc_mass, lo, hi)
    cnt['pubchem'] = b - a
    if b > a:
        smis = _w13_decode(pc_off, pc_buf, a, b)
        iks = np.asarray(pc_ik[a:b])
        ms = np.asarray(pc_mass[a:b])
        nbs = np.asarray(pc_npb[a:b])
        for i in range(b - a):
            add(iks[i].decode('ascii', 'replace'), smis[i], ms[i], 4, nbs[i])
    for nm, S in sorted(SUPP.items()):
        a, b = _w13_ab(S['mass'], lo, hi)
        cnt[nm] = b - a
        smis = _w13_decode(S['off'], S['buf'], a, b)
        for i in range(b - a):
            add(S['ik'][a + i].decode('ascii', 'replace'), smis[i], S['mass'][a + i], S['bit'], S['npb'][a + i])
    cnt['unique'] = len(out)
    return T, Tc, out, cnt


# --- plan chunks by window size (cheap counts) ---------------------------------------------------------------
_sizes = {}
for m in MIDS:
    T = float(TG[m]); Tc = T * float(W13_SCALE)
    lo, hi = min(T, Tc) * (1 - W13_PPM * 1e-6), max(T, Tc) * (1 + W13_PPM * 1e-6)
    a, b = _w13_ab(pc_mass, lo, hi)
    _sizes[m] = b - a + 1
CHUNKS, cur, n = [], [], 0
for m in MIDS:
    if cur and n + _sizes[m] > int(W13_CHUNK):
        CHUNKS.append(cur); cur, n = [], 0
    cur.append(m); n += _sizes[m]
if cur:
    CHUNKS.append(cur)
print('[w13] PubChem window sizes: median', int(np.median(list(_sizes.values()))), 'max', max(_sizes.values()),
      'total', sum(_sizes.values()), '| chunks', len(CHUNKS), flush=True)
AUD['pc_window_total'] = int(sum(_sizes.values()))

# --- models and spectra (W2's hj_cell functions) -------------------------------------------------------------
_cfg = {_k: globals()[_k] for _k in HJ_DEFAULTS}
_DIRS = _hj_model_dirs(_cfg)
assert 'dg0' in _DIRS and 'dg1' in _DIRS, f'DreaMS-GINE model directories not found: {_DIRS}'
_MODS = _hj_import(_DIRS, str(WK))
SPECS = _hj_query_spectra(str(TEST_P), MIDS, _cfg)
print('[w13] model dirs', _DIRS, '| molecules with spectra', len(SPECS), flush=True)
_W13_GE = _MODS['gine_encoder']


def _w13_feat(smis):
    return _hj_featurize(smis, _W13_GE)


_POOLP = _wmp.get_context('fork').Pool(int(W13_WORKERS))


def _w13_featurize(uniq):
    k = max(1, int(W13_WORKERS) * 4)
    step = max(1, (len(uniq) + k - 1) // k)
    parts = [uniq[i:i + step] for i in range(0, len(uniq), step)]
    res = _POOLP.map(_w13_feat, parts)
    fp = np.concatenate([r[0] for r in res], axis=0) if res else np.zeros((0, 4263), np.uint8)
    graphs, s2i, off = [], {}, 0
    for (f, g, d), p in zip(res, parts):
        graphs.extend(g)
        for s, i in d.items():
            s2i[s] = i + off
        off += len(p)
    return fp, graphs, s2i


DEV = torch.device('cpu')
TGT_ROWS, rate, t_loop = [], None, _wt.time()
for ci, ch in enumerate(CHUNKS):
    now = _wt.time()
    est = (rate or 0.02) * sum(_sizes[m] for m in ch) * 1.4
    if now - NB_T0 + est > float(W13_END_S):
        AUD['stopped'] = {'chunk': ci, 'elapsed_s': round(now - NB_T0), 'est_next_s': round(est)}
        print('[w13] stop before chunk', ci, AUD['stopped'], flush=True)
        break
    t0 = _wt.time()
    wins = {}
    for m in ch:
        T, Tc, w, cnt = _w13_window(m)
        wins[m] = (T, Tc, w)
        TGT_ROWS.append({'molecule_id': m, 'bank': BANK_OF.get(m), 'T': T, 'Tc': Tc, **{f'n_{k}': v for k, v in cnt.items()},
                         'n_spectra': len(SPECS.get(m, [])), 'chunk': ci})
    uniq = sorted({r[0] for _, _, w in wins.values() for r in w.values()})
    t1 = _wt.time()
    feats = _w13_featurize(uniq)
    t2 = _wt.time()
    lists = {m: [r[0] for r in w.values()] for m, (_, _, w) in wins.items() if m in SPECS}
    deadline = NB_T0 + float(W13_END_S) + 2400.0
    sc = {}
    for key in ('dg0', 'dg1'):
        try:
            sc[key] = _hj_score_dreams(_DIRS[key], _MODS, lists, SPECS, feats, DEV, deadline)
        except Exception as _e:  # noqa: BLE001
            AUD['errors'].append(f'chunk {ci} {key}: {type(_e).__name__}: {str(_e)[:300]}')
            sc[key] = {}
    t3 = _wt.time()
    rows = {c: [] for c in ('molecule_id', 'smiles', 'mkey', 'src', 'np_bits', 'ppm_u', 'ppm_c', 'score_f0',
                            'score_f1')}
    for m, (T, Tc, w) in wins.items():
        d0, d1 = sc['dg0'].get(m) or {}, sc['dg1'].get(m) or {}
        for key, (smi, mass, src, npb) in w.items():
            rows['molecule_id'].append(m)
            rows['smiles'].append(smi)
            rows['mkey'].append(key)
            rows['src'].append(src)
            rows['np_bits'].append(npb)
            rows['ppm_u'].append((mass - T) / T * 1e6)
            rows['ppm_c'].append((mass - Tc) / Tc * 1e6)
            rows['score_f0'].append(d0.get(smi, float('nan')))
            rows['score_f1'].append(d1.get(smi, float('nan')))
    df = pd.DataFrame(rows)
    df['src'] = df.src.astype(np.uint8)
    df['np_bits'] = df.np_bits.astype(np.uint8)
    for c in ('ppm_u', 'ppm_c', 'score_f0', 'score_f1'):
        df[c] = df[c].astype(np.float32)
    df['score_mean'] = ((df.score_f0 + df.score_f1) / 2).astype(np.float32)
    df['bank'] = df.molecule_id.map(BANK_OF).astype(str)
    df.to_parquet(PARTS / f'part_{ci:04d}.parquet', index=False, compression='zstd')
    t4 = _wt.time()
    rate = (t4 - t0) / max(1, len(df))
    info = {'chunk': ci, 'mols': len(ch), 'cands': len(df), 'uniq_smiles': len(uniq), 'feat_ok': len(feats[2]),
            'scored_f0': int(df.score_f0.notna().sum()), 'scored_f1': int(df.score_f1.notna().sum()),
            'win_s': round(t1 - t0, 1), 'feat_s': round(t2 - t1, 1), 'score_s': round(t3 - t2, 1),
            'write_s': round(t4 - t3, 1), 'ms_per_cand': round(1000 * rate, 3), 'elapsed_s': round(t4 - NB_T0)}
    AUD['chunks'].append(info)
    print('[w13] chunk', _wj.dumps(info), flush=True)
    if len(AUD['chunks']) == 1 and min(info['scored_f0'], info['scored_f1']) < 0.5 * max(1, info['cands']):
        (WK / 'w13_window_audit.json').write_text(_wj.dumps(AUD, indent=1, default=str))
        raise RuntimeError('[w13] fail fast: under half of the first chunk scored ' + _wj.dumps(info))
    del feats, wins, df, rows, sc
_POOLP.close()
_POOLP.join()

# --- outputs -------------------------------------------------------------------------------------------------
parts = sorted(PARTS.glob('part_*.parquet'))
if parts:
    tabs = [pq.read_table(p) for p in parts]
    pq.write_table(pa.concat_tables(tabs), WK / 'w13_window_scores.parquet', compression='zstd')
    for p in parts:
        p.unlink()
    PARTS.rmdir()
tg = pd.DataFrame(TGT_ROWS)
tg.to_parquet(WK / 'w13_targets.parquet', index=False)
AUD['n_molecules_done'] = int(tg.molecule_id.nunique()) if len(tg) else 0
AUD['n_molecules_planned'] = len(MIDS)
AUD['seconds'] = round(_wt.time() - NB_T0)
(WK / 'w13_window_audit.json').write_text(_wj.dumps(AUD, indent=1, default=str))
print('[w13] done', _wj.dumps({k: v for k, v in AUD.items() if k != 'chunks'}, default=str)[:3000], flush=True)
'''


def cell_settings(cfg: dict) -> str:
    full = dict(W13_DEFAULTS, **cfg)
    head = ["# ===== Ours (W13 DREAMS-RESCUE): settings (generated by scripts/make_dreams_rescue.py) ====="]
    for k, v in full.items():
        head.append(f"{k} = {pprint.pformat(v, width=110)}")
    return "\n".join(head)


def hj_cell_text() -> str:
    import make_hjrrf as mh
    head, _ = mh.cell_settings({"HJ_MODE": "free", "HJ_BUDGET_S": 12 * 3600.0, "HJ_DEVICE": "cpu"})
    return head + "\n\n" + CELL_FILE.read_text(encoding="utf-8")


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def _lint(src: str) -> None:
    for bad in ("/home/", "/root/", "\u2014", "requests", "urllib", "socket", "os.system", "Popen"):
        assert bad not in src, f"cell contains {bad!r}"
    assert not re.search(r"(?<![.\w])(exec|eval)\(", src), "cell calls exec/eval"


def window_notebook(cfg: dict) -> dict:
    cells = [_code(RDKIT_CELL, "w13-rdkit"), _code(cell_settings(cfg), "w13-settings"),
             _code(hj_cell_text(), "w13-hj"), _code(DRIVER, "w13-window")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
    for c in cells[1:]:
        _lint(c["source"])
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def write(bank: str, cfg: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb = window_notebook(cfg)
    path = OUT_DIR / f"{BANKS[bank]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells ({path.stat().st_size / 1e3:.0f} kB)")
    return path


def bank_datasets(bank: str) -> list[str]:
    return [BANKS[b]["dataset"] for b in BANK_TAGS[bank].split(",")]


def push(bank: str, cfg: dict, a: argparse.Namespace) -> int:
    b = BANKS[bank]
    own = kc.owner(a.owner)
    assert not b["slug"].startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    nb = json.loads(write(bank, cfg).read_text(encoding="utf-8"))
    body = {"slug": f"{own}/{b['slug']}", "newTitle": b["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": False, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": DB_DATASETS + bank_datasets(bank),
            "competitionDataSources": [], "kernelDataSources": list(HJ_KERNELS), "modelDataSources": [],
            "categoryIds": []}
    d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
    problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                       "invalidKernelSources") if d.get(k)}
    if problems:
        kc.die(f"SaveKernel: {problems}")
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (CPU, private, internet off)")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": b["slug"], "version": ver, "cfg": cfg,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": b["slug"]})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')}, datasets {pm.get('datasetDataSources')}, kernels {pm.get('kernelDataSources')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if a.wait:
        st = wait(own, b["slug"], a)
        if a.fetch and st == "COMPLETE":
            fetch(own, bank, f"v{ver}")
        return 0 if st == "COMPLETE" else 1
    return 0


def wait(own: str, slug: str, a: argparse.Namespace) -> str:
    global RETRIES_429
    RETRIES_429 = 0
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {own}/{slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            return st
        if time.time() - t0 > a.timeout:
            raise kc.KaggleError(f"kernel {own}/{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, a.poll_s))


KEEP = re.compile(r"^(w13_[a-z0-9_]+\.(parquet|json))$")


def fetch(own: str, bank: str, tag: str) -> Path:
    import requests
    slug = BANKS[bank]["slug"]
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
            if KEEP.match(name):
                r = requests.get(f["url"], timeout=1200)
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
        if line.startswith(("[w13]", "[hj]")) or "Error" in line or "Traceback" in line:
            kc.say("  " + line[:800])
    return dest


EXTRA = re.compile(r"^(e004_candidate_inputs\.json|pc_lists\.json|eng_lists\.json|vt_lists\.json|uniq_fp_lists\.json|"
                   r"outsider_ours\.parquet|outsider_public\.parquet|rank2_overlay\.json|candidate_audit\.json)$")


def fetch_extra(own: str, kernel: str, dest: Path) -> Path:
    """Read-only: the pre-cut candidate pool files of a fork bank run (not in make_rrf_bank's KEEP list).

    One listing call, no polling, and only after main's single bank fetcher has landed the run locally (12-07 rule:
    no agent polls casmi26-0527-bank-v1 through the API)."""
    import requests
    landed = FETCH_DIR / f"{kernel}_v1" / "bank_lists_final.csv"
    log = ROOT / "logs" / "rrf_push_bank_v1.log"
    if not (landed.is_file() and log.is_file() and "--- wait exited rc=0" in log.read_text(errors="replace")):
        kc.die(f"fetch-extra: {kernel} has not landed locally yet (python scripts/wait_bank_local.py); not calling the API")
    dest.mkdir(parents=True, exist_ok=True)
    token, n = "", 0
    while True:
        body = {"userName": own, "kernelSlug": kernel, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if EXTRA.match(name):
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    kc.say(f"fetched {n} pre-cut pool files of {own}/{kernel} into {dest}")
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "wait", "fetch", "fetch-extra"))
    p.add_argument("--kernel", default="casmi26-0527-bank-v1", help="fetch-extra: the bank run kernel")
    p.add_argument("--dest", default=None, help="fetch-extra: destination (default <bank output>/w13extra)")
    p.add_argument("--bank", choices=tuple(BANKS), default="v1")
    p.add_argument("--owner", default=None)
    p.add_argument("--max-mols", type=int, default=0)
    p.add_argument("--end-h", type=float, default=None, help="W13_END_S in hours")
    p.add_argument("--shard", default="0/1", help="W13_SHARD i/n")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--version-tag", default="latest")
    a = p.parse_args(argv)
    cfg = {"W13_MAX_MOLS": int(a.max_mols), "W13_SHARD": str(a.shard), "W13_BANKS": BANK_TAGS[a.bank]}
    if a.end_h is not None:
        cfg["W13_END_S"] = float(a.end_h) * 3600.0
    if a.cmd == "notebook":
        write(a.bank, cfg)
        return 0
    if a.cmd == "push":
        return push(a.bank, cfg, a)
    own = kc.owner(a.owner)
    if a.cmd == "fetch-extra":
        dest = Path(a.dest) if a.dest else FETCH_DIR / f"{a.kernel}_{a.version_tag}" / "w13extra"
        fetch_extra(own, a.kernel, dest)
        return 0
    slug = BANKS[a.bank]["slug"]
    if a.cmd == "status":
        kc.say(f"{own}/{slug}: {kc.kernel_status(own, slug)}")
        return 0
    if a.cmd == "wait":
        st = wait(own, slug, a)
        if a.fetch and st == "COMPLETE":
            fetch(own, a.bank, a.version_tag)
        return 0 if st == "COMPLETE" else 1
    fetch(own, a.bank, a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
