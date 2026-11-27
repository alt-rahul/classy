"""Track A2: the 0.510 fork plus our candidates where the fork's evidence is weak.

Builds a derived notebook from our private fork ``ograhulrajkumar/casmi26-koushikrudra-0510-
kmax1-fork`` v1 (byte-identical to koushikrudra's 0.510 notebook). The fork's 24 cells are
copied unchanged (no hook was needed: every fork layer leaves its inputs in /kaggle/working);
four cells are appended:

A2-0  markdown: what the cells do.
A2-1  settings: ``A2_CFG`` (our config, time budget, merge groups, ranks, threshold) and the
      calibrated confidence model (``data/processed/fork_merge/confidence_<tag>.json`` from
      ``scripts/sim_fork_merge.py``).
A2-2  our pipeline: finds our datasets by slug, builds the artefact symlink tree as our own
      inference notebook does (``scripts/package_kaggle.py``), checks RDKit in a clean child
      (installs the metric wheel offline if missing) and runs ``python -m casmi.guards
      supervise`` with our config plus the ``a2conf`` stage (``scripts/fork_merge_plugin.py``,
      confidence features). Everything runs in child processes with our code alone on
      PYTHONPATH (the fork imports its own package named ``casmi`` in the notebook process),
      under a hard deadline: min(start + BUDGET_S, session start + SESSION_END_S - margin).
A2-3  merge: a child process classifies every molecule by the fork's evidence
      (``fork_merge_plugin.fork_groups``: frozen_candidate_evidence.parquet,
      submission_pre_apex_extlib.csv, submission_pre_uniq.csv, submission_before_vt.csv,
      polarity), and for molecules in ``GROUPS`` with confidence >= ``TAU`` puts our top
      candidates at ranks START..K (rank 1 never changes), metric-key de-duplication with
      ``casmi.metric.mkeys``, 25 kept. The result is validated (``casmi.io.validate_submission``)
      and replaces submission.csv atomically (snapshot ``submission_pre_a2.csv``); on any
      failure, timeout or missing pipeline output the fork's file stays byte for byte.

In a commit run (visible test, fast mode) the fork writes dummy lists and no evidence; with
``COMMIT_EXERCISE`` the merge then treats every molecule as eligible, so the whole path runs.

Commands::

    python scripts/make_fork_merge.py notebook [--config b1_library] [--tag b1]
    python scripts/make_fork_merge.py push [--wait --fetch]
    python scripts/make_fork_merge.py status | fetch
    python scripts/make_fork_merge.py local --work DIR --input DIR     # run A2-1..3 locally

Kernel: ``ograhulrajkumar/casmi26-a2-fork-merge`` (private, GPU T4 x2, internet off, the fork's
Docker image, data sources = the fork's plus ours). Never submits.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import pprint
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "fork_merge"
FORK_OWNER = "ograhulrajkumar"
FORK_SLUG = "casmi26-koushikrudra-0510-kmax1-fork"
FORK_CODE_SHA = "0bf13e6b6690951a"          # sha256 prefix of the fork v1 code cells (KAGGLE_INTEL 11.8)
SLUG = "casmi26-a2-fork-merge"
TITLE = "CASMI26 A2 fork merge"
PLUGIN = Path(__file__).resolve().parent / "fork_merge_plugin.py"
# Artefact subdirectory (under CASMI_ARTEFACTS) -> our dataset slug; optional ones are
# attached only when they exist on Kaggle.
ARTEFACTS = {"processed/db/np": "casmi-db-np", "processed/db/pubchem": "casmi-db-pubchem",
             "processed/library": "casmi-library"}
OPTIONAL_ARTEFACTS = {"processed/extlib": "casmi-extlib", "processed/db/va": "casmi-db-va",
                      "models": "casmi-models"}
CODE_DATASET = "casmi-code"

DEFAULT_CFG = {
    "ENABLED": True,
    "OUR_CONFIG": "b1_library",   # configs/<name>.yaml in the code dataset
    "N_JOBS": None,               # None: the config's own n_jobs
    "BUDGET_S": 7200,             # hard limit of our pipeline (its child process is killed)
    "SOFT_FRAC": 0.75,            # soft deadline (optional stages skipped) at this share
    "SESSION_END_S": 31680,       # 8.8 h: our cells end before this session time (Kaggle limit 9 h)
    "MERGE_MARGIN_S": 600,        # kept free for the merge and the notebook export
    "MIN_BUDGET_S": 600,          # skip our pipeline when less than this is left
    "GROUPS": ["weak"],           # fork evidence groups that receive our candidates
    "START": 2,                   # our candidates take ranks START..K (rank 1 never changes)
    "K": 6,
    "TAU": 0.0,                   # min calibrated P(our top-1 correct); 0 = no gate
    "LIB_STRONG": 0.825,          # the fork's VT stratum gate on library_max
    "LIB_HI": 0.9,
    "COMMIT_EXERCISE": True,      # commit run without fork evidence: merge every molecule
    "MERGE_TIMEOUT_S": 900,
    # R8 modes (our config must end with the casmi.ranker 'rank' stage): candidates and p_true from
    # the ranker's calibrated lists. 'insert' = START..K rule above with TAU; 'rank2' = our top-1 at
    # rank 2 if p1 >= T; 'replace' = our top-1 at rank 1 (the fork's rank 1 moves to 2) if p1 >= T;
    # 'replace+rank2' = replace if p1 >= T, else rank 2 if p1 >= T2; 'topk_each' = our top M with
    # p >= T each at ranks 2..M+1.
    "MODE": "insert",
    "T": 1.0,
    "T2": 1.0,
    "M": 1,
}


# --- the fork notebook ------------------------------------------------------------------

def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def code_sha(nb: dict) -> str:
    return hashlib.sha256("".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code")
                          .encode()).hexdigest()


def fork_notebook(refresh: bool = False) -> tuple[dict, dict]:
    """The fork's current source and metadata (cached under dist/kaggle/fork_merge/)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_path, meta_path = OUT_DIR / "fork_v1.ipynb", OUT_DIR / "fork_v1.meta.json"
    if refresh or not nb_path.is_file() or not meta_path.is_file():
        d = kc.get_v1("kernels/pull", {"userName": FORK_OWNER, "kernelSlug": FORK_SLUG})
        nb = json.loads(d["blob"]["source"])
        meta = d["metadata"]
        nb_path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        meta_path.write_text(json.dumps(meta, indent=1) + "\n")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    meta = json.loads(meta_path.read_text())
    h = code_sha(nb)
    if not h.startswith(FORK_CODE_SHA):
        kc.die(f"fork code sha256 {h[:16]} != expected {FORK_CODE_SHA} (fork changed?)")
    return nb, meta


# --- appended cells -----------------------------------------------------------------------

A2_MD = """## A2 (ours): our candidates in the fork's weak-evidence lists

The cells above are the 0.510 public pipeline, unchanged. The cells below run our own pipeline
(private datasets `casmi-code`, `casmi-db-np`, `casmi-db-pubchem`, `casmi-library`) on the same
test file under a hard time budget, then, for molecules where the fork's evidence is weak
(`A2_CFG['GROUPS']`, default: positive mode only, no library match >= 0.825, no ExtLib change),
put our top candidates at ranks `START`..`K`. Rank 1 never changes. Any failure keeps the
fork's `submission.csv` byte for byte."""

RUN_CELL = r'''
# ===== A2 (ours) 2/3: our pipeline on the same test file, in child processes, time-boxed =====
import os as _a2_os, sys as _a2_sys, json as _a2_json, time as _a2_time, glob as _a2_glob
import base64 as _a2_b64, shutil as _a2_shutil, subprocess as _a2_sp, traceback as _a2_tb
from pathlib import Path as _A2Path

A2_T0 = _a2_time.time()
_A2_WORK = _A2Path(_a2_os.environ.get('A2_WORK_DIR', '/kaggle/working'))
_A2_INPUT = _A2Path(_a2_os.environ.get('A2_INPUT_DIR', '/kaggle/input'))
_A2_RUNDIR = _A2Path(_a2_os.environ.get('A2_RUN_DIR', '/tmp/a2run'))
_A2_OUT = _A2_WORK / 'a2'
A2_STATE = {'run': {'status': 'not started'}, 'merge': {'status': 'not started'}}


def _a2_find(slug, owner=None):
    """Mount directory of an attached dataset, found by slug (any Kaggle mount layout)."""
    for cand in ([_A2_INPUT / 'datasets' / owner / slug] if owner else []) + [_A2_INPUT / slug]:
        if cand.is_dir():
            return cand
    hits = []
    for dirpath, dirnames, _ in _a2_os.walk(_A2_INPUT):
        depth = len(_A2Path(dirpath).relative_to(_A2_INPUT).parts)
        if depth >= 4:
            dirnames[:] = []
            continue
        for d in sorted(dirnames):
            if d.lower() == slug.lower():
                hits.append(_A2Path(dirpath) / d)
    if owner:
        hits.sort(key=lambda p: (owner not in p.parts, len(p.parts), str(p)))
    return hits[0] if hits else None


def _a2_test():
    comp = globals().get('COMP')
    if comp is not None and (_A2Path(comp) / 'test.parquet').is_file():
        return _A2Path(comp) / 'test.parquet'
    hits = sorted(_A2_INPUT.rglob('test.parquet'), key=lambda p: ('competitions' not in p.parts, len(str(p))))
    if not hits:
        raise FileNotFoundError('no test.parquet under ' + str(_A2_INPUT))
    return hits[0]


def _a2_env(code):
    env = dict(_a2_os.environ)
    for k in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP'):
        env.pop(k, None)
    art = _A2_RUNDIR / 'artefacts'
    env.update({'PYTHONPATH': str(code) + _a2_os.pathsep + str(_A2_RUNDIR / 'py'),
                'CASMI_ROOT': str(_A2_RUNDIR), 'CASMI_ARTEFACTS': str(art),
                'CASMI_CONFIGS': str(_A2_RUNDIR / 'configs'),
                'NUMBA_CACHE_DIR': str(_A2_RUNDIR / 'numba_cache'),
                'A2_CONF_DIR': str(_A2_RUNDIR / 'conf'), 'PYTHONHASHSEED': '0',
                'PYTHONUNBUFFERED': '1', 'PYTHONNOUSERSITE': '1'})
    return env


def _a2_child(cmd, env, timeout, tag):
    """Run a child in the run dir (never /kaggle/working: the fork has its own 'casmi' there)."""
    t = _a2_time.time()
    logp = _A2_RUNDIR / f'{tag}.log'
    with open(logp, 'wb') as lf:
        p = _a2_sp.Popen(cmd, stdout=lf, stderr=_a2_sp.STDOUT, cwd=str(_A2_RUNDIR), env=env,
                         start_new_session=True)
        try:
            rc = p.wait(timeout=max(5.0, timeout))
        except _a2_sp.TimeoutExpired:
            import signal as _sg
            for sig in (_sg.SIGTERM, _sg.SIGKILL):
                try:
                    _a2_os.killpg(p.pid, sig)
                except Exception:
                    pass
                try:
                    p.wait(timeout=20)
                    break
                except _a2_sp.TimeoutExpired:
                    continue
            rc = 'timeout'
    tail = logp.read_text(errors='replace').splitlines()[-25:] if logp.is_file() else []
    for line in tail:
        print(f'[a2 {tag}]', line[:300], flush=True)
    return {'rc': rc, 'wall_s': round(_a2_time.time() - t, 1), 'log_tail': tail[-8:]}


def _a2_run():
    st = A2_STATE['run']
    if not A2_CFG.get('ENABLED', True):
        st['status'] = 'disabled'
        return
    t_sess = float(globals().get('NB_T0', A2_T0))
    end = t_sess + float(A2_CFG['SESSION_END_S']) - float(A2_CFG['MERGE_MARGIN_S'])
    hard = min(_a2_time.time() + float(A2_CFG['BUDGET_S']), end)
    left = hard - _a2_time.time()
    st.update(session_s_at_start=round(_a2_time.time() - t_sess, 1), budget_s=round(left, 1))
    print(f"[a2] session {(_a2_time.time() - t_sess) / 3600:.2f} h, our pipeline budget {left:.0f} s", flush=True)
    if left < float(A2_CFG['MIN_BUDGET_S']):
        st['status'] = 'skipped: no time left'
        return
    if _A2_RUNDIR.exists():
        _a2_shutil.rmtree(_A2_RUNDIR, ignore_errors=True)
    for d in ('py', 'configs', 'conf', 'numba_cache', 'artefacts/processed/cache'):
        (_A2_RUNDIR / d).mkdir(parents=True, exist_ok=True)
    _A2_OUT.mkdir(parents=True, exist_ok=True)
    (_A2_RUNDIR / 'py' / 'a2conf.py').write_bytes(_a2_b64.b64decode(_A2_FILES['a2conf.py']))
    for _n in ('a2_merge.py', 'a2_pipe.py'):
        (_A2_RUNDIR / 'py' / _n).write_bytes(_a2_b64.b64decode(_A2_FILES[_n]))
    test = _a2_test()
    code = _a2_find(A2_CODE_DATASET, A2_OWNER)
    if code is None or not (code / 'casmi' / '__init__.py').is_file():
        raise FileNotFoundError(f'code dataset {A2_CODE_DATASET} not found ({code})')
    art = _A2_RUNDIR / 'artefacts'
    linked = {}
    for sub, slug in sorted(A2_ARTEFACTS.items()):
        src = _a2_find(slug, A2_OWNER)
        if src is None:
            print(f'[a2] dataset {slug} not attached: {sub} missing', flush=True)
            continue
        dst = art / sub
        if dst.exists() and dst.is_dir() and not dst.is_symlink():
            _a2_shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src, target_is_directory=True)
        linked[sub] = str(src)
    if not (art / 'models').exists():
        (art / 'models').mkdir(parents=True, exist_ok=True)
    st.update(test=str(test), code=str(code), linked=linked)
    env = _a2_env(code)
    # RDKit for our children (the fork may have installed it only inside its own processes)
    chk = _a2_sp.run([_a2_sys.executable, '-c', 'import rdkit, numpy, pandas; print(rdkit.__version__, numpy.__version__, pandas.__version__)'],
                     capture_output=True, text=True, cwd=str(_A2_RUNDIR), env=env, timeout=300)
    if chk.returncode != 0:
        tag = f'cp{_a2_sys.version_info.major}{_a2_sys.version_info.minor}'
        whl = sorted(w for w in _a2_glob.glob(str(_A2_INPUT / '**' / 'rdkit-2026.3.3-*.whl'), recursive=True) if tag in w)
        assert whl, 'RDKit wheel missing'
        r = _a2_sp.run([_a2_sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]],
                       capture_output=True, text=True, timeout=600)
        print('[a2] rdkit install', r.returncode, r.stderr[-400:], flush=True)
        chk = _a2_sp.run([_a2_sys.executable, '-c', 'import rdkit, numpy, pandas; print(rdkit.__version__, numpy.__version__, pandas.__version__)'],
                         capture_output=True, text=True, cwd=str(_A2_RUNDIR), env=env, timeout=300)
    st['versions'] = chk.stdout.strip() or chk.stderr[-300:]
    print('[a2] rdkit numpy pandas:', st['versions'], flush=True)
    assert chk.returncode == 0, 'RDKit not importable in our child'
    # derived config: ours + the a2conf stage before assemble
    import yaml as _a2_yaml
    base = _a2_yaml.safe_load((code / 'configs' / f"{A2_CFG['OUR_CONFIG']}.yaml").read_text()) or {}
    plugins = list(base.get('pipeline_plugins') or [])
    stages = list(base.get('pipeline_stages') or ['mass', 'pool', 'features', 'score', 'assemble'])
    if 'a2conf' not in plugins:
        plugins.append('a2conf')
    if 'a2conf' not in stages:
        stages.insert(stages.index('assemble') if 'assemble' in stages else len(stages), 'a2conf')
    base.update(pipeline_plugins=plugins, pipeline_stages=stages)
    if A2_CFG.get('N_JOBS'):
        base['n_jobs'] = int(A2_CFG['N_JOBS'])
    for f in (code / 'configs').glob('*.yaml'):
        _a2_shutil.copy2(f, _A2_RUNDIR / 'configs' / f.name)
    cfg_path = _A2_RUNDIR / 'configs' / f"a2_{A2_CFG['OUR_CONFIG']}.yaml"
    cfg_path.write_text(_a2_yaml.safe_dump(base, sort_keys=False))
    st['config'] = base
    soft = float(A2_CFG['SOFT_FRAC']) * (hard - _a2_time.time())
    st['driver'] = 'casmi.guards supervise' if (code / 'casmi' / 'guards.py').is_file() else 'a2_pipe.py (no casmi.guards)'
    if (code / 'casmi' / 'guards.py').is_file():
        cmd = [_a2_sys.executable, '-m', 'casmi.guards', 'supervise', '--test', str(test), '--config', str(cfg_path),
               '--out', str(_A2_RUNDIR / 'ours_submission.csv'), '--work-dir', str(_A2_RUNDIR / 'guard'),
               '--soft', f'{soft:.0f}', '--hard', f'{hard - _a2_time.time():.0f}']
    else:   # older code dataset: plain pipeline.run in one child, killed at the hard deadline
        cmd = [_a2_sys.executable, str(_A2_RUNDIR / 'py' / 'a2_pipe.py'), str(test), str(cfg_path), str(_A2_RUNDIR / 'guard')]
    ph = _a2_child(cmd, env, hard - _a2_time.time() + 240, 'supervise')
    st.update(supervise=ph)
    rep = _A2_RUNDIR / 'guard' / 'supervise_report.json'
    if rep.is_file():
        r = _a2_json.loads(rep.read_text())
        st['report'] = {k: r.get(k) for k in ('n_molecules', 'sources', 'wall_s', 'cgroup_peak_mb')}
        st['phases'] = [{k: p.get(k) for k in ('phase', 'status', 'rc', 'wall_s', 'peak_rss_children_mb')}
                        for p in r.get('phases', [])]
    st['status'] = 'ok' if ph['rc'] == 0 else f"supervise rc {ph['rc']}"
    for f in ('ours_submission.csv', 'guard/supervise_report.json', 'guard/main/molecules.csv',
              'guard/main/guard_report.json', 'supervise.log'):
        if (_A2_RUNDIR / f).is_file():
            _a2_shutil.copy2(_A2_RUNDIR / f, _A2_OUT / f.replace('/', '_'))


try:
    _a2_run()
except Exception:
    A2_STATE['run']['status'] = 'failed'
    A2_STATE['run']['error'] = _a2_tb.format_exc()[-2000:]
    _a2_tb.print_exc()
A2_STATE['run']['cell_s'] = round(_a2_time.time() - A2_T0, 1)
print('[a2] our pipeline:', A2_STATE['run'].get('status'), '| cell', A2_STATE['run']['cell_s'], 's |',
      _a2_json.dumps(A2_STATE['run'].get('report'), default=str), flush=True)
'''

MERGE_CELL = r'''
# ===== A2 (ours) 3/3: leader-safe merge into the fork's weak-evidence lists (fail closed) =====
_a2_t1 = _a2_time.time()


def _a2_merge():
    st = A2_STATE['merge']
    sub = _A2_WORK / 'submission.csv'
    if A2_STATE['run'].get('status') != 'ok':
        st['status'] = 'skipped: our pipeline ' + str(A2_STATE['run'].get('status'))
        return
    is_rerun = bool(_a2_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))
    job = dict(A2_CFG, work=str(_A2_WORK), test=A2_STATE['run']['test'], run=str(_A2_RUNDIR),
               out=str(_A2_RUNDIR / 'merged.csv'), audit=str(_A2_RUNDIR / 'a2_audit.json'),
               conf_model=A2_CONF_MODEL, is_rerun=is_rerun)
    (_A2_RUNDIR / 'merge_job.json').write_text(_a2_json.dumps(job, default=str))
    code = _A2Path(A2_STATE['run']['code'])
    before = sub.read_bytes()
    t_sess = float(globals().get('NB_T0', A2_T0))
    left = t_sess + float(A2_CFG['SESSION_END_S']) - _a2_time.time()
    assert left > 120, 'session nearly over: merge skipped'
    ph = _a2_child([_a2_sys.executable, str(_A2_RUNDIR / 'py' / 'a2_merge.py'), str(_A2_RUNDIR / 'merge_job.json')],
                   _a2_env(code), min(float(A2_CFG['MERGE_TIMEOUT_S']), left - 60), 'merge')
    st.update(child=ph)
    audit = _A2_RUNDIR / 'a2_audit.json'
    if audit.is_file():
        st['audit'] = _a2_json.loads(audit.read_text())
    out = _A2_RUNDIR / 'merged.csv'
    assert ph['rc'] == 0 and out.is_file(), f"merge child rc {ph['rc']}"
    import pandas as _a2_pd
    a = _a2_pd.read_csv(sub, dtype=str, keep_default_na=False)
    b = _a2_pd.read_csv(out, dtype=str, keep_default_na=False)
    assert list(b.columns) == ['molecule_id', 'smiles'] and len(a) == len(b), 'merged file shape'
    assert (a.molecule_id.values == b.molecule_id.values).all(), 'merged file molecule order'
    n = b.smiles.map(lambda x: len([t for t in x.split(';') if t]))
    assert ((n >= 1) & (n <= 25)).all(), 'merged list length'
    n_r1 = sum(x.split(';')[0] != y.split(';')[0] for x, y in zip(a.smiles, b.smiles))
    allowed = int((st.get('audit') or {}).get('n_rank1_changed', 0)) if 'replace' in str(A2_CFG.get('MODE')) else 0
    assert n_r1 <= allowed, f'rank 1 changed for {n_r1} molecules (allowed {allowed})'
    st['rank1_changed'] = int(n_r1)
    assert sub.read_bytes() == before, 'submission.csv changed while merging'
    st['changed_lists'] = int((a.smiles != b.smiles).sum())
    if not st['changed_lists']:
        st['status'] = 'no list changed: fork submission kept'
        return
    tmp = _A2_WORK / 'submission.csv.a2_tmp'          # /tmp is another filesystem: stage next to the target
    _a2_shutil.copyfile(out, tmp)
    assert tmp.read_bytes() == out.read_bytes(), 'staged copy differs'
    (_A2_WORK / 'submission_pre_a2.csv').write_bytes(before)
    _a2_os.replace(tmp, sub)
    st['status'] = 'applied'


try:
    _a2_merge()
except Exception:
    A2_STATE['merge']['status'] = 'failed: fork submission kept'
    A2_STATE['merge']['error'] = _a2_tb.format_exc()[-2000:]
    _a2_tb.print_exc()
A2_STATE['merge']['cell_s'] = round(_a2_time.time() - _a2_t1, 1)
A2_STATE['total_s'] = round(_a2_time.time() - A2_T0, 1)
try:
    _A2_OUT.mkdir(parents=True, exist_ok=True)
    (_A2_OUT / 'a2_state.json').write_text(_a2_json.dumps(A2_STATE, indent=1, default=str))
    _a2_shutil.rmtree(_A2_RUNDIR / 'artefacts', ignore_errors=True)
except Exception:
    _a2_tb.print_exc()
_a2_au = A2_STATE['merge'].get('audit') or {}
print('[a2] merge:', A2_STATE['merge'].get('status'), '| changed', A2_STATE['merge'].get('changed_lists'),
      '| groups', _a2_au.get('groups'), '| merged', _a2_au.get('n_merged'), flush=True)
print(f"A2 TIME our pipeline cell {A2_STATE['run'].get('cell_s')} s, merge cell {A2_STATE['merge']['cell_s']} s, "
      f"total {A2_STATE['total_s']} s", flush=True)
'''

MERGE_DRIVER = r'''
"""A2 merge child: fork evidence groups, our lists and confidence, leader-safe merge."""
import json, os, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a2conf as fmp
from casmi import io, metric
from casmi.config import Config


def _ok(g, k):
    return (isinstance(g, list) and 1 <= len(g) <= k and
            all(isinstance(s, str) and s.strip() and not any(c in s for c in ";,\n\"") for s in g))


def read_lists(path, k):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    out = {}
    for m, cell in zip(df["molecule_id"], df["smiles"]):
        g = [s for s in str(cell).split(";") if s.strip()]
        if _ok(g, k):
            out[str(m)] = g
    return out


def read_progress(path, k):
    """Valid lists of the guard's progress JSONL (last line wins; a torn last line is skipped)."""
    out = {}
    if not os.path.isfile(path):
        return out
    for line in open(path, encoding="utf-8", errors="replace").read().splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for m, g in (d.get("preds") or {}).items():
            if _ok(g, k):
                out[str(m)] = list(g)
    return out


def main():
    t0 = time.time()
    job = json.load(open(sys.argv[1]))

    work, run = job["work"], job["run"]
    audit = {"version": 2, "config": {k: job.get(k) for k in ("OUR_CONFIG", "GROUPS", "START", "K", "TAU",
                                                               "MODE", "T", "T2", "M", "LIB_STRONG", "LIB_HI",
                                                               "COMMIT_EXERCISE")},
             "is_rerun": bool(job["is_rerun"])}
    groups = fmp.fork_groups(work, job["test"], float(job["LIB_STRONG"]), float(job["LIB_HI"]))
    audit["groups"] = {str(k): int(v) for k, v in groups["group"].value_counts().sort_index().items()}
    audit["rank1_channel"] = {str(k): int(v) for k, v in groups["rank1_channel"].fillna("none").value_counts().sort_index().items()}
    fork = fmp._lists(os.path.join(work, "submission.csv"))
    order = pd.read_csv(os.path.join(work, "submission.csv"), dtype=str, keep_default_na=False)["molecule_id"].astype(str).tolist()

    # our lists: the complete main run, else its finished batches; molecules with errors or
    # last-resort padding are not used
    k = 25
    main_dir = os.path.join(run, "guard", "main")
    rep = json.load(open(os.path.join(run, "guard", "supervise_report.json")))
    ok = [p for p in rep.get("phases", []) if p.get("phase") == "main" and p.get("status") == "ok"]
    ours = {}
    if ok and os.path.isfile(os.path.join(main_dir, "submission.csv")):
        ours = read_lists(os.path.join(main_dir, "submission.csv"), k)
    for m, g in read_progress(os.path.join(main_dir, "progress.jsonl"), k).items():
        ours.setdefault(m, g)
    bad = set()
    mp = os.path.join(main_dir, "molecules.csv")
    if os.path.isfile(mp):
        mr = pd.read_csv(mp, dtype={"molecule_id": str}, keep_default_na=False)
        err = mr.get("error", pd.Series([""] * len(mr))).astype(str) != ""
        lr = pd.to_numeric(mr.get("n_last_resort", 0), errors="coerce").fillna(0) > 0
        bad = set(mr.loc[err | lr, "molecule_id"].astype(str))
    audit["ours"] = {"lists": len(ours), "bad": len(bad), "main_ok": bool(ok)}

    feats = fmp.read_features(os.path.join(run, "conf"))
    p1 = dict(zip(feats["molecule_id"].astype(str), fmp.confidence(feats, job.get("conf_model"))))
    audit["conf"] = {"n": len(feats), "quantiles": [float(x) for x in np.nanquantile(list(p1.values()), [0.1, 0.5, 0.9])] if p1 else None}

    tau = float(job["TAU"])
    start, kk = int(job["START"]), int(job["K"])
    n_ins = max(0, kk - start + 1)
    mode = str(job.get("MODE") or "insert")
    t1, t2, mm = float(job.get("T", 1.0)), float(job.get("T2", 1.0)), int(job.get("M", 1))
    rp = fmp.read_ranker_preds(os.path.join(run, "conf")) if mode != "insert" else {}
    audit["mode"] = {"MODE": mode, "T": t1, "T2": t2, "M": mm, "ranker_lists": len(rp)}
    if mode != "insert":   # R8 modes: our candidates and p_true from the ranker's calibrated lists
        ours = {m: v[0] for m, v in rp.items()}
        pr = {m: v[1] for m, v in rp.items()}
        p1 = {m: (v[0] if v else 0.0) for m, v in pr.items()}
    want = set(job["GROUPS"])
    exercise = bool(job["COMMIT_EXERCISE"]) and not job["is_rerun"]
    grp = dict(zip(groups["molecule_id"].astype(str), groups["group"].astype(str)))
    sel, why = [], {}
    for m in order:
        g = grp.get(m, "unknown")
        if not (g in want or (exercise and g == "unknown")):
            why["group"] = why.get("group", 0) + 1; continue
        if m not in ours or m in bad or not fork.get(m):
            why["no_list"] = why.get("no_list", 0) + 1; continue
        p = p1.get(m, float("nan"))
        if mode == "insert" and tau > 0 and not (p >= tau):
            why["tau"] = why.get("tau", 0) + 1; continue
        sel.append(m)
    audit["n_eligible_skipped"] = why
    audit["exercise"] = exercise
    depth = n_ins + 10 if mode == "insert" else max(mm, 1) + 5
    smi = sorted({s for m in sel for s in fork[m] + ours[m][:depth] if s})
    keys = dict(zip(smi, metric.mkeys(smi, Config(), n_jobs=2, cache=True))) if smi else {}
    audit["n_keys"] = len(keys)
    new, changed, acts = {}, 0, {}
    for m in sel:
        if mode == "insert":
            L = fmp.merge_lists(fork[m], ours[m], n_ins, keys.get, start=start, top_k=k)
            act = "insert"
        else:
            cand = [(s, p) for s, p in zip(ours[m][:depth], pr[m][:depth]) if s and keys.get(s)
                    and ";" not in s and "," not in s]
            L, act = list(fork[m]), "none"
            if cand:
                s1, q1 = cand[0]
                if keys.get(s1) == keys.get(fork[m][0]):
                    act = "agree"           # our top-1 is the fork's rank 1: list unchanged
                elif mode in ("replace", "replace+rank2") and q1 >= t1:
                    L, act = fmp.replace_lists(fork[m], s1, keys.get, top_k=k), "replace"
                elif (mode == "rank2" and q1 >= t1) or (mode == "replace+rank2" and q1 >= t2):
                    L, act = fmp.merge_lists(fork[m], [s1], 1, keys.get, start=2, top_k=k), "rank2"
                elif mode == "topk_each":
                    ins = [s for s, p in cand[:mm] if p >= t1]
                    if ins:
                        L, act = fmp.merge_lists(fork[m], ins, len(ins), keys.get, start=2, top_k=k), "topk"
        assert 1 <= len(L) <= k and len(set(L)) == len(L), m
        assert act == "replace" or L[0] == fork[m][0], m
        acts[act] = acts.get(act, 0) + 1
        new[m] = L
        changed += L != fork[m]
    audit["actions"] = acts
    audit["n_rank1_changed"] = int(sum(1 for m in new if new[m][0] != fork[m][0]))
    rows = [{"molecule_id": m, "smiles": ";".join(new.get(m, fork.get(m, [])))} for m in order]
    out = pd.DataFrame(rows)
    out.to_csv(job["out"] + ".tmp", index=False)
    # the fork's own file defines the molecule set (it was written and checked for this test)
    audit["validate"] = io.validate_submission(job["out"] + ".tmp", test_df=pd.DataFrame({"molecule_id": order}),
                                               max_guesses=k)
    os.replace(job["out"] + ".tmp", job["out"])
    inserted = {m: [s for s in new[m] if s not in set(fork[m])] for m in sel}
    audit.update(n_merged=len(sel), n_changed=int(changed),
                 n_inserted=int(sum(len(v) for v in inserted.values())),
                 by_group={str(g): int(sum(1 for m in sel if grp.get(m) == g)) for g in sorted(set(grp.values()))},
                 wall_s=round(time.time() - t0, 1))
    fmp.write_json(job["audit"], audit)
    print(json.dumps({k2: audit[k2] for k2 in ("groups", "ours", "n_merged", "n_changed", "n_inserted", "wall_s")}, default=str))


if __name__ == "__main__":   # forkserver workers re-import this file as __mp_main__
    main()
'''


PIPE_DRIVER = r'''
"""A2 fallback child (code dataset without casmi.guards): pipeline.run, guard-like outputs."""
import json, sys, time
from pathlib import Path

from casmi import io, pipeline
from casmi.config import load_config


def main():
    test, cfg_path, work = sys.argv[1:4]
    out = Path(work) / "main"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    cfg = load_config(cfg_path)
    pipeline.limit_threads(cfg.n_jobs)
    tdf = io.read_test(test)
    res = pipeline.run(tdf, cfg)
    io.write_submission(res.preds, out / "submission.csv", test_df=tdf, max_guesses=cfg.top_k)
    res.molecules.to_csv(out / "molecules.csv", index=False)
    wall = round(time.time() - t0, 1)
    rep = {"n_molecules": len(res.preds), "sources": {"main": len(res.preds)}, "wall_s": wall,
           "phases": [{"phase": "main", "status": "ok", "rc": 0, "wall_s": wall}]}
    (Path(work) / "supervise_report.json").write_text(json.dumps(rep))


if __name__ == "__main__":
    main()
'''


def _code(text: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def _md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n") + "\n"}


def config_cell(cfg: dict, model: dict | None, artefacts: dict, owner: str, commit: str,
                tag: str) -> str:
    files = {"a2conf.py": base64.b64encode(PLUGIN.read_bytes()).decode(),
             "a2_merge.py": base64.b64encode(MERGE_DRIVER.strip("\n").encode() + b"\n").decode(),
             "a2_pipe.py": base64.b64encode(PIPE_DRIVER.strip("\n").encode() + b"\n").decode()}
    return (
        "# ===== A2 (ours) 1/3: settings (generated by scripts/make_fork_merge.py; edit here only) =====\n"
        f"# git {commit}; confidence model {tag} from scripts/sim_fork_merge.py\n"
        "# GROUPS: fork evidence groups that get our candidates (unknown, ext, lib_hi, lib_mid, neg, weak);\n"
        "# our candidates take ranks START..K (rank 1 never changes) when P(our top-1 correct) >= TAU.\n"
        f"A2_CFG = {pprint.pformat(cfg, sort_dicts=False, width=100)}\n"
        f"A2_OWNER = {owner!r}\n"
        f"A2_CODE_DATASET = {CODE_DATASET!r}\n"
        f"A2_ARTEFACTS = {pprint.pformat(artefacts, width=100)}   # subdir under CASMI_ARTEFACTS -> dataset\n"
        f"A2_CONF_MODEL = {model!r}\n"
        f"_A2_FILES = {files!r}\n"
    )


def build(cfg: dict, model: dict | None, artefacts: dict, owner: str, tag: str) -> dict:
    nb, _ = fork_notebook()
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    commit = _git_commit()
    out["cells"] += [_md(A2_MD), _code(config_cell(cfg, model, artefacts, owner, commit, tag)),
                     _code(RUN_CELL), _code(MERGE_CELL)]
    for i, c in enumerate(out["cells"]):
        c.setdefault("metadata", {})
        c["id"] = c.get("id") or f"a2-{i:02d}"
    md = out.setdefault("metadata", {})
    md.setdefault("casmi", {})
    md["a2"] = {"fork": f"{FORK_OWNER}/{FORK_SLUG} v1", "fork_code_sha256": code_sha(nb),
                "fork_cells": len(nb["cells"]), "appended": 4, "edited_fork_cells": [],
                "git": commit, "conf_model": tag}
    assert code_sha({"cells": out["cells"][:len(nb["cells"])]}) == code_sha(nb)
    return out


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _defaults(a: argparse.Namespace) -> tuple[dict, dict | None]:
    cfg = dict(DEFAULT_CFG)
    sim = ROOT / "data" / "processed" / "fork_merge" / f"sim_{a.tag}.json"
    if sim.is_file() and not a.no_sim:
        rec = json.loads(sim.read_text()).get("recommended") or {}
        for k_sim, k_cfg in (("start", "START"), ("k", "K"), ("tau", "TAU")):
            if k_sim in rec:
                cfg[k_cfg] = rec[k_sim]
    for k_cfg, v in (("OUR_CONFIG", a.config), ("START", a.start), ("K", a.k), ("TAU", a.tau),
                     ("BUDGET_S", a.budget_s), ("N_JOBS", a.n_jobs), ("MODE", a.mode), ("T", a.t),
                     ("T2", a.t2), ("M", a.m)):
        if v is not None:
            cfg[k_cfg] = v
    if a.groups:
        cfg["GROUPS"] = [g.strip() for g in a.groups.split(",") if g.strip()]
    if not (ROOT / "configs" / f"{cfg['OUR_CONFIG']}.yaml").is_file():
        kc.die(f"configs/{cfg['OUR_CONFIG']}.yaml does not exist")
    mp = ROOT / "data" / "processed" / "fork_merge" / f"confidence_{a.tag}.json"
    model = json.loads(mp.read_text()) if mp.is_file() else None
    if model is None and float(cfg["TAU"]) > 0:
        kc.die(f"TAU {cfg['TAU']} needs {mp} (run scripts/sim_fork_merge.py --tag {a.tag})")
    return cfg, model


def _artefacts(own: str, check: bool, extra: list[str] | None = None) -> dict:
    arts = dict(ARTEFACTS)
    for spec in extra or []:
        sub, _, slug = spec.partition("=")
        if not sub or not slug:
            kc.die(f"--artefact {spec}: expected SUBDIR=SLUG")
        arts[sub.strip("/")] = slug
    for sub, slug in OPTIONAL_ARTEFACTS.items():
        if check and kc.dataset_status(own, slug) == "READY":
            arts[sub] = slug
    return arts


def write(a: argparse.Namespace, own: str, check: bool) -> tuple[Path, dict, dict]:
    cfg, model = _defaults(a)
    arts = _artefacts(own, check, a.artefact)
    nb = build(cfg, model, arts, own, a.tag)
    text = json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
    for bad in ("/home/", "/root/"):
        if bad in "".join(_src(c) for c in nb["cells"][-4:]):
            kc.die(f"appended cells would contain a local path ({bad})")
    if any("\u2014" in _src(c) for c in nb["cells"][-4:]):   # the fork's own cells may have them
        kc.die("appended cells contain an em-dash")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{SLUG}.ipynb"
    path.write_text(text, encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells (fork 24 unchanged + 4), "
           f"config {cfg}, artefacts {sorted(arts.values())}, confidence model "
           f"{'yes' if model else 'none'}")
    return path, cfg, arts


def push(a: argparse.Namespace, own: str) -> int:
    path, cfg, arts = write(a, own, check=True)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = fork_notebook()
    datasets = list(meta["datasetDataSources"])
    for slug in [CODE_DATASET, *sorted(set(arts.values()))]:
        ref = f"{own}/{slug}"
        if ref not in datasets:
            datasets.append(ref)
    body = {"slug": f"{own}/{SLUG}", "newTitle": TITLE, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": datasets,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage") and not a.no_pin:
        body["dockerImage"] = meta["dockerImage"]
    t_try = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        busy = "session count" in str(problems.get("error", "")).lower()
        if busy and time.time() - t_try < a.retry_gpu_s:
            kc.say(f"  {problems['error']} - retry in {a.retry_every_s:.0f} s ({time.time() - t_try:.0f} s waited)")
            time.sleep(a.retry_every_s)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    kc.say(f"  {len(datasets)} datasets, kernel sources {meta['kernelDataSources']}, GPU "
           f"{body['machineShape']}, docker {'pinned to the fork' if 'dockerImage' in body else 'default'}")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": SLUG})["metadata"]
        kc.say(f"  kernel metadata: docker {pm.get('dockerImage')}, private {pm.get('isPrivate')}, "
               f"internet {pm.get('enableInternet')}, machine {pm.get('machineShape')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    t0 = time.time()
    st = kc.wait_kernel(own, SLUG, timeout_s=a.timeout, poll_s=60)
    kc.say(f"kernel {own}/{SLUG} v{ver}: {st} after {time.time() - t0:.0f} s")
    if a.fetch:
        fetch(own, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, tag: str) -> Path:
    import re

    import requests

    dest = ROOT / "dist" / "kaggle" / "output" / f"{SLUG}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    keep = re.compile(r"^(submission[^/]*\.csv|a2/.*|[a-z0-9_]*audit\.json|frozen_run_info\.json)$")
    token, n = "", 0
    log_text = None
    while True:
        body = {"userName": own, "kernelSlug": SLUG, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if not keep.match(name) or ".." in Path(name).parts:
                continue
            out = dest / name
            out.parent.mkdir(parents=True, exist_ok=True)
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                out.write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{SLUG}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if "[a2]" in line or "A2 TIME" in line:
            kc.say("  " + line[:400])
    return dest


def local(a: argparse.Namespace, own: str) -> int:
    """Execute the appended cells A2-1..A2-3 locally (A2_WORK_DIR / A2_INPUT_DIR / A2_RUN_DIR)."""
    path, _, _ = write(a, own, check=False)
    nb = json.loads(path.read_text(encoding="utf-8"))
    os.environ["A2_WORK_DIR"] = str(Path(a.work).resolve())
    os.environ["A2_INPUT_DIR"] = str(Path(a.input).resolve())
    os.environ["A2_RUN_DIR"] = str(Path(a.run_dir).resolve())
    g: dict = {"__name__": "__main__", "IS_RERUN": bool(a.rerun), "NB_T0": time.time()}
    for c in nb["cells"][-3:]:
        exec(compile(_src(c), "a2_cell", "exec"), g)  # noqa: S102 - our own generated cells
    print(json.dumps({k: {kk: v for kk, v in d.items() if kk not in ("config", "audit", "child", "supervise")}
                      for k, d in g["A2_STATE"].items() if isinstance(d, dict)}, indent=1, default=str)[:4000])
    return 0 if str(g["A2_STATE"]["merge"].get("status", "")).startswith(("applied", "no list")) else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "fetch", "local", "pull-fork"))
    p.add_argument("--owner", default=None)
    p.add_argument("--tag", default="b1", help="simulator tag: sim_<tag>.json / confidence_<tag>.json")
    p.add_argument("--no-sim", action="store_true", help="ignore the simulator's recommended START/K/TAU")
    p.add_argument("--config", default=None, help="our config name (configs/<name>.yaml)")
    p.add_argument("--groups", default=None, help="comma-separated fork groups (default weak)")
    p.add_argument("--start", type=int, default=None)
    p.add_argument("--k", type=int, default=None)
    p.add_argument("--tau", type=float, default=None)
    p.add_argument("--budget-s", type=float, default=None)
    p.add_argument("--mode", default=None, choices=("insert", "rank2", "replace", "replace+rank2", "topk_each"))
    p.add_argument("--t", type=float, default=None)
    p.add_argument("--t2", type=float, default=None)
    p.add_argument("--m", type=int, default=None)
    p.add_argument("--artefact", action="append", default=[], metavar="SUBDIR=SLUG",
                   help="extra artefact dataset of the owner (e.g. models/ranker/v1=casmi-ranker)")
    p.add_argument("--n-jobs", type=int, default=None)
    p.add_argument("--no-pin", action="store_true", help="do not pin the fork's Docker image")
    p.add_argument("--retry-gpu-s", type=float, default=0.0,
                   help="push: while all batch GPU sessions are busy, keep retrying for this long")
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--timeout", type=float, default=3 * 3600)
    p.add_argument("--version-tag", default="latest", help="fetch: name of the output folder")
    p.add_argument("--work", default=None, help="local: stand-in for /kaggle/working")
    p.add_argument("--input", default=None, help="local: stand-in for /kaggle/input")
    p.add_argument("--run-dir", default=None, help="local: our run dir (default <work>/../a2run)")
    p.add_argument("--rerun", action="store_true", help="local: behave as the scoring rerun")
    a = p.parse_args(argv)
    own = kc.owner(a.owner) if a.cmd not in ("notebook", "local") else (a.owner or FORK_OWNER)
    if a.cmd == "pull-fork":
        fork_notebook(refresh=True)
        kc.say(f"fork source cached in {OUT_DIR.relative_to(ROOT)}")
        return 0
    if a.cmd == "notebook":
        write(a, own, check=False)
        return 0
    if a.cmd == "push":
        return push(a, own)
    if a.cmd == "status":
        st, msg = kc.kernel_status(own, SLUG)
        kc.say(f"{own}/{SLUG}: {st} {msg}")
        return 0
    if a.cmd == "fetch":
        fetch(own, a.version_tag)
        return 0
    if a.cmd == "local":
        if not a.work or not a.input:
            kc.die("local needs --work and --input")
        a.run_dir = a.run_dir or str(Path(a.work).resolve().parent / "a2run")
        return local(a, own)
    return 2


if __name__ == "__main__":
    sys.exit(main())
