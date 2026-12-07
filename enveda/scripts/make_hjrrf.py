"""W2 board arms: the 0.527 fork + sanpier's swap cell + hukumjailer's fold-honest scorers in k = 10 rank fusion.

Notebook = ``make_swap.build('swap')`` (our fork, sanpier's e160 export line, the swap cell after STRAT) plus ONE
cell inserted right after the swap cell and before the proof cell: the settings header generated here, the text of
``scripts/hj_cell.py`` verbatim, and the call. The cell scores every final list (2-25 candidates, library_max below
0.825) with hukumjailer's DreaMS-GINE (fold 0 + fold 1) and all-adduct forward-MS2 (fold 0 + fold 1) models, mounted
as kernel outputs, and reorders it by 1/(K + base_pos) + W_dreams/(K + r_dreams) + W_fwd/(K + r_fwd).
Docs: docs/W2_HJ_RRF.md.

Arms (private, GPU T4, internet off, the fork's Docker image and data sources + the four hukumjailer kernels)::

    hjrrf     casmi26-0527-swap-hjrrf     HJ_MODE 'free'   the recipe, ungated (rank 1 can change)
    hjrrf-c   casmi26-0527-swap-hjrrf-c   HJ_MODE 'agree'  conservative: rank 1 changes only when both scorers
                                                           put the fused leader first
    hjrrf-m   casmi26-0527-swap-hjrrf-m   HJ_MODE 'mlock'  free, but rank 1 kept where the fork's top-1 margin
                                                           (six e160 scorers, mean z gap) >= the --mlock-q quantile
                                                           of this run's eligible lists (or the absolute --mlock-thr)
Every arm writes submission_hj_free.csv and submission_hj_agree.csv as well (and submission_hj_mlock.csv when
--mlock-q / --mlock-thr is given), submission.csv per mode; one run can be submitted under any policy with
kaggle_submit --file.

Bank scoring (CPU, no GPU lease): ``--arm bank`` / ``bank-np`` score every list of a labelled-bank run and write
hj_*.parquet for scripts/eval_bank_hj.py (the arms replayed: free, agree, lock, margin lock) and eval_bank_all --ext.

Standalone CPU test (no GPU lease; slug outside the casmi* namespace that scripts/gpu_slots.py counts)::

    w2-hjcell-cpu   the cell on (A) the fork's 12 smoke lists of the visible test (commit path, raises on error)
                    and (B) synthetic 25-lists for all 400 visible molecules (timing, CPU path)

Commands::

    python scripts/make_hjrrf.py notebook --arm hjrrf|hjrrf-c|hjrrf-m|test|bank [--mlock-q 0.5 | --mlock-thr X] [--w-dreams 0.5 --w-fwd 0]
    python scripts/make_hjrrf.py push --arm hjrrf [--wait --fetch]      # GPU lease protocol for the arms
    python scripts/make_hjrrf.py status|fetch|check --arm hjrrf [--version-tag v1]
"""

from __future__ import annotations

import argparse
import json
import pprint
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_nlc_cell as mn  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_swap as ms  # noqa: E402

ROOT = kc.ENV_ROOT
HERE = Path(__file__).resolve().parent
CELL_FILE = HERE / "hj_cell.py"
OUT_DIR = ROOT / "dist" / "kaggle" / "hjrrf"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
HJ_KERNELS = ["hukumjailer/casmi26-dreams-gine-fold0", "hukumjailer/casmi26-dreams-gine-fold1",
              "hukumjailer/casmi26-forward-ms2-alladduct-fold0", "hukumjailer/casmi26-forward-ms2-alladduct-fold1"]
CELL_ID = "w2-hjrrf"
SWAP_REF = FETCH_DIR / "casmi26-0527-swap_v1"     # the swap arm's output: identity reference for submission_pre_hj
ARMS = {
    "hjrrf": {"slug": "casmi26-0527-swap-hjrrf", "title": "CASMI26 0527 swap hjrrf", "cfg": {"HJ_MODE": "free"}},
    "hjrrf-c": {"slug": "casmi26-0527-swap-hjrrf-c", "title": "CASMI26 0527 swap hjrrf c",
                "cfg": {"HJ_MODE": "agree"}},
    "hjrrf-m": {"slug": "casmi26-0527-swap-hjrrf-m", "title": "CASMI26 0527 swap hjrrf m",
                "cfg": {"HJ_MODE": "mlock"}},
}
TEST = {"slug": "w2-hjcell-cpu", "title": "w2 hjcell cpu"}
# Bank scoring (CPU): hukumjailer scores for every final list of a labelled-bank run of the fork, for
# scripts/eval_bank_all.py --ext. Lists: the bank kernel's submission_pre_rrf.csv (the fork's final lists).
BANKS = {"bank": {"slug": "w2-hjbank-cpu", "title": "w2 hjbank cpu", "dataset": "ograhulrajkumar/casmi-bank-v1",
                  "kernel": "ograhulrajkumar/casmi26-0527-bank-v1"},
         "bank-np": {"slug": "w2-hjbank-np-cpu", "title": "w2 hjbank np cpu",
                     "dataset": "ograhulrajkumar/casmi-bank-np-v1", "kernel": "ograhulrajkumar/casmi26-0527-bank-np"}}
OWN = {a["slug"] for a in ARMS.values()} | {TEST["slug"]} | {b["slug"] for b in BANKS.values()}


def cell_settings(cfg: dict) -> tuple[str, dict]:
    from importlib import util
    spec = util.spec_from_file_location("hj_cell_defaults", CELL_FILE)
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    unknown = set(cfg) - set(mod.HJ_DEFAULTS)
    assert not unknown, unknown
    full = dict(mod.HJ_DEFAULTS, **cfg)
    head = ["# ===== Ours (W2 HJ-RRF): settings (generated by scripts/make_hjrrf.py; edit here only) =====",
            f"# git {mr._git_commit()}"]
    for k, v in full.items():
        head.append(f"{k} = {pprint.pformat(v, width=110)}")
    return "\n".join(head), full


def cell_source(cfg: dict) -> str:
    """Settings header + scripts/hj_cell.py verbatim + the call (fork globals: ROOT, IS_RERUN, LIB_MAX, NB_T0, COMP)."""
    head, _ = cell_settings(cfg)
    body = CELL_FILE.read_text(encoding="utf-8")
    call = (
        "\n# ----- call (generated) -----\n"
        "_hj_comp = globals().get('COMP')\n"
        "HJ_STATE = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS},\n"
        "                   work=str(globals().get('ROOT', '/kaggle/working')),\n"
        "                   is_rerun=bool(_hj_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False)),\n"
        "                   lib_extra=globals().get('LIB_MAX'), nb_t0=globals().get('NB_T0'),\n"
        "                   test_path=(_hj_os.path.join(str(_hj_comp), 'test.parquet') if _hj_comp is not None else None),\n"
        "                   fork_state=globals().get('_C2_E160_STATE'))\n"
    )
    src = head + "\n\n" + body.rstrip("\n") + "\n" + call
    _lint(src)
    return src


def _lint(src: str) -> None:
    for bad in ("/home/", "/root/", "\u2014", "requests", "urllib", "socket", "subprocess", "os.system", "Popen"):
        assert bad not in src, f"cell contains {bad!r}"
    assert not re.search(r"(?<![.\w])(exec|eval)\(", src), "cell calls exec/eval"
    compile(src, "w2_hj_cell", "exec")


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb = ms.build("swap")
    at = mr.STRAT_INDEX + 2
    assert nb["cells"][at - 1].get("id") == ms.SWAP_CELL_ID, "swap cell not after STRAT"
    assert "000-v66ag-proof.json" in mr._src(nb["cells"][at]), "proof cell not after the swap cell"
    nb["cells"].insert(at, mr._code(cell_source(a["cfg"]), CELL_ID))
    _, full = cell_settings(a["cfg"])
    nb["metadata"]["hjrrf"] = {"arm": arm, "cfg": a["cfg"], "cell_index": at, "kernels": HJ_KERNELS,
                               "base": "make_swap.build('swap')", "git": mr._git_commit(),
                               "settings": {k: (list(v) if isinstance(v, tuple) else v) for k, v in full.items()
                                            if k in ("HJ_MODE", "HJ_K", "HJ_W", "HJ_W_BASE", "HJ_LIB_TAU")}}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    return nb


def test_notebook() -> dict:
    """Standalone CPU kernel: the cell on the fork's 12 smoke lists (commit path) and on 400 synthetic lists."""
    body = CELL_FILE.read_text(encoding="utf-8")
    head, _ = cell_settings({"HJ_MODE": "free"})
    c1 = """\
import glob, os, subprocess, sys, time
tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
whls = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in os.path.basename(w)]
if whls:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whls[0]], check=True)
from rdkit import rdBase; print('RDKit', rdBase.rdkitVersion, flush=True)
"""
    c2 = """\
import shutil, random
from pathlib import Path
import pandas as pd
NB_T0 = time.time()
COMP = next(p.parent for p in sorted(Path('/kaggle/input').rglob('test.parquet'), key=lambda p: len(str(p)))
            if 'enveda' in str(p).lower() or 'competitions' in str(p))
ev_p = sorted(Path('/kaggle/input').rglob('frozen_candidate_evidence.parquet'), key=lambda p: len(str(p)))[0]
fork_out = ev_p.parent
print('COMP', COMP, 'fork output', fork_out, flush=True)
A = Path('/kaggle/working/t12'); A.mkdir(parents=True, exist_ok=True)
shutil.copyfile(fork_out / 'submission.csv', A / 'submission.csv')
shutil.copyfile(ev_p, A / 'frozen_candidate_evidence.parquet')
B = Path('/kaggle/working/t400'); B.mkdir(parents=True, exist_ok=True)
ev = pd.read_parquet(ev_p, columns=['molecule_id', 'smiles'])
pool = sorted(set(ev.smiles.astype(str)))
rng = random.Random(0)
sub = pd.read_csv(fork_out / 'submission.csv', dtype=str, keep_default_na=False)
sub['smiles'] = [';'.join(rng.sample(pool, 25)) for _ in range(len(sub))]
sub.to_csv(B / 'submission.csv', index=False)
pd.DataFrame({'molecule_id': sub.molecule_id, 'library_max': 0.0}).to_parquet(B / 'frozen_candidate_evidence.parquet', index=False)
C = Path('/kaggle/working/t400c'); C.mkdir(parents=True, exist_ok=True)
shutil.copyfile(B / 'submission.csv', C / 'submission.csv')
shutil.copyfile(B / 'frozen_candidate_evidence.parquet', C / 'frozen_candidate_evidence.parquet')
FORK_STATE = {'_v10_out': {m: {t: rng.random() for t in str(x).split(';')} for m, x in zip(sub.molecule_id, sub.smiles)},
              '_gl_out': {m: {t: rng.random() for t in str(x).split(';')} for m, x in zip(sub.molecule_id, sub.smiles)}}
print('pool', len(pool), 'lists', len(sub), flush=True)
"""
    c4 = """\
# C first (fresh process: imports only the DreaMS sources): DreaMS-only, W 0.5, margin lock in quantile mode q 0.5
_cfg_c = dict({_k: globals()[_k] for _k in HJ_DEFAULTS}, HJ_MODE='mlock', HJ_W={'dreams': 0.5},
              HJ_FAMILIES=(('dreams', ('dg0', 'dg1')),), HJ_MLOCK_Q=0.5)
st_c = _hj_run(_cfg_c, work=str(C), is_rerun=True, nb_t0=NB_T0, test_path=str(COMP / 'test.parquet'),
               fork_state=FORK_STATE)
st_a = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS}, work=str(A), is_rerun=False, nb_t0=NB_T0,
               test_path=str(COMP / 'test.parquet'))
st_b = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS}, work=str(B), is_rerun=True, nb_t0=NB_T0,
               test_path=str(COMP / 'test.parquet'))
for nm, stx in (('A', st_a), ('B', st_b), ('C', st_c)):
    print('[test]', nm, stx['status'], stx.get('device'), stx.get('model_seconds'), stx.get('r1_changed'),
          stx.get('cover_dreams'), stx.get('cover_fwd'), stx.get('mlock'), stx.get('seconds'), flush=True)
assert st_a['status'] == 'applied' and st_b['status'] == 'applied' and st_c['status'] == 'applied'
assert sorted(st_c['model_seconds']) == ['dg0', 'dg1'] and 'cover_fwd' not in st_c
assert 150 <= st_c['mlock']['locked'] <= 250, st_c['mlock']
"""
    cells = [mr._code(c1, "w2-t1"), mr._code(c2, "w2-t2"), mr._code(head + "\n\n" + body, "w2-t3"),
             mr._code(c4, "w2-t4")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
    _lint(cells[2]["source"])
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def bank_notebook() -> dict:
    """CPU kernel: every list (2-25 candidates) of the bank run's final lists scored by the four models; writes
    hj_bank_scores.parquet (molecule_id, smiles, base_pos, dg0, dg1, fw0, fw1, dreams, fwd: family = mean within-list
    z) and one parquet per model / family with a 'score' column (molecule_id, smiles, score) for
    scripts/eval_bank_all.py --ext."""
    body = CELL_FILE.read_text(encoding="utf-8")
    head, _ = cell_settings({"HJ_MODE": "free", "HJ_BUDGET_S": 5 * 3600.0})
    c1 = test_notebook()["cells"][0]["source"]
    c2 = """\
import time
from pathlib import Path
import pandas as pd
NB_T0 = time.time()
test_p = sorted(Path('/kaggle/input').rglob('bank_test.parquet'), key=lambda p: len(str(p)))[0]
# every stage's lists of the bank run (the harness reads submission_pre_rrf.csv first and replays the later
# stages offline): candidates = the ordered union over the files, base_pos = position in that union
_names = ('submission_pre_rrf.csv', 'bank_lists_final.csv', 'submission.csv', 'bank_lists_nlc.csv',
          'bank_lists_fork.csv', 'submission_pre_nlc.csv', 'submission_pre_c2probe.csv', 'submission_pre_strat.csv',
          'submission_pre_e160.csv', 'submission_pre_overlay.csv', 'submission_pre_hj.csv')
LIST_FILES = []
for _n in _names:
    _h = [p for p in sorted(Path('/kaggle/input').rglob(_n), key=lambda p: len(str(p))) if 'bank' in str(p)]
    if _h:
        LIST_FILES.append(_h[0])
assert LIST_FILES, 'no list file of the bank run under /kaggle/input'
LISTS = {}
for _p in LIST_FILES:
    _sub = pd.read_csv(_p, dtype=str, keep_default_na=False)
    if not {'molecule_id', 'smiles'} <= set(_sub.columns):
        continue
    for _m, _s in zip(_sub.molecule_id, _sub.smiles):
        _cl = LISTS.setdefault(str(_m), [])
        for _t in str(_s).split(';'):
            if _t and _t not in _cl:
                _cl.append(_t)
LISTS = {m: c for m, c in LISTS.items() if len(c) >= 2}
print('bank test', test_p, 'list files', [str(p) for p in LIST_FILES], len(LISTS), 'lists',
      sum(map(len, LISTS.values())), 'candidates', flush=True)
"""
    c4 = """\
import json as _j
W = Path('/kaggle/working')
_st = {}
_cfg = {_k: globals()[_k] for _k in HJ_DEFAULTS}
SC = _hj_score(LISTS, str(test_p), _cfg, time.time() + float(_cfg['HJ_BUDGET_S']), str(W), _st)
rows = []
fams = tuple((str(a), tuple(b)) for a, b in _cfg['HJ_FAMILIES'])
for mid, cl in sorted(LISTS.items()):
    fz = {}
    for fam, names in fams:
        zs = [_hj_zscores(cl, (SC.get(nm) or {}).get(mid)) for nm in names]
        fz[fam] = [(lambda v: sum(v) / len(v) if v else None)([z[i] for z in zs if z[i] is not None])
                   for i in range(len(cl))]
    for i, s in enumerate(cl):
        r = {'molecule_id': mid, 'smiles': s, 'base_pos': i + 1}
        for nm in sorted(SC):
            r[nm] = (SC[nm].get(mid) or {}).get(s)
        for fam, _ in fams:
            r[fam] = fz[fam][i]
        rows.append(r)
df = pd.DataFrame(rows)
df.to_parquet(W / 'hj_bank_scores.parquet', index=False)
for col in [c for c in df.columns if c not in ('molecule_id', 'smiles', 'base_pos')]:
    df[['molecule_id', 'smiles', col]].rename(columns={col: 'score'}).dropna().to_parquet(W / f'hj_{col}.parquet',
                                                                                         index=False)
(W / 'hj_bank_audit.json').write_text(_j.dumps(_st, indent=1, default=str))
print('[hjbank]', _j.dumps({k: v for k, v in _st.items() if k != 'model_dirs'}, default=str), len(df), 'rows',
      flush=True)
"""
    cells = [mr._code(c1, "w2-b1"), mr._code(c2, "w2-b2"), mr._code(head + "\n\n" + body, "w2-b3"),
             mr._code(c4, "w2-b4")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def write(arm: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if arm in BANKS:
        nb, slug = bank_notebook(), BANKS[arm]["slug"]
    elif arm == "test":
        nb, slug = test_notebook(), TEST["slug"]
    else:
        nb, slug = build(arm), ARMS[arm]["slug"]
    path = OUT_DIR / f"{slug}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells ({path.stat().st_size / 1e6:.2f} MB)")
    return path


# --- Kaggle ---------------------------------------------------------------------------------------------------

def _body(arm: str, own: str) -> dict:
    _, meta = mr.fork_notebook()
    if arm in BANKS:
        b = BANKS[arm]
        nb = json.loads(write(arm).read_text(encoding="utf-8"))
        return {"slug": f"{own}/{b['slug']}", "newTitle": b["title"], "text": json.dumps(nb),
                "language": "python", "kernelType": "notebook", "isPrivate": True, "enableGpu": False,
                "enableTpu": False, "enableInternet": False,
                "datasetDataSources": ["metric/rdkit-2026-3-3-wheel", b["dataset"]],
                "competitionDataSources": list(meta["competitionDataSources"]),
                "kernelDataSources": [b["kernel"]] + HJ_KERNELS, "modelDataSources": [], "categoryIds": []}
    if arm == "test":
        nb = json.loads(write("test").read_text(encoding="utf-8"))
        return {"slug": f"{own}/{TEST['slug']}", "newTitle": TEST["title"], "text": json.dumps(nb),
                "language": "python", "kernelType": "notebook", "isPrivate": True, "enableGpu": False,
                "enableTpu": False, "enableInternet": False, "datasetDataSources": ["metric/rdkit-2026-3-3-wheel"],
                "competitionDataSources": list(meta["competitionDataSources"]),
                "kernelDataSources": [f"{mr.FORK_OWNER}/{mr.FORK_SLUG}"] + HJ_KERNELS, "modelDataSources": [],
                "categoryIds": []}
    a = ARMS[arm]
    nb = json.loads(write(arm).read_text(encoding="utf-8"))
    assert a["title"].lower().replace(" ", "-") == a["slug"]
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + HJ_KERNELS, "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _slug(arm: str) -> str:
    if arm in BANKS:
        return BANKS[arm]["slug"]
    return TEST["slug"] if arm == "test" else ARMS[arm]["slug"]


def _lease(slug: str, minutes: int) -> None:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"W2 {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {minutes}\n")


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    slug = _slug(a.arm)
    body = _body(a.arm, own)
    if a.arm in ARMS:
        ms._wait_slot(own, slug, a)
        _lease(slug, 480)
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": a.arm, "slug": slug, "version": ver,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, {len(pm.get('datasetDataSources') or [])} datasets, "
               f"kernels {pm.get('kernelDataSources')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    st = wait(own, slug, a)
    kc.say(f"kernel {own}/{slug} v{ver}: {st}")
    if a.fetch and st == "COMPLETE":
        return check(a.arm, fetch(own, a.arm, f"v{ver}"))
    return 0 if st == "COMPLETE" else 1


def wait(own: str, slug: str, a: argparse.Namespace) -> str:
    assert slug in OWN
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {own}/{slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            return st
        if time.time() - t0 > a.timeout:
            raise kc.KaggleError(f"kernel {own}/{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, a.poll_s))


KEEP = re.compile(r"^(?:t12/|t400/|t400c/)?(submission[^/]*\.csv|hj_[a-z0-9_]*\.(?:json|parquet)|c2[a-z_]*\.(json|csv)|"
                  r"e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json)$")


def fetch(own: str, arm: str, tag: str) -> Path:
    import requests
    slug = _slug(arm)
    dest = FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": own, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if KEEP.match(name) and ".." not in name:
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).parent.mkdir(parents=True, exist_ok=True)
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[hj]", "[hjbank]", "[test]", "[c2", "[strat]")):
            kc.say("  " + line[:1500])
    if arm in BANKS:
        add_mkey(dest)
    return dest


def add_mkey(dest: Path) -> None:
    """Bank scores: add the metric key (casmi.metric.mkeys: stereo-free InChIKey14) as column mkey to
    hj_bank_scores.parquet and every hj_<col>.parquet, the key scripts/eval_bank_all.py load_ext reads first."""
    import pandas as pd
    from casmi.metric import mkeys
    files = sorted(dest.glob("hj_*.parquet"))
    smi = sorted({s for f in files for s in pd.read_parquet(f, columns=["smiles"]).smiles.astype(str) if s})
    km = dict(zip(smi, mkeys(smi, n_jobs=4)))
    for f in files:
        df = pd.read_parquet(f)
        df["mkey"] = [km.get(str(s)) for s in df.smiles]
        df.to_parquet(f, index=False)
    kc.say(f"mkey added to {len(files)} parquet files ({sum(v is None for v in km.values())} of {len(km)} SMILES unkeyed)")


def _lists(p: Path) -> dict[str, list[str]]:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(s).split(";") if t] for m, s in zip(df.molecule_id, df.smiles)}


def check(arm: str, dest: Path) -> int:
    """submission.csv valid (400 rows, ids = sample, 1-25 SMILES, no NaN); every list a permutation of the pre-HJ
    list; pre-HJ lists identical to the swap arm's output (if fetched); the HJ audit."""
    if arm in BANKS:
        p = dest / "hj_bank_scores.parquet"
        ok = p.is_file()
        if ok:
            import pandas as pd
            df = pd.read_parquet(p)
            kc.say(f"hj_bank_scores.parquet: {len(df)} rows, {df.molecule_id.nunique()} lists, non-null "
                   + ", ".join(f"{c} {int(df[c].notna().sum())}" for c in df.columns[3:]))
        kc.say("CHECK " + ("OK" if ok else "FAILED"))
        return 0 if ok else 1
    if arm == "test":
        ok = True
        for sub in ("t12", "t400", "t400c"):
            p = dest / sub / "hj_audit.json"
            if p.is_file():
                au = json.loads(p.read_text())
                kc.say(f"{sub}: status {au.get('status')!r}, device {au.get('device')}, seconds {au.get('seconds')}, "
                       f"model_seconds {au.get('model_seconds')}, r1_changed {au.get('r1_changed')}")
                ok &= au.get("status") == "applied"
            else:
                kc.say(f"{sub}: no hj_audit.json")
                ok = False
        kc.say("CHECK " + ("OK" if ok else "FAILED"))
        return 0 if ok else 1
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    probs = mn.validate(sub, ROOT / "data" / "raw" / "sample_submission.csv")
    ok = not probs
    kc.say(f"submission.csv: {'OK' if not probs else 'FAIL ' + '; '.join(probs)}")
    pre = dest / "submission_pre_hj.csv"
    if pre.is_file():
        a, b = _lists(pre), _lists(sub)
        perm = list(a) == list(b) and all(sorted(a[m]) == sorted(b[m]) for m in a)
        ch = [m for m in a if a[m] != b[m]]
        r1 = [m for m in a if a[m] and b[m] and a[m][0] != b[m][0]]
        kc.say(f"pre_hj -> submission: permutation {perm}, {len(ch)} lists reordered, {len(r1)} rank-1 changes")
        ok &= perm
        ref = SWAP_REF / "submission.csv"
        if ref.is_file():
            same = ref.read_bytes() == pre.read_bytes()
            kc.say(f"identity submission_pre_hj.csv == {ref.parent.name}/submission.csv: {same}")
    else:
        kc.say("FAIL: no submission_pre_hj.csv")
        ok = False
    aud = dest / "hj_audit.json"
    if aud.is_file():
        au = json.loads(aud.read_text())
        kc.say(f"hj_audit: status {au.get('status')!r}, mode {au.get('mode')}, exercise {au.get('exercise')}, "
               f"device {au.get('device')}, eligible {au.get('n_eligible')}, lib {au.get('n_lib')}, r1_changed "
               f"{au.get('r1_changed')}, reordered {au.get('reordered')}, cover {au.get('cover_dreams')}/"
               f"{au.get('cover_fwd')}, model_seconds {au.get('model_seconds')}, errors {au.get('model_errors')}")
        ok &= str(au.get("status", "")).startswith(("applied", "off"))
    else:
        kc.say("FAIL: no hj_audit.json")
        ok = False
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "wait", "status", "fetch", "check"))
    p.add_argument("--arm", required=True, choices=tuple(ARMS) + ("test",) + tuple(BANKS))
    p.add_argument("--owner", default=None)
    p.add_argument("--retry-gpu-s", type=float, default=8 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--mlock-thr", type=float, default=None,
                   help="HJ_MLOCK_THR for the GPU arms (fork top-1 margin above which rank 1 is kept; from "
                        "scripts/eval_bank_hj.py): every arm then also writes submission_hj_mlock.csv, and arm "
                        "hjrrf-m submits it as submission.csv")
    p.add_argument("--mlock-q", type=float, default=None,
                   help="HJ_MLOCK_Q for the GPU arms (quantile mode, preferred over --mlock-thr: rank 1 kept where the "
                        "fork margin >= the q-quantile of the run's eligible lists, computed at runtime; 0.5 = upper half)")
    p.add_argument("--w-dreams", type=float, default=None, help="HJ_W['dreams'] for the GPU arms (default 1)")
    p.add_argument("--w-fwd", type=float, default=None,
                   help="HJ_W['fwd'] for the GPU arms (default 1); 0 drops the forward-MS2 family (DreaMS-only)")
    a = p.parse_args(argv)
    if a.w_dreams is not None or a.w_fwd is not None:
        wd = 1.0 if a.w_dreams is None else float(a.w_dreams)
        wf = 1.0 if a.w_fwd is None else float(a.w_fwd)
        fams = (("dreams", ("dg0", "dg1")),) + ((("fwd", ("fw0", "fw1")),) if wf > 0 else ())
        for arm in ARMS.values():
            arm["cfg"]["HJ_W"] = {"dreams": wd, "fwd": wf} if wf > 0 else {"dreams": wd}
            arm["cfg"]["HJ_FAMILIES"] = fams
    if a.mlock_thr is not None:
        for arm in ARMS.values():
            arm["cfg"]["HJ_MLOCK_THR"] = float(a.mlock_thr)
    if a.mlock_q is not None:
        if not 0.0 <= a.mlock_q <= 1.0:
            p.error("--mlock-q must be in [0, 1]")
        for arm in ARMS.values():
            arm["cfg"]["HJ_MLOCK_Q"] = float(a.mlock_q)
    cfg_m = ARMS["hjrrf-m"]["cfg"]
    if (a.arm == "hjrrf-m" and cfg_m.get("HJ_MLOCK_THR") is None and cfg_m.get("HJ_MLOCK_Q") is None
            and a.cmd in ("notebook", "push")):
        p.error("--arm hjrrf-m needs --mlock-q (preferred) or --mlock-thr")
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    slug = _slug(a.arm)
    if a.cmd == "status":
        st, msg = kc.kernel_status(own, slug)
        kc.say(f"{own}/{slug}: {st} {msg}")
        return 0
    if a.cmd == "wait":
        st = wait(own, slug, a)
        if a.fetch and st == "COMPLETE":
            return check(a.arm, fetch(own, a.arm, a.version_tag))
        return 0 if st == "COMPLETE" else 1
    if a.cmd == "fetch":
        return check(a.arm, fetch(own, a.arm, a.version_tag))
    return check(a.arm, FETCH_DIR / f"{slug}_{a.version_tag}")


if __name__ == "__main__":
    sys.exit(main())
