# ===== Ours (ARB): leader arbiter - ranks 1 and 2 swap when the fork's scorers agree on rank 2 =====
# Source: scripts/arbiter_cell.py, inlined verbatim by scripts/make_arbiter.py (settings above, call below);
# tests/test_arbiter_cell.py imports this same file. docs/FABLE_LEVERS_1207C.md section 11, lever 1, rescoped as the
# extension of sanpier's neural rank-1 swap (cell 'c2-swap', arm a: ICE-blind lists only).
#
# Runs LAST (after NLC and the swap cell). For each list in scope (ARB_SCOPE: 'ice_covered' = lists where ICEBERG or
# GLACIER scored a candidate, i.e. outside arm a's domain; 'not_swapped' = every list the swap left alone; 'all'):
#   n = scorers (V10, V9, CrossPhys, V11, ICEBERG, GLACIER; the e160 cell's member scores, exported as _C2_E160_STATE
#       or dumped as w4_*.json) with a finite score for both rank 1 and rank 2; v = those scoring rank 2 higher;
#   fire when n >= ARB_MIN_ACTIVE, v >= min(ARB_K, n), library_max < ARB_LIB_CEIL (and always < ARB_LIB_TAU), and,
#   with ARB_FAM, at least half of each family's active members (fwd: v10, v9, ice, gl; x: v11, cp) prefer rank 2;
#   at most ARB_CAP lists (largest v/n, then the mean z gap); the fired list becomes [rank 2, rank 1] + ranks 3-25.
# Nothing else moves. ARB_FITTED False (until the gate constants are filled from the NP bank): a dry run that writes
# arb_dryrun.csv and arb_report.json and keeps submission.csv. Fail closed: any exception, no scores, no
# library_max, a failed check or the session guard keeps submission.csv byte for byte. The commit run (12 smoke lists,
# all library hits) is always a dry run with the library gates lifted (ARB_COMMIT_EXERCISE) and re-raises on errors.
import json as _arb_json
import math as _arb_math
import os as _arb_os
import time as _arb_time

ARB_DEFAULTS = {
    'ARB_ON': True,
    'ARB_FITTED': False,
    'ARB_K': 5,
    'ARB_MIN_ACTIVE': 4,
    'ARB_LIB_CEIL': 0.50,
    'ARB_LIB_TAU': 0.825,
    'ARB_FAM': False,
    'ARB_SCOPE': 'ice_covered',
    'ARB_CAP': 15,
    'ARB_SCORERS': ('v10', 'v9', 'cp', 'v11', 'ice', 'gl'),
    'ARB_FAMILIES': (('fwd', ('v10', 'v9', 'ice', 'gl')), ('x', ('v11', 'cp'))),
    'ARB_SCORE_FILES': ('w4_scores.json', 'w4_icegl.json'),
    'ARB_SESSION_END_S': 8.85 * 3600,
    'ARB_COMMIT_EXERCISE': True,
}
_ARB_STATE_KEYS = {'v10': '_v10_out', 'v9': '_v9_out', 'cp': '_cp_out', 'v11': '_v11_out', 'ice': '_ice_out', 'gl': '_gl_out'}
_ARB_BAD = frozenset(('', 'C', 'CC', 'CCC'))


class _ARBFail(Exception):
    """A fail-closed condition (the lists stay as they are)."""


def _arb_num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if _arb_math.isfinite(x) else None


def _arb_read_lists(path):
    import csv
    with open(path, encoding='utf-8', newline='') as fh:
        rows = list(csv.reader(fh))
    if not rows or rows[0] != ['molecule_id', 'smiles']:
        raise _ARBFail(f'bad header in {_arb_os.path.basename(path)}')
    return [(r[0], r[1]) for r in rows[1:] if r]


def _arb_scores(state, work, files, names):
    """{scorer: {mid: {smiles: score}}} from the exported e160 state, else from the W4 dump files."""
    out = {}
    if isinstance(state, dict):
        for nm in names:
            d = state.get(_ARB_STATE_KEYS[nm])
            if isinstance(d, dict):
                out[nm] = {str(m): x for m, x in d.items() if isinstance(x, dict)}
    if len(out) < len(names):
        for f in files:
            p = _arb_os.path.join(work, f)
            if _arb_os.path.isfile(p):
                with open(p, encoding='utf-8') as fh:
                    for nm, d in _arb_json.load(fh).items():
                        if nm in names and nm not in out and isinstance(d, dict):
                            out[nm] = {str(m): x for m, x in d.items() if isinstance(x, dict)}
    missing = [nm for nm in names if nm not in ('ice', 'gl') and nm not in out]
    if missing:
        raise _ARBFail(f'scores missing: {missing}')
    return out


def _arb_lib_max(work, lib_extra):
    import pandas as pd
    p = _arb_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if not _arb_os.path.isfile(p):
        raise _ARBFail('frozen_candidate_evidence.parquet missing')
    ev = pd.read_parquet(p, columns=['molecule_id', 'library_max'])
    lm = {str(k): float(v) for k, v in ev.groupby('molecule_id')['library_max'].max().items()}
    if isinstance(lib_extra, dict):
        for k, v in lib_extra.items():
            lm[str(k)] = max(lm.get(str(k), 0.0), float(v))
    return lm


def _arb_swapped(work):
    """Lists the swap cell changed: its audit's fired molecules, plus any whose leader differs from the pre-swap file."""
    out = set()
    for f in sorted(_arb_os.listdir(work)):
        if f.startswith('c2') and f.endswith('_real_audit.json'):
            with open(_arb_os.path.join(work, f), encoding='utf-8') as fh:
                au = _arb_json.load(fh)
            if au.get('written'):
                out |= {str(e.get('mid')) for e in au.get('fired') or []}
    pre = _arb_os.path.join(work, 'submission_pre_c2probe.csv')
    if _arb_os.path.isfile(pre):
        cur = dict(_arb_read_lists(_arb_os.path.join(work, 'submission.csv')))
        for m, x in _arb_read_lists(pre):
            if x.split(';')[0] != cur.get(m, x).split(';')[0]:
                out.add(m)
    return out


def _arb_vote(mid, r1, r2, scores, names, families):
    n = v = 0
    gaps, fam = [], {f: [0, 0] for f, _ in families}
    for nm in names:
        d = (scores.get(nm) or {}).get(mid) or {}
        a, b = _arb_num(d.get(r1)), _arb_num(d.get(r2))
        if a is None or b is None:
            continue
        n += 1
        v += b > a
        vals = [x for x in (_arb_num(t) for t in d.values()) if x is not None]
        mu = sum(vals) / len(vals)
        sd = _arb_math.sqrt(sum((x - mu) ** 2 for x in vals) / len(vals))
        gaps.append((b - a) / sd if sd > 1e-9 else 0.0)
        for f, mem in families:
            if nm in mem:
                fam[f][0] += 1
                fam[f][1] += b > a
    return n, v, (sum(gaps) / len(gaps) if gaps else 0.0), fam


def _arb_select(rows, scores, lm, cfg, scope_skip, lib_gates=True):
    names, fams = tuple(cfg['ARB_SCORERS']), tuple(cfg['ARB_FAMILIES'])
    k, nmin = int(cfg['ARB_K']), int(cfg['ARB_MIN_ACTIVE'])
    ceil_, tau = float(cfg['ARB_LIB_CEIL']), float(cfg['ARB_LIB_TAU'])
    picks, st = [], {'lists': 0, 'scope_skipped': 0, 'lib_skipped': 0, 'short': 0, 'too_few_active': 0, 'no_vote': 0,
                     'fam_veto': 0}
    for mid, x in rows:
        st['lists'] += 1
        L = x.split(';')
        if mid in scope_skip:
            st['scope_skipped'] += 1
            continue
        if len(L) < 2 or L[0] in _ARB_BAD or L[1] in _ARB_BAD or L[0] == L[1]:
            st['short'] += 1
            continue
        if lib_gates:
            if mid not in lm:
                raise _ARBFail(f'no library_max for {mid}')
            if not (lm[mid] < tau and lm[mid] < ceil_):
                st['lib_skipped'] += 1
                continue
        n, v, gap, fam = _arb_vote(mid, L[0], L[1], scores, names, fams)
        if n < nmin:
            st['too_few_active'] += 1
            continue
        if v < min(k, n):
            st['no_vote'] += 1
            continue
        if cfg['ARB_FAM'] and not all(2 * p >= a for a, p in fam.values() if a > 0):
            st['fam_veto'] += 1
            continue
        picks.append({'mid': mid, 'n': n, 'v': v, 'gap': round(gap, 4), 'lib': round(lm.get(mid, -1.0), 4),
                      'lead': L[0], 'second': L[1]})
    picks.sort(key=lambda e: (-e['v'] / e['n'], -e['gap'], e['mid']))
    st['eligible'] = len(picks)
    cap = cfg.get('ARB_CAP')
    return (picks[:int(cap)] if cap is not None else picks), st


def _arb_rewrite(rows, fire):
    out = []
    for mid, x in rows:
        if mid in fire:
            L = x.split(';')
            out.append((mid, ';'.join([L[1], L[0]] + L[2:])))
        else:
            out.append((mid, x))
    return out


def _arb_check(before, after, fire):
    if [m for m, _ in before] != [m for m, _ in after]:
        raise _ARBFail('molecule order changed')
    n = 0
    for (m, a), (_, b) in zip(before, after):
        if a == b:
            continue
        n += 1
        A, B = a.split(';'), b.split(';')
        if m not in fire or sorted(A) != sorted(B) or A[2:] != B[2:] or (B[0], B[1]) != (A[1], A[0]):
            raise _ARBFail(f'unexpected change in {m}')
    if n != len(fire):
        raise _ARBFail(f'{n} lists changed, {len(fire)} fired')


def _arb_write(path, rows):
    import csv
    tmp = path + '.arb_tmp'
    with open(tmp, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['molecule_id', 'smiles'])
        w.writerows(rows)
    if _arb_read_lists(tmp) != rows:
        raise _ARBFail('written file differs')
    return tmp


def _arb_apply(cfg, work, is_rerun, weak_fn, nb_t0, state, lib_extra, st):
    if not cfg['ARB_ON']:
        st['status'] = 'off'
        return
    if is_rerun and nb_t0 is not None and _arb_time.time() - float(nb_t0) > float(cfg['ARB_SESSION_END_S']):
        raise _ARBFail('session guard')
    sub = _arb_os.path.join(work, 'submission.csv')
    rows = _arb_read_lists(sub)
    scores = _arb_scores(state, work, cfg['ARB_SCORE_FILES'], tuple(cfg['ARB_SCORERS']))
    exercise = (not is_rerun) and bool(cfg['ARB_COMMIT_EXERCISE'])
    lm = _arb_lib_max(work, lib_extra)
    scope = cfg['ARB_SCOPE']
    if scope == 'ice_covered':
        ice, gl = scores.get('ice') or {}, scores.get('gl') or {}
        skip = {m for m, _ in rows if not any(v is not None for v in (ice.get(m) or {}).values())
                and not any(v is not None for v in (gl.get(m) or {}).values())}
    elif scope == 'not_swapped':
        skip = set()
    elif scope == 'all':
        skip = set()
    else:
        raise _ARBFail(f'unknown scope {scope!r}')
    skip |= _arb_swapped(work)                       # never re-touch a list the swap changed
    picks, sel = _arb_select(rows, scores, lm, cfg, skip, lib_gates=not exercise)
    fire = {e['mid'] for e in picks}
    weak = set()
    if callable(weak_fn):
        try:
            weak = set(weak_fn(work))
        except Exception as e:  # noqa: BLE001 - audit only
            st['weak_error'] = repr(e)[:200]
    st.update(sel, fired=len(fire), fired_weak=len(fire & weak), picks=picks, scope=scope, exercise=exercise,
              scored={nm: len(d) for nm, d in scores.items()})
    after = _arb_rewrite(rows, fire)
    _arb_check(rows, after, fire)
    if exercise or not is_rerun or not cfg['ARB_FITTED']:
        tmp = _arb_write(_arb_os.path.join(work, 'arb_dryrun.csv'), after)
        _arb_os.replace(tmp, _arb_os.path.join(work, 'arb_dryrun.csv'))
        st['status'] = 'dry run (submission.csv kept): ' + ('commit' if not is_rerun else 'gate constants not fitted')
        return
    if not fire:
        st['status'] = 'applied: nothing fired'
        return
    with open(sub, 'rb') as fh:
        before_bytes = fh.read()
    with open(_arb_os.path.join(work, 'submission_pre_arb.csv'), 'wb') as fh:
        fh.write(before_bytes)
    tmp = _arb_write(sub, after)
    with open(sub, 'rb') as fh:
        if fh.read() != before_bytes:
            raise _ARBFail('submission changed concurrently')
    _arb_os.replace(tmp, sub)
    st['status'] = 'applied'


def _arb_run(cfg, work='/kaggle/working', is_rerun=True, weak_fn=None, nb_t0=None, state=None, lib_extra=None):
    """Fail-closed driver: writes arb_report.json, prints the [arb] line, returns the state dict."""
    cfg = dict(ARB_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'K': cfg['ARB_K'], 'ceil': cfg['ARB_LIB_CEIL'], 'fitted': cfg['ARB_FITTED']}
    t0 = _arb_time.time()
    sub = _arb_os.path.join(work, 'submission.csv')
    snap, err = None, None
    try:
        with open(sub, 'rb') as fh:
            snap = fh.read()
        _arb_apply(cfg, work, is_rerun, weak_fn, nb_t0, state, lib_extra, st)
    except Exception as e:  # noqa: BLE001 - fail closed
        err = e
        st['status'] = f'kept: {type(e).__name__}: {str(e)[:300]}'
        try:
            if snap is not None:
                with open(sub, 'rb') as fh:
                    if fh.read() != snap:
                        with open(sub + '.arb_restore', 'wb') as fh2:
                            fh2.write(snap)
                        _arb_os.replace(sub + '.arb_restore', sub)
            if _arb_os.path.exists(sub + '.arb_tmp'):
                _arb_os.remove(sub + '.arb_tmp')
        except Exception as e2:  # noqa: BLE001
            st['restore_error'] = repr(e2)
    st['seconds'] = round(_arb_time.time() - t0, 2)
    try:
        with open(_arb_os.path.join(work, 'arb_report.json'), 'w', encoding='utf-8') as fh:
            _arb_json.dump(dict(st, cfg=cfg), fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['report_error'] = repr(e)
    print('[arb]', _arb_json.dumps({k: v for k, v in st.items() if k != 'picks'}, default=str), flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[arb] commit run failed ({st['status']}); submission.csv kept") from err
    return st
