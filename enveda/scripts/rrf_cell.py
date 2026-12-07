# ===== Ours (W4 RRF): rank fusion of the fork's own scorers over the whole list =====
# Source: scripts/rrf_cell.py, inlined verbatim into the notebook by scripts/make_rrf.py (settings above, call below);
# tests/test_rrf_cell.py imports this same file.
#
# Cell 36 (e160) scores every top-25 candidate of every list with jnliang v10 (2 seeds), v9, CrossPhys and v11
# (2 seeds), and ICEBERG / GLACIER score the candidates of every covered positive-mode list; the fork uses those
# scores only inside same-formula groups. Our patch of cell 36 dumps them (w4_scores.json, w4_icegl.json:
# scorer -> molecule_id -> SMILES -> score). This cell, run after STRAT (the last stage that writes the lists):
#
#   per scorer and list: z over the candidates with a finite score (>= 2 of them and sd > 1e-9, else unused);
#   per family (fwd: v10, v9, ICEBERG, GLACIER; x: v11, CrossPhys): a candidate's family score is the mean of its
#   available z; candidates with a family score are ranked 1..m (ties: base order), the others get the median
#   rank (m + 1) / 2; a family with m < 2 is inactive for that list (constant term);
#   s = 1/(K + base_pos) + W * sum over active families of 1/(K + r_family); stable sort, base order breaks ties.
#
# Rank-1 policies: 'free' sorts the whole list by s; 'lock' keeps rank 1 and sorts ranks 2..n; 'gate' (W4-a) is
# 'lock' unless every family is active, the same candidate is first in every family and it sits at base rank 2
# or 3 (RRF_GATE_POS): then it becomes rank 1 and the rest are sorted by s.
# Groups: 'lib' (library_max >= RRF_LIB_TAU: never touched), 'weak' (the fork's _weak_group: positive only,
# library_max < 0.825, ExtLib left rank 1 alone), 'nonweak' (the rest). Modes (RRF_MODE):
#   'w4a'     nonweak: gate                  (primary arm W4-a)
#   'nonweak' nonweak: free                  (W4-b, ungated, rank 1 included)
#   'w4c'     nonweak: gate, weak: lock      (W4-c, weak lists ranks 2-25 only)
#   'all'     nonweak: free, weak: free
#   'off'     nothing (submission.csv untouched; the pre-RRF copy is still written for the identity check)
# Fail-closed: any exception, a missing score file or required scorer dict, no weak flag or library_max, the time
# budget or the session guard keeps submission.csv byte for byte. The commit run (12 smoke lists, all library
# hits) lifts the library guard when RRF_COMMIT_EXERCISE (library lists then follow the nonweak policy) so the
# whole path runs, and raises on any failure so a broken cell cannot pass a smoke commit; the scoring rerun
# never raises and never exercises.
import hashlib as _rrf_hashlib
import json as _rrf_json
import math as _rrf_math
import os as _rrf_os
import shutil as _rrf_shutil
import time as _rrf_time

RRF_DEFAULTS = {
    'RRF_MODE': 'w4a',
    'RRF_K': 10.0,
    'RRF_W': 1.0,
    'RRF_LIB_TAU': 0.825,
    'RRF_GATE_POS': (2, 3),
    'RRF_FAMILIES': (('fwd', ('v10', 'v9', 'ice', 'gl')), ('x', ('v11', 'cp'))),
    'RRF_REQUIRED': ('v10', 'v9', 'cp', 'v11'),
    'RRF_SCORE_FILES': ('w4_scores.json', 'w4_icegl.json'),
    'RRF_BUDGET_S': 600.0,
    'RRF_SESSION_END_S': 8.85 * 3600,
    'RRF_COMMIT_EXERCISE': True,
}
_RRF_POLICY = {
    'off': {},
    'w4a': {'nonweak': 'gate'},
    'nonweak': {'nonweak': 'free'},
    'w4c': {'nonweak': 'gate', 'weak': 'lock'},
    'all': {'nonweak': 'free', 'weak': 'free'},
}


class _RRFFail(Exception):
    """A fail-closed condition (the lists stay as they are)."""


def _rrf_num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if _rrf_math.isfinite(x) else None


def _rrf_zscores(cands, d):
    """z of each candidate's score within the list, None where missing; all None when the scorer is unusable
    here (fewer than 2 finite scores or sd < 1e-9). Population sd, as the fork's _zscore_dict."""
    d = d if isinstance(d, dict) else {}
    vals = [_rrf_num(d.get(s)) for s in cands]
    ok = [v for v in vals if v is not None]
    if len(ok) < 2:
        return [None] * len(cands)
    mu = sum(ok) / len(ok)
    sd = _rrf_math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok))
    if sd < 1e-9:
        return [None] * len(cands)
    return [None if v is None else (v - mu) / sd for v in vals]


def _rrf_family_ranks(cands, dicts):
    """Ranks of one family over the list: mean of the available z per candidate, ranked 1..m (ties by base
    order), missing candidates at the median rank (m + 1) / 2. Returns None when fewer than 2 candidates
    have a family score (inactive family)."""
    zs = [_rrf_zscores(cands, d) for d in dicts]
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


def _rrf_scores(n, fam_ranks, k, w):
    """s_i = 1/(K + pos_i) + W * sum over active families of 1/(K + r_i), pos 1-based."""
    s = [1.0 / (k + i + 1) for i in range(n)]
    for ranks in fam_ranks:
        if ranks is None:
            continue
        for i in range(n):
            s[i] += w * (1.0 / (k + ranks[i]))
    return s


def _rrf_order(n, fam_ranks, k, w, rank1, gate_pos=(2, 3)):
    """New order (indices into the base list) and whether the gate fired. rank1: 'free' | 'lock' | 'gate'."""
    s = _rrf_scores(n, fam_ranks, k, w)
    if rank1 == 'free':
        return sorted(range(n), key=lambda i: (-s[i], i)), False
    lead = 0
    if rank1 == 'gate' and fam_ranks and all(r is not None for r in fam_ranks):
        tops = {min(range(n), key=lambda i: (r[i], i)) for r in fam_ranks}
        c = tops.pop() if len(tops) == 1 else None
        if c is not None and all(r[c] == 1.0 for r in fam_ranks) and (c + 1) in tuple(gate_pos):
            lead = c
    elif rank1 not in ('lock', 'gate'):
        raise ValueError(f'rank1 policy {rank1!r}')
    rest = sorted((i for i in range(n) if i != lead), key=lambda i: (-s[i], i))
    return [lead] + rest, lead != 0


def _rrf_list(cands, mid, scores, families, k, w, rank1, gate_pos=(2, 3)):
    """Rerank one list. scores: scorer -> molecule_id -> {smiles: score}. Returns (new list, info)."""
    fam_ranks = []
    for _, names in families:
        fam_ranks.append(_rrf_family_ranks(cands, [(scores.get(nm) or {}).get(mid) for nm in names]))
    active = sum(r is not None for r in fam_ranks)
    info = {'active': active, 'gate': False}
    if active == 0 or len(cands) < 2:
        return list(cands), info
    order, fired = _rrf_order(len(cands), fam_ranks, k, w, rank1, gate_pos)
    info['gate'] = fired
    return [cands[i] for i in order], info


def _rrf_load_scores(work, files, required):
    scores = {}
    for fn in files:
        p = _rrf_os.path.join(work, fn)
        if not _rrf_os.path.isfile(p):
            raise _RRFFail(f'score file {fn} missing')
        with open(p, encoding='utf-8') as fh:
            d = _rrf_json.load(fh)
        if not isinstance(d, dict):
            raise _RRFFail(f'score file {fn} is not an object')
        for nm, v in d.items():
            if not isinstance(v, dict):
                raise _RRFFail(f'scorer {nm} in {fn} is not a dict')
            scores[str(nm)] = {str(m): x for m, x in v.items() if isinstance(x, dict)}
    for nm in required:
        if not scores.get(nm):
            raise _RRFFail(f'scorer dict {nm} missing or empty')
    return scores


def _rrf_library_max(work, extra=None):
    import pandas as pd
    p = _rrf_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if not _rrf_os.path.isfile(p):
        raise _RRFFail('frozen_candidate_evidence.parquet missing (no library_max)')
    ev = pd.read_parquet(p, columns=['molecule_id', 'library_max'])
    lm = {str(m): float(v) for m, v in ev.groupby('molecule_id').library_max.max().items()}
    if isinstance(extra, dict):     # cell 36 also folds in the notebook's LIB_MAX
        for m, v in extra.items():
            x = _rrf_num(v)
            if x is not None:
                lm[str(m)] = max(lm.get(str(m), 0.0), x)
    return lm


def _rrf_sha(path):
    with open(path, 'rb') as fh:
        return _rrf_hashlib.sha256(fh.read()).hexdigest()


def _rrf_apply(cfg, work, is_rerun, weak_fn, lib_extra, nb_t0, st):
    import pandas as pd
    t0 = _rrf_time.time()
    mode = cfg['RRF_MODE']
    if mode not in _RRF_POLICY:
        raise ValueError(f'RRF_MODE {mode!r}')
    k, w = float(cfg['RRF_K']), float(cfg['RRF_W'])
    sub_path = _rrf_os.path.join(work, 'submission.csv')
    st['sha_before'] = _rrf_sha(sub_path)
    _rrf_shutil.copyfile(sub_path, _rrf_os.path.join(work, 'submission_pre_rrf.csv'))
    if mode == 'off':
        st['status'] = 'off'
        return
    if isinstance(nb_t0, (int, float)) and _rrf_time.time() - float(nb_t0) > float(cfg['RRF_SESSION_END_S']):
        raise _RRFFail('session guard')
    scores = _rrf_load_scores(work, cfg['RRF_SCORE_FILES'], cfg['RRF_REQUIRED'])
    st['scored_molecules'] = {nm: len(v) for nm, v in scores.items()}
    lm = _rrf_library_max(work, lib_extra)
    if weak_fn is None:
        raise _RRFFail('no weak flag (_weak_group missing)')
    weak = {str(m) for m in weak_fn()}
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    if list(sub.columns[:2]) != ['molecule_id', 'smiles']:
        raise _RRFFail(f'unexpected columns {list(sub.columns)}')
    policy = _RRF_POLICY[mode]
    exercise = bool(cfg['RRF_COMMIT_EXERCISE']) and not is_rerun
    st.update(exercise=exercise, rerun=bool(is_rerun))
    tau = float(cfg['RRF_LIB_TAU'])
    fams = tuple((str(a), tuple(b)) for a, b in cfg['RRF_FAMILIES'])
    gate_pos = tuple(cfg['RRF_GATE_POS'])
    cnt = {}
    new, moves, touched = [], [], set()

    def bump(key, by=1):
        cnt[key] = cnt.get(key, 0) + by

    for j, (mid, raw) in enumerate(zip(sub.molecule_id.astype(str), sub.smiles)):
        if j % 50 == 0 and _rrf_time.time() - t0 > float(cfg['RRF_BUDGET_S']):
            raise _RRFFail(f"budget {cfg['RRF_BUDGET_S']} s exceeded")
        cands = [t for t in str(raw).split(';') if t]
        grp = 'lib' if lm.get(mid, 0.0) >= tau else ('weak' if mid in weak else 'nonweak')
        bump(f'n_{grp}')
        pol = policy.get(grp)
        if grp == 'lib':
            pol = policy.get('nonweak') if exercise else None
        if pol is None or len(cands) < 2:
            new.append(raw)
            continue
        if len(cands) > 25:
            bump(f'skipped_long_{grp}')
            new.append(raw)
            continue
        out, info = _rrf_list(cands, mid, scores, fams, k, w, pol, gate_pos)
        bump(f'eligible_{grp}')
        bump(f'active{info["active"]}_{grp}')
        if out != cands:
            bump(f'reordered_{grp}')
            touched.add(j)
        if out[0] != cands[0]:
            bump(f'leader_changed_{grp}')
            moves.append({'molecule_id': mid, 'group': grp, 'from_pos': cands.index(out[0]) + 1,
                          'gate': bool(info['gate'])})
        if info['gate']:
            bump(f'gate_fired_{grp}')
        new.append(';'.join(out))
    st['counts'] = cnt
    st['reordered'] = sum(v for kk, v in cnt.items() if kk.startswith('reordered_'))
    st['leaders_changed'] = sum(v for kk, v in cnt.items() if kk.startswith('leader_changed_'))
    st['leader_moves'] = moves[:50]
    res = sub.copy()
    res['smiles'] = new
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id)
    for j, (m0, a, b) in enumerate(zip(sub.molecule_id, sub.smiles, res.smiles)):
        if j not in touched:
            assert a == b, f'{m0}: untouched list changed'
            continue
        la, lb = [t for t in a.split(';') if t], b.split(';')
        assert sorted(la) == sorted(lb), f'{m0}: not a permutation'
        assert 2 <= len(lb) <= 25 and all(lb) and len(set(lb)) == len(set(la)), f'{m0}: bad list'
    if st['reordered'] == 0:
        st['status'] = 'applied: nothing to reorder (file kept)'
        st['sha_after'] = st['sha_before']
        return
    tmp = sub_path + '.rrf_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert chk.equals(res), 'round trip'
    _rrf_os.replace(tmp, sub_path)
    st['sha_after'] = _rrf_sha(sub_path)
    st['status'] = 'applied'


def _rrf_run(cfg, work='/kaggle/working', is_rerun=True, weak_fn=None, lib_extra=None, nb_t0=None):
    """Fail-closed driver. Returns the state dict (also written to rrf_audit.json and printed)."""
    cfg = dict(RRF_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'mode': cfg.get('RRF_MODE'), 'K': cfg.get('RRF_K'), 'W': cfg.get('RRF_W')}
    t0 = _rrf_time.time()
    sub_path = _rrf_os.path.join(work, 'submission.csv')
    snap = None
    err = None
    try:
        with open(sub_path, 'rb') as fh:
            snap = fh.read()
        _rrf_apply(cfg, work, is_rerun, weak_fn, lib_extra, nb_t0, st)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {e}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.rrf_restore', 'wb') as fh:
                        fh.write(snap)
                    _rrf_os.replace(sub_path + '.rrf_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)
        try:
            tmp = sub_path + '.rrf_tmp'
            if _rrf_os.path.exists(tmp):
                _rrf_os.remove(tmp)
        except OSError:
            pass
    st['seconds'] = round(_rrf_time.time() - t0, 2)
    try:
        with open(_rrf_os.path.join(work, 'rrf_audit.json'), 'w', encoding='utf-8') as fh:
            _rrf_json.dump(st, fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['audit_error'] = repr(e)
    print('[rrf]', _rrf_json.dumps({kk: v for kk, v in st.items() if kk != 'leader_moves'}, default=str), flush=True)
    if st.get('leader_moves'):
        print('[rrf] leader moves:', _rrf_json.dumps(st['leader_moves'], default=str)[:2000], flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[rrf] commit run failed ({st['status']}); submission.csv kept") from err
    return st
