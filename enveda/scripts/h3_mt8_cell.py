# ===== Ours (H3): MASS-TOP8, the timsTOF mass band on list positions 2-8 (rank 1 locked; fail closed) =====
# Source: scripts/h3_mt8_cell.py (this driver, our own code), composed into the notebook by scripts/make_mt8.py (the
# call below is generated); tests/test_h3_mt8_cell.py executes this same text. Written from the published spec of the
# MASS-TOP8 idea (docs/H2_INTEL.md 4A); no third-party code is copied or imported.
#
# Rule (per list, after the last list-writing cell, right before the proof cell):
#   nm(mid)   = median over the molecule's spectra of precursor_mz - adduct offset (Stage 5's mass-prior table _ADD,
#               rows with an unknown adduct or nm <= 50 Da dropped): the same neutral mass the Stage 5 MASS_PPM uses
#   ppm(s)    = (RDKit ExactMolWt(s) - nm) / nm * 1e6                       (= MASS_PPM's definition)
#   in band   = |ppm(s) - H3M_CENTER| <= H3M_BAND (centre -1.5 = MASS_CENTER, band 7 ppm); unparsable -> out of band
#   reorder   = stable partition of positions 2..H3M_TOP (8): in-band candidates first, then the others, each group in
#               its old order. Position 1 never moves; positions 9-25 never move; nothing is added or dropped. A list
#               without a neutral mass, or whose window is all in band or all out of band, is kept as it is.
#               Idempotent: a second pass changes nothing.
# Fail closed: off, no pipeline answer, a session past H3M_START_MAX_H, the work budget H3M_CAP_S exceeded, a guard
# violation (ids / order / per-row answer multiset / rank 1 / unchanged rows byte-identical) or any error keeps
# submission.csv byte for byte (the scoring rerun never raises; a commit run raises on errors). The W19 fast commit
# never reaches this cell (the gate skips every cell after cell 9).
import csv as _h3m_csv
import hashlib as _h3m_hashlib
import io as _h3m_io
import json as _h3m_json
import math as _h3m_math
import os as _h3m_os
import statistics as _h3m_stats
import time as _h3m_time

H3M_DEFAULTS = {
    'H3M_ON': True,
    'H3M_BAND': 7.0,          # ppm half-width around the centre
    'H3M_CENTER': -1.5,       # ppm, (exact - neutral) / neutral of the true structure on timsTOF (= MASS_CENTER)
    'H3M_TOP': 8,             # positions 2..H3M_TOP are permutable
    'H3M_CAP_S': 120.0,       # work budget of this cell, seconds (about 10k ExactMolWt calls need a few seconds)
    'H3M_START_MAX_H': 8.90,  # session hours (NB_T0): later -> skipped, file kept (= the W10 dedup's start bound)
}
# Stage 5's adduct offsets (the mass-prior table that fills MASS_PPM), verbatim values
H3M_ADDUCTS = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823,
               '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201, '[M+HCOO]-': 44.998201, '[M+CHO2]-': 44.998201,
               '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M+CH3COO]-': 59.013851}


class _H3MFail(RuntimeError):
    pass


def _h3m_neutral(rows, adducts=None):
    """{molecule_id: median neutral mass} from (molecule_id, precursor_mz, adduct) rows."""
    add = H3M_ADDUCTS if adducts is None else adducts
    by = {}
    for mid, mz, ad in rows:
        off = add.get(str(ad))
        if off is None:
            continue
        try:
            x = float(mz) - float(off)
        except (TypeError, ValueError):
            continue
        if _h3m_math.isfinite(x) and x > 50.0:
            by.setdefault(str(mid), []).append(x)
    return {m: float(_h3m_stats.median(v)) for m, v in by.items()}


def _h3m_exact_mass_fn():
    """A cached SMILES -> RDKit ExactMolWt function (None for an unparsable SMILES)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    RDLogger.DisableLog('rdApp.*')
    cache = {}

    def mass(s):
        if s not in cache:
            m = Chem.MolFromSmiles(s)
            cache[s] = float(Descriptors.ExactMolWt(m)) if m is not None else None
        return cache[s]

    mass.cache = cache
    return mass


def _h3m_ppm(cands, nm, mass, deadline=None):
    """{smiles: ppm} for the candidates with a mass; ppm = (exact - nm) / nm * 1e6."""
    row = {}
    for s in cands:
        if deadline is not None and _h3m_time.monotonic() > deadline:
            raise _H3MFail('work budget exhausted')
        x = mass(s)
        if x is not None and nm:
            row[s] = (x - nm) / nm * 1e6
    return row


def _h3m_in_band(v, center, band):
    return v is not None and _h3m_math.isfinite(float(v)) and abs(float(v) - center) <= band


def _h3m_rank(cands, row, band=7.0, top=8, center=-1.5):
    """Stable partition of positions 2..top (in-band first); position 1 and positions top+1.. untouched."""
    out = list(cands)
    k = min(len(out), max(int(top), 1))
    idx = list(range(1, k))
    keep = [i for i in idx if _h3m_in_band(row.get(out[i]), center, band)]
    drop = [i for i in idx if not _h3m_in_band(row.get(out[i]), center, band)]
    if keep and drop:
        out = out[:1] + [out[i] for i in keep] + [out[i] for i in drop] + out[k:]
    return out


def _h3m_lists(cfg, lists, neutral, mass, deadline=None):
    """{mid: new list} for {mid: list}; plus counts. Pure: the bank replay calls this."""
    band, top, center = float(cfg['H3M_BAND']), int(cfg['H3M_TOP']), float(cfg['H3M_CENTER'])
    out, cnt = {}, {'lists': 0, 'with_nm': 0, 'changed': 0, 'moved_down': 0, 'out_of_band_in_window': 0}
    for mid, cands in lists.items():
        cnt['lists'] += 1
        nm = neutral.get(str(mid))
        if not nm:
            out[mid] = list(cands)
            continue
        cnt['with_nm'] += 1
        row = _h3m_ppm(list(cands)[:max(int(top), 1)], nm, mass, deadline)
        new = _h3m_rank(cands, row, band, top, center)
        win = list(cands)[1:max(int(top), 1)]
        cnt['out_of_band_in_window'] += sum(1 for s in win if not _h3m_in_band(row.get(s), center, band))
        if new != list(cands):
            cnt['changed'] += 1
            cnt['moved_down'] += sum(1 for j, s in enumerate(new) if j > list(cands).index(s))
        out[mid] = new
    return out, cnt


def _h3m_split(body):
    """CSV bytes -> (header line, [(raw line bytes, [molecule_id, smiles])]); one record per physical line."""
    if not body.endswith(b'\n'):
        raise _H3MFail('submission.csv does not end with a newline')
    lines = body[:-1].split(b'\n')
    recs = []
    for ln in lines:
        r = list(_h3m_csv.reader(_h3m_io.StringIO(ln.decode('utf-8'))))
        if len(r) != 1 or len(r[0]) != 2:
            raise _H3MFail('a line is not one 2-field record')
        recs.append((ln, r[0]))
    if not recs or recs[0][1] != ['molecule_id', 'smiles']:
        raise _H3MFail('unexpected header')
    return recs[0][0], recs[1:]


def _h3m_line(mid, cands):
    buf = _h3m_io.StringIO()
    _h3m_csv.writer(buf, lineterminator='\n').writerow([mid, ';'.join(cands)])
    return buf.getvalue()[:-1].encode('utf-8')


def _h3m_guard(before, after, top=8):
    """Ids and order kept, per row the answer multiset, rank 1 and positions top+1.. kept, at most 25 answers,
    unchanged rows byte-identical. Returns the number of changed rows; raises otherwise."""
    hb, rb = _h3m_split(before)
    ha, ra = _h3m_split(after)
    if hb != ha or len(rb) != len(ra):
        raise _H3MFail('guard: header or row count')
    changed = 0
    for (lb, (mb, sb)), (la, (ma, sa)) in zip(rb, ra):
        if mb != ma:
            raise _H3MFail('guard: molecule id or order')
        tb, ta = [t for t in sb.split(';') if t], [t for t in sa.split(';') if t]
        if sorted(tb) != sorted(ta) or len(ta) != len(sa.split(';')):
            raise _H3MFail('guard: answer multiset')
        if tb[:1] != ta[:1]:
            raise _H3MFail('guard: rank 1 moved')
        if not 1 <= len(ta) <= 25:
            raise _H3MFail('guard: list length')
        if tb[int(top):] != ta[int(top):]:
            raise _H3MFail('guard: positions after the window moved')
        if tb != ta:
            changed += 1
        elif lb != la:
            raise _H3MFail('guard: an unchanged row changed bytes')
    return changed


def _h3m_apply(cfg, work, comp, pipeline_done, nb_t0, mass_ppm, mass_center, st):
    import pandas as pd
    if not cfg['H3M_ON']:
        st['status'] = 'off'
        return
    if not pipeline_done:
        st['status'] = 'skipped: no pipeline answer in this run (file kept)'
        return
    if mass_center is not None and abs(float(mass_center) - float(cfg['H3M_CENTER'])) > 1e-9:
        raise _H3MFail(f'MASS_CENTER {mass_center} != H3M_CENTER {cfg["H3M_CENTER"]}')
    el = (_h3m_time.time() - float(nb_t0)) / 3600.0 if isinstance(nb_t0, (int, float)) else None
    st['session_h'] = None if el is None else round(el, 3)
    if el is None or el > float(cfg['H3M_START_MAX_H']):
        st['status'] = 'skipped: session past the start bound or no NB_T0 (file kept)'
        return
    deadline = _h3m_time.monotonic() + float(cfg['H3M_CAP_S'])
    sub_path = _h3m_os.path.join(work, 'submission.csv')
    before = open(sub_path, 'rb').read()
    st['sha_before'] = _h3m_hashlib.sha256(before).hexdigest()[:16]
    _, recs = _h3m_split(before)
    lists = {}
    for _, (mid, smi) in recs:
        if mid in lists:
            raise _H3MFail('repeated molecule id')
        lists[mid] = [t for t in smi.split(';') if t]
    tp = _h3m_os.path.join(str(comp), 'test.parquet')
    if not _h3m_os.path.isfile(tp):
        tp = _h3m_os.path.join(work, 'effective_query_spectra.parquet')
    te = pd.read_parquet(tp, columns=['molecule_id', 'precursor_mz', 'adduct'])
    neutral = _h3m_neutral(zip(te.molecule_id.astype(str), pd.to_numeric(te.precursor_mz, errors='coerce'),
                               te.adduct.astype(str)))
    mass = _h3m_exact_mass_fn()
    new, cnt = _h3m_lists(cfg, lists, neutral, mass, deadline)
    st['counts'] = cnt
    # cross-check against Stage 5's MASS_PPM where both have the candidate (information only)
    chk, bad = 0, 0
    for mid, L in lists.items():
        ref = (mass_ppm or {}).get(mid) or {}
        nm = neutral.get(mid)
        for s in L[:int(cfg['H3M_TOP'])]:
            if s in ref and nm and mass(s) is not None:
                chk += 1
                bad += abs((mass(s) - nm) / nm * 1e6 - float(ref[s])) > 1e-6
    st['mass_ppm_check'] = {'compared': chk, 'differ': bad}
    if not cnt['changed']:
        st['status'] = 'applied: no list changed (file kept)'
        st['sha_after'] = st['sha_before']
        return
    out = []
    for ln, (mid, smi) in recs:
        out.append(ln if new[mid] == lists[mid] else _h3m_line(mid, new[mid]))
    head = before.split(b'\n', 1)[0]
    after = b'\n'.join([head] + out) + b'\n'
    n = _h3m_guard(before, after, int(cfg['H3M_TOP']))
    if n != cnt['changed']:
        raise _H3MFail(f'guard: {n} changed rows != {cnt["changed"]}')
    if open(sub_path, 'rb').read() != before:
        raise _H3MFail('submission.csv changed under this cell')
    if _h3m_time.monotonic() > deadline:
        raise _H3MFail('work budget exhausted')
    with open(_h3m_os.path.join(work, 'submission_pre_h3mt8.csv'), 'wb') as fh:
        fh.write(before)
    tmp = sub_path + '.h3m_tmp'
    with open(tmp, 'wb') as fh:
        fh.write(after)
        fh.flush()
        _h3m_os.fsync(fh.fileno())
    if open(tmp, 'rb').read() != after:
        raise _H3MFail('round trip')
    _h3m_os.replace(tmp, sub_path)
    st['sha_after'] = _h3m_hashlib.sha256(after).hexdigest()[:16]
    st['changed_ids'] = [m for m in lists if new[m] != lists[m]][:60]
    st['status'] = 'applied'


def _h3m_run(cfg=None, work='/kaggle/working', comp='/kaggle/input', is_rerun=True, pipeline_done=False,
             nb_t0=None, mass_ppm=None, mass_center=None):
    """Fail-closed driver. Returns the state dict (also written to h3_mt8_audit.json and printed)."""
    cfg = dict(H3M_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'rerun': bool(is_rerun)}
    t0 = _h3m_time.time()
    sub_path = _h3m_os.path.join(str(work), 'submission.csv')
    snap, err = None, None
    try:
        if _h3m_os.path.isfile(sub_path):
            with open(sub_path, 'rb') as fh:
                snap = fh.read()
        _h3m_apply(cfg, str(work), comp, pipeline_done, nb_t0, mass_ppm, mass_center, st)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {str(e)[:200]}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.h3m_restore', 'wb') as fh:
                        fh.write(snap)
                    _h3m_os.replace(sub_path + '.h3m_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)[:200]
        try:
            if _h3m_os.path.exists(sub_path + '.h3m_tmp'):
                _h3m_os.remove(sub_path + '.h3m_tmp')
        except OSError:
            pass
    st['seconds'] = round(_h3m_time.time() - t0, 2)
    try:
        with open(_h3m_os.path.join(str(work), 'h3_mt8_audit.json'), 'w', encoding='utf-8') as fh:
            _h3m_json.dump(dict(st, cfg=cfg), fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['audit_error'] = repr(e)[:200]
    print('[h3-mt8]', _h3m_json.dumps({k: v for k, v in st.items() if k != 'changed_ids'}, default=str), flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[h3-mt8] commit run failed ({st['status']}); submission.csv kept") from err
    return st
