"""T3 probe B, Kaggle GPU session: fine-tuned GLACIER vs stock GLACIER vs ICEBERG on the C3h top-10 window rows.

Spec: docs/FABLE_T3_WINDOW_RANK.md, 3.3. Private kernel, GPU T4, internet off, image pinned to the 0.527 fork.

    python scripts/class3_probes/t3_gl_kernel.py build            # writes dist/kaggle/t3_gl/t3_gl_kernel.ipynb
    python scripts/class3_probes/t3_gl_kernel.py push [--wait]    # waits for a free GPU slot (priority kernels first)
    python scripts/class3_probes/t3_gl_kernel.py status
    python scripts/class3_probes/t3_gl_kernel.py fetch            # -> scripts/class3_probes/_out/t3_gl_kernel_out/

Inputs: private dataset <owner>/casmi-t3-gl-inputs (scripts/class3_probes/_out/t3_gl, t3_gl_input.py).
Outputs in /kaggle/working: ice_out.json, gl_base_out.json, gl_ft_out.json, gl_ft_h1n1_out.json (+ .meta.json),
arm_scores.parquet (rows.parquet + one score column per arm), truth_folds.parquet, run_summary.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kaggle_common as kc  # noqa: E402

SLUG = "casmi26-t3-gl-window"
TITLE = "casmi26 t3 gl window"
INPUT_DS = "casmi-t3-gl-inputs"
DATASETS = ["ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg", "metric/rdkit-2026-3-3-wheel",
            "dmitriigluzdov/casmi26-identity-disjoint-validation-folds"]
KERNELS = ["hukumjailer/casmi26-timstof-glacier-fold0"]
FORK_META = kc.ENV_ROOT / "data/external/kaggle_notebooks/kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12.meta.json"
# slot priority set by the coordinator: VA control2, va-joint, rrf-nw go before this kernel
PRIORITY = ["casmi26-0527-va-insert-c2", "casmi26-0527-va-joint", "casmi26-0527-rrf-nw"]
NB_PATH = kc.ENV_ROOT / "dist/kaggle/t3_gl/t3_gl_kernel.ipynb"
OUT = Path(__file__).resolve().parent / "_out" / "t3_gl_kernel_out"

CELL = r'''# T3 probe B (docs/FABLE_T3_WINDOW_RANK.md 3.3): fine-tuned GLACIER vs stock GLACIER vs ICEBERG on window rows
import hashlib, json, math, os, platform, shutil, subprocess, sys, time, traceback
from pathlib import Path
import numpy as np, pandas as pd

T0 = time.time()
INP, W, TMP = Path('/kaggle/input'), Path('/kaggle/working'), Path('/tmp/t3gl')
TMP.mkdir(parents=True, exist_ok=True)
SITE = str(TMP / 'ice_site')          # outside /kaggle/working: keeps the output small
BUDGET = 1500.0
_TAG = 't3_gl'
_ig_Path = Path
SUM = {'tag': _TAG, 'steps': {}, 'errors': [], 'arms': {}, 'budget_s': BUDGET}


def save():
    SUM['elapsed_s'] = round(time.time() - T0, 1)
    (W / 'run_summary.json').write_text(json.dumps(SUM, indent=1, default=str))


def step(name, fn, *a):
    t = time.time()
    print(f'[{_TAG}] === {name} ({t - T0:.0f} s)', flush=True)
    try:
        r = fn(*a)
        SUM['steps'][name] = {'ok': True, 's': round(time.time() - t, 1)}
        return r
    except Exception:
        tb = traceback.format_exc()
        print(f'[{_TAG}] step {name} FAILED\n{tb}', flush=True)
        SUM['steps'][name] = {'ok': False, 's': round(time.time() - t, 1)}
        SUM['errors'].append(f'{name}: {tb[-1500:]}')
        return None
    finally:
        save()


def env_info():
    import torch
    SUM['env'] = {'python': platform.python_version(), 'torch': torch.__version__,
                  'cuda': torch.cuda.is_available(),
                  'gpus': [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]}
    print(SUM['env'], flush=True)


# 1. locate (= cell 36 of the 0.527 fork)
def locate():
    gl_hits = sorted([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))
    ice_hits = sorted([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()], key=lambda p: len(str(p)))
    assert gl_hits and ice_hits, (gl_hits, ice_hits)
    gl_pkg, ice_pkg = str(gl_hits[0].parent), str(ice_hits[0].parent)
    for p in (gl_pkg, ice_pkg):
        if p not in sys.path:
            sys.path.insert(0, p)
    ins = sorted(INP.rglob('gl_in_h1n1.json'), key=lambda p: len(str(p)))
    assert ins, 'input dataset not mounted'
    ck = sorted(INP.rglob('glacier_timstof_fold1.pt'), key=lambda p: len(str(p)))
    fo = sorted([p for p in INP.rglob('structures.parquet') if 'identity-disjoint' in str(p)], key=lambda p: len(str(p)))
    L = {'gl_pkg': gl_pkg, 'ice_pkg': ice_pkg, 'IN': str(ins[0].parent), 'ckpt': str(ck[0]) if ck else None,
         'folds': str(fo[0]) if fo else None}
    SUM['paths'] = L
    print(L, flush=True)
    return L


# 2. wheel staging: verbatim from cell 36 of the 0.527 fork (decoded lines 154 to 178)
def _v9_stage_ice_pkg(pkg_dir, staging, kaggle_input):
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg = _ig_Path(pkg_dir); stg = _ig_Path(staging)
    whls = stg / 'wheels'; whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name != 'wheels':
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    def winfo(p):
        return parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w)
            has_rd |= (nm == 'rdkit')
    if has_rd:
        return ()
    for w in sorted(_ig_Path(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
        if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
            (whls / w.name).symlink_to(w)
            print(f'[{_TAG}] ICE+GL staging compatible RDKit wheel: {w.name}', flush=True)
            return ('--any-rdkit',)
    return ('--any-rdkit',)


def stage(L):
    stg = TMP / 'ice_stg'
    if stg.exists():
        shutil.rmtree(stg)
    xargs = tuple(_v9_stage_ice_pkg(L['ice_pkg'], str(stg), '/kaggle/input'))
    SUM['stage'] = {'stg': str(stg), 'xargs': list(xargs), 'wheels': sorted(p.name for p in (stg / 'wheels').iterdir())}
    print(SUM['stage'], flush=True)
    return str(stg), xargs


# 3. fail-closed check of the fine-tuned checkpoint
def check_ckpt(L):
    import torch
    SUM['ft'] = {'ok': False}
    if not L['ckpt']:
        SUM['ft']['why'] = 'glacier_timstof_fold1.pt not found under /kaggle/input'
        return False
    hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    st = torch.load(os.path.join(L['gl_pkg'], 'ckpt', 'glacier.pt'), map_location='cpu', weights_only=True)
    ft = torch.load(L['ckpt'], map_location='cpu', weights_only=True)
    hp_eq = hp(ft) == hp(st)
    ss, fs = st['state_dict'], ft['state_dict']
    shapes_eq = set(ss) == set(fs) and all(tuple(ss[k].shape) == tuple(fs[k].shape) for k in ss)
    n_diff = sum(1 for k in ss if not torch.equal(ss[k], fs[k])) if shapes_eq else -1
    h = hashlib.sha256(open(L['ckpt'], 'rb').read()).hexdigest()
    ok = bool(hp_eq and shapes_eq and n_diff > 0)
    SUM['ft'] = {'ok': ok, 'hp_equal': hp_eq, 'keys_shapes_equal': shapes_eq, 'n_tensors': len(fs),
                 'n_tensors_differ': n_diff, 'sha256': h, 'bytes': os.path.getsize(L['ckpt'])}
    if not ok:
        SUM['ft']['why'] = 'hyper_parameters / state_dict layout differ from the stock checkpoint, or identical weights'
    print('[t3_gl] fine-tuned checkpoint check:', SUM['ft'], flush=True)
    del st, ft
    return ok


# 4. runs
def run_arm(name, kind, items_file, extra=()):
    import gl_fuse, fuse as ice_fuse
    logs = []
    def lg(*a):
        s = ' '.join(str(x) for x in a)
        logs.append(s)
        print(f'[{name}]', s, flush=True)
    items = json.load(open(Path(L['IN']) / items_file))
    wd = TMP / name
    t = time.time()
    if kind == 'ice':
        out = ice_fuse.run_ice(STG, items, workdir=str(wd), device='cuda', budget_s=BUDGET, site=SITE,
                               extra_args=XARGS, log=lg)
        fout = wd / 'ice_out.json'
    else:
        out = gl_fuse.run_gl(L['gl_pkg'], items, workdir=str(wd), device='cuda', budget_s=BUDGET, site=SITE,
                             wheels=str(Path(STG) / 'wheels'), extra_args=list(XARGS) + list(extra), log=lg)
        fout = wd / 'gl_out.json'
    dt = time.time() - t
    meta = {}
    if fout.exists():
        shutil.copy(fout, W / f'{name}_out.json')
    if Path(str(fout) + '.meta.json').exists():
        shutil.copy(str(fout) + '.meta.json', W / f'{name}_out.json.meta.json')
        meta = json.load(open(str(fout) + '.meta.json'))
    keep = ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'n_pred', 'n_pred_fail',
            'seconds', 't_load', 'pred_per_s', 'device', 'rdkit', 'torch', 'max_mem_gb', 'bs_final')
    SUM['arms'][name] = dict({k: meta.get(k) for k in keep}, wall_s=round(dt, 1), extra=list(extra),
                             n_scored_returned=sum(v is not None for d in out.values() for v in d.values()),
                             errors=(meta.get('errors') or [])[:5], log_tail=logs[-1][-1500:] if logs else '')
    print(f'[{_TAG}] {name}: {SUM["arms"][name]["status"]} n_scored {SUM["arms"][name]["n_scored_returned"]} '
          f'in {dt:.0f} s', flush=True)
    return out


def ft_effective(base, ft):
    # fail-closed: the --ckpt run must give different scores from the stock run on the same items
    both = [(base[m][s], ft[m][s]) for m in base if m in ft for s in base[m]
            if base[m][s] is not None and ft[m].get(s) is not None]
    n_diff = sum(abs(a - b) > 1e-6 for a, b in both)
    r = {'n_both': len(both), 'n_diff': n_diff, 'share_diff': round(n_diff / max(len(both), 1), 4)}
    r['ok'] = bool(len(both) > 0 and r['share_diff'] >= 0.5)
    SUM['ft_effective'] = r
    print('[t3_gl] fine-tuned vs stock scores differ:', r, flush=True)
    if not r['ok']:
        print('[t3_gl] WARNING: the fine-tuned arm is NOT distinguishable from the stock arm -> invalid', flush=True)
    return r


# 5. fold table
def folds(L):
    R = pd.read_parquet(Path(L['IN']) / 'rows.parquet')
    S = pd.read_parquet(L['folds'], columns=['inchikey14', 'fold_identity'])
    nconf = int((S.groupby('inchikey14').fold_identity.nunique() > 1).sum())
    S = S.drop_duplicates('inchikey14').rename(columns={'inchikey14': 'truth_ik14'})
    T = pd.DataFrame({'truth_ik14': sorted(R.truth_ik14.unique())}).merge(S, on='truth_ik14', how='left')
    T.to_parquet(W / 'truth_folds.parquet', index=False)
    M = R.drop_duplicates('molecule_id').merge(T, on='truth_ik14', how='left')
    SUM['folds'] = {'n_truth': len(T), 'n_missing': int(T.fold_identity.isna().sum()), 'n_ik14_fold_conflicts': nconf,
                    'probe_mols_by_fold': M.fold_identity.value_counts(dropna=False).sort_index().to_dict(),
                    'fold1_np_tims': int(((M.fold_identity == 1) & (M['set'] == 'NP-TIMS')).sum())}
    print(SUM['folds'], flush=True)


# 6. per-row scores as parquet + 7. sanity
def finish(outs):
    R = pd.read_parquet(Path(L['IN']) / 'rows.parquet')
    for n, o in outs.items():
        R[f's_{n}'] = [(o.get(m) or {}).get(s) for m, s in zip(R.molecule_id, R.smiles)]
        R[f's_{n}'] = pd.to_numeric(R[f's_{n}'], errors='coerce')
    R.to_parquet(W / 'arm_scores.parquet', index=False)
    COV = ('[M+H]+', '[M+Na]+')
    for n in outs:
        items = json.load(open(Path(L['IN']) / ('gl_in_h1n1.json' if n.endswith('h1n1') else 'gl_in.json')))
        cov = {it['mid'] for it in items if any(str(s.get('mode')).lower().startswith('pos') and s.get('adduct') in COV
                                                  for s in it['spectra'])}
        c = R[R.molecule_id.isin(cov)]
        share = float(c[f's_{n}'].notna().mean()) if len(c) else float('nan')
        x = R[f's_{n}']
        g = x.groupby(R.molecule_id)
        z = (x - g.transform('mean')) / g.transform('std')
        zt = z[R.is_truth.astype(bool) & z.notna()]
        SUM['arms'][n]['sanity'] = {'covered_mols': len(cov), 'share_covered_cands_scored': round(share, 4),
                                    'mean_truth_z': round(float(zt.mean()), 4), 'n_truth_z': int(len(zt))}
        print(f'[{_TAG}] sanity {n}:', SUM['arms'][n]['sanity'], flush=True)


step('env', env_info)
L = step('locate', locate)
STG, XARGS = step('stage', stage, L) or (None, ())
FT_OK = step('check_ckpt', check_ckpt, L) if L else False
OUTS = {}
if L and STG:
    OUTS['ice'] = step('run_ice', run_arm, 'ice', 'ice', 'gl_in.json') or {}
    if FT_OK:
        OUTS['gl_ft'] = step('run_gl_ft', run_arm, 'gl_ft', 'gl', 'gl_in.json', ['--ckpt', L['ckpt']]) or {}
    else:
        print('[t3_gl] fine-tuned arms SKIPPED: checkpoint check failed', SUM.get('ft'), flush=True)
    OUTS['gl_base'] = step('run_gl_base', run_arm, 'gl_base', 'gl', 'gl_in.json') or {}
    if FT_OK:
        step('ft_effective', ft_effective, OUTS['gl_base'], OUTS['gl_ft'])
        OUTS['gl_ft_h1n1'] = step('run_gl_ft_h1n1', run_arm, 'gl_ft_h1n1', 'gl', 'gl_in_h1n1.json',
                                  ['--ckpt', L['ckpt']]) or {}
if L and L.get('folds'):
    step('folds', folds, L)
if L:
    step('finish', finish, {k: v for k, v in OUTS.items() if v})
SUM['done'] = True
save()
print(json.dumps({k: SUM[k] for k in ('steps', 'errors', 'elapsed_s')}, indent=1, default=str)[:4000], flush=True)
'''


def notebook() -> dict:
    return {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": CELL}],
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 4}


def build() -> dict:
    nb = notebook()
    compile(CELL, "t3_gl_cell", "exec")
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    NB_PATH.write_text(json.dumps(nb, indent=1))
    kc.say(f"wrote {NB_PATH}")
    return nb


def _state(own: str, slug: str) -> str:
    try:
        return str(kc.get_v1("kernels/status", {"userName": own, "kernelSlug": slug}).get("status", "")).lower()
    except kc.KaggleError as exc:
        return "missing" if ("404" in str(exc) or "403" in str(exc)) else f"err:{exc}"


def push(a: argparse.Namespace) -> None:
    nb = build()
    own = kc.owner()
    meta = json.loads(FORK_META.read_text())
    body = {"slug": f"{own}/{SLUG}", "newTitle": TITLE, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": [f"{own}/{INPUT_DS}"] + DATASETS,
            "competitionDataSources": [], "kernelDataSources": KERNELS, "modelDataSources": [], "categoryIds": [],
            "machineShape": "NvidiaTeslaT4", "dockerImage": meta["dockerImage"]}
    t0 = time.time()
    while True:
        st = {s: _state(own, s) for s in PRIORITY}
        # a priority kernel that is queued always blocks; one not created yet blocks for --missing-grace-s
        grace = time.time() - t0 < a.missing_grace_s
        waiting = [s for s, v in st.items() if v == "queued" or v.startswith("err") or (v == "missing" and grace)]
        if waiting and not a.ignore_priority and time.time() - t0 < a.retry_s:
            kc.say(f"  {time.strftime('%H:%M:%S')} priority kernels not yet running/complete: {st} - check in {a.poll_s:.0f} s")
            time.sleep(a.poll_s)
            continue
        break
    _save(body, a)
    if a.wait:
        watch(own, body, a)


def _save(body: dict, a: argparse.Namespace) -> dict:
    """SaveKernel, retried every --poll-s while the account is at its GPU session cap."""
    t0 = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        if problems and "session count" in str(problems.get("error", "")).lower() and time.time() - t0 < a.retry_s:
            kc.say(f"  {time.strftime('%H:%M:%S')} {problems['error']} - retry in {a.poll_s:.0f} s")
            time.sleep(a.poll_s)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"{time.strftime('%H:%M:%S')} pushed {d.get('ref')} version {d.get('versionNumber')} "
           f"(private, GPU T4, internet off, docker pinned)")
    return d


def watch(own: str, body: dict, a: argparse.Namespace) -> None:
    """Wait for the run. Kaggle quirk: a GPU kernel can sit 'queued' indefinitely while counting toward the
    session cap; after --queued-limit-s in 'queued' THIS script's own kernel (SLUG only) is deleted and re-created."""
    assert body["slug"] == f"{own}/{SLUG}"
    q0, n_re, last = time.time(), 0, None
    while True:
        st = _state(own, SLUG)
        if st != last:
            kc.say(f"  {time.strftime('%H:%M:%S')} kernel {own}/{SLUG}: {st}")
            last = st
        if st in ("complete", "error", "cancelacknowledged", "cancel_acknowledged"):
            return
        if st in ("queued", "missing"):
            if q0 is not None and time.time() - q0 > a.queued_limit_s and n_re < a.max_recreate:
                n_re += 1
                kc.say(f"  {time.strftime('%H:%M:%S')} queued > {a.queued_limit_s:.0f} s: delete and re-create "
                       f"{own}/{SLUG} (attempt {n_re})")
                kc.rpc("kernels.KernelsApiService", "DeleteKernel", {"userName": own, "kernelSlug": SLUG})
                time.sleep(20)
                _save(body, a)
                q0 = time.time()
        else:
            q0 = None                                      # running: the queued timer no longer applies
        time.sleep(60)


def fetch() -> None:
    got = kc.kernel_output(kc.owner(), SLUG, OUT)
    for p in got:
        kc.say(f"  {p.relative_to(OUT)} {p.stat().st_size / 1e6:.2f} MB")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("build", "push", "watch", "status", "fetch"))
    p.add_argument("--wait", action="store_true")
    p.add_argument("--retry-s", type=float, default=6 * 3600)
    p.add_argument("--poll-s", type=float, default=150)
    p.add_argument("--ignore-priority", action="store_true", help="push as soon as a slot is free")
    p.add_argument("--queued-limit-s", type=float, default=1200, help="delete + re-create our kernel after this long queued")
    p.add_argument("--max-recreate", type=int, default=3)
    p.add_argument("--missing-grace-s", type=float, default=3600,
                   help="how long a priority kernel that does not exist yet keeps blocking the push")
    a = p.parse_args()
    if a.cmd == "build":
        build()
    elif a.cmd == "push":
        push(a)
    elif a.cmd == "watch":                                  # resume the wait (and the queued-quirk fix) after a push
        own = kc.owner()
        meta = json.loads(FORK_META.read_text())
        body = {"slug": f"{own}/{SLUG}", "newTitle": TITLE, "text": json.dumps(build()), "language": "python",
                "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
                "enableInternet": False, "datasetDataSources": [f"{own}/{INPUT_DS}"] + DATASETS,
                "competitionDataSources": [], "kernelDataSources": KERNELS, "modelDataSources": [],
                "categoryIds": [], "machineShape": "NvidiaTeslaT4", "dockerImage": meta["dockerImage"]}
        watch(own, body, a)
    elif a.cmd == "status":
        own = kc.owner()
        kc.say(f"{SLUG}: {_state(own, SLUG)}; priority: {({s: _state(own, s) for s in PRIORITY})}")
    else:
        fetch()


if __name__ == "__main__":
    main()
