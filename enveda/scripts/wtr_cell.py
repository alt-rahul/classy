# ===== Ours (WTR): weak-tail reorder by the fork's six scorers, rank 1 locked, inside same-formula blocks =====
# Source: scripts/wtr_cell.py, inlined verbatim into the notebook by scripts/make_wtr.py (settings above, call below);
# tests/test_wtr_cell.py imports this same file. docs/FABLE_LEVERS_1207C.md section 10.3.
#
# STRAT (cell 38) restores the fork's weak lists (cell 37 _weak_group: positive only, library_max < 0.825, ExtLib
# left rank 1 alone) to the pre-overlay snapshot, so the six trained scorers of cell 36 never order them. Our patch
# of cell 36 dumps their per-candidate scores (w4_scores.json: v10, v9, CrossPhys, v11; w4_icegl.json: ICEBERG,
# GLACIER). This cell runs AFTER the NLC cell and composes with it: the base order is the list as NLC left it
# (NLC's z(1/rank) + 0.5 z(NLC) order where NLC fired, the fork's order elsewhere), and for every weak list
#
#   inside each same-formula block (RDKit formula; unparsable candidates stay where they are) with >= 2 members:
#   per scorer: z over the block members with a finite score (>= 2 and sd > 1e-9, else unused);
#   per family (fwd: v10, v9, ICEBERG, GLACIER; x: v11, CrossPhys): mean of the member's available z, ranked
#   1..m inside the block (ties: base order), members without a family score at the median rank (m + 1) / 2,
#   a family with m < 2 inactive for that block;
#   s = 1/(K + base rank inside the block) + W * sum over active families of 1/(K + r_family);
#   the members are re-sorted by s (stable) into the block's own positions; the block holding rank 1 keeps it.
#
# So rank 1 never changes, a candidate never leaves its formula block's positions, non-weak and library lists are
# never touched (library_max >= WTR_LIB_TAU is skipped even if flagged weak), and with no scorer active a block keeps
# its order. Fail closed: any exception, a missing score file or required scorer dict, no weak flag, no
# library_max, a failed check, the time budget or the session guard keeps submission.csv byte for byte. The commit
# run (12 smoke lists, all library hits, no weak list) lifts the weak and library gates when WTR_COMMIT_EXERCISE so
# the whole path runs, and re-raises after restoring the file; the scoring rerun never exercises and never raises.
import json as _wtr_json
import math as _wtr_math
import os as _wtr_os
import time as _wtr_time

WTR_DEFAULTS = {
    'WTR_ON': True,
    'WTR_K': 10.0,
    'WTR_W': 1.0,
    'WTR_LIB_TAU': 0.825,
    'WTR_FAMILIES': (('fwd', ('v10', 'v9', 'ice', 'gl')), ('x', ('v11', 'cp'))),
    'WTR_REQUIRED': ('v10', 'v9', 'cp', 'v11'),
    'WTR_SCORE_FILES': ('w4_scores.json', 'w4_icegl.json'),
    'WTR_BUDGET_S': 600.0,
    'WTR_SESSION_END_S': 8.85 * 3600,
    'WTR_COMMIT_EXERCISE': True,
}


class _WTRFail(Exception):
    """A fail-closed condition (the lists stay as they are)."""


def _wtr_num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if _wtr_math.isfinite(x) else None


def _wtr_zscores(cands, d):
    d = d if isinstance(d, dict) else {}
    vals = [_wtr_num(d.get(s)) for s in cands]
    ok = [v for v in vals if v is not None]
    if len(ok) < 2:
        return [None] * len(cands)
    mu = sum(ok) / len(ok)
    sd = _wtr_math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok))
    if sd < 1e-9:
        return [None] * len(cands)
    return [None if v is None else (v - mu) / sd for v in vals]


def _wtr_family_ranks(cands, dicts):
    zs = [_wtr_zscores(cands, d) for d in dicts]
    fam = []
    for i in range(len(cands)):
        v = [z[i] for z in zs if z[i] is not None]
        fam.append(sum(v) / len(v) if v else None)
    have = sorted((i for i in range(len(cands)) if fam[i] is not None), key=lambda i: (-fam[i], i))
    if len(have) < 2:
        return None
    ranks = [(len(have) + 1) / 2.0] * len(cands)
    for r, i in enumerate(have, 1):
        ranks[i] = float(r)
    return ranks


def _wtr_block_order(members, mid, scores, families, k, w):
    """members: block candidates in base order. Returns (new order, number of active families)."""
    fam_ranks = [_wtr_family_ranks(members, [(scores.get(nm) or {}).get(mid) for nm in names])
                 for _, names in families]
    active = [r for r in fam_ranks if r is not None]
    if not active:
        return list(members), 0
    s = [1.0 / (k + i + 1) + w * sum(1.0 / (k + r[i]) for r in active) for i in range(len(members))]
    # exact ties (e.g. one family against the base order) keep the base order, whatever the float rounding
    return [members[i] for i in sorted(range(len(members)), key=lambda i: (-round(s[i], 12), i))], len(active)


def _wtr_list(cands, formulas, mid, scores, families, k, w):
    """Rank 1 locked; each same-formula block re-sorted into its own positions. Returns (new list, info)."""
    out = list(cands)
    blocks = {}
    for pos, f in enumerate(formulas):
        if f is not None:
            blocks.setdefault(f, []).append(pos)
    info = {'blocks': 0, 'active_blocks': 0, 'changed_blocks': 0}
    for f in sorted(blocks):
        pos = [p for p in blocks[f] if p != 0]       # rank 1 is locked: its block reorders around it
        if len(pos) < 2:
            continue
        info['blocks'] += 1
        members = [cands[p] for p in pos]
        new, n_act = _wtr_block_order(members, mid, scores, families, k, w)
        info['active_blocks'] += n_act > 0
        info['changed_blocks'] += new != members
        for p, c in zip(pos, new):
            out[p] = c
    return out, info


def _wtr_load_scores(work, files, required):
    scores = {}
    for fn in files:
        p = _wtr_os.path.join(work, fn)
        if not _wtr_os.path.isfile(p):
            raise _WTRFail(f'score file {fn} missing')
        with open(p, encoding='utf-8') as fh:
            d = _wtr_json.load(fh)
        if not isinstance(d, dict):
            raise _WTRFail(f'score file {fn} is not an object')
        for nm, v in d.items():
            if not isinstance(v, dict):
                raise _WTRFail(f'scorer {nm} in {fn} is not a dict')
            scores[str(nm)] = {str(m): x for m, x in v.items() if isinstance(x, dict)}
    for nm in required:
        if not scores.get(nm):
            raise _WTRFail(f'scorer dict {nm} missing or empty')
    return scores


def _wtr_formulas(cands, cache):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    out = []
    for s in cands:
        if s not in cache:
            try:
                m = Chem.MolFromSmiles(s)
                cache[s] = str(rdMolDescriptors.CalcMolFormula(m)) if m is not None else None
            except Exception:  # noqa: BLE001
                cache[s] = None
        out.append(cache[s])
    return out


def _wtr_apply(cfg, work, is_rerun, weak_fn, nb_t0, st, formula_fn=None):
    import pandas as pd
    t0 = _wtr_time.time()
    if not cfg['WTR_ON']:
        st['status'] = 'off: submission.csv untouched'
        return
    if isinstance(nb_t0, (int, float)) and t0 - float(nb_t0) > float(cfg['WTR_SESSION_END_S']):
        raise _WTRFail('session guard')
    k, w = float(cfg['WTR_K']), float(cfg['WTR_W'])
    fams = tuple((str(a), tuple(b)) for a, b in cfg['WTR_FAMILIES'])
    sub_path = _wtr_os.path.join(work, 'submission.csv')
    with open(sub_path, 'rb') as fh:
        before = fh.read()
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    if list(sub.columns[:2]) != ['molecule_id', 'smiles'] or sub.molecule_id.duplicated().any():
        raise _WTRFail(f'unexpected submission.csv ({list(sub.columns)})')
    scores = _wtr_load_scores(work, cfg['WTR_SCORE_FILES'], cfg['WTR_REQUIRED'])
    ev_path = _wtr_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if not _wtr_os.path.isfile(ev_path):
        raise _WTRFail('frozen_candidate_evidence.parquet missing (no library_max)')
    ev = pd.read_parquet(ev_path, columns=['molecule_id', 'library_max'])
    lm = {str(m): float(v) for m, v in ev.groupby('molecule_id').library_max.max().items()}
    if weak_fn is None:
        raise _WTRFail('no weak flag (_weak_group missing)')
    weak = {str(m) for m in weak_fn()}
    exercise = bool(cfg['WTR_COMMIT_EXERCISE']) and not is_rerun
    tau = float(cfg['WTR_LIB_TAU'])
    st.update(rerun=bool(is_rerun), exercise=exercise, weak=len(weak), molecules=len(sub))
    formula_fn = formula_fn or _wtr_formulas
    cache = {}
    cnt = {'eligible': 0, 'blocks': 0, 'active_blocks': 0, 'changed_blocks': 0, 'changed': 0, 'skipped_lib': 0}
    new = []
    for j, (mid, raw) in enumerate(zip(sub.molecule_id.astype(str), sub.smiles)):
        if j % 50 == 0 and _wtr_time.time() - t0 > float(cfg['WTR_BUDGET_S']):
            raise _WTRFail(f"budget {cfg['WTR_BUDGET_S']} s exceeded")
        cands = [t for t in str(raw).split(';') if t]
        gate = mid in weak or exercise
        if gate and lm.get(mid, 0.0) >= tau and not exercise:
            cnt['skipped_lib'] += 1
            gate = False
        if not gate or len(cands) < 3 or len(cands) > 25:
            new.append(raw)
            continue
        cnt['eligible'] += 1
        forms = formula_fn(cands, cache)
        out, info = _wtr_list(cands, forms, mid, scores, fams, k, w)
        for kk in ('blocks', 'active_blocks', 'changed_blocks'):
            cnt[kk] += info[kk]
        # checks: a permutation, rank 1 kept, every position keeps its formula (no candidate leaves its block)
        assert sorted(out) == sorted(cands) and out[0] == cands[0], f'{mid}: rank 1 / permutation'
        assert formula_fn(out, cache) == forms, f'{mid}: a candidate left its formula block'
        if out != cands:
            cnt['changed'] += 1
            new.append(';'.join(out))
        else:
            new.append(raw)
    st['counts'] = cnt
    res = pd.DataFrame({'molecule_id': sub.molecule_id, 'smiles': new})
    for c in sub.columns[2:]:
        res[c] = sub[c]
    assert list(res.molecule_id) == list(sub.molecule_id) and len(res) == len(sub), 'ids / order'
    with open(sub_path, 'rb') as fh:
        assert fh.read() == before, 'submission.csv changed while the cell ran'
    if cnt['changed'] == 0:
        st['status'] = 'applied: nothing to reorder (file kept)'
        return
    tmp = sub_path + '.wtr_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert chk.equals(res), 'round trip'
    with open(_wtr_os.path.join(work, 'submission_pre_wtr.csv'), 'wb') as fh:
        fh.write(before)
    _wtr_os.replace(tmp, sub_path)
    st['status'] = 'applied'


def _wtr_run(cfg, work='/kaggle/working', is_rerun=True, weak_fn=None, nb_t0=None, formula_fn=None):
    """Fail-closed driver: writes wtr_report.json, prints the [wtr] line, returns the state dict."""
    cfg = dict(WTR_DEFAULTS, **(cfg or {}))
    st = {'status': 'init', 'K': cfg.get('WTR_K'), 'W': cfg.get('WTR_W')}
    t0 = _wtr_time.time()
    sub_path = _wtr_os.path.join(work, 'submission.csv')
    snap, err = None, None
    try:
        with open(sub_path, 'rb') as fh:
            snap = fh.read()
        _wtr_apply(cfg, work, is_rerun, weak_fn, nb_t0, st, formula_fn)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {str(e)[:300]}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.wtr_restore', 'wb') as fh:
                        fh.write(snap)
                    _wtr_os.replace(sub_path + '.wtr_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)
        try:
            if _wtr_os.path.exists(sub_path + '.wtr_tmp'):
                _wtr_os.remove(sub_path + '.wtr_tmp')
        except OSError:
            pass
    st['seconds'] = round(_wtr_time.time() - t0, 2)
    try:
        with open(_wtr_os.path.join(work, 'wtr_report.json'), 'w', encoding='utf-8') as fh:
            _wtr_json.dump(dict(st, cfg=cfg), fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['report_error'] = repr(e)
    print('[wtr]', _wtr_json.dumps(st, default=str), flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[wtr] commit run failed ({st['status']}); submission.csv kept") from err
    return st
