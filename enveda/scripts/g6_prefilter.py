"""G6 step 0 for G3 item B: does the fork's PubChem channel lose in-PubChem truths AT its ECFP4 pass-1 shortlist,
or after it, and what would full-bit FPNet scoring of the whole mass window change?

Docs: docs/G6_COVERAGE.md section 7. Private CPU kernel, internet off, slug outside the casmi* prefix (no GPU lease).
The fork's own casmi package (casmi26-v3-models code: FPNet ModelBank, raw_fingerprint, score_key) runs only inside
that kernel; nothing third-party runs here. The driver below is ours and mirrors the fork's PubChem channel
(frozen cell 34: pc_runner + probe_core2 + V17 patch + store union) with the src0 settings of final 2:

    z      = 1.5 * mean(A, B, fold-safe fold 0) FPNet logits, 0.5 * (per-spectrum mean + per-polarity merged mean)
    window = PubChem tier + delta + growth stores, +-10 ppm of the median neutral mass (spectra[:16])
    pass 1 = ECFP4 block of the selected bits, top PC_N1 = 5,000 rows, union the top POP_UNION = 200 rows by pop
    pass 2 = full selected-bit f.z, S = z-score(f.z over the pass-2 set) + POP_LAM (0.15) * pop
    pop    = lsid + lpmid + 1.0 * NP member + 0.5 * ln-LOTUS prior + 0.5 * synonyms (no source-group column)
    list   = walk S, metric score key, drop duplicates and pool keys, keep 25

Per bank-v1 molecule the kernel also computes the full f.z of EVERY parsable window row and replays the list under
wider shortlists (N1 = 10,000 / 20,000 / all rows) and with no popularity term. Truth rows are found by the
database InChIKey14 arrays (pc_ik14, delta/growth ik14) or by the truth's score key during the walk.

Output (/kaggle/working): g6p_rows.jsonl (one record per molecule), g6p_audit.json.

Commands::

    python scripts/g6_prefilter.py notebook --shard a
    python scripts/g6_prefilter.py push --shard a|b
    python scripts/g6_prefilter.py status --shard a
    python scripts/g6_prefilter.py fetch --shard a
    python scripts/g6_prefilter.py analyse
"""

from __future__ import annotations

import argparse
import json
import pprint
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "g6_prefilter"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
FUNNEL = ROOT / "data" / "processed" / "g6" / "g6_funnel_v1.parquet"
RESULT = ROOT / "data" / "processed" / "g6"
SHARDS = {"a": {"slug": "g6-prefilter-a", "title": "g6 prefilter a"},
          "b": {"slug": "g6-prefilter-b", "title": "g6 prefilter b"}}
DATASETS = ["metric/rdkit-2026-3-3-wheel", "dmitriigluzdov/casmi26-pubchem-popularity-prior",
            "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "dmitriigluzdov/casmi26-natural-product-knowledge-table", "ograhulrajkumar/casmi-bank-v1"]
VARIANTS = ("n5000", "n10000", "n20000", "all", "all_nopop")
MISS = ("B_window_only", "C_pc6-25", "D_pc1-5", "E_cut_late")
DEFAULTS = {
    "G6P_PPM": 10.0, "G6P_N1": 5000, "G6P_UNION": 200, "G6P_LAM": 0.15, "G6P_NP_BONUS": 1.0,
    "G6P_LOTUS_W": 0.5, "G6P_SYN_W": 0.5, "G6P_K": 25, "G6P_WORKERS": 4, "G6P_END_S": 10.5 * 3600,
    "G6P_MIDS": [],
}

RDKIT_CELL = """\
import glob, os, subprocess, sys, time
NB_T0 = time.time()
tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
whls = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True)
        if tag in os.path.basename(w) and os.path.basename(w).startswith('rdkit-2026.3.3-')]
assert whls, 'RDKit 2026.3.3 wheel missing'
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whls[0]], check=True)
import rdkit; print('RDKit', rdkit.__version__, flush=True)
assert rdkit.__version__ == '2026.03.3'
"""

DRIVER = r'''
# ===== Ours (G6 step 0): the PubChem channel's pass-1 shortlist versus full-bit scoring, bank v1 =====
import glob as _gg, hashlib as _gh, json as _gj, os as _go, sys as _gs, time as _gt
import multiprocessing as _gmp
from pathlib import Path as _GP
import numpy as np
import pandas as pd
WK = _GP('/kaggle/working')
ROWS = WK / 'g6p_rows.jsonl'
AUD = {'cfg': {k: globals()[k] for k in sorted(globals()) if k.startswith('G6P_') and k != 'G6P_MIDS'},
       'n_mids': len(G6P_MIDS), 'errors': []}


def _g6_find(pattern, contains=None):
    hits = sorted(_gg.glob('/kaggle/input/**/' + pattern, recursive=True), key=len)
    if contains:
        hits = [h for h in hits if contains in h]
    if not hits:
        raise FileNotFoundError(pattern)
    return _GP(hits[0])


def _g6_sha(p):
    h = _gh.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


V3CODE = str(_g6_find('casmi26-v3-models/**/casmi/engine.py').parent.parent)
V3MOD = str(_g6_find('casmi26-v3-models/**/ranker_0.pkl').parent)
POOL_DIR = _g6_find('pool_meta.parquet').parent
PC_DIR = _g6_find('pc_smiles.npy').parent
POP = _g6_find('casmi26-pubchem-popularity-prior/pc_lsid.npy').parent
FOLD0 = _g6_find('casmi26-fold-safe-fpnet/**/fpnet_fold0.pt')
BANK_TEST = _g6_find('bank_test.parquet', contains='casmi-bank-v1')
BANK_TRUTH = _g6_find('bank_truth.parquet', contains='casmi-bank-v1')
assert _g6_sha(FOLD0) == 'ddf6eaaa8e541a16e3f0357ed30f0346e529054f75d5619aedb6024dcb1bd7f0', 'untested fold-0 checkpoint'
AUD['paths'] = {k: str(v) for k, v in dict(V3CODE=V3CODE, V3MOD=V3MOD, POOL_DIR=POOL_DIR, PC_DIR=PC_DIR, POP=POP,
                                           FOLD0=FOLD0, BANK_TEST=BANK_TEST, BANK_TRUTH=BANK_TRUTH).items()}
print('[g6p] paths', AUD['paths'], flush=True)
_go.makedirs('/kaggle/working/numba_cache', exist_ok=True)
_go.environ['NUMBA_CACHE_DIR'] = '/kaggle/working/numba_cache'
_gs.path.insert(0, V3CODE)
import torch
torch.set_num_threads(4)
from casmi import chem as _gchem, fpnet as _gfp
from casmi.spectra import merge_spectra as _gmerge

_GW = {}


def _g6_logits(bank, spectra):
    items_s = []
    for s in spectra:
        pm, pi = _gfp.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        items_s.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=_gchem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    items_m = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = _gmerge([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = _gfp.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        ad = max(ads, key=ads.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=_gchem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (1.5 * 0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def _g6_init():
    W = _GW
    W['chem'] = _gchem
    r = _gchem._rdkit()
    W['gen'] = r['gen'].GetMorganGenerator(radius=2, fpSize=4096)
    W['Chem'] = r['Chem']
    bits = np.load(POOL_DIR / 'fp_bits.npy')
    W['bits'] = bits
    W['sel_e'] = np.where(bits < 4096)[0]
    W['raw_e'] = bits[W['sel_e']]
    W['pool_keys'] = set(pd.read_parquet(POOL_DIR / 'pool_meta.parquet', columns=['key']).key.astype(str).tolist())
    _gs.path.insert(0, str(POP))
    from aligned_public_priors import load_lotus_refs, lotus_log_prior
    W['lotus_log'] = lotus_log_prior
    mass = np.load(PC_DIR / 'pc_mass.npy', mmap_mode='r')
    tier = dict(name='tier', mass=mass, off=np.load(PC_DIR / 'pc_off.npy', mmap_mode='r'),
                buf=np.load(PC_DIR / 'pc_smiles.npy', mmap_mode='r'), ik=np.load(POP / 'pc_ik14.npy', mmap_mode='r'),
                ls=np.load(POP / 'pc_lsid.npy', mmap_mode='r'), lp=np.load(POP / 'pc_lpmid.npy', mmap_mode='r'),
                np=np.load(POP / 'pc_np.npy', mmap_mode='r'), syn=np.load(POP / 'pc_lsynonyms.npy', mmap_mode='r'),
                lotus=load_lotus_refs(str(POP), tier_rows=len(mass)))
    stores = [tier]
    for prefix in ('delta_pc', 'growth_pc'):
        if not (POP / (prefix + '_mass.npy')).is_file():
            continue
        st = dict(name=prefix)
        for key, suf in (('mass', 'mass'), ('off', 'off'), ('buf', 'smiles'), ('ik', 'ik14'), ('ls', 'lsid'),
                         ('lp', 'lpmid'), ('np', 'np'), ('lotus', 'lotus_refs'), ('syn', 'lsynonyms')):
            st[key] = np.load(POP / (prefix + '_' + suf + '.npy'), mmap_mode='r')
        stores.append(st)
    for st in stores:
        n = len(st['mass'])
        for key in ('ik', 'ls', 'lp', 'np', 'syn', 'lotus'):
            assert len(st[key]) == n, (st['name'], key, 'row alignment')
        assert len(st['off']) == n + 1
    W['stores'] = stores


def _g6_bundle(target):
    tol = float(target) * float(G6P_PPM) * 1e-6
    smis, ik, parts, counts = [], [], {k: [] for k in ('ls', 'lp', 'np', 'syn', 'lotus')}, {}
    for st in _GW['stores']:
        a = int(np.searchsorted(st['mass'], target - tol, 'left'))
        b = int(np.searchsorted(st['mass'], target + tol, 'right'))
        counts[st['name']] = b - a
        if b <= a:
            continue
        off = np.asarray(st['off'][a:b + 1], np.int64)
        raw = bytes(st['buf'][off[0]:off[-1]])
        first = int(off[0])
        smis.extend(raw[int(off[i]) - first:int(off[i + 1]) - first].decode('ascii') for i in range(b - a))
        ik.extend(x.decode('ascii', 'replace') if isinstance(x, bytes) else str(x) for x in np.asarray(st['ik'][a:b]))
        for k in parts:
            parts[k].append(np.asarray(st[k][a:b]))
    pri = {k: (np.concatenate(v) if v else np.zeros(0, np.float32)) for k, v in parts.items()}
    return smis, ik, pri, counts


def _g6_diag(task):
    mid, target, z, tkeys, tsmi = task
    W = _GW
    chem, Chem, gen = W['chem'], W['Chem'], W['gen']
    t0 = _gt.time()
    smis, ik, pri, counts = _g6_bundle(float(target))
    n = len(smis)
    rec = dict(molecule_id=mid, target=float(target), n=n, counts=counts)
    if n == 0:
        return rec
    try:
        tkey = chem.score_key(tsmi)
    except Exception:
        tkey = None
    rec['tkey'] = tkey
    tset = set(tkeys)
    tr = np.array([i for i in range(n) if ik[i] in tset], dtype=np.int64)
    rec['n_truth_rows'] = int(len(tr))
    rec['truth_in_pool'] = bool((tkey is not None and tkey in W['pool_keys']) or any(k in W['pool_keys'] for k in tset))
    # pass 1 exactly as the fork: ECFP4 block of the selected bits
    raw_e, z_e = W['raw_e'], z[W['sel_e']].astype(np.float32)
    E = np.zeros((n, len(raw_e)), np.float32)
    ok = np.zeros(n, bool)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s)
        if m is None:
            continue
        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]
        ok[i] = True
    sc1 = E @ z_e
    sc1[~ok] = -np.inf
    del E
    t1 = _gt.time()
    pop = np.asarray(pri['ls'], np.float32) + np.asarray(pri['lp'], np.float32)
    pop = pop + float(G6P_NP_BONUS) * (np.asarray(pri['np']) != 0).astype(np.float32)
    pop = pop + float(G6P_LOTUS_W) * W['lotus_log'](pri['lotus'])
    pop = pop + float(G6P_SYN_W) * np.asarray(pri['syn'], np.float32)
    # full selected-bit f.z of every parsable row (what full-bit scoring of the whole window sees)
    fz = np.full(n, np.nan)
    okr = np.zeros(n, bool)
    bits = W['bits']
    for i in np.where(ok)[0]:
        fp = chem.raw_fingerprint(smis[i])
        if fp is None:
            continue
        fz[i] = float(fp[bits].astype(np.float32) @ z)
        okr[i] = True
    t2 = _gt.time()
    okn = int(ok.sum())
    rec.update(n_ok=okn, n_okr=int(okr.sum()), t_ecfp=round(t1 - t0, 2), t_raw=round(t2 - t1, 2))
    if okn == 0:
        return rec
    ku = min(int(G6P_UNION), okn)
    pp = np.where(ok, pop, -np.inf)
    popu = np.argpartition(-pp, ku - 1)[:ku]
    trk = tr[ok[tr]] if len(tr) else tr
    if len(trk):
        best = float(np.max(sc1[trk]))
        rec['truth_ecfp_rank'] = int(np.sum(sc1 > best)) + 1
        rec['truth_in_popu'] = bool(np.isin(trk, popu).any())
        trf = trk[okr[trk]]
        if len(trf):
            fb = float(np.nanmax(fz[trf]))
            rec['truth_fz_rank'] = int(np.sum(fz[okr] > fb)) + 1
            rec['truth_fz'] = fb
        rec['truth_pop'] = float(np.max(pop[trk]))
    keyc = {}

    def key(row):
        if row not in keyc:
            try:
                keyc[row] = chem.score_key(smis[row])
            except Exception:
                keyc[row] = None
        return keyc[row]
    trs = set(int(x) for x in tr)
    out = {}
    for var in ('n5000', 'n10000', 'n20000', 'all', 'all_nopop'):
        n1 = {'n5000': int(G6P_N1), 'n10000': 10000, 'n20000': 20000}.get(var, okn)
        n1 = min(n1, okn)
        top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]
        idx = np.union1d(top1, popu)
        idx = idx[okr[idx]]
        if not len(idx):
            out[var] = dict(n_set=0)
            continue
        f = fz[idx]
        zf = (f - f.mean()) / (f.std() + 1e-9)
        S = zf + (0.0 if var == 'all_nopop' else float(G6P_LAM)) * pop[idx]
        order = np.argsort(-S, kind='stable')
        d = dict(n_set=int(len(idx)), in_set=bool(len(trs & set(int(x) for x in idx))))
        if d['in_set']:
            pos = np.where(np.isin(idx[order], tr))[0]
            d['truth_srow'] = int(pos[0]) + 1
        seen, listed, rank, top = set(), 0, None, []
        for j in order:
            row = int(idx[j])
            k = key(row)
            if k is None or k in seen:
                continue
            seen.add(k)
            if k in W['pool_keys']:
                continue
            listed += 1
            if row in trs or (tkey is not None and k == tkey):
                rank = listed
                break
            if listed <= 5:
                top.append([k, round(float(S[j]), 3), round(float(pop[row]), 2)])
            if listed >= int(G6P_K):
                break
        d['rank'] = rank
        d['top5'] = top
        d['S1'] = round(float(S[order[0]]), 3)
        out[var] = d
    rec['var'] = out
    rec['n_keyed'] = len(keyc)
    rec['secs'] = round(_gt.time() - t0, 2)
    return rec


# --- spectra, logits (main process, CPU) ------------------------------------------------------------------
te = pd.read_parquet(BANK_TEST)
te['molecule_id'] = te.molecule_id.astype(str)
truth = pd.read_parquet(BANK_TRUTH)
truth['molecule_id'] = truth.molecule_id.astype(str)
TK = {r.molecule_id: ([k for k in (r.ik14, r.ik14_plain) if isinstance(k, str)], str(r.smiles))
      for r in truth.itertuples()}
te['nm'] = _gchem.neutral_mass(te.precursor_mz.values.astype(np.float64), te.adduct.values)
want = [m for m in G6P_MIDS if m in TK]
groups = {m: g for m, g in te.groupby('molecule_id', sort=False)}
models = sorted(_gg.glob(_go.path.join(V3MOD, 'fpnet_*.pt')))
assert len(models) == 2, models
bank = _gfp.ModelBank(models + [str(FOLD0)], device='cpu')
bits0 = np.load(POOL_DIR / 'fp_bits.npy')
assert bank.nbits == len(bits0), (bank.nbits, len(bits0))
assert np.array_equal(bits0, np.load(FOLD0.parent / 'fp_bits.npy')), 'fingerprint bit order differs'
tasks = []
for mid in want:
    sub = groups.get(mid)
    if sub is None:
        AUD['errors'].append(f'{mid}: no spectra')
        continue
    nms = sub.nm.values[np.isfinite(sub.nm.values)]
    if not len(nms):
        AUD['errors'].append(f'{mid}: no finite neutral mass')
        continue
    target = float(np.median(nms))
    spectra = []
    for r in sub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        spectra.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                            mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                            prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                            ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    try:
        z = _g6_logits(bank, spectra[:16])
    except Exception as e:  # noqa: BLE001
        AUD['errors'].append(f'{mid}: logits {e!r}')
        z = None
    if z is None:
        continue
    tasks.append((mid, target, z, TK[mid][0], TK[mid][1]))
del bank
AUD['t_logits'] = round(_gt.time() - NB_T0, 1)
print(f'[g6p] logits for {len(tasks)} of {len(want)} molecules, {AUD["t_logits"]} s', flush=True)

# --- windows (fork workers, 4 processes) -----------------------------------------------------------------
done = 0
with open(ROWS, 'w') as fh, _gmp.get_context('fork').Pool(int(G6P_WORKERS), initializer=_g6_init) as P:
    it = P.imap_unordered(_g6_diag, tasks, chunksize=1)
    while True:
        if _gt.time() - NB_T0 > float(G6P_END_S):
            AUD['errors'].append(f'stopped at the time guard after {done} molecules')
            P.terminate()
            break
        try:
            rec = next(it)
        except StopIteration:
            break
        except Exception as e:  # noqa: BLE001
            AUD['errors'].append(f'worker: {e!r}')
            continue
        fh.write(_gj.dumps(rec) + '\n')
        fh.flush()
        done += 1
        if done % 10 == 0 or done == len(tasks):
            print(f'[g6p] {done}/{len(tasks)} {_gt.time() - NB_T0:.0f} s', flush=True)
AUD['done'] = done
AUD['t_total'] = round(_gt.time() - NB_T0, 1)
(WK / 'g6p_audit.json').write_text(_gj.dumps(AUD, indent=1))
print('[g6p] done', done, 'molecules', AUD['t_total'], 's; errors', AUD['errors'][:10], flush=True)
'''


# ------------------------------------------------------------------------------------------------- local side
def shard_mids(shard: str) -> list[str]:
    """a = bank-v1 molecules whose truth is in the database but not in the final top 25 (B, C, D, E);
    b = the other 330 (the truths the channel already finds: the harm side of a wider shortlist)."""
    f = pd.read_parquet(FUNNEL)
    miss = f.cat.isin(MISS)
    sel = f[miss] if shard == "a" else f[~miss]
    order = {"B_window_only": 0, "E_cut_late": 1, "C_pc6-25": 2, "D_pc1-5": 3}
    sel = sel.assign(_o=sel.cat.map(order).fillna(9)).sort_values(["_o", "molecule_id"])
    return sel.molecule_id.astype(str).tolist()


def cell_settings(cfg: dict) -> str:
    full = dict(DEFAULTS, **cfg)
    head = ["# ===== Ours (G6 step 0): settings (generated by scripts/g6_prefilter.py) ====="]
    for k, v in full.items():
        head.append(f"{k} = {pprint.pformat(v, width=110, compact=True)}")
    return "\n".join(head)


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def lint(src: str) -> None:
    for bad in ("/home/", "/root/", "—", "requests", "urllib", "socket", "os.system", "Popen", "src_mask",
                "pc_src", "src_observed"):
        assert bad not in src, f"cell contains {bad!r}"
    assert not re.search(r"(?<![.\w])(exec|eval)\(", src), "cell calls exec/eval"


def notebook(shard: str) -> dict:
    cells = [_code(RDKIT_CELL, "g6p-rdkit"), _code(cell_settings({"G6P_MIDS": shard_mids(shard)}), "g6p-settings"),
             _code(DRIVER, "g6p-driver")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
        lint(c["source"])
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def write(shard: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb = notebook(shard)
    path = OUT_DIR / f"{SHARDS[shard]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = len(shard_mids(shard))
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells, {n} molecules")
    return path


def push(shard: str, owner: str | None) -> int:
    s = SHARDS[shard]
    own = kc.owner(owner)
    assert not s["slug"].startswith("casmi"), "CPU kernels stay outside the casmi* prefix"
    nb = json.loads(write(shard).read_text(encoding="utf-8"))
    d = kc.save_kernel(own, s["slug"], s["title"], nb, datasets=DATASETS, competitions=[], kernels=[],
                       private=True, gpu=False, internet=False)
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, private, internet off)")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": s["slug"], "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    return 0


def fetch(shard: str, owner: str | None) -> Path:
    own = kc.owner(owner)
    dest = FETCH_DIR / SHARDS[shard]["slug"]
    got = kc.kernel_output(own, SHARDS[shard]["slug"], dest)
    kc.say(f"fetched {len(got)} files into {dest.relative_to(ROOT)}")
    lines = kc.log_text_lines((dest / f"{SHARDS[shard]['slug']}.log").read_text())
    for line in lines:
        if line.startswith("[g6p]") or "Error" in line or "Traceback" in line:
            kc.say("  " + line[:600])
    return dest


# ------------------------------------------------------------------------------------------------- analysis
def load_rows() -> pd.DataFrame:
    recs = []
    for s in SHARDS.values():
        p = FETCH_DIR / s["slug"] / "g6p_rows.jsonl"
        if p.is_file():
            recs += [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    rows = []
    for r in recs:
        d = {k: r.get(k) for k in ("molecule_id", "n", "n_ok", "n_okr", "n_truth_rows", "truth_in_pool", "truth_ecfp_rank",
                                   "truth_in_popu", "truth_fz_rank", "truth_pop", "t_ecfp", "t_raw", "secs")}
        for v in VARIANTS:
            x = (r.get("var") or {}).get(v, {})
            d[f"{v}_rank"] = x.get("rank")
            d[f"{v}_in"] = x.get("in_set")
            d[f"{v}_srow"] = x.get("truth_srow")
            d[f"{v}_nset"] = x.get("n_set")
        rows.append(d)
    return pd.DataFrame(rows)


def pass1_status(r: dict) -> str:
    """Where a tier truth stands in the fork's pass 1 (n5000 variant of the replay)."""
    nt = pd.to_numeric(r.get("n_truth_rows"), errors="coerce")
    if nt is None or not np.isfinite(nt):
        return "not_run"
    if nt == 0:
        return "not_in_tier"
    if r.get("truth_in_pool") is True:
        return "pool_structure"
    if not r.get("n5000_in"):
        return "lost_at_prefilter"
    rk = r.get("n5000_rank")
    if rk is None or not np.isfinite(float(rk)):
        return "lost_after_prefilter"
    return "pc_top5" if float(rk) <= 5 else "pc_6_25"


def bucket(rank) -> str:
    x = pd.to_numeric(rank, errors="coerce")
    if x is None or not np.isfinite(x):
        return "none"
    return "1" if x == 1 else "2" if x == 2 else "3" if x == 3 else "4-5" if x <= 5 else "6-10" if x <= 10 else "11-25"


def analyse() -> dict:
    df = load_rows()
    f = pd.read_parquet(FUNNEL)[["molecule_id", "cat", "pc_rank", "final_rank", "lib_max", "group", "win_src"]]
    df = f.merge(df, on="molecule_id", how="left")
    df["p1"] = [pass1_status(r) for r in df.to_dict("records")]
    tier = df[(df.n_truth_rows.fillna(0) > 0) & (df.truth_in_pool != True)]  # noqa: E712
    out = {"n_rows": int(df.n.notna().sum()), "n_tier_truths": int(len(tier))}
    out["pass1_by_cat"] = {c: g.p1.value_counts().to_dict() for c, g in df.groupby("cat")}
    miss = tier[tier.cat.isin(MISS)]
    out["misses_in_tier"] = int(len(miss))
    out["misses_lost_at_prefilter"] = int((miss.p1 == "lost_at_prefilter").sum())
    out["prefilter_share"] = round(out["misses_lost_at_prefilter"] / max(1, len(miss)), 4)
    pc = pd.to_numeric(tier.pc_rank, errors="coerce")
    rp = pd.to_numeric(tier.n5000_rank, errors="coerce")
    out["replay_vs_bank"] = {"both_in25": int((pc.notna() & rp.notna()).sum()), "bank_only": int((pc.notna() & rp.isna()).sum()),
                             "replay_only": int((pc.isna() & rp.notna()).sum()),
                             "same_rank": int(((pc == rp) & pc.notna()).sum())}
    var = {}
    base = pd.to_numeric(tier["n5000_rank"], errors="coerce")
    for v in VARIANTS:
        rk = pd.to_numeric(tier[f"{v}_rank"], errors="coerce")
        var[v] = {"top1": int((rk == 1).sum()), "top5": int((rk <= 5).sum()), "top25": int(rk.notna().sum()),
                  "mrr_tier": round(float((1.0 / rk).fillna(0).sum() / max(1, len(tier))), 4),
                  "gain_top5": int(((rk <= 5) & ~(base <= 5)).sum()), "loss_top5": int((~(rk <= 5) & (base <= 5)).sum()),
                  "gain_top1": int(((rk == 1) & (base != 1)).sum()), "loss_top1": int(((rk != 1) & (base == 1)).sum()),
                  "in_set": int(tier[f"{v}_in"].fillna(False).astype(bool).sum())}
    out["variants"] = var
    # bank-v1 translation of a channel rank into the final list: mean final reciprocal rank of in-tier truths by
    # (library shield, bank channel-rank bucket); a variant's estimated MRR change moves each truth between buckets
    ft = f[f.win_src == 4]
    ft = ft.assign(shield=ft.lib_max >= 0.9, rr=(1.0 / pd.to_numeric(ft.final_rank, errors="coerce")).fillna(0.0),
                   pcb=[bucket(x) for x in pd.to_numeric(ft.pc_rank, errors="coerce")])
    table = ft.groupby(["shield", "pcb"]).rr.mean().to_dict()
    tier = tier.assign(shield=tier.lib_max >= 0.9)
    out["rr_by_bucket"] = {f"{'shield' if k[0] else 'open'}|{k[1]}": round(float(v), 3) for k, v in table.items()}
    for v in VARIANTS:
        d = 0.0
        for r in tier.itertuples():
            old_b, new_b = bucket(getattr(r, "n5000_rank")), bucket(getattr(r, f"{v}_rank"))
            if old_b != new_b:
                d += table.get((r.shield, new_b), 0.0) - table.get((r.shield, old_b), 0.0)
        var[v]["est_dmrr_bank_v1"] = round(d / 400.0, 4)
    tt = df.dropna(subset=["t_raw"])
    n5 = tt["n5000_nset"].astype(float)
    per_row = tt.t_raw.sum() / tt.n_okr.astype(float).sum()
    out["timing"] = {"molecules": int(len(tt)), "rows_all": int(tt.n_okr.sum()), "rows_pass2": int(n5.sum()),
                     "ratio_all_over_pass2": round(float(tt.n_okr.sum() / n5.sum()), 3),
                     "raw_fp_ms_per_row": round(1000 * float(per_row), 3),
                     "ecfp_s_sum": round(float(tt.t_ecfp.sum()), 1), "raw_s_sum": round(float(tt.t_raw.sum()), 1)}
    RESULT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(RESULT / "g6_prefilter_v1.parquet", index=False)
    (RESULT / "g6_prefilter.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "fetch", "analyse"))
    p.add_argument("--shard", choices=tuple(SHARDS), default="a")
    p.add_argument("--owner", default=None)
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(a.shard)
    elif a.cmd == "push":
        return push(a.shard, a.owner)
    elif a.cmd == "status":
        st, msg = kc.kernel_status(kc.owner(a.owner), SHARDS[a.shard]["slug"])
        kc.say(f"{SHARDS[a.shard]['slug']}: {st} {msg}".rstrip())
    elif a.cmd == "fetch":
        fetch(a.shard, a.owner)
    elif a.cmd == "analyse":
        analyse()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
