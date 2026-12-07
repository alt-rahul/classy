# ===== Ours (W7 LIBSWAP): new public library rows, matched with the fork's own ExtLib rules =====
# The 0.527 fork's ExtLib overlay (Stage 7, cell 17) searches Source A (taeyangg4 extlib-gnps-full) and Source B
# (samartalwar MassBank harmonised) and promotes a hit to rank 1. This cell repeats that search with the same query
# spectra, precursor window, cosine, peak count, mass check and library shield over the union of Sources A + B and
# the private dataset "casmi26-libswap" (public MS/MS rows of structures that are neither train nor Source A / B
# structures). It acts only on molecules whose best match over the union comes from the new rows, with the fork's
# rules: cosine >= 0.80 -> the match goes to rank 1 (old rank 1 to rank 2, the rest in order); 0.72 <= cosine < 0.80
# -> rank 2 hedge; skipped when the frozen pipeline's library_max >= 0.90. Runs after the last list-writing cell.
# Commit run (visible test): dry run, writes libswap_dryrun.csv and leaves submission.csv alone; a code error
# raises. Scoring rerun: writes submission.csv atomically; any error keeps submission.csv.
LIBSWAP_DEFAULTS = dict(
    LIBSWAP_ON=True,
    LIBSWAP_TAU=0.80,          # = EXTLIB_TAU
    LIBSWAP_TIER2=0.72,        # = EXTLIB_TIER2_TAU (rank-2 hedge); None switches it off
    LIBSWAP_K=4,               # = EXTLIB_K (matched peaks)
    LIBSWAP_LIB_TAU=0.90,      # = EXTLIB_LIB_TAU (frozen library_max shield)
    LIBSWAP_MAX_PPM=15.0,      # = EXTLIB_MAX_PPM (match exact mass vs query neutral mass)
    LIBSWAP_SOURCES=None,      # None: every source of the dataset; else a tuple of `source` values
    LIBSWAP_VS_AB=True,        # act only when the new rows beat Sources A + B (the fork's union semantics)
    LIBSWAP_SESSION_S=8.7 * 3600,
)
for _k, _v in LIBSWAP_DEFAULTS.items():
    globals().setdefault(_k, _v)


def _libswap_run(cfg, work, inp, comp, is_rerun, nb_t0=None):
    import glob, hashlib, json, os, time
    import numpy as np
    import pandas as pd
    t0 = time.time()
    audit = dict(rerun=bool(is_rerun), written=0, reason='', cfg={k: cfg[k] for k in cfg})
    sub_path = os.path.join(work, 'submission.csv')
    if not cfg['LIBSWAP_ON']:
        audit['reason'] = 'off'
        return audit
    if nb_t0 is not None and time.time() - nb_t0 > cfg['LIBSWAP_SESSION_S']:
        audit['reason'] = 'session_guard'
        return audit
    valid = lambda p: 'sample_submission' not in p.replace('\\', '/').split('/')
    hit = lambda pat: sorted([p for p in glob.glob(os.path.join(inp, '**', pat), recursive=True) if valid(p)], key=len)
    mp, op, zp, ip = hit('libswap_meta.parquet'), hit('libswap_offsets.npy'), hit('libswap_mz.npy'), hit('libswap_in.npy')
    if not (mp and op and zp and ip):
        audit['reason'] = 'dataset_missing'
        return audit
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    tp = os.path.join(str(comp), 'test.parquet')
    te = pd.read_parquet(tp if os.path.exists(tp) else os.path.join(work, 'effective_query_spectra.parquet'))

    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    from rdkit.Chem.rdMolDescriptors import CalcExactMolWt
    RDLogger.DisableLog('rdApp.*')
    taut = rdMolStandardize.TautomerEnumerator()
    k14c, mwc = {}, {}

    def k14(s):
        if s not in k14c:
            try:
                m = Chem.MolFromSmiles(s)
                k14c[s] = Chem.MolToInchiKey(taut.Canonicalize(m))[:14] if m is not None else ''
            except Exception:
                k14c[s] = ''
        return k14c[s]

    def mw(s):
        if s not in mwc:
            try:
                m = Chem.MolFromSmiles(s)
                mwc[s] = float(CalcExactMolWt(m)) if m is not None else None
            except Exception:
                mwc[s] = None
        return mwc[s]

    # the fork's adduct table and query construction (cell 17, verbatim semantics)
    AD = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+K]+': 38.963158, '[M+NH4]+': 18.033823,
          '[M+CH2O2-H]-': 44.998201, '[M+HCOO]-': 44.998201, '[M+CHO2]-': 44.998201, '[M+Cl]-': 34.969402,
          '[M-H2O+H]+': -17.003289, '[M+CH3COO]-': 59.013851}
    queries = {}
    for r in te.itertuples(index=False):
        m = np.asarray(r.ms2_mzs, dtype=np.float64); it = np.asarray(r.ms2_normalized_intensities, dtype=np.float64)
        prec = float(r.precursor_mz)
        mode = 1 if 'pos' in str(getattr(r, 'ionization_mode', 'positive')).lower() else -1
        ok = (m > 0) & (it > 0) & (m <= prec + 0.5)
        m, it = m[ok], it[ok]
        o = np.argsort(m)
        queries.setdefault(str(r.molecule_id), []).append(
            (mode, prec, prec - AD.get(str(getattr(r, 'adduct', '')), 1.007276 * mode), m[o], it[o]))
    lib_max = {}
    ev = os.path.join(work, 'frozen_candidate_evidence.parquet')
    if os.path.exists(ev):
        e = pd.read_parquet(ev, columns=['molecule_id', 'library_max'])
        lib_max = {str(k): float(v) for k, v in e.groupby('molecule_id').library_max.max().items()}

    # new rows: (mode, prec, smiles, source, sub_lib, record_id, mz, it)
    meta = pd.read_parquet(mp[0])
    off = np.load(op[0]); zz = np.load(zp[0], mmap_mode='r'); ii = np.load(ip[0], mmap_mode='r')
    assert len(off) == len(meta) + 1 and int(off[-1]) == len(zz) == len(ii), 'libswap arrays misaligned'
    if cfg['LIBSWAP_SOURCES'] is not None:
        sel = np.flatnonzero(meta.source.isin(list(cfg['LIBSWAP_SOURCES'])).to_numpy())
    else:
        sel = np.arange(len(meta))
    new = []
    for j in sel:
        a, b = int(off[j]), int(off[j + 1])
        x, y = np.asarray(zz[a:b], np.float64), np.asarray(ii[a:b], np.float64)
        k = (x > 0) & (y > 0)
        x, y = x[k], y[k]
        if len(x) < 3:
            continue
        o = np.argsort(x)
        new.append((1 if str(meta.ionization_mode.iat[j]).startswith('pos') else -1, float(meta.precursor_mz.iat[j]),
                    str(meta.smiles.iat[j]), str(meta.source.iat[j]), str(meta.sub_lib.iat[j]), str(meta.record_id.iat[j]),
                    x[o], y[o]))
    audit['new_rows'] = len(new)

    # Sources A + B exactly as the fork loads them (cell 17); only precursor, mode and peaks are needed. Loaded on the
    # first molecule whose new-row match passes the gate (most runs never need them).
    _ab = {}

    def load_ab():
        if 'rows' in _ab:
            return _ab['rows'], _ab['ix']
        ab = []
        mh, zh, ih = hit('ext_meta.parquet'), hit('ext_mz.npy'), hit('ext_in.npy')
        if mh and zh and ih:
            md = pd.read_parquet(mh[0])
            za = np.load(zh[0], mmap_mode='r'); ia = np.load(ih[0], mmap_mode='r')
            if 'source_library' in md.columns:
                md = md[~md['source_library'].astype(str).str.contains('NIST', case=False, na=False)]
            mpth = os.path.join(os.path.dirname(mh[0]), 'ext_mass.parquet')
            if os.path.isfile(mpth):
                mm = pd.read_parquet(mpth)
                if 'exact_mass' in mm.columns and len(mm) == len(pd.read_parquet(mh[0], columns=['precursor_mz'])):
                    md = md.assign(exact_mass=mm['exact_mass'].values[md.index.to_numpy()])
                    md = md[md['exact_mass'].notna() & (md['exact_mass'] > 0)]
            for idx, mode_s, prec in zip(md.index.to_numpy(), md['ionization_mode'].astype(str), md['precursor_mz']):
                x = np.asarray(za[idx], np.float64); y = np.asarray(ia[idx], np.float64)
                k = (x > 0) & (y > 0)
                x, y = x[k], y[k]
                if len(x) < 3:
                    continue
                o = np.argsort(x)
                ab.append((1 if 'pos' in mode_s.lower() else -1, float(prec), x[o], y[o]))
        bh = sorted([p for p in hit('spectra.parquet')], key=lambda p: ('massbank' not in p.lower(), len(p)))
        if bh and 'massbank' in bh[0].lower():
            b = pd.read_parquet(bh[0], columns=['smiles', 'exact_mass', 'ion_mode', 'mzs', 'intensities', 'is_casmi_subset'])
            b = b[(~b.is_casmi_subset.astype(bool)) & b.smiles.notna()]
            for r in b.itertuples(index=False):
                try:
                    mode = 1 if 'pos' in str(r.ion_mode).lower() else -1
                    x = np.asarray(r.mzs, np.float64); y = np.asarray(r.intensities, np.float64)
                    k = (x > 0) & (y > 0)
                    x, y = x[k], y[k]
                    if len(x) < 3:
                        continue
                    o = np.argsort(x)
                    ab.append((mode, float(r.exact_mass) + 1.007276 * mode, x[o], y[o]))
                except Exception:
                    continue
        ab.sort(key=lambda r: r[1])
        _ab['rows'], _ab['ix'] = ab, np.array([r[1] for r in ab], np.float64)
        audit['ab_rows'] = len(ab)
        return _ab['rows'], _ab['ix']

    new.sort(key=lambda r: r[1])
    new_ix = np.array([r[1] for r in new], np.float64)

    def cosine(qm, qi, rm, ri, tol=0.015):          # the fork's calc_cosine (sqrt, greedy, 0.015 Da)
        if len(qm) == 0 or len(rm) == 0:
            return 0.0, 0
        qa, ra = np.sqrt(qi), np.sqrt(ri)
        qa = qa / (np.linalg.norm(qa) + 1e-12); ra = ra / (np.linalg.norm(ra) + 1e-12)
        j0 = np.searchsorted(rm, qm - tol, 'left'); j1 = np.searchsorted(rm, qm + tol, 'right')
        pairs = [(qa[i] * ra[j], i, j) for i in range(len(qm)) for j in range(j0[i], j1[i])]
        if not pairs:
            return 0.0, 0
        pairs.sort(reverse=True)
        ui, uj, s, n = set(), set(), 0.0, 0
        for p, i, j in pairs:
            if i in ui or j in uj:
                continue
            ui.add(i); uj.add(j); s += p; n += 1
        return float(s), n

    def best(qs, refs, index, with_meta):
        out = (0.0, 0, None, 0.0)
        for mode, prec, nm, qm, qi in qs:
            tol = prec * 10e-6 + 0.002
            for ri in range(np.searchsorted(index, prec - tol, 'left'), np.searchsorted(index, prec + tol, 'right')):
                ref = refs[ri]
                if ref[0] != mode:
                    continue
                c, n = cosine(qm, qi, ref[-2], ref[-1])
                if n >= cfg['LIBSWAP_K'] and c > out[0]:
                    out = (c, n, ref if with_meta else None, nm)
        return out

    TAU, T2 = float(cfg['LIBSWAP_TAU']), cfg['LIBSWAP_TIER2']
    gate = min(TAU, float(T2)) if T2 is not None else TAU
    rows, hits, res = [], [], []
    n_skip_lib = 0
    for mid, s in zip(sub.molecule_id.astype(str), sub.smiles.astype(str)):
        smis = [t for t in s.split(';') if t]
        new_smis = list(smis)
        try:
            if lib_max.get(mid, 0.0) >= cfg['LIBSWAP_LIB_TAU']:
                n_skip_lib += 1
                res.append(s); continue
            qs = queries.get(mid, [])
            if not qs or not smis:
                res.append(s); continue
            bn = best(qs, new, new_ix, True)
            if bn[2] is None or bn[0] < gate:
                res.append(s); continue
            ba = best(qs, *load_ab(), False) if cfg['LIBSWAP_VS_AB'] else (0.0, 0, None, 0.0)
            ref = bn[2]
            rec = dict(molecule_id=mid, cos=round(bn[0], 4), n_matched=bn[1], ab_cos=round(ba[0], 4), smiles=ref[2],
                       source=ref[3], sub_lib=ref[4], record_id=ref[5], library_max=round(lib_max.get(mid, 0.0), 4),
                       action='none')
            if cfg['LIBSWAP_VS_AB'] and ba[0] >= bn[0]:
                rec['action'] = 'ab_wins'; hits.append(rec); res.append(s); continue
            cmw = mw(ref[2])
            if cmw is not None and bn[3] > 0 and abs(cmw - bn[3]) / bn[3] > cfg['LIBSWAP_MAX_PPM'] * 1e-6:
                rec['action'] = 'mass_rejected'; hits.append(rec); res.append(s); continue
            mk = k14(ref[2]); ks = [k14(t) for t in smis]
            rec['old_rank'] = (ks.index(mk) + 1) if mk and mk in ks else 0
            if bn[0] >= TAU:
                if mk and ks[0] == mk:
                    rec['action'] = 'already_rank1'
                elif mk and mk in ks[1:]:
                    i = ks.index(mk)
                    new_smis = ([smis[i], smis[0]] + [t for j, t in enumerate(smis[1:], 1) if j != i])[:25]
                    rec['action'] = 'promote_rank1'
                else:
                    rest = [t for t, k in zip(smis[1:], ks[1:]) if not (mk and k == mk) and t != ref[2]]
                    new_smis = ([ref[2], smis[0]] + rest)[:25]
                    rec['action'] = 'insert_rank1'
            elif T2 is not None and mk:
                if ks[0] == mk or (len(ks) > 1 and ks[1] == mk):
                    rec['action'] = 'already_top2'
                elif mk in ks[2:]:
                    i = ks.index(mk)
                    new_smis = ([smis[0], smis[i]] + [t for j, t in enumerate(smis[1:], 1) if j != i])[:25]
                    rec['action'] = 'promote_rank2'
                else:
                    new_smis = ([smis[0], ref[2]] + smis[1:])[:25]
                    rec['action'] = 'insert_rank2'
            hits.append(rec)
        except Exception as exc:
            if not is_rerun:
                raise
            new_smis = smis
            hits.append(dict(molecule_id=mid, action='error:' + type(exc).__name__))
        res.append(';'.join(new_smis) if new_smis else s)
    out = sub.copy()
    out['smiles'] = res
    assert len(out) == len(sub) and (out.molecule_id == sub.molecule_id).all()
    assert all(1 <= len(v.split(';')) <= 25 and all(v.split(';')) for v in out.smiles)
    assert all(len(set(v.split(';'))) == len(v.split(';')) for v, w in zip(out.smiles, sub.smiles) if v != w)
    changed = int((out.smiles != sub.smiles).sum())
    r1 = int(sum(a.split(';')[0] != b.split(';')[0] for a, b in zip(out.smiles, sub.smiles)))
    acts = {}
    for h in hits:
        acts[h['action']] = acts.get(h['action'], 0) + 1
    audit.update(molecules=len(sub), skipped_library_max=n_skip_lib, changed=changed, rank1_changed=r1, actions=acts,
                 hits=hits, seconds=round(time.time() - t0, 1),
                 pre_sha256=hashlib.sha256(open(sub_path, 'rb').read()).hexdigest())
    if is_rerun:
        sub.to_csv(os.path.join(work, 'submission_pre_libswap.csv'), index=False)
        out.to_csv(sub_path + '.libswap_tmp', index=False)
        os.replace(sub_path + '.libswap_tmp', sub_path)
        audit['written'] = changed
        audit['reason'] = 'written'
    else:
        out.to_csv(os.path.join(work, 'libswap_dryrun.csv'), index=False)
        audit['reason'] = 'commit_dry_run'
    return audit


try:
    LIBSWAP_STATE = _libswap_run({_k: globals()[_k] for _k in LIBSWAP_DEFAULTS}, work=str(globals().get('ROOT', '/kaggle/working')),
                                 inp=str(globals().get('INPUT', '/kaggle/input')),
                                 comp=str(globals().get('COMP', '/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra')),
                                 is_rerun=bool(globals().get('IS_RERUN', False)), nb_t0=globals().get('NB_T0'))
except Exception:
    import traceback
    traceback.print_exc()
    if not globals().get('IS_RERUN'):
        raise
    LIBSWAP_STATE = dict(reason='failed_in_rerun')
    print('[libswap] failed in the scoring rerun: submission.csv kept', flush=True)
try:
    import json as _ls_json
    open(str(globals().get('ROOT', '/kaggle/working')) + '/libswap_audit.json', 'w').write(_ls_json.dumps(LIBSWAP_STATE, indent=1, default=str))
except Exception:
    pass
print('[libswap]', {k: v for k, v in LIBSWAP_STATE.items() if k not in ('hits', 'cfg')}, flush=True)
for _h in (LIBSWAP_STATE.get('hits') or [])[:60]:
    print('[libswap] hit', _h, flush=True)
