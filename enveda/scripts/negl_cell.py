# ===== Ours (W6 NEG-GL): GLACIER-PosNeg on negative-only lists (docs/W6_NEGATIVE.md) =====
# Source: scripts/negl_cell.py, inlined verbatim by scripts/make_negl.py (settings above, call below).
#
# Why: on negative-only molecules (all spectra in negative mode) the fork's two forward simulators ICEBERG and GLACIER
# score nothing (the e160 cell's GL/ICE inputs are positive [M+H]+ / [M+Na]+ views only), so e160 fuses ranks 2-25
# with the four jnliang scorers alone and rank 1 has no forward model behind it (only sanpier's 4/4 swap).
# What: hukumjailer's public GLACIER-PosNeg fine-tune (kernel output casmi26-glacier-posneg-fold0[/1]: the stock
# MassSpecGym GLACIER of ahmedberatozer/casmi26-glacier, fine-tuned on train.parquet across all 10 test adducts, its
# trainer asserts zero NIST rows) scores the candidates of those lists on their NEGATIVE spectra. It runs through the
# fork's own gl_runner.py (subprocess, --ckpt), whose is_covered() is replaced by a negative-adduct filter in a
# 10-line wrapper; adducts are mapped to GLACIER's ion table ([M+CH2O2-H]- -> [M+CHO2]-).
# Scope: negative-only molecules, library_max < NEGL_LIB_GUARD (not library-protected), list length >= 2.
# Change, inside the existing top 25 only:
#   ranks 2-25: within each same-formula group (>= 2 GL-scored members) fused = z(base 1/(i+2)) + NEGL_LAM * z(GL)
#               (z over the group, ddof 1, missing -> 0), members put back into the group's own slots (= fuse.rerank);
#   rank 1:     (NEGL_R1, OFF by default after the bank) a same-formula challenger (another metric key) takes rank 1
#               and the leader goes to rank 2 only if GL(c) - GL(lead) >= NEGL_R1_DELTA, z_GL(c) - z_GL(lead) >=
#               NEGL_R1_ZMARGIN (z over the list's GL-scored candidates, ddof 0, >= 3 scored) AND at least NEGL_R1_AGREE of the four jnliang scorers (V10, V9, CP,
#               V11 raw scores from the e160 state export) score it above the leader; lists the sanpier swap already
#               changed keep their rank 1; the NEGL_R1_CAP lists with the largest GL margin fire.
# Fail-closed: any error, missing checkpoint / state, session guard or empty scoring keeps submission.csv byte for byte
# in the scoring rerun. Every changed row keeps its exact multiset (asserted). Commit run (visible placeholder): dry
# run with the library guard open; the result goes to negl_dryrun.csv, code errors raise.
import collections as _ng_c
import hashlib as _ng_hashlib
import json as _ng_json
import math as _ng_math
import os as _ng_os
import shutil as _ng_shutil
import subprocess as _ng_sp
import sys as _ng_sys
import time as _ng_time
import traceback as _ng_tb

NEGL_DEFAULTS = {
    'NEGL_MODE': 'apply',             # 'apply' | 'off'
    'NEGL_LAM': 1.0,                  # weight of z(GL-PosNeg) against z(current order) in ranks 2-25
    'NEGL_R1': False,                 # bank v1 (docs/W6_NEGATIVE.md 5): on NP isomers GL-PosNeg puts a decoy clearly above
                                      # the truth in 27% of molecules and the truth clearly on top in 0% -> off by default
    'NEGL_R1_DELTA': 0.05,            # raw entropy-similarity gap challenger - leader
    'NEGL_R1_ZMARGIN': 1.0,           # GL z gap over the list's scored candidates (ddof 0)
    'NEGL_R1_AGREE': 3,               # of the 4 jnliang scorers
    'NEGL_R1_CAP': 6,                 # lists of 400 (about 2 public)
    'NEGL_LIB_GUARD': 0.825,          # = e160 _LIB_GUARD
    'NEGL_START_MAX_H': 8.40,         # session hours: later -> no change
    'NEGL_END_H': 8.70,               # the GL runner's budget ends here
    'NEGL_BUDGET_S': 900.0,
    'NEGL_CKPTS': {                   # file name -> sha256 (pinned; a mismatch skips that checkpoint)
        'glacier_posneg_fold0.pt': 'c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528',
        'glacier_posneg_fold1.pt': None,  # not public yet (hukumjailer/casmi26-glacier-posneg-fold1 RUNNING on 12-07)
    },
    'NEGL_COMMIT_PROBE': True,        # commit: also score the dual molecules' negative spectra (plumbing check)
}
_NG_ADDUCTS = {'[M-H]-': '[M-H]-', '[M+Cl]-': '[M+Cl]-', '[M-H2O-H]-': '[M-H2O-H]-', '[M-H-H2O]-': '[M-H2O-H]-',
               '[M+CH2O2-H]-': '[M+CHO2]-', '[M+CHO2]-': '[M+CHO2]-', '[M+HCOO]-': '[M+CHO2]-', '[M+FA-H]-': '[M+CHO2]-'}
_NG_BAD = frozenset(('', 'C', 'CC', 'CCC', 'CO', 'CCO'))
_NG_NEURAL = ('_v10_out', '_v9_out', '_cp_out', '_v11_out')

_NG_WRAPPER = '''"""W6 NEG-GL wrapper: the fork's gl_runner.py with is_covered() = negative-mode adducts of GLACIER's ion table."""
import importlib.util, sys
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('gl_runner_w6neg', {orig!r})
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)
NEG_COV = ('[M-H]-', '[M+CHO2]-', '[M+Cl]-', '[M-H2O-H]-')


def is_covered(sp):
    md = sp.get('mode')
    neg = (md == -1) or (isinstance(md, str) and md.lower() in ('negative', 'neg', '-', '-1'))
    return bool(neg and sp.get('adduct') in NEG_COV)


G.is_covered = is_covered
if __name__ == '__main__':
    sys.exit(G.main())
'''


def _ng_f(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return _ng_math.nan
    return v if _ng_math.isfinite(v) else _ng_math.nan


# ----------------------------------------------------------------------------------------------- pure logic -------
def _ng_z1(vals):
    """= fuse._z: (x - mean) / std(ddof=1) over the finite values; n < 2 or std 0 -> 0; missing -> 0."""
    ok = [isinstance(v, (int, float)) and _ng_math.isfinite(v) for v in vals]
    xs = [float(v) for v, o in zip(vals, ok) if o]
    if len(xs) < 2:
        return [0.0] * len(vals)
    mu = sum(xs) / len(xs)
    sd = _ng_math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))
    if not sd > 0:
        return [0.0] * len(vals)
    return [((float(v) - mu) / sd) if o else 0.0 for v, o in zip(vals, ok)]


def _ng_rerank(smis, formulas, gl, lam):
    """fuse.rerank on one list (the ranks it is given): base = 1/(i+2); within each formula group with >= 2 GL-scored
    members, fused = z(base) + lam * z(GL); members re-sorted (stable) into the group's own slots."""
    n = len(smis)
    order = list(range(n))
    base = [1.0 / (i + 2) for i in range(n)]
    groups = {}
    for i in range(n):
        groups.setdefault(formulas[i], []).append(i)
    for f, idx in groups.items():
        if f is None or len(idx) < 2:
            continue
        g = [_ng_f(gl.get(smis[i])) for i in idx]
        if sum(_ng_math.isfinite(x) for x in g) < 2:
            continue
        zb, zg = _ng_z1([base[i] for i in idx]), _ng_z1(g)
        fused = [a + lam * b for a, b in zip(zb, zg)]
        new = [idx[k] for k in sorted(range(len(idx)), key=lambda k: (-round(fused[k], 9), k))]
        for slot, src in zip(idx, new):
            order[slot] = src
    return order


def _ng_list(L, gl, N4, formula, key, cfg, allow_r1=True, rerank=True):
    """One list -> (new list, rank-1 proposal or None, stats). Only the first 25 entries move; the multiset is kept."""
    L = list(L)
    top, tail = L[:25], L[25:]
    st = {}
    if rerank and len(top) > 2:
        rest = top[1:]
        order = _ng_rerank(rest, [formula(s) for s in rest], gl, float(cfg['NEGL_LAM']))
        top = [top[0]] + [rest[i] for i in order]
    st['reordered'] = top != L[:25]
    prop = None
    if allow_r1 and cfg.get('NEGL_R1') and len(top) >= 2 and top[0] not in _NG_BAD:
        lead = top[0]
        fl, kl = formula(lead), key(lead)
        gls = {s: _ng_f(gl.get(s)) for s in top}
        sc = [v for v in gls.values() if _ng_math.isfinite(v)]
        gld = gls.get(lead, _ng_math.nan)
        if fl and kl and _ng_math.isfinite(gld) and len(sc) >= 3:
            mu = sum(sc) / len(sc)
            sd = _ng_math.sqrt(sum((x - mu) ** 2 for x in sc) / len(sc))
            rl = [_ng_f((d or {}).get(lead)) for d in N4]
            best = None
            for c in top[1:]:
                if c in _NG_BAD or formula(c) != fl:
                    continue
                kc_ = key(c)
                if not kc_ or kc_ == kl:
                    continue
                gc = gls.get(c, _ng_math.nan)
                if not _ng_math.isfinite(gc):
                    continue
                delta = gc - gld
                zm = delta / sd if sd > 1e-9 else 0.0
                rc = [_ng_f((d or {}).get(c)) for d in N4]
                agree = sum(1 for x, y in zip(rc, rl) if _ng_math.isfinite(x) and _ng_math.isfinite(y) and x > y)
                if delta >= cfg['NEGL_R1_DELTA'] and zm >= cfg['NEGL_R1_ZMARGIN'] and agree >= cfg['NEGL_R1_AGREE']:
                    cand = (round(delta, 9), round(zm, 9), -top.index(c), c, agree)
                    if best is None or cand[:3] > best[:3]:
                        best = cand
            if best is not None:
                prop = dict(lead=lead, chal=best[3], rank=top.index(best[3]) + 1, delta=best[0], zmargin=best[1],
                            agree=best[4])
    return top + tail, prop, st


def _ng_apply(lists, targets, gl, N4, formula, key, cfg, r1_locked=(), r2_skip=()):
    """lists {mid: [smiles]}; targets: mids in scope; gl {mid: {smiles: score}}; N4: four {mid: {smiles: score}}.
    r1_locked: mids whose rank 1 stays; r2_skip: mids whose ranks 2-25 are already GLACIER-fused (W1 GL-ALL).
    Returns (new lists for the changed mids, fired rank-1 entries, stats). Pure; no I/O."""
    new, props, st = {}, [], _ng_c.Counter()
    r1_locked, r2_skip = set(r1_locked), set(r2_skip)
    for mid in targets:
        L = lists.get(mid) or []
        if len(L) < 2:
            st['short'] += 1
            continue
        g = gl.get(mid) or {}
        if sum(_ng_math.isfinite(_ng_f(v)) for v in g.values()) < 2:
            st['gl_unscored'] += 1
            continue
        st['scored'] += 1
        n4 = [(d or {}).get(mid) or {} for d in N4]
        out, prop, s1 = _ng_list(L, g, n4, formula, key, cfg, allow_r1=mid not in r1_locked, rerank=mid not in r2_skip)
        st['r2_skipped'] += mid in r2_skip
        if s1['reordered']:
            st['reordered'] += 1
            new[mid] = out
        if prop is not None:
            prop['mid'] = mid
            props.append(prop)
    props.sort(key=lambda e: (-e['delta'], -e['zmargin'], e['mid']))
    fired = props[:int(cfg['NEGL_R1_CAP'])]
    st['r1_eligible'], st['r1_fired'] = len(props), len(fired)
    for e in fired:
        L = list(new.get(e['mid']) or lists[e['mid']])
        assert L[0] == e['lead'] and e['chal'] in L[1:25], e
        new[e['mid']] = [e['chal'], e['lead']] + [t for t in L[1:] if t != e['chal']]
    for mid, L in new.items():
        assert _ng_c.Counter(L) == _ng_c.Counter(lists[mid]), mid
    return new, fired, dict(st)


# ------------------------------------------------------------------------------------------------- scoring --------
def _ng_stage(pkg_dir, staging, kaggle_input):
    """= the e160 cell's _v9_stage_ice_pkg: casmi26-iceberg wheels compatible with this Python (+ RDKit 2026.3.3)."""
    from pathlib import Path
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg, stg = Path(pkg_dir), Path(staging)
    whls = stg / 'wheels'
    whls.mkdir(parents=True, exist_ok=True)

    def winfo(p):
        return parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w)
            has_rd |= (nm == 'rdkit')
    if not has_rd:
        for w in sorted(Path(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
            if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
                (whls / w.name).symlink_to(w)
                break
    return str(whls)


def _ng_prepare(cfg, work, inp='/kaggle/input', tmp='/tmp/negl'):
    """Locate the packages and checkpoints, stage the wheels, write the runner wrapper. The runner site is the e160
    cell's <work>/ice_site when its marker lists exactly our staged wheels (no reinstall), else a fresh one in tmp."""
    from pathlib import Path
    gl_pkg, ice_pkg, ck = _ng_locate(inp, list(cfg['NEGL_CKPTS']))
    t = Path(tmp)
    if t.exists():
        _ng_shutil.rmtree(t, ignore_errors=True)
    t.mkdir(parents=True)
    wheels = _ng_stage(ice_pkg, str(t / 'stg'), inp)
    wrapper = str(t / 'gl_runner_w6neg.py')
    Path(wrapper).write_text(_NG_WRAPPER.format(orig=str(Path(gl_pkg) / 'gl_runner.py')))
    site = str(t / 'site')
    mark = Path(work) / 'ice_site' / '.ice_site_ok'
    want = '\n'.join(sorted(p.name for p in Path(wheels).iterdir()))
    try:
        if mark.is_file() and mark.read_text() == want:
            site = str(mark.parent)
    except OSError:
        pass
    return dict(gl_pkg=gl_pkg, ice_pkg=ice_pkg, ckpts=ck, wheels=wheels, wrapper=wrapper, site=site)


def _ng_locate(inp, names):
    from pathlib import Path
    gl = sorted([p for p in Path(inp).rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))
    ice = sorted([p for p in Path(inp).rglob('fuse.py') if 'iceberg' in str(p).lower()], key=lambda p: len(str(p)))
    assert gl and ice, 'casmi26-glacier / casmi26-iceberg not mounted'
    ck = {}
    for n in names:
        h = sorted(Path(inp).rglob(n), key=lambda p: len(str(p)))
        if h:
            ck[n] = str(h[0])
    return str(gl[0].parent), str(ice[0].parent), ck


def _ng_check_ckpt(gl_pkg, path, want_sha):
    """Fail-closed checkpoint check: pinned sha256 (if given), stock GLACIER hyper_parameters and tensor shapes,
    weights differ from the stock checkpoint."""
    import torch
    h = _ng_hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if want_sha and h != want_sha:
        return False, dict(sha256=h, why='sha256 differs from the pinned value')
    hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    st = torch.load(_ng_os.path.join(gl_pkg, 'ckpt', 'glacier.pt'), map_location='cpu', weights_only=True)
    ft = torch.load(path, map_location='cpu', weights_only=True)
    ss, fs = st['state_dict'], ft['state_dict']
    shapes = set(ss) == set(fs) and all(tuple(ss[k].shape) == tuple(fs[k].shape) for k in ss)
    n_diff = sum(1 for k in ss if not torch.equal(ss[k], fs[k])) if shapes else -1
    ok = bool(hp(st) == hp(ft) and shapes and n_diff > 0)
    info = dict(sha256=h, hp_equal=hp(st) == hp(ft), shapes_equal=shapes, n_tensors=len(fs), n_differ=n_diff,
                bytes=_ng_os.path.getsize(path))
    del st, ft
    return ok, info


def _ng_items(test_df, cands_by_mid):
    """test rows + {mid: [smiles]} -> runner items with the molecule's NEGATIVE spectra only (mapped adducts)."""
    def fl(x):
        try:
            return [float(v) for v in x] if x is not None else None
        except TypeError:
            return None

    def s(x):
        return None if x is None or (isinstance(x, float) and _ng_math.isnan(x)) else str(x)
    by = {}
    for r in test_df.itertuples(index=False):
        by.setdefault(str(r.molecule_id), []).append(r)
    items = []
    for mid, cands in cands_by_mid.items():
        sp = []
        for r in by.get(str(mid), []):
            if str(getattr(r, 'ionization_mode', '')).lower() != 'negative':
                continue
            ad = _NG_ADDUCTS.get(str(getattr(r, 'adduct', '')).strip())
            if ad is None:
                continue
            try:
                sp.append(dict(mz=fl(r.ms2_mzs) or [], it=fl(r.ms2_normalized_intensities) or [], prec=float(r.precursor_mz),
                               adduct=ad, mode='negative', instrument=s(getattr(r, 'instrument_type', None)),
                               ce_ev=fl(getattr(r, 'collision_energy_ev', None)), ce_orig=s(getattr(r, 'collision_energy_orig', None)),
                               ce_units=s(getattr(r, 'collision_energy_orig_units', None))))
            except Exception:
                continue
        if sp and cands:
            items.append(dict(mid=str(mid), spectra=sp, cands=[str(c) for c in dict.fromkeys(cands)]))
    return items


def _ng_run_gl(gl_pkg, wrapper, items, ckpt, workdir, device, budget_s, site, wheels, log=print):
    """One GLACIER-PosNeg run (subprocess) -> ({mid: {smiles: score | None}}, meta). Never raises."""
    try:
        _ng_os.makedirs(workdir, exist_ok=True)
        fin, fout = _ng_os.path.join(workdir, 'in.json'), _ng_os.path.join(workdir, 'out.json')
        for f in (fout, fout + '.meta.json'):
            if _ng_os.path.exists(f):
                _ng_os.remove(f)
        with open(fin, 'w') as fh:
            _ng_json.dump(items, fh)
        cmd = [_ng_sys.executable, wrapper, gl_pkg, fin, fout, '--device', device, '--budget', str(float(budget_s)),
               '--site', site, '--wheels', wheels, '--any-rdkit', '--ckpt', ckpt]
        try:
            r = _ng_sp.run(cmd, stdout=_ng_sp.PIPE, stderr=_ng_sp.STDOUT, text=True, timeout=float(budget_s) + 240.0)
            tail = r.stdout[-2500:]
        except _ng_sp.TimeoutExpired as e:
            tail = 'TIMEOUT ' + str(e.stdout or '')[-2000:]
        log(tail)
        out = _ng_json.load(open(fout)) if _ng_os.path.exists(fout) else {}
        meta = _ng_json.load(open(fout + '.meta.json')) if _ng_os.path.exists(fout + '.meta.json') else {}
        meta = {k: meta.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'n_pred',
                                         'n_pred_fail', 'seconds', 'pred_per_s', 'device', 'rdkit', 'errors')}
        return out, meta
    except Exception as e:
        log(f'[negl] run failed: {e!r}')
        return {}, {'status': f'exception {e!r}'[:300]}


def _ng_score(items, cfg, work, device, budget_s, inp='/kaggle/input', log=print):
    """GLACIER-PosNeg scores of the items' candidates: mean over the usable checkpoints. Returns (scores, audit)."""
    from pathlib import Path
    A = {'items': len(items), 'cands': sum(len(i['cands']) for i in items), 'ckpts': {}}
    P = _ng_prepare(cfg, work, inp)
    gl_pkg, ck, wheels, wrapper, site = P['gl_pkg'], P['ckpts'], P['wheels'], P['wrapper'], P['site']
    A['gl_pkg'], A['ckpt_found'], A['site'] = gl_pkg, sorted(ck), site
    if not ck:
        raise RuntimeError('no GLACIER-PosNeg checkpoint mounted')
    root = Path(work) / 'negl_work'
    root.mkdir(parents=True, exist_ok=True)
    t_end = _ng_time.time() + float(budget_s)
    runs = []
    for n, p in sorted(ck.items()):
        ok, info = _ng_check_ckpt(gl_pkg, p, cfg['NEGL_CKPTS'].get(n))
        A['ckpts'][n] = dict(info, ok=ok)
        if not ok:
            log(f'[negl] checkpoint {n} rejected: {info}')
            continue
        left = t_end - _ng_time.time()
        if left < 60:
            A['ckpts'][n]['skipped'] = 'budget'
            continue
        out, meta = _ng_run_gl(gl_pkg, wrapper, items, p, str(root / n.replace('.pt', '')), device, left - 30.0, site, wheels, log)
        A['ckpts'][n]['run'] = meta
        n_ok = sum(v is not None for d in out.values() for v in d.values())
        A['ckpts'][n]['n_scored'] = n_ok
        if meta.get('status') == 'ok' and n_ok > 0:
            runs.append(out)
    scores = {}
    for it in items:
        m = it['mid']
        d = {}
        for c in it['cands']:
            vs = [_ng_f((r.get(m) or {}).get(c)) for r in runs]
            vs = [v for v in vs if _ng_math.isfinite(v)]
            if vs and len(vs) == len(runs):            # every usable checkpoint scored it: mean
                d[c] = sum(vs) / len(vs)
        if d:
            scores[m] = d
    A['runs_used'] = len(runs)
    A['mols_scored'] = len(scores)
    A['cands_scored'] = sum(len(d) for d in scores.values())
    return scores, A


def _ng_bank(cfg, items_path, work='/kaggle/working', inp='/kaggle/input', budget_s=4 * 3600.0, log=print):
    """Bank job: every checkpoint scores every item of ``items_path`` (runner items, see scripts/negl_bank_inputs.py);
    raw outputs per checkpoint -> <work>/negl_bank_<ckpt stem>.json (+ .meta.json), audit -> negl_bank_audit.json."""
    import torch
    items = _ng_json.load(open(items_path))
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    P = _ng_prepare(cfg, work, inp)
    A = dict(items=len(items), cands=sum(len(i['cands']) for i in items), device=dev, site=P['site'], ckpts={})
    t_end = _ng_time.time() + float(budget_s)
    for n, p in sorted(P['ckpts'].items()):
        ok, info = _ng_check_ckpt(P['gl_pkg'], p, cfg['NEGL_CKPTS'].get(n))
        A['ckpts'][n] = dict(info, ok=ok)
        log(f'[negl-bank] {n}: {A["ckpts"][n]}')
        if not ok:
            continue
        stem = n.replace('.pt', '')
        out, meta = _ng_run_gl(P['gl_pkg'], P['wrapper'], items, p, _ng_os.path.join(work, 'negl_bank_work', stem), dev,
                               max(60.0, t_end - _ng_time.time() - 60.0), P['site'], P['wheels'], log)
        A['ckpts'][n]['run'] = meta
        _ng_json.dump(out, open(_ng_os.path.join(work, f'negl_bank_{stem}.json'), 'w'))
    _ng_json.dump(A, open(_ng_os.path.join(work, 'negl_bank_audit.json'), 'w'), indent=1, default=str)
    log('[negl-bank] done', _ng_json.dumps(A, default=str)[:3000])
    return A


# ---------------------------------------------------------------------------------------------------- glue --------
def _ng_chem():
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    te = rdMolStandardize.TautomerEnumerator()
    fc, kc_ = {}, {}

    def formula(s):
        if s not in fc:
            try:
                m = Chem.MolFromSmiles(s) if s else None
                fc[s] = rdMolDescriptors.CalcMolFormula(m) if m is not None else None
            except Exception:
                fc[s] = None
        return fc[s]

    def key(s):                                       # metric key: stereo removed, tautomer-canonical InChIKey-14
        if s not in kc_:
            try:
                m = Chem.MolFromSmiles(s) if s else None
                if m is not None:
                    m = Chem.Mol(m)
                    Chem.RemoveStereochemistry(m)
                    k = Chem.MolToInchiKey(te.Canonicalize(m))[:14]
                else:
                    k = None
            except Exception:
                k = None
            kc_[s] = k or None
        return kc_[s]
    return formula, key


def _ng_libmax(work, g):
    import pandas as pd
    lm = {}
    p = _ng_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if _ng_os.path.isfile(p):
        ev = pd.read_parquet(p, columns=['molecule_id', 'library_max'])
        lm = {str(k): float(v) for k, v in ev.groupby('molecule_id')['library_max'].max().items()}
    lg = g.get('LIB_MAX')
    if isinstance(lg, dict):
        for k, v in lg.items():
            lm[str(k)] = max(lm.get(str(k), 0.0), float(v))
    return lm


def _ng_test_df(g):
    import pandas as pd
    from pathlib import Path
    comp = g.get('COMP')
    p = Path(str(comp)) / 'test.parquet' if comp is not None else None
    if p is None or not p.is_file():
        hits = sorted([q for q in Path('/kaggle/input').rglob('test.parquet') if 'sample_submission' not in str(q)],
                      key=lambda q: ('mass-spectra' not in str(q).lower(), len(str(q))))
        p = hits[0]
    return pd.read_parquet(p)


def _ng_run(cfg, work='/kaggle/working', g=None):
    import pandas as pd
    g = globals() if g is None else g
    rerun = bool(_ng_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(g.get('IS_RERUN', False))
    t0 = _ng_time.time()
    nb_t0 = g.get('NB_T0')
    el = (t0 - float(nb_t0)) / 3600.0 if isinstance(nb_t0, (int, float)) else 0.0
    sub_path = _ng_os.path.join(work, 'submission.csv')
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    assert list(sub.columns) == ['molecule_id', 'smiles'], list(sub.columns)
    ids = [str(m) for m in sub.molecule_id]
    lists = {m: [t for t in x.split(';') if t] for m, x in zip(ids, sub.smiles)}
    audit = dict(tag='w6_negl', rerun=rerun, session_h=round(el, 3), cfg={k: v for k, v in cfg.items() if k != 'NEGL_CKPTS'},
                 molecules=len(ids))
    new, fired, reason = {}, [], None
    try:
        if cfg['NEGL_MODE'] == 'off':
            raise _NgAbort('NEGL_MODE off')
        if rerun and el > cfg['NEGL_START_MAX_H']:
            raise _NgAbort(f'session {el:.2f} h > {cfg["NEGL_START_MAX_H"]} h')
        test = _ng_test_df(g)
        pol = test.assign(n=test.ionization_mode.astype(str).str.lower().eq('negative')).groupby('molecule_id').n.agg(['all', 'any'])
        neg_only = {str(m) for m, a in pol['all'].items() if a}
        dual = {str(m) for m, (a, b) in pol.iterrows() if b and not a}
        lib = _ng_libmax(work, g)
        guard = cfg['NEGL_LIB_GUARD'] if rerun else None          # commit: the visible molecules are library-matched
        targets = [m for m in ids if m in neg_only and len(lists.get(m) or []) >= 2 and lists[m][0] not in _NG_BAD
                   and (guard is None or lib.get(m, 0.0) < guard)]
        audit.update(neg_only=len(neg_only & set(ids)), dual=len(dual & set(ids)), targets=len(targets),
                     lib_guarded=sum(1 for m in ids if m in neg_only and guard is not None and lib.get(m, 0.0) >= guard))
        formula, key = _ng_chem()
        cands = {}
        for m in targets:
            top = lists[m][:25]
            cnt = _ng_c.Counter(formula(s) for s in top)
            cands[m] = [s for s in top if s not in _NG_BAD and formula(s) is not None and cnt[formula(s)] >= 2]
        cands = {m: c for m, c in cands.items() if len(c) >= 2}
        probe = {}
        if not rerun and cfg.get('NEGL_COMMIT_PROBE'):
            for m in ids:
                if m in dual and len(lists.get(m) or []) >= 2 and m not in cands:
                    probe[m] = [s for s in lists[m][:25] if s not in _NG_BAD]
        audit['to_score'] = dict(targets=len(cands), probe=len(probe))
        if not cands and not probe:
            raise _NgAbort('no negative-only list with a same-formula group')
        left_h = cfg['NEGL_END_H'] - el if rerun else 1.0
        budget = min(float(cfg['NEGL_BUDGET_S']), left_h * 3600.0 - 60.0)
        if budget < 120.0:
            raise _NgAbort(f'budget {budget:.0f} s')
        try:
            import torch
            dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        except Exception:
            dev = 'cpu'
        items = _ng_items(test, dict(list(cands.items()) + list(probe.items())))
        gl, sa = _ng_score(items, cfg, work, dev, budget)
        audit['scoring'] = sa
        _ng_json.dump(gl, open(_ng_os.path.join(work, 'negl_scores.json'), 'w'))
        if not rerun:
            assert sa['cands_scored'] > 0, f"commit: GLACIER-PosNeg scored nothing ({sa})"
        S = g.get('_C2_E160_STATE') or {}
        N4 = [S.get(n) if isinstance(S.get(n), dict) else {} for n in _NG_NEURAL]
        audit['e160_state'] = bool(S) and all(N4)
        if not audit['e160_state']:
            cfg = dict(cfg, NEGL_R1=False)                         # no jnliang agreement available -> ranks 2-25 only
            audit['r1_off'] = 'e160 state missing'
        locked, sj = set(), {}
        sw = _ng_os.path.join(work, 'c2a_real_audit.json')
        if _ng_os.path.isfile(sw):
            try:
                sj = _ng_json.load(open(sw))
                if rerun and sj.get('written'):
                    locked = {str(e['mid']) for e in sj.get('fired') or []}
            except Exception:
                locked, sj = set(), {}
        audit['r1_locked_by_swap'] = len(locked & set(cands))
        audit['swap_vs_gl'] = [dict(mid=e.get('mid'), d_gl=round(_ng_f((gl.get(e.get('mid')) or {}).get(e.get('chal')))
                                                              - _ng_f((gl.get(e.get('mid')) or {}).get(e.get('lead'))), 4))
                               for e in (sj.get('fired') or []) if isinstance(e, dict) and e.get('mid') in cands]
        GA = g.get('_GLALL') if isinstance(g.get('_GLALL'), dict) else {}
        r2_skip = set(GA.get('new') or ()) if GA.get('status') == 'applied' else set()   # W1 GL-ALL stacked below
        audit['r2_skip_glall'] = len(r2_skip & set(cands))
        new, fired, st = _ng_apply(lists, list(cands), gl, N4, formula, key, cfg, r1_locked=locked, r2_skip=r2_skip)
        audit['apply'] = st
        audit['fired'] = fired
        if probe:                                                  # commit only: the mechanism on the dual lists (log)
            _, pf, ps = _ng_apply(lists, list(probe), gl, N4, formula, key, cfg)
            audit['probe_apply'] = dict(ps, fired=[{k: e[k] for k in ('mid', 'rank', 'delta', 'zmargin', 'agree')} for e in pf])
        if not new:
            raise _NgAbort('no list changed')
    except _NgAbort as ex:
        reason = str(ex)
    except Exception:
        if not rerun:
            raise
        reason = 'error: ' + _ng_tb.format_exc()[-1500:]
    if reason is not None:
        new, fired = {}, []
    out = [';'.join(new[m]) if m in new else x for m, x in zip(ids, sub.smiles)]
    res = sub.assign(smiles=out)
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id)
    for a_, b_ in zip(sub.smiles, res.smiles):
        la, lb = a_.split(';'), b_.split(';')
        assert _ng_c.Counter(la) == _ng_c.Counter(lb), (a_[:80], b_[:80])
        assert 1 <= len(lb) <= 25 and all(lb), b_[:80]
    audit.update(changed=int(sum(a_ != b_ for a_, b_ in zip(sub.smiles, res.smiles))),
                 rank1_changed=int(sum(a_.split(';')[0] != b_.split(';')[0] for a_, b_ in zip(sub.smiles, res.smiles))),
                 reason=reason, seconds=round(_ng_time.time() - t0, 1))
    _ng_json.dump(audit, open(_ng_os.path.join(work, 'negl_audit.json'), 'w'), indent=1, default=str)
    short = {k: audit.get(k) for k in ('rerun', 'neg_only', 'dual', 'targets', 'lib_guarded', 'to_score', 'apply', 'changed',
                                       'rank1_changed', 'reason', 'seconds')}
    if not rerun:
        res.to_csv(_ng_os.path.join(work, 'negl_dryrun.csv'), index=False)
        print('[negl] commit dry run ok (submission.csv unchanged):', _ng_json.dumps(short, default=str), flush=True)
        return audit
    if not new:
        print('[negl] NO CHANGE (list kept):', _ng_json.dumps(short, default=str), flush=True)
        return audit
    sub.to_csv(_ng_os.path.join(work, 'submission_pre_negl.csv'), index=False)
    tmp = sub_path + '.negl_tmp'
    res.to_csv(tmp, index=False)
    assert pd.read_csv(tmp, dtype=str, keep_default_na=False).equals(res)
    _ng_os.replace(tmp, sub_path)
    print('[negl] written:', _ng_json.dumps(short, default=str), flush=True)
    for e in fired:
        print('[negl] rank-1', _ng_json.dumps(e, default=str), flush=True)
    return audit


class _NgAbort(Exception):
    """A planned no-change (mode off, guard, nothing to do)."""
