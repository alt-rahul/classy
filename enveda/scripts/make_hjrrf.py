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
    dreams-glft  casmi26-0527-swap-dreams-glft  pre-registered primary 4 (fixed settings, CLI overrides ignored):
                 families DreaMS (dg0 + dg1) W 0.5 and GLACIER-ft (gf0 + gf1) W 0.5, K 10, HJ_MODE 'mlock',
                 HJ_MLOCK_Q 0.5; GLACIER-ft = W1's scorer cell (scripts/make_glft.py glft_scorer_cell: the fork's
                 gl_runner.py via gl_fuse.run_gl --ckpt, glacier_timstof.pt fold 0 + glacier_timstof_fold1.pt fold 1)
                 inserted as its own cell right before ours; lists GLACIER-ft cannot score (or a GLACIER-ft failure
                 in the rerun) fall back to DreaMS-only. Mounts: the two DreaMS kernels + the two GLACIER-ft kernels.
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
    python scripts/make_hjrrf.py smoke --arm dreams-glft    # offline structure test of the built notebook (stubs only)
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
GLFT_KERNELS = ["hukumjailer/casmi26-timstof-glacier-fold0-np", "hukumjailer/casmi26-timstof-glacier-fold0"]
GLFT_PKGS = ["ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg"]   # the fork's GLACIER / ICEBERG packages
# = W1's CKPTS (scripts/make_glft.py GLFT_SCORER_SRC): the phase-4 pool's gl_timstof channel
GLFT_CKPTS = {"gl_ft0": ("glacier_timstof.pt", "72b891f88ffba5bb781ff91522dc63288bea2298d4916fd57879ed410e894d63"),
              "gl_ft": ("glacier_timstof_fold1.pt", "6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb")}
CELL_ID = "w2-hjrrf"
GLFT_CELL_ID = "w1-glft-scorer"
SWAP_REF = FETCH_DIR / "casmi26-0527-swap_v1"     # the swap arm's output: identity reference for submission_pre_hj
# W12's DreaMS-only setting (scripts/make_dreams_arm.py SETTING; passed bank v1 vs the stock-GL control) and primary 4
DREAMS_CFG = {"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.5, "HJ_W": {"dreams": 0.5}, "HJ_FAMILIES": (("dreams", ("dg0", "dg1")),)}
GLFT_CFG = {"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.5, "HJ_W": {"dreams": 0.5, "glft": 0.5},
            "HJ_FAMILIES": (("dreams", ("dg0", "dg1")), ("glft", ("gf0", "gf1"))), "HJ_BUDGET_S": 2700.0}
SWAPB_NB = ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-swap-b.ipynb"   # the notebook pushed as casmi26-0527-swap-b
FIX_BUNDLE = (1, 2, 3, 4)   # W10's casmi26-0527-swap-fix bundle (kaggle_submit config swap_fix_1234)
SWAP_NB = ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-swap.ipynb"      # the notebook pushed as casmi26-0527-swap
FIX_NB = ROOT / "dist" / "kaggle" / "fix" / "casmi26-0527-swap-fix.ipynb"    # ... as casmi26-0527-swap-fix
POST_SWAP_CELL_ID = "w2-swapb-last"   # SWAP-LAST: the swap-b cell (make_swap arm 'b6') once more, after our cell
# SWAP-LAST stacks (docs/FABLE_NEXT_1207.md levers 2 and 3, final 2): swap arm a, then our cell with LIB-TAIL, then
# the swap-b cell (arm a re-run, arm b 6-of-6 cap 10) as the last list-changing cell; '-lo' = DreaMS W 0.25 with the
# union lock (quantile q 0.5 OR v10 and v9 both on rank 1)
SWAPLAST_CFG = dict(DREAMS_CFG, HJ_LIB_TAIL=True)
SWAPLAST_LO_CFG = dict(DREAMS_CFG, HJ_W={"dreams": 0.25}, HJ_MLOCK_V109=True, HJ_LIB_TAIL=True)
SWAPLAST_GLFT_CFG = dict(GLFT_CFG, HJ_LIB_TAIL=True)
SWAPLAST_GLFT_LO_CFG = dict(GLFT_CFG, HJ_W={"dreams": 0.25, "glft": 0.25}, HJ_MLOCK_V109=True, HJ_LIB_TAIL=True)
ARMS = {
    "hjrrf": {"slug": "casmi26-0527-swap-hjrrf", "title": "CASMI26 0527 swap hjrrf", "cfg": {"HJ_MODE": "free"}},
    "hjrrf-c": {"slug": "casmi26-0527-swap-hjrrf-c", "title": "CASMI26 0527 swap hjrrf c",
                "cfg": {"HJ_MODE": "agree"}},
    "hjrrf-m": {"slug": "casmi26-0527-swap-hjrrf-m", "title": "CASMI26 0527 swap hjrrf m",
                "cfg": {"HJ_MODE": "mlock"}},
    # 12-09 stack arms (coordinator 12-07; fixed settings): the swap-b base (make_swap arm 'b6': arm a cap 15 + arm b
    # 6-of-6 cap 10) + the DreaMS cell (W12's setting, the arm that passed bank v1); optionally W10's fix bundle
    # (config swap_fix_1234 = fixes 1-4, the dedup cell after the swap cell) and the GLACIER-ft variant (primary 4).
    # The DreaMS-only arms mount the four hukumjailer kernels, as casmi26-0527-swap-dreams does.
    "swapb-dreams": {"slug": "casmi26-0527-swapb-dreams", "title": "CASMI26 0527 swapb dreams", "fixed": True,
                     "base": "swap-b", "kernels": HJ_KERNELS, "cfg": dict(DREAMS_CFG)},
    "swapb-fix-dreams": {"slug": "casmi26-0527-swapb-fix-dreams", "title": "CASMI26 0527 swapb fix dreams",
                         "fixed": True, "base": "swap-b-fix", "kernels": HJ_KERNELS, "cfg": dict(DREAMS_CFG)},
    "swapb-fix-dreams-glft": {"slug": "casmi26-0527-swapb-fix-dreams-glft", "title": "CASMI26 0527 swapb fix dreams glft",
                              "fixed": True, "base": "swap-b-fix", "glft": True, "kernels": HJ_KERNELS[:2] + GLFT_KERNELS,
                              "cfg": dict(GLFT_CFG)},
    "dreams-swapb-last": {"slug": "casmi26-0527-dreams-swapb-last", "title": "CASMI26 0527 dreams swapb last",
                          "fixed": True, "base": "swap", "post_swap": True, "kernels": HJ_KERNELS,
                          "cfg": dict(SWAPLAST_CFG)},
    "fix-dreams-swapb-last": {"slug": "casmi26-0527-fix-dreams-swapb-last", "title": "CASMI26 0527 fix dreams swapb last",
                              "fixed": True, "base": "swap-fix", "post_swap": True, "kernels": HJ_KERNELS,
                              "cfg": dict(SWAPLAST_CFG)},
    "dreams-swapb-last-lo": {"slug": "casmi26-0527-dreams-swapb-last-lo", "title": "CASMI26 0527 dreams swapb last lo",
                             "fixed": True, "base": "swap", "post_swap": True, "kernels": HJ_KERNELS,
                             "cfg": dict(SWAPLAST_LO_CFG)},
    "fix-dreams-swapb-last-lo": {"slug": "casmi26-0527-fix-dreams-swapb-last-lo",
                                 "title": "CASMI26 0527 fix dreams swapb last lo", "fixed": True, "base": "swap-fix",
                                 "post_swap": True, "kernels": HJ_KERNELS, "cfg": dict(SWAPLAST_LO_CFG)},
    # the primary-4 versions (build / push only if primary 4 passes and wins the tiebreak)
    "dreams-glft-swapb-last": {"slug": "casmi26-0527-dreams-glft-swapb-last",
                               "title": "CASMI26 0527 dreams glft swapb last", "fixed": True, "base": "swap",
                               "post_swap": True, "glft": True, "kernels": HJ_KERNELS[:2] + GLFT_KERNELS,
                               "cfg": dict(SWAPLAST_GLFT_CFG)},
    "fix-dreams-glft-swapb-last": {"slug": "casmi26-0527-fix-dreams-glft-swapb-last",
                                   "title": "CASMI26 0527 fix dreams glft swapb last", "fixed": True,
                                   "base": "swap-fix", "post_swap": True, "glft": True,
                                   "kernels": HJ_KERNELS[:2] + GLFT_KERNELS, "cfg": dict(SWAPLAST_GLFT_CFG)},
    "fix-dreams-glft-swapb-last-lo": {"slug": "casmi26-0527-fix-dreams-glft-swapb-last-lo",
                                      "title": "CASMI26 0527 fix dreams glft swapb last lo", "fixed": True,
                                      "base": "swap-fix", "post_swap": True, "glft": True,
                                      "kernels": HJ_KERNELS[:2] + GLFT_KERNELS, "cfg": dict(SWAPLAST_GLFT_LO_CFG)},
    # pre-registered primary 4 (fixed: the CLI weight / lock overrides do not apply)
    "dreams-glft": {"slug": "casmi26-0527-swap-dreams-glft", "title": "CASMI26 0527 swap dreams glft", "fixed": True,
                    "glft": True, "kernels": HJ_KERNELS[:2] + GLFT_KERNELS, "cfg": dict(GLFT_CFG)},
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
        "                   fork_state=globals().get('_C2_E160_STATE'),\n"
        "                   ext_scorers={'glft': globals().get('_w1_glft_score')})\n"
    )
    src = head + "\n\n" + body.rstrip("\n") + "\n" + call
    _lint(src)
    return src


def _lint(src: str) -> None:
    for bad in ("/home/", "/root/", "\u2014", "requests", "urllib", "socket", "subprocess", "os.system", "Popen"):
        assert bad not in src, f"cell contains {bad!r}"
    assert not re.search(r"(?<![.\w])(exec|eval)\(", src), "cell calls exec/eval"
    compile(src, "w2_hj_cell", "exec")


def glft_cell() -> str:
    """W1's GLACIER-ft scorer cell (scripts/make_glft.py glft_scorer_cell, imported, not copied): defines
    ``_w1_glft_score`` only. Checked here: its checkpoint pins are the ones named in docs/W2_HJ_RRF.md."""
    import make_glft as mg
    src = mg.glft_scorer_cell()
    for fn, sha in GLFT_CKPTS.values():
        assert fn in src and sha in src, (fn, sha)
    for bad in ("/home/", "/root/", "\u2014"):
        assert bad not in src, bad
    compile(src, GLFT_CELL_ID, "exec")
    return src


def _cellsig(nb: dict) -> list:
    return [(mr._src(c), c.get("id")) for c in nb["cells"]]


def base_notebook(kind: str) -> tuple[dict, str, str]:
    """(base notebook, id of the cell ours goes right after, description). 'swap' = make_swap.build('swap');
    'swap-b' = make_swap.build('swap-b'), checked cell for cell against the notebook pushed as casmi26-0527-swap-b;
    'swap-b-fix' = W10's fix bundle (make_fix.apply_fixes, fixes 1-4 = config swap_fix_1234) on that swap-b base: the
    DreaMS cell then goes after W10's dedup cell (swap -> dedup -> ours -> proof), as in casmi26-0527-swap-fix-dreams."""
    if kind == "swap":
        nb = ms.build("swap")
        if SWAP_NB.is_file():
            assert _cellsig(nb) == _cellsig(json.loads(SWAP_NB.read_text(encoding="utf-8"))), \
                "make_swap.build('swap') no longer reproduces the pushed casmi26-0527-swap notebook"
        return nb, ms.SWAP_CELL_ID, "make_swap.build('swap')"
    if kind == "swap-fix":   # = casmi26-0527-swap-fix (W10): swap arm a + fixes 1-4, dedup after the swap cell
        import make_fix as mf
        assert tuple(mf.ARMS["fix"]["fixes"]) == FIX_BUNDLE, mf.ARMS["fix"]["fixes"]
        nb = mf.build("fix")
        if FIX_NB.is_file():
            assert _cellsig(nb) == _cellsig(json.loads(FIX_NB.read_text(encoding="utf-8"))), \
                "make_fix.build('fix') no longer reproduces the pushed casmi26-0527-swap-fix notebook"
        return nb, mf.DEDUP_CELL_ID, "make_fix.build('fix')"
    nb = ms.build("swap-b")
    if SWAPB_NB.is_file():
        assert _cellsig(nb) == _cellsig(json.loads(SWAPB_NB.read_text(encoding="utf-8"))), \
            "make_swap.build('swap-b') no longer reproduces the pushed casmi26-0527-swap-b notebook"
    if kind == "swap-b":
        return nb, ms.SWAP_CELL_ID, "make_swap.build('swap-b')"
    assert kind == "swap-b-fix", kind
    import make_fix as mf
    assert tuple(mf.ARMS["fix"]["fixes"]) == FIX_BUNDLE, mf.ARMS["fix"]["fixes"]
    out = mf.apply_fixes(nb, FIX_BUNDLE)
    return out, mf.DEDUP_CELL_ID, f"make_fix.apply_fixes(make_swap.build('swap-b'), {FIX_BUNDLE})"


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb, after, base_desc = base_notebook(a.get("base", "swap"))
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.count(after) == 1 and ids.count(ms.SWAP_CELL_ID) == 1, (after, ids.count(after))
    at = ids.index(after) + 1
    assert ids.index(ms.SWAP_CELL_ID) < at, "our cell must run after the swap cell"
    assert at == len(nb["cells"]) - 1 and "000-v66ag-proof.json" in mr._src(nb["cells"][at]), \
        "the proof cell (the last cell) must follow the swap (/ dedup) cell"
    nb["cells"].insert(at, mr._code(cell_source(a["cfg"]), CELL_ID))
    glft_at = None
    if a.get("glft"):
        glft_at, at = at, at + 1
        nb["cells"].insert(glft_at, mr._code(glft_cell(), GLFT_CELL_ID))
    post_at = None
    if a.get("post_swap"):   # SWAP-LAST: the swap-b cell, byte-identical to the one pushed in casmi26-0527-swap-b
        post = ms.swap_cell_source("b6")
        if SWAPB_NB.is_file():
            ref = [mr._src(c) for c in json.loads(SWAPB_NB.read_text(encoding="utf-8"))["cells"]
                   if c.get("id") == ms.SWAP_CELL_ID]
            assert ref == [post], "the swap-b cell differs from the pushed casmi26-0527-swap-b"
        post_at = at + 1
        nb["cells"].insert(post_at, mr._code(post, POST_SWAP_CELL_ID))
    assert "000-v66ag-proof.json" in mr._src(nb["cells"][-1]), "the proof cell must stay last"
    _, full = cell_settings(a["cfg"])
    nb["metadata"]["hjrrf"] = {"arm": arm, "cfg": a["cfg"], "cell_index": at, "glft_cell_index": glft_at,
                               "post_swap_cell_index": post_at,
                               "kernels": a.get("kernels", HJ_KERNELS), "after_cell": after,
                               "base": base_desc, "git": mr._git_commit(),
                               "settings": {k: (list(v) if isinstance(v, tuple) else v) for k, v in full.items()
                                            if k in ("HJ_MODE", "HJ_K", "HJ_W", "HJ_W_BASE", "HJ_LIB_TAU",
                                                     "HJ_MLOCK_Q", "HJ_MLOCK_V109", "HJ_LIB_TAIL")}}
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
D = Path('/kaggle/working/t12g'); D.mkdir(parents=True, exist_ok=True)
shutil.copyfile(A / 'submission.csv', D / 'submission.csv')
shutil.copyfile(A / 'frozen_candidate_evidence.parquet', D / 'frozen_candidate_evidence.parquet')
_s12 = pd.read_csv(A / 'submission.csv', dtype=str, keep_default_na=False)
FORK12 = {'_v10_out': {m: {t: rng.random() for t in str(x).split(';')} for m, x in zip(_s12.molecule_id, _s12.smiles)}}
print('pool', len(pool), 'lists', len(sub), flush=True)
"""
    c4 = """\
import json as _j
# C first (fresh process: imports only the DreaMS sources): DreaMS-only, W 0.5, margin lock in quantile mode q 0.5
_cfg_c = dict({_k: globals()[_k] for _k in HJ_DEFAULTS}, HJ_MODE='mlock', HJ_W={'dreams': 0.5},
              HJ_FAMILIES=(('dreams', ('dg0', 'dg1')),), HJ_MLOCK_Q=0.5)
st_c = _hj_run(_cfg_c, work=str(C), is_rerun=True, nb_t0=NB_T0, test_path=str(COMP / 'test.parquet'),
               fork_state=FORK_STATE)
# D: the dreams-glft arm's settings on the 12 smoke lists, commit path (raises on any failure, GLACIER-ft included),
# with W1's real GLACIER-ft scorer (the fork's gl_runner.py --ckpt, both fold checkpoints) on CPU
_cfg_d = dict({_k: globals()[_k] for _k in HJ_DEFAULTS}, HJ_MODE='mlock', HJ_W={'dreams': 0.5, 'glft': 0.5},
              HJ_FAMILIES=(('dreams', ('dg0', 'dg1')), ('glft', ('gf0', 'gf1'))), HJ_MLOCK_Q=0.5, HJ_BUDGET_S=2700.0)
st_d = _hj_run(_cfg_d, work=str(D), is_rerun=False, nb_t0=NB_T0, test_path=str(COMP / 'test.parquet'),
               fork_state=FORK12, ext_scorers={'glft': _w1_glft_score})
print('[test] D ext', _j.dumps(st_d.get('ext'), default=str)[:3000], flush=True)
st_a = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS}, work=str(A), is_rerun=False, nb_t0=NB_T0,
               test_path=str(COMP / 'test.parquet'))
st_b = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS}, work=str(B), is_rerun=True, nb_t0=NB_T0,
               test_path=str(COMP / 'test.parquet'))
for nm, stx in (('A', st_a), ('B', st_b), ('C', st_c), ('D', st_d)):
    print('[test]', nm, stx['status'], stx.get('device'), stx.get('model_seconds'), stx.get('r1_changed'),
          stx.get('cover_dreams'), stx.get('cover_fwd'), stx.get('cover_glft'), stx.get('mlock'), stx.get('seconds'),
          flush=True)
assert st_a['status'] == 'applied' and st_b['status'] == 'applied' and st_c['status'] == 'applied'
assert st_d['status'].startswith('applied') and st_d['ext']['glft']['status'] == 'ok', st_d.get('ext')
assert sorted(st_c['model_seconds']) == ['dg0', 'dg1'] and 'cover_fwd' not in st_c
assert 150 <= st_c['mlock']['locked'] <= 250, st_c['mlock']
"""
    cells = [mr._code(c1, "w2-t1"), mr._code(c2, "w2-t2"), mr._code(glft_cell(), GLFT_CELL_ID),
             mr._code(head + "\n\n" + body, "w2-t3"), mr._code(c4, "w2-t4")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
    _lint(cells[3]["source"])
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
                "enableTpu": False, "enableInternet": False,
                "datasetDataSources": ["metric/rdkit-2026-3-3-wheel"] + GLFT_PKGS,
                "competitionDataSources": list(meta["competitionDataSources"]),
                "kernelDataSources": [f"{mr.FORK_OWNER}/{mr.FORK_SLUG}"] + HJ_KERNELS + GLFT_KERNELS,
                "modelDataSources": [],
                "categoryIds": []}
    a = ARMS[arm]
    nb = json.loads(write(arm).read_text(encoding="utf-8"))
    assert a["title"].lower().replace(" ", "-") == a["slug"]
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + list(a.get("kernels", HJ_KERNELS)),
            "modelDataSources": [],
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
        if st == "UNKNOWN" and slug in {b["slug"] for b in BANKS.values()}:
            # GetKernelSessionStatus can 429 while ListKernelSessionOutput answers (12-07): a bank kernel's scores
            # file in the output listing means the run finished (bank slugs are pushed once per bank)
            try:
                d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput",
                           {"userName": own, "kernelSlug": slug, "pageSize": 200})
                if "hj_bank_scores.parquet" in {f.get("fileName") for f in d.get("files") or []}:
                    st, msg = "COMPLETE", "(from the output listing; the status call failed)"
            except kc.KaggleError:
                pass
        if st != last:
            kc.say(f"  kernel {own}/{slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            return st
        if time.time() - t0 > a.timeout:
            raise kc.KaggleError(f"kernel {own}/{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, a.poll_s))


KEEP = re.compile(r"^(?:t12/|t12g/|t400/|t400c/)?(submission[^/]*\.csv|hj_[a-z0-9_]*\.(?:json|parquet)|c2[a-z_]*\.(json|csv)|"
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
        for sub in ("t12", "t400", "t400c", "t12g"):
            p = dest / sub / "hj_audit.json"
            if p.is_file():
                au = json.loads(p.read_text())
                kc.say(f"{sub}: status {au.get('status')!r}, device {au.get('device')}, seconds {au.get('seconds')}, "
                       f"model_seconds {au.get('model_seconds')}, r1_changed {au.get('r1_changed')}")
                if au.get("ext"):
                    kc.say(f"{sub} ext: {json.dumps(au['ext'], default=str)[:1500]}")
                ok &= str(au.get("status", "")).startswith("applied")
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
               f"{au.get('cover_fwd')}/{au.get('cover_glft')}, model_seconds {au.get('model_seconds')}, errors "
               f"{au.get('model_errors')}, mlock {au.get('mlock')}")
        if au.get("ext"):
            kc.say(f"hj_audit ext: {json.dumps(au['ext'], default=str)[:1500]}")
        ok &= str(au.get("status", "")).startswith(("applied", "off"))
    else:
        kc.say("FAIL: no hj_audit.json")
        ok = False
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


# --- offline smoke: the built notebook's cells with every scorer stubbed (nothing third-party runs here) ----------

def smoke(arm: str, tmp: Path) -> dict:
    """Execute the arm's W1 GLACIER-ft cell (it only defines functions) and our cell in a fresh namespace on synthetic
    fork outputs, with ``_hj_score`` (DreaMS) and ``_w1_glft_score`` replaced by stubs that keep the real signature
    (checked with inspect): commit path (exercise), scoring rerun (quantile lock, GLACIER-ft on part of the lists, the
    rest DreaMS-only), GLACIER-ft failure in the rerun (= the DreaMS-only output), and the fail-closed paths (no e160
    export, session guard, DreaMS error, GLACIER-ft error in the commit run): submission.csv byte for byte. A
    DreaMS-only arm (no 'glft') runs the commit, rerun and fail-closed paths, with a DreaMS stub that moves the base
    leader to the bottom (rank 1 then changes where 1/12 + W/11 > 1/11 + W/(10 + m) under 'free', fewer under
    'mlock'). HJ_LIB_TAIL arms: library lists reordered with rank 1 kept; HJ_MLOCK_V109 arms: the union lock adds
    lists (a v9 export is stubbed in); SWAP-LAST arms: the swap-b cell sits between ours and the proof cell (not run)."""
    import inspect
    import os
    import random

    import pandas as pd
    a = ARMS[arm]
    gl = bool(a.get("glft"))
    path = OUT_DIR / f"{a['slug']}.ipynb"
    nb = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else build(arm)
    m = nb["metadata"]["hjrrf"]
    src = mr._src(nb["cells"][m["cell_index"]])
    assert nb["cells"][m["cell_index"]].get("id") == CELL_ID
    body, call = src.split("\n# ----- call (generated) -----\n")
    glsrc = mr._src(nb["cells"][m["glft_cell_index"]]) if m.get("glft_cell_index") is not None else None
    assert (glsrc is not None) == gl
    if gl:
        assert m["glft_cell_index"] == m["cell_index"] - 1
    if a.get("post_swap"):   # SWAP-LAST: the swap-b cell right after ours, the proof cell last (sanpier's code: not run)
        assert m["post_swap_cell_index"] == m["cell_index"] + 1 == len(nb["cells"]) - 2
        post = nb["cells"][m["post_swap_cell_index"]]
        assert post.get("id") == POST_SWAP_CELL_ID and mr._src(post) == ms.swap_cell_source("b6")
    assert "000-v66ag-proof.json" in mr._src(nb["cells"][-1])
    cfg = a["cfg"]
    wd, wg = float(cfg["HJ_W"]["dreams"]), float(cfg["HJ_W"].get("glft", 0.0))
    tail_on, union = bool(cfg.get("HJ_LIB_TAIL")), bool(cfg.get("HJ_MLOCK_V109"))
    rng = random.Random(0)
    mids = [f"m_{i:03d}" for i in range(40)]
    lists = {mm: [f"C{'C' * j}N{i}" for j in range(rng.randint(3, 25))] for i, mm in enumerate(mids)}
    lib = {mm: (0.9 if i % 8 == 0 else 0.2) for i, mm in enumerate(mids)}
    covered = {mm for i, mm in enumerate(mids) if i % 3}                 # GLACIER-ft scores two lists in three
    fork = {"_v10_out": {}, "_gl_out": {}}
    for i, mm in enumerate(mids):
        gap = (i % 5) * 0.8
        fork["_v10_out"][mm] = {t: (gap if j == 0 else -0.1 * j) for j, t in enumerate(lists[mm])}
        fork["_gl_out"][mm] = {t: (gap / 2 if j == 0 else -0.2 * j) for j, t in enumerate(lists[mm])}
        if union:   # v9 on rank 1 on the even lists (v10 always is): the union lock adds some of those
            fork.setdefault("_v9_out", {})[mm] = {t: (1.0 if j == (i % 2) else -0.3 * j) for j, t in enumerate(lists[mm])}
    tail = {mm for mm in mids if tail_on and lib[mm] >= 0.825 and 2 <= len(lists[mm]) <= 25}
    calls = []

    def dreams(ls, test_path, cfg, deadline, work, st):
        used = sorted({str(nm) for _, names in cfg["HJ_FAMILIES"] for nm in names if str(nm)[:2] in ("dg", "fw")})
        out = {k: {} for k in used}
        for mm, c in ls.items():
            for dk in out.values():
                if not gl:   # DreaMS-only arm: base 2 first, the base leader last, base 3 next to last
                    dk[mm] = {t: (5.0 if j == 1 else -1000.0 if j == 0 else -50.0 if j == 2 else -float(j))
                              for j, t in enumerate(c)}
                    continue
                # DreaMS: base 2 first, base 3 second, the base leader third, base 5 fourth,
                # base 4 last (a lower-rank swap on lists of 7 or more: the DreaMS-only output differs from the input)
                dk[mm] = {t: (5.0 if j == 1 else 1.0 if j == 2 else 0.5 if j == 0 else 0.3 if j == 4
                              else -100.0 if j == 3 else -float(j)) for j, t in enumerate(c)}
        st["scored_lists"] = {k: len(v) for k, v in out.items()}
        st["model_seconds"] = {k: 0.0 for k in out}
        st["device"] = "cpu"
        return out

    def glft_ok(cands_by_mid, test_df, root="/kaggle/working", budget_s=900.0, device="cuda", nb_t0=None,
                is_rerun=False, which=("gl_ft0", "gl_ft")):
        calls.append({"n": len(cands_by_mid), "budget_s": budget_s, "which": tuple(which), "device": device})
        out = {t: {mm: ({t2: (4.0 if j == 1 else -float(j)) for j, t2 in enumerate(c)} if mm in covered
                        else {t2: None for t2 in c}) for mm, c in cands_by_mid.items()} for t in which}
        out["meta"] = {"stub": True}
        return out

    def glft_err(*args, **kw):
        raise RuntimeError("stub: GLACIER-ft failed")

    def setup(d: Path) -> bytes:
        d.mkdir(parents=True, exist_ok=True)
        sub = pd.DataFrame({"molecule_id": mids, "smiles": [";".join(lists[mm]) for mm in mids]})
        sub.to_csv(d / "submission.csv", index=False)
        pd.DataFrame({"molecule_id": mids, "library_max": [lib[mm] for mm in mids]}).to_parquet(
            d / "frozen_candidate_evidence.parquet", index=False)
        pd.DataFrame({"molecule_id": mids}).to_parquet(d / "test.parquet", index=False)
        return (d / "submission.csv").read_bytes()

    def run(d: Path, rerun: bool, state, nb_t0, score=dreams, glft=glft_ok, families=None):
        g = {"__name__": "w2_smoke", "ROOT": d, "IS_RERUN": rerun, "LIB_MAX": {}, "NB_T0": nb_t0, "COMP": d,
             "_C2_E160_STATE": state}
        if glsrc is not None:
            exec(compile(glsrc, GLFT_CELL_ID, "exec"), g)  # noqa: S102 - W1's cell: defines functions only
            real = g["_w1_glft_score"]
            inspect.signature(real).bind({}, None, root=str(d), budget_s=1.0, device="cpu", nb_t0=0.0,
                                         is_rerun=True, which=("gl_ft0", "gl_ft"))
            assert set(GLFT_CKPTS) <= set(real.__globals__["CKPTS"]), "W1 checkpoint tags"
            assert {k: tuple(v) for k, v in real.__globals__["CKPTS"].items()} == GLFT_CKPTS
            g["_w1_glft_score"] = glft
        exec(compile(body, CELL_ID, "exec"), g)  # noqa: S102 - our generated cell (scripts/hj_cell.py)
        g["_hj_score"] = score
        if families is not None:
            g["HJ_FAMILIES"] = families
        old = os.environ.pop("KAGGLE_IS_COMPETITION_RERUN", None)
        try:
            exec(compile(call, CELL_ID + "-call", "exec"), g)  # noqa: S102
        finally:
            if old is not None:
                os.environ["KAGGLE_IS_COMPETITION_RERUN"] = old
        return g["HJ_STATE"]

    rep = {}
    n_open = sum(1 for mm in mids if lib[mm] < 0.825 and 2 <= len(lists[mm]) <= 25)
    d = tmp / "commit"
    setup(d)
    st = run(d, False, fork, time.time())
    assert st["status"] == "applied" and st["exercise"] and st["n_eligible"] == len(mids), st
    if gl:
        assert st["ext"]["glft"]["status"] == "ok" and calls[-1]["which"] == ("gl_ft0", "gl_ft"), st.get("ext")
    else:
        assert not st.get("ext") and not calls, st.get("ext")
    rep["commit"] = {k: st.get(k) for k in ("status", "n_eligible", "r1_changed", "ext")}
    d = tmp / "rerun"
    before = setup(d)
    st = run(d, True, fork, time.time())
    assert st["status"] == "applied" and not st["exercise"] and st["n_eligible"] == n_open, st
    assert st["mlock"]["q"] == 0.5 and 0 < st["mlock"]["locked"] < n_open
    assert st["W"] == cfg["HJ_W"], st["W"]
    assert st["cover_dreams"] == 1.0 and "cover_fwd" not in st
    n_cov = sum(1 for mm in covered if lib[mm] < 0.825)
    if tail_on:
        assert st["lib_tail"]["lists"] == len(tail) > 0 and st["lib_tail"]["reordered"] > 0, st.get("lib_tail")
    else:
        assert "lib_tail" not in st
    assert (st["mlock"].get("v109_only", 0) > 0) == union, st["mlock"]
    if gl:
        n_sc = n_cov + sum(1 for mm in covered if mm in tail)
        assert st["ext"]["glft"]["scored_lists"] == {"gf0": n_sc, "gf1": n_sc}, st["ext"]
        assert abs(st["cover_glft"] - round(n_cov / n_open, 3)) < 1e-9
        assert 0 < calls[-1]["budget_s"] <= 750.0 and calls[-1]["device"] == "cpu"
    else:
        assert not st.get("ext") and "cover_glft" not in st and not calls
    out = pd.read_csv(d / "submission.csv", dtype=str, keep_default_na=False)
    assert (d / "submission_pre_hj.csv").read_bytes() == before
    assert out.equals(pd.read_csv(d / "submission_hj_mlock.csv", dtype=str, keep_default_na=False))
    for mm, b in zip(out.molecule_id, out.smiles):
        assert sorted(b.split(";")) == sorted(lists[mm])
        if lib[mm] >= 0.825:   # library lists: untouched, or (LIB-TAIL) rank 1 kept
            assert (b.split(";")[0] == lists[mm][0]) if mm in tail else b == ";".join(lists[mm])
    rep["rerun"] = {k: st.get(k) for k in ("status", "n_eligible", "n_lib", "r1_changed", "mlock", "cover_dreams",
                                           "cover_glft", "lib_tail") if k in st}
    if not gl:
        # DreaMS-only, W w: base 2 (1/12 + w/11) passes the leader ranked last of m by DreaMS (1/11 + w/(10 + m))
        # (W 0.5: m >= 4; W 0.25: m >= 7); 'mlock' keeps rank 1 on the locked lists
        n4 = sum(1 for mm in mids if lib[mm] < 0.825 and 2 <= len(lists[mm]) <= 25
                 and 1 / 12 + wd / 11 > 1 / 11 + wd / (10 + len(lists[mm])))
        r1 = st["r1_changed"]
        assert r1["free"] == n4 > 0 and 0 < r1["mlock"] < r1["free"], (r1, n4)
        for name, state, t0, score in (("no_export", None, time.time(), dreams),
                                       ("session_guard", fork, 0.0, dreams),
                                       ("dreams_error", fork, time.time(), lambda *x: 1 / 0)):
            d = tmp / name
            before = setup(d)
            st = run(d, True, state, t0, score)
            assert st["status"].startswith("kept"), (name, st["status"])
            assert (d / "submission.csv").read_bytes() == before, name
            rep[name] = st["status"]
        return rep
    # W 0.5 / 0.5: the base runner-up, first in both families, passes a leader ranked 3rd by DreaMS and 2nd by
    # GLACIER-ft (1/12 + 0.5/11 + 0.5/11 = 0.1742 > 1/11 + 0.5/13 + 0.5/12 = 0.1710); DreaMS alone does not
    # (0.1288 < 0.1294), so rank 1 changes exactly on the GLACIER-ft lists (free policy); at W 0.25 / 0.25 nowhere
    flip_cov = 1 / 12 + wd / 11 + wg / 11 > 1 / 11 + wd / 13 + wg / 12
    flip_unc = 1 / 12 + wd / 11 > 1 / 11 + wd / 13
    n_exp = sum((flip_cov if mm in covered else flip_unc) for mm in mids if lib[mm] < 0.825)
    r1_free = st["r1_changed"]["free"]
    assert r1_free == n_exp, (r1_free, n_exp)
    # GLACIER-ft failing in the rerun: the family drops, every list = the DreaMS-only output
    d = tmp / "glft_error"
    setup(d)
    st_e = run(d, True, fork, time.time(), glft=glft_err)
    d0 = tmp / "dreams_only"
    setup(d0)
    st_0 = run(d0, True, fork, time.time(), families=(("dreams", ("dg0", "dg1")),))
    assert st_e["ext"]["glft"]["status"].startswith("failed") and st_e["cover_glft"] == 0.0, st_e
    assert (d / "submission.csv").read_bytes() == (d0 / "submission.csv").read_bytes()
    assert st_e["status"] == st_0["status"] == "applied" and st_e["reordered"]["mlock"] > 0
    rep["glft_error"] = {"status": st_e["status"], "ext": st_e["ext"]["glft"]["status"],
                         "equals_dreams_only": True, "r1_changed": st_e["r1_changed"]}
    for name, state, t0, score, gl, rerun in (
            ("no_export", None, time.time(), dreams, glft_ok, True),
            ("session_guard", fork, 0.0, dreams, glft_ok, True),
            ("dreams_error", fork, time.time(), lambda *x: 1 / 0, glft_ok, True)):
        d = tmp / name
        before = setup(d)
        st = run(d, rerun, state, t0, score, gl)
        assert st["status"].startswith("kept"), (name, st["status"])
        assert (d / "submission.csv").read_bytes() == before, name
        rep[name] = st["status"]
    d = tmp / "commit_glft_error"
    before = setup(d)
    try:
        run(d, False, fork, time.time(), glft=glft_err)
        raise AssertionError("the commit run must raise when GLACIER-ft fails")
    except RuntimeError:
        pass
    assert (d / "submission.csv").read_bytes() == before
    rep["commit_glft_error"] = "raised, file kept"
    return rep


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "wait", "status", "fetch", "check", "smoke"))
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
        for arm in (x for x in ARMS.values() if not x.get("fixed")):
            arm["cfg"]["HJ_W"] = {"dreams": wd, "fwd": wf} if wf > 0 else {"dreams": wd}
            arm["cfg"]["HJ_FAMILIES"] = fams
    if a.mlock_thr is not None:
        for arm in (x for x in ARMS.values() if not x.get("fixed")):
            arm["cfg"]["HJ_MLOCK_THR"] = float(a.mlock_thr)
    if a.mlock_q is not None:
        if not 0.0 <= a.mlock_q <= 1.0:
            p.error("--mlock-q must be in [0, 1]")
        for arm in (x for x in ARMS.values() if not x.get("fixed")):
            arm["cfg"]["HJ_MLOCK_Q"] = float(a.mlock_q)
    cfg_m = ARMS["hjrrf-m"]["cfg"]
    if (a.arm == "hjrrf-m" and cfg_m.get("HJ_MLOCK_THR") is None and cfg_m.get("HJ_MLOCK_Q") is None
            and a.cmd in ("notebook", "push")):
        p.error("--arm hjrrf-m needs --mlock-q (preferred) or --mlock-thr")
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    if a.cmd == "smoke":
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            rep = smoke(a.arm, Path(td))
        kc.say("smoke OK " + json.dumps(rep, default=str)[:3000])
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
