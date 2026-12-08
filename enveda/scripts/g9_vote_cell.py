# ===== Ours (G9): the stock GLACIER + ICEBERG open vote, after NLC (fail closed) =====
# Source: scripts/g9_vote_cell.py (this driver) and the fusion helpers of scripts/hj_cell.py (above, verbatim: the
# DreaMS cell's code that ran in the scored #15 / #16 board arms), composed by scripts/make_g9_vote.py (settings above,
# call below); tests/test_g9_vote_arms.py executes this same text.
#
# The arm is G5's round-2 control, frozen before any read (docs/G9_GLICE_VOTE.md 3.1); it reads the e160 cell's own
# member scores (_C2_E160_STATE, exported by its one added line), so nothing is recomputed and nothing is mounted.
#   vote   per list (its top G9V_LIST_TOP): sum over stock GLACIER and stock ICEBERG of each scorer's within-list z
#          (population sd; a scorer with fewer than 2 finite scores is left out; sd <= 1e-12 divides by 1); candidates
#          a scorer did not score get z 0 (= scripts/g9_glice_vote.py glice_scores = g5_own_scorer.zsum_lists).
#   fusion hj_cell's RRF with one family, the vote: s = G9V_W_BASE/(G9V_K + pos) + G9V_W/(G9V_K + r_vote), r_vote =
#          rank of the z-sum over the list (ties by list order; the family is inactive when the z-sum is constant).
#   lists  eligible = library_max < G9V_LIB_TAU (frozen_candidate_evidence max with LIB_MAX: the e160 cell's _lm) and
#          2-25 entries; library lists untouched.
#   lock   margin = mean over the fork's six e160 scorers of z(rank 1) - z(rank 2) on THIS cell's input lists; lists
#          with margin >= the G9V_Q quantile of the eligible lists' margins keep rank 1 (ranks 2..n by s); the others
#          take the full fused order.
# Fail closed: a missing or failed e160 export, a session past G9V_START_MAX_H, or any error keeps submission.csv
# byte for byte (the scoring rerun never raises; a commit run raises on errors). The fast commit never reaches it.
import time as _g9v_time

import numpy as _g9v_np

G9V_DEFAULTS = {
    'G9V_ON': True,
    'G9V_SCORERS': ('gl', 'ice'),
    'G9V_LIST_TOP': 25,
    'G9V_K': 10.0,
    'G9V_W_BASE': 1.0,
    'G9V_W': 0.5,
    'G9V_Q': 0.5,
    'G9V_LIB_TAU': 0.825,
    'G9V_START_MAX_H': 8.80,
}


def _g9v_f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float('nan')
    return x if _hj_math.isfinite(x) else float('nan')


def _g9v_zsum(cands, mid, fork_scores, scorers, top):
    """{smiles: z-sum} over the list's top ``top`` (G5's control vote; unscored -> z 0)."""
    L = list(cands)[:int(top)]
    tot = _g9v_np.zeros(len(L))
    for nm in scorers:
        dm = ((fork_scores or {}).get(nm) or {}).get(mid) or {}
        v = _g9v_np.array([_g9v_f(dm.get(s)) for s in L], float)
        if _g9v_np.isfinite(v).sum() < 2:
            continue
        sd = _g9v_np.nanstd(v)
        tot += _g9v_np.nan_to_num((v - _g9v_np.nanmean(v)) / (sd if sd > 1e-12 else 1.0))
    return dict(zip(L, tot))


def _g9v_apply(cfg, work, is_rerun, lib_extra, nb_t0, fork_state, st):
    import pandas as pd
    if not cfg['G9V_ON']:
        st['status'] = 'off'
        return
    el = (_g9v_time.time() - float(nb_t0)) / 3600.0 if isinstance(nb_t0, (int, float)) else 0.0
    st['session_h'] = round(el, 3)
    if el > float(cfg['G9V_START_MAX_H']):
        raise _HJFail(f'session {el:.2f} h > {cfg["G9V_START_MAX_H"]} h')
    if not isinstance(fork_state, dict):
        raise _HJFail('e160 state not exported (_C2_E160_STATE missing)')
    st['e160_status'] = (fork_state.get('_audit') or {}).get('status')
    if st['e160_status'] != 'applied':
        raise _HJFail(f'e160 member scores unusable (status {st["e160_status"]!r})')
    fork_scores = _hj_fork_scores(fork_state)
    scorers = tuple(str(x) for x in cfg['G9V_SCORERS'])
    if not fork_scores or not any(nm in fork_scores for nm in scorers):
        raise _HJFail(f'no {scorers} scores in the e160 export')
    st['fork_scorers'] = sorted(fork_scores)
    sub_path = _hj_os.path.join(work, 'submission.csv')
    st['sha_before'] = _hj_sha_file(sub_path)
    lm = _hj_library_max(work, lib_extra)
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    if list(sub.columns[:2]) != ['molecule_id', 'smiles']:
        raise _HJFail(f'unexpected columns {list(sub.columns)}')
    tau = float(cfg['G9V_LIB_TAU'])
    rows = []
    for mid, raw in zip(sub.molecule_id.astype(str), sub.smiles):
        cands = [t for t in str(raw).split(';') if t]
        rows.append((mid, raw, cands, lm.get(mid, 0.0) < tau and 2 <= len(cands) <= 25))
    lists = {mid: cands for mid, _, cands, go in rows if go}
    st['n_lists'], st['n_eligible'] = len(rows), len(lists)
    st['n_lib'] = sum(1 for mid, _, _, _ in rows if lm.get(mid, 0.0) >= tau)
    if not lists:
        st['status'] = 'applied: no eligible list (file kept)'
        st['sha_after'] = st['sha_before']
        return
    S = {'glice': {m: _g9v_zsum(c, m, fork_scores, scorers, cfg['G9V_LIST_TOP']) for m, c in lists.items()}}
    margins = {m: _hj_fork_margin(c, m, fork_scores) for m, c in lists.items()}
    thr = _hj_quantile(margins.values(), float(cfg['G9V_Q']))
    if thr is None:
        raise _HJFail('no finite fork margin for the quantile lock')
    fams = (('glice', ('glice',)),)
    k, w_base, w = float(cfg['G9V_K']), float(cfg['G9V_W_BASE']), float(cfg['G9V_W'])
    new, touched, moves = [], set(), []
    cnt = {'active': 0, 'locked': 0, 'reordered': 0, 'r1_changed': 0}
    for j, (mid, raw, cands, go) in enumerate(rows):
        if not go:
            new.append(raw)
            continue
        free, _, info = _hj_list(cands, mid, S, fams, [w], k, w_base)
        locked = margins[mid] >= thr
        out = [cands[0]] + [t for t in free if t != cands[0]] if locked else free
        cnt['active'] += bool(info.get('active'))
        cnt['locked'] += bool(locked)
        if out != cands:
            touched.add(j)
            cnt['reordered'] += 1
        if out[0] != cands[0]:
            cnt['r1_changed'] += 1
            moves.append({'molecule_id': mid, 'from_pos': cands.index(out[0]) + 1})
        new.append(';'.join(out) if out != cands else raw)
    st['lock'] = {'q': float(cfg['G9V_Q']), 'thr': round(float(thr), 6)}
    st['counts'] = cnt
    st['leader_moves'] = moves[:60]
    res = sub.copy()
    res['smiles'] = new
    _hj_check(sub, res, touched, 'g9v')
    if not touched:
        st['status'] = 'applied: nothing to reorder (file kept)'
        st['sha_after'] = st['sha_before']
        return
    sub.to_csv(_hj_os.path.join(work, 'submission_pre_g9vote.csv'), index=False)
    tmp = sub_path + '.g9v_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert chk.equals(res), 'round trip'
    _hj_os.replace(tmp, sub_path)
    st['sha_after'] = _hj_sha_file(sub_path)
    st['status'] = 'applied'


def _g9v_run(cfg, work='/kaggle/working', is_rerun=True, lib_extra=None, nb_t0=None, fork_state=None):
    """Fail-closed driver. Returns the state dict (also written to g9_vote_audit.json and printed)."""
    cfg = dict(G9V_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'rerun': bool(is_rerun)}
    t0 = _g9v_time.time()
    sub_path = _hj_os.path.join(work, 'submission.csv')
    snap, err = None, None
    try:
        with open(sub_path, 'rb') as fh:
            snap = fh.read()
        _g9v_apply(cfg, work, is_rerun, lib_extra, nb_t0, fork_state, st)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {str(e)[:300]}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.g9v_restore', 'wb') as fh:
                        fh.write(snap)
                    _hj_os.replace(sub_path + '.g9v_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)
        try:
            if _hj_os.path.exists(sub_path + '.g9v_tmp'):
                _hj_os.remove(sub_path + '.g9v_tmp')
        except OSError:
            pass
    st['seconds'] = round(_g9v_time.time() - t0, 2)
    try:
        with open(_hj_os.path.join(work, 'g9_vote_audit.json'), 'w', encoding='utf-8') as fh:
            _hj_json.dump(dict(st, cfg=cfg), fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['audit_error'] = repr(e)
    print('[g9v]', _hj_json.dumps({kk: v for kk, v in st.items() if kk != 'leader_moves'}, default=str), flush=True)
    if st.get('leader_moves'):
        print('[g9v] leader moves:', _hj_json.dumps(st['leader_moves'], default=str)[:2500], flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[g9v] commit run failed ({st['status']}); submission.csv kept") from err
    return st
