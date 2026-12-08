"""W19 fast commit: src-free board notebooks whose commit run ends COMPLETE in a few minutes.

Problem. The 0.527 lineage has ``COMMIT_MODE`` in cell 1: 'smoke' (the commit run ranks 12 visible molecules, about
45 GPU min) or 'fast'. Cell 2 sets ``IS_RERUN = KAGGLE_IS_COMPETITION_RERUN or md5(sorted test ids) != visible hash``
and ``RUN_PIPELINE = IS_RERUN or COMMIT_MODE != 'fast'``. In a fast commit, cell 9 (packed "Upstream V66AG code
cell 8") runs Stage 0 (``materialise_sources``), skips the pipeline, copies the sample file and raises SystemExit, so
the commit ends in ERROR and the version cannot be submitted.

Patch (two edits, nothing else changes):

1. cell 1: ``COMMIT_MODE = 'fast'`` (was 'smoke'); the line's comment says so.
2. one new code cell ``w19-fast-gate`` right before cell 9. Its whole body is ``if not RUN_PIPELINE:``. In a fast
   commit (IS_RERUN false) it runs cell 9's pipeline-free commit work (Stage 0: pinned sources and their sha256 pins,
   neural bundle, official RDKit wheel), writes a placeholder submission.csv (the sample's ids in its order, 25
   distinct dummy guesses each: methane to pentacosane), checks it, and appends an IPython *cleanup* input
   transformer that turns every later cell into a comment, so no later cell (cell 9 included) executes and the commit
   ends COMPLETE. The cleanup transformers run before IPython's magic and escape handling, so a later cell magic is
   skipped as cleanly as plain code. Without IPython it does nothing and cell 9 behaves as upstream.

The scoring rerun (IS_RERUN true) and a smoke commit have RUN_PIPELINE true: the gate does nothing, no transformer is
registered, every later cell runs exactly as in the parent and its errors raise as before. ``COMMIT_MODE`` is named on
eight code lines over all decoded layers (``COMMIT_READS``): its assignment, ``RUN_PIPELINE = IS_RERUN or ...``, five
upstream guards ``not IS_RERUN and ... COMMIT_MODE == 'fast'`` (cells 9, 14, 15, 16, 19) and the gate's own assert;
every read is short-circuited by IS_RERUN, so the value is inert in the rerun. The frozen inner notebook (FROZEN_B64)
has its own IS_RERUN and never reads COMMIT_MODE.

Arms (private, GPU T4, internet off, the fork's Docker image, data sources and kernel sources)::

    swap-fix-b-src0     casmi26-0527-swap-fix-b-src0     final 1: swap + fix + swap-b (make_hjrrf base 'swap-b-fix')
    swap-fix-nlc-src0   casmi26-0527-swap-fix-nlc-src0   final 2: swap + fix + NLC (NLC cell of casmi26-0527-nlc-swap
                                                         v1, placed right before the swap cell as in nlc-swap:
                                                         STRAT -> NLC -> swap -> W10 dedup -> proof)
    swap-fix-src0-fast  casmi26-0527-swap-fix-src0-fast  reference: make_src0's swap-fix-src0 + the fast patch (own
                                                         slug: make_src0 owns casmi26-0527-swap-fix-src0, its smoke twin)
    swap-fix-b15-src0   casmi26-0527-swap-fix-b15-src0   G4: final 1 with swap-b's arm-b cap 10 -> 15 (one line of the
                                                         swap-b cell; docs/G4_RERUN_COMPUTE.md)
    swap-fix-nlc-b15-src0  casmi26-0527-swap-fix-nlc-b15-src0  G4: final 2 with the swap-b cell (arm b cap 15) in place
                                                         of its arm-a swap cell (STRAT -> NLC -> swap-b -> dedup)

All three apply make_src0.apply_src0 (W18), so ``make_src0.py check`` must print CHECK OK. ``rerun_report`` proves
that every cell equals a cell of a smoke-validated parent (casmi26-0527-swap-fix v1, casmi26-0527-swap-b v1,
casmi26-0527-nlc-swap v1), except the three src0 cells (equal to W18's swap-fix-src0), the COMMIT_MODE line and the
gate. CPU check: ``cpu-push`` saves the exact notebook under an own non-casmi slug (w19-fast-cpu-*) with no
accelerator, so the fast path is proven without GPU quota.

Commands::

    python scripts/make_fast.py notebook --arm ARM|all
    python scripts/make_fast.py smoke --arm ARM|all          # rerun_report + src0 scan + local gate run (stubs)
    python scripts/make_fast.py cpu-push --arm ARM|all       # CPU copy, no GPU lease
    python scripts/make_fast.py cpu-wait --arm ARM [--fetch]
    python scripts/make_fast.py push --arm ARM [--wait --fetch] [--min-gpu-h 0.25]   # GPU fast commit
    python scripts/make_fast.py wait|fetch --arm ARM [--version-tag v1]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import re
import sys
import time
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fix as mf  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "fast"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "w19-fast"
TAG = "ours (W19 fast commit, scripts/make_fast.py)"

FIX_V1 = ROOT / "dist" / "kaggle" / "fix" / "casmi26-0527-swap-fix.ipynb"        # pushed as casmi26-0527-swap-fix v1
SWAPB_V1 = ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-swap-b.ipynb"       # ... casmi26-0527-swap-b v1
NLCSWAP_V1 = ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-nlc-swap.ipynb"   # ... casmi26-0527-nlc-swap v1
SRC0_REF = ROOT / "dist" / "kaggle" / "src0" / "casmi26-0527-swap-fix-src0.ipynb"  # W18's build (never pushed)

ARMS = {
    "swap-fix-b-src0": {"slug": "casmi26-0527-swap-fix-b-src0", "title": "CASMI26 0527 swap fix b src0",
                        "base": "swap-b-fix", "cpu_slug": "w19-fast-cpu-b", "cpu_title": "W19 fast cpu b",
                        "config": "swap_fix_1234_swapb_src0",
                        "message": "0527 swap + bug-fix bundle + swap-b (arm b 6-of-6, cap 10), src0 (no PubChem "
                                   "source-group column); fast commit"},
    "swap-fix-nlc-src0": {"slug": "casmi26-0527-swap-fix-nlc-src0", "title": "CASMI26 0527 swap fix nlc src0",
                          "base": "swap-fix-nlc", "cpu_slug": "w19-fast-cpu-nlc", "cpu_title": "W19 fast cpu nlc",
                          "config": "swap_fix_1234_nlc_src0",
                          "message": "0527 swap + bug-fix bundle + NLC weak-tail rerank (rank 1 locked), src0 (no "
                                     "PubChem source-group column); fast commit"},
    "swap-fix-nlc-glft-src0": {"slug": "casmi26-0527-swap-fix-nlc-glft-src0",
                               "title": "CASMI26 0527 swap fix nlc glft src0", "base": "swap-fix-nlc", "glft": "ft0",
                               "cpu_slug": "w19-fast-cpu-glft", "cpu_title": "W19 fast cpu glft",
                               "config": "swap_fix_1234_nlc_glft0_src0",
                               "message": "0527 swap + bug-fix bundle + NLC + GLACIER timsTOF fine-tune (fold-0 file) as "
                                          "the e160 drop-in, src0 (no PubChem source-group column); fast commit"},
    "swap-fix-src0-fast": {"slug": "casmi26-0527-swap-fix-src0-fast", "title": "CASMI26 0527 swap fix src0 fast",
                           "base": "swap-fix", "cpu_slug": "w19-fast-cpu-plain", "cpu_title": "W19 fast cpu plain",
                           "config": "swap_fix_1234_src0",
                           "message": "0527 swap + bug-fix bundle, src0 (no PubChem source-group column); fast commit "
                                      "(reference for the src0 cost)"},
    # G4 (docs/G4_RERUN_COMPUTE.md): the one cap that binds on both banks, swap-b's arm-b cap, lifted 10 -> 15
    "swap-fix-b15-src0": {"slug": "casmi26-0527-swap-fix-b15-src0", "title": "CASMI26 0527 swap fix b15 src0",
                          "base": "swap-b-fix", "b_cap": 15, "cpu_slug": "g4-fast-cpu-b15",
                          "cpu_title": "G4 fast cpu b15", "config": "swap_fix_1234_swapb15_src0",
                          "message": "final 1 with swap-b's arm-b cap 10 -> 15 (6-of-6 unchanged): 0527 swap + bug-fix "
                                     "bundle + swap-b, src0; fast commit"},
    "swap-fix-nlc-b15-src0": {"slug": "casmi26-0527-swap-fix-nlc-b15-src0",
                              "title": "CASMI26 0527 swap fix nlc b15 src0", "base": "swap-b-fix-nlc", "b_cap": 15,
                              "cpu_slug": "g4-fast-cpu-nlcb15", "cpu_title": "G4 fast cpu nlcb15",
                              "config": "swap_fix_1234_nlc_swapb15_src0",
                              "message": "final 2 with the swap-b cell (arm a cap 15, arm b 6-of-6 cap 15) in place of "
                                         "the arm-a swap: 0527 swap + bug-fix bundle + NLC + swap-b, src0; fast commit"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}

CONFIG_ID = "cfb27552"
SRC0_IDS = ("c802e720", "3d46a71b", "035e4aed")   # pinned sources (FROZEN_B64), DocPrior, e160
SWAP_ID, NLC_ID, DEDUP_ID = "c2-swap", "nlc-rerank", "w10-dedup"
GATE_ID = "w19-fast-gate"
GLFT_ID, GLFT_AUDIT_ID, E160_ID = "w1-glft", "w1-glft-audit", "035e4aed"
GLFT_W1 = ROOT / "dist" / "kaggle" / "glft" / "casmi26-0527-swap-glft.ipynb"   # W1's arm (fold-1 file; never pushed)
GATE_ANCHOR = "PIPELINE_DONE = run_public_pipeline()"      # cell 9 (packed): the first pipeline call
EXIT_LINE = "    raise SystemExit('fast commit: sample file written, the scoring rerun runs every stage')"
MODE_OLD = "COMMIT_MODE = 'smoke'         # 'smoke': the commit run ranks 12 visible molecules and draws every figure\n"
MODE_NEW = ("COMMIT_MODE = 'fast'          # ours (W19, scripts/make_fast.py): was 'smoke'; the gate cell before cell 9 "
            "ends the commit COMPLETE. 'smoke': the commit run ranks 12 visible molecules and draws every figure\n")
COMMIT_READS = (   # every line over all decoded layers that names COMMIT_MODE (rerun: each short-circuits on IS_RERUN)
    "COMMIT_MODE = 'fast'",
    "RUN_PIPELINE = IS_RERUN or COMMIT_MODE != 'fast'",
    "if not PIPELINE_DONE and not IS_RERUN and COMMIT_MODE == 'fast':",
    "assert not IS_RERUN and COMMIT_MODE == 'fast', (IS_RERUN, COMMIT_MODE)",   # the gate, inside 'if not RUN_PIPELINE'
    "if not globals().get('PIPELINE_DONE') and not globals().get('IS_RERUN') and globals().get('COMMIT_MODE') == 'fast':",
    'if not globals().get("PIPELINE_DONE") and not globals().get("IS_RERUN") and globals().get("COMMIT_MODE") == "fast":',
)
DUMMY = ";".join("C" * k for k in range(1, 26))   # methane .. pentacosane: 25 distinct structures (metric keys)
B_CAP_OLD = "C2_CAPS = {'a': 15, 'b': 10, 'c': 25}   # ours (swap-b): per-arm caps\n"   # swap-b v1's cap line
B_CAP_NEW = ("C2_CAPS = {'a': 15, 'b': __B__, 'c': 25}   # ours (swap-b): per-arm caps; G4 (scripts/make_fast.py): arm b "
             "cap 10 -> __B__, the cap binds on both banks (docs/G4_RERUN_COMPUTE.md)\n")
SWAPB_BASES = ("swap-b-fix", "swap-b-fix-nlc")     # the swap cell is swap-b v1's
NLC_BASES = ("swap-fix-nlc", "swap-b-fix-nlc")     # the NLC cell of nlc-swap v1 right before the swap cell

GATE_CELL = r'''
# ===== ours (W19 fast commit, scripts/make_fast.py): the fast-commit gate =====
# A commit with COMMIT_MODE = 'fast' (cell 1) on the visible test has IS_RERUN false, so RUN_PIPELINE is false. The
# next cell would then copy the sample file and raise SystemExit, which ends the commit in ERROR (no version that can
# be submitted). In that case only, this cell does the next cell's pipeline-free commit work (Stage 0: the pinned
# sources and their sha256 pins, the neural bundle, the official RDKit wheel), writes a placeholder submission.csv
# (the sample's ids in order, 25 distinct dummy guesses each), checks it, and appends an IPython cleanup input
# transformer that turns every later cell into a comment: nothing after this cell executes and the commit ends
# COMPLETE. Cleanup transformers run before magic and escape handling, so later cell magics are skipped too.
# The scoring rerun (IS_RERUN true) and a smoke commit have RUN_PIPELINE true and skip this whole block: nothing is
# registered, every later cell runs exactly as in the parent notebook, and its errors raise as before.
if not RUN_PIPELINE:
    assert not IS_RERUN and COMMIT_MODE == 'fast', (IS_RERUN, COMMIT_MODE)
    try:
        _w19_cleanup = get_ipython().input_transformers_cleanup
    except (NameError, AttributeError):
        _w19_cleanup = None
    if _w19_cleanup is None:
        print('[w19] fast commit: no IPython input transformers; the next cell keeps the upstream fast path', flush=True)
    else:
        BUNDLE = materialise_sources()
        _w19_cols = list(pd.read_csv(COMP / 'sample_submission.csv', dtype=str, nrows=0).columns)
        assert _w19_cols == ['molecule_id', 'smiles'], _w19_cols
        _w19_guess = ';'.join('C' * _w19_k for _w19_k in range(1, 26))   # methane .. pentacosane
        pd.DataFrame({'molecule_id': SAMPLE_IDS, 'smiles': _w19_guess}).to_csv(ROOT / 'submission.csv', index=False)
        _w19_sub = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
        assert list(_w19_sub.columns) == _w19_cols and _w19_sub.molecule_id.tolist() == list(SAMPLE_IDS)
        assert len(_w19_sub) == len(set(SAMPLE_IDS)) > 0, 'sample ids missing or repeated'
        assert all(len(set(_w19_s.split(';'))) == 25 and all(_w19_s.split(';')) for _w19_s in _w19_sub.smiles)
        _w19_sha = hashlib.sha256((ROOT / 'submission.csv').read_bytes()).hexdigest()

        def _w19_skip_cell(lines):
            return ['# W19 fast commit: this cell is skipped in the commit run (the scoring rerun runs it)\n']

        _w19_cleanup.append(_w19_skip_cell)
        print(f'[w19] fast commit: Stage 0 ok (pipeline source sha256 {FROZEN_SHA256[:16]}, {len(MODULES)} modules, '
              f'bundle {Path(BUNDLE).name}); submission.csv placeholder {len(_w19_sub)} rows x 25 guesses, '
              f'sha256 {_w19_sha[:16]}; every later cell is skipped; the scoring rerun runs every stage', flush=True)
'''


# --- build ---------------------------------------------------------------------------------------------------------

def _src(c: dict) -> str:
    return mr._src(c)


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _byid(nb: dict) -> dict[str, dict]:
    out = {}
    for c in nb["cells"]:
        assert c.get("id") not in out, c.get("id")
        out[c.get("id")] = c
    return out


def nlc_cell() -> dict:
    """The NLC cell of casmi26-0527-nlc-swap v1, byte for byte (rebuilt with make_swap, checked against dist/)."""
    import make_swap as ms
    nb = ms.build("nlc-swap")
    (cell,) = [c for c in nb["cells"] if c.get("id") == NLC_ID]
    if NLCSWAP_V1.is_file():
        assert _src(cell) == _src(_byid(_load(NLCSWAP_V1))[NLC_ID]), "NLC cell differs from casmi26-0527-nlc-swap v1"
    return mr._code(_src(cell), NLC_ID)


def base_notebook(kind: str) -> dict:
    """The src0 notebook the fast patch goes on (each parent is rebuilt by its own builder and checked against the
    notebook that was pushed)."""
    if kind == "swap-fix":
        nb = m0.build("swap-fix-src0")   # make_fix.build('fix') checked against casmi26-0527-swap-fix v1, then src0
        if SRC0_REF.is_file():
            sig = lambda n: [(_src(c), c.get("id"), c["cell_type"]) for c in n["cells"]]  # noqa: E731
            assert sig(nb) == sig(_load(SRC0_REF)), "make_src0 no longer reproduces dist/kaggle/src0 swap-fix-src0"
        return nb
    if kind in ("swap-b-fix", "swap-b-fix-nlc"):
        import make_hjrrf as mh
        nb, _, _ = mh.base_notebook("swap-b-fix")   # make_fix.apply_fixes(make_swap.build('swap-b'), (1, 2, 3, 4))
        if kind == "swap-b-fix-nlc":   # G4: final 2's NLC cell at final 2's place, before the swap-b cell
            nb = json.loads(json.dumps(nb))
            ids = [c.get("id") for c in nb["cells"]]
            nb["cells"].insert(ids.index(SWAP_ID), nlc_cell())   # STRAT -> NLC -> swap -> dedup -> proof
        return m0.apply_src0(nb)
    assert kind == "swap-fix-nlc", kind
    nb = m0.parent_notebook("swap-fix-src0")   # = casmi26-0527-swap-fix v1 (rebuild-checked)
    nb = json.loads(json.dumps(nb))
    ids = [c.get("id") for c in nb["cells"]]
    nb["cells"].insert(ids.index(SWAP_ID), nlc_cell())   # STRAT -> NLC -> swap -> dedup -> proof
    return m0.apply_src0(nb)


GLFT_CHECK_ID = "w19-glft-check"
GLFT_CHECK = r'''
# ===== ours (W19 fast commit, scripts/make_fast.py): GL-ft preflight =====
# Fast commit only (inert when RUN_PIPELINE: the scoring rerun and a smoke commit skip it). The checks that W1's GL-ft
# setup cell (right before the e160 cell) makes, read-only (no sys.path change, no gl_fuse import), so the fast commit
# shows on Kaggle that the checkpoint __FILE__ (kernel output __KERNEL__) is mounted with the pinned sha256 and
# ckpt/glacier.pt's architecture, and that the runner takes --ckpt. Any failure raises: the fast commit ends ERROR.
if not RUN_PIPELINE:
    import hashlib as _w19g_hl
    _w19g_inp = Path('/kaggle/input')
    _w19g_ck = sorted(_w19g_inp.rglob('__FILE__'), key=lambda p: len(str(p)))
    _w19g_rn = sorted([p for p in _w19g_inp.rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))
    assert _w19g_ck and _w19g_rn, ('GL-ft preflight: checkpoint / runner not mounted', len(_w19g_ck), len(_w19g_rn))
    _w19g_pkg = _w19g_rn[0].parent                     # W1's rule (= the e160 cell's _gl_pkg)
    assert _w19g_pkg.name == 'casmi26-glacier', ('GL-ft preflight: the e160 rule picks another package', str(_w19g_pkg))
    _w19g_h = _w19g_hl.sha256()
    with open(_w19g_ck[0], 'rb') as _w19g_fh:
        for _w19g_b in iter(lambda: _w19g_fh.read(1 << 22), b''):
            _w19g_h.update(_w19g_b)
    assert _w19g_h.hexdigest() == '__SHA__', ('GL-ft preflight: sha256', _w19g_h.hexdigest())
    _w19g_rt = (_w19g_pkg / 'gl_runner.py').read_text()
    _w19g_ft = (_w19g_pkg / 'gl_fuse.py').read_text()
    assert "add_argument('--ckpt'" in _w19g_rt and 'def run_gl(' in _w19g_ft and 'extra_args' in _w19g_ft, 'GL-ft preflight: runner'
    import torch as _w19g_torch
    _w19g_a = _w19g_torch.load(str(_w19g_pkg / 'ckpt' / 'glacier.pt'), map_location='cpu', weights_only=True)
    _w19g_c = _w19g_torch.load(str(_w19g_ck[0]), map_location='cpu', weights_only=True)
    _w19g_hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    _w19g_sh = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
    assert _w19g_hp(_w19g_a) == _w19g_hp(_w19g_c) and _w19g_sh(_w19g_a) == _w19g_sh(_w19g_c), 'GL-ft preflight: architecture'
    _w19g_n = sum(1 for k, v in _w19g_a['state_dict'].items() if not _w19g_torch.equal(v, _w19g_c['state_dict'][k]))
    assert _w19g_n > 0, 'GL-ft preflight: same weights as stock'
    print(f'[w19] GL-ft preflight ok: {_w19g_ck[0]} sha256 {_w19g_h.hexdigest()[:16]}, pkg {_w19g_pkg} '
          f'(of {len(_w19g_rn)} glacier gl_runner.py), '
          f'{len(_w19g_c["state_dict"])} tensors, {_w19g_n} differ from ckpt/glacier.pt', flush=True)
    del _w19g_a, _w19g_c
'''


def _ck(ckpt: str) -> dict:
    import make_glft as mg
    return mg.CKPTS[ckpt]


def _fill(text: str, ckpt: str) -> str:
    ck = _ck(ckpt)
    out = text.replace("__SHA__", ck["sha256"]).replace("__FILE__", ck["file"]).replace("__KERNEL__", ck["kernel"])
    compile(out, "glft", "exec")
    assert not re.search(r"__(SHA|FILE|KERNEL)__", out), "placeholder left"
    return out


def glft_cells(ckpt: str = "ft0") -> tuple[dict, dict, dict]:
    """W1's two GL-ft cells (scripts/make_glft.py arm glft) for checkpoint ``ckpt`` (the setup cell wraps
    gl_fuse.run_gl so that the e160 cell's GLACIER calls pass --ckpt, fail-closed, and raises in a commit run if it
    does not apply; the audit cell reads files only) and our read-only preflight for the fast commit."""
    import make_glft as mg
    return (mg._code(_fill(mg.GLFT_CELL, ckpt), GLFT_ID), mg._code(mg.GLFT_POST, GLFT_AUDIT_ID),
            mr._code(_fill(GLFT_CHECK, ckpt), GLFT_CHECK_ID))


def add_glft(nb: dict, ckpt: str = "ft0") -> dict:
    """The GL-ft drop-in at W1's places (setup cell right before the e160 cell, audit cell right after it) plus the
    preflight right before cell 9 (the fast commit's last cells). Never with swap-b: arm b's 6-of-6 gate reads the
    GLACIER scores (docs/W20_DROPIN_PARITY.md 3.4)."""
    out = json.loads(json.dumps(nb))
    ids = [c.get("id") for c in out["cells"]]
    assert GLFT_ID not in ids and ids.count(E160_ID) == 1
    setup, audit, check = glft_cells(ckpt)
    k = ids.index(E160_ID)
    out["cells"][k:k + 1] = [setup, out["cells"][k], audit]
    out["cells"].insert(gate_index(out), check)
    return out


def gate_index(nb: dict) -> int:
    i = mf._one(nb, GATE_ANCHOR, packed=True)
    body = mf.unpack_v66ag(_src(nb["cells"][i]))
    assert body.count(EXIT_LINE) == 1 and body.index(GATE_ANCHOR) < body.index(EXIT_LINE), "cell 9 fast exit moved"
    assert not mf._cells_with(nb, "run_public_pipeline()", packed=False), "a plain cell calls the pipeline"
    return i


def add_fast_gate(nb: dict) -> dict:
    """COMMIT_MODE 'fast' in the config cell and the gate cell right before cell 9; nothing else changes."""
    out = json.loads(json.dumps(nb))
    (ic,) = [i for i, c in enumerate(out["cells"]) if c.get("id") == CONFIG_ID]
    s = _src(out["cells"][ic])
    assert s.count(MODE_OLD) == 1 and s.count("COMMIT_MODE") == 1, "config cell anchor"
    out["cells"][ic]["source"] = s.replace(MODE_OLD, MODE_NEW)
    ig = gate_index(out)
    out["cells"].insert(ig, mr._code(GATE_CELL, GATE_ID))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    return out


def b_cap_text(swap_src: str, cap: int) -> str:
    """swap-b v1's swap cell with arm b's cap set to ``cap`` (one line; every other byte unchanged)."""
    assert swap_src.count(B_CAP_OLD) == 1 and swap_src.count("C2_CAPS = ") == 1, "swap-b cap line anchor"
    assert isinstance(cap, int) and 10 < cap <= 25, cap
    return swap_src.replace(B_CAP_OLD, B_CAP_NEW.replace("__B__", str(cap)))


def set_b_cap(nb: dict, cap: int) -> dict:
    """G4: the swap-b cell's arm-b cap 10 -> ``cap`` (arm a 15, the 6-of-6 gate, library guard, session guards and the
    margin order unchanged)."""
    out = json.loads(json.dumps(nb))
    (k,) = [i for i, c in enumerate(out["cells"]) if c.get("id") == SWAP_ID]
    out["cells"][k]["source"] = b_cap_text(_src(out["cells"][k]), cap)
    compile(_src(out["cells"][k]), SWAP_ID, "exec")
    return out


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb = base_notebook(a["base"])
    if a.get("b_cap"):
        assert a["base"] in SWAPB_BASES, "the arm-b cap lives in the swap-b cell"
        nb = set_b_cap(nb, a["b_cap"])
    if a.get("glft"):
        assert a["base"] not in SWAPB_BASES, "GL-ft stays out of swap-b stacks"
        nb = add_glft(nb, a["glft"])
    nb = add_fast_gate(nb)
    nb["metadata"]["w19_fast"] = {"arm": arm, "slug": a["slug"], "base": a["base"], "gate_cell": GATE_ID,
                                  "gate_index": [c.get("id") for c in nb["cells"]].index(GATE_ID),
                                  "gate_sha16": hashlib.sha256(GATE_CELL.strip("\n").encode()).hexdigest()[:16],
                                  "commit_mode": "fast", "glft": a.get("glft"), "git": mr._git_commit()}
    if a.get("b_cap"):
        nb["metadata"]["w19_fast"]["b_cap"] = a["b_cap"]
    return nb


def write(arm: str) -> Path:
    nb = build(arm)
    for t in (GATE_CELL, MODE_NEW):
        for bad in ("—", "/home/", "/root/"):
            assert bad not in t, bad
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(path)}: {len(nb['cells'])} cells, gate at {nb['metadata']['w19_fast']['gate_index']} "
           f"({path.stat().st_size / 1e6:.2f} MB)")
    return path


def notebook_of(arm: str) -> dict:
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    return _load(path) if path.is_file() else build(arm)


# --- structural proof: the rerun path equals smoke-validated parents ---------------------------------------------

def _gate_is_inert(src: str) -> None:
    """The gate's module body is one ``if not RUN_PIPELINE:`` statement (no else): nothing runs when it is true."""
    tree = ast.parse(src)
    assert len(tree.body) == 1, "gate: one statement"
    st = tree.body[0]
    assert isinstance(st, ast.If) and not st.orelse
    t = st.test
    assert isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not) and isinstance(t.operand, ast.Name) \
        and t.operand.id == "RUN_PIPELINE", ast.dump(t)


def commit_mode_reads(nb: dict) -> list[str]:
    """Stripped code lines, over every decoded layer, whose tokens name COMMIT_MODE (comments and strings aside)."""
    out = []
    for name, kind, text in m0.layers(nb):
        if kind != "text" or "COMMIT_MODE" not in text:
            continue
        try:
            toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except (tokenize.TokenError, IndentationError, SyntaxError):
            toks = None
        lines = text.split("\n")
        if toks is None:
            out += [f"{name}: {ln.strip()}" for ln in lines if "COMMIT_MODE" in ln]
            continue
        rows = sorted({t.start[0] for t in toks if (t.type == tokenize.NAME and t.string == "COMMIT_MODE")
                       or (t.type == tokenize.STRING and t.string.strip("'\"") == "COMMIT_MODE")})
        out += [f"{name}: {lines[r - 1].strip().split('  #')[0].strip()}" for r in rows]
    return out


def rerun_report(arm: str, nb: dict | None = None) -> dict:
    """Every cell of the arm's notebook, gate aside, is byte-identical (source, id, type) to a cell of a smoke-
    validated parent, or is one of the intended edits; raises otherwise."""
    nb = nb if nb is not None else notebook_of(arm)
    base = ARMS[arm]["base"]
    fix, swb, nls, s0 = _byid(_load(FIX_V1)), _byid(_load(SWAPB_V1)), _byid(_load(NLCSWAP_V1)), _byid(_load(SRC0_REF))
    ids = [c.get("id") for c in nb["cells"]]
    fix_ids = [c.get("id") for c in _load(FIX_V1)["cells"]]
    want = [i for i in ids if i not in (GATE_ID, NLC_ID, GLFT_ID, GLFT_AUDIT_ID, GLFT_CHECK_ID)]
    assert want == fix_ids, "cell order differs from casmi26-0527-swap-fix v1"
    glft, w1 = ARMS[arm].get("glft"), {}
    bcap = ARMS[arm].get("b_cap")
    assert not bcap or base in SWAPB_BASES, "the arm-b cap lives in the swap-b cell"
    if glft:   # W1's places around the e160 cell; the preflight right before the gate
        assert base not in SWAPB_BASES and SWAP_ID in ids and ids.index(SWAP_ID) > ids.index(E160_ID)
        assert ids.index(GLFT_ID) + 1 == ids.index(E160_ID) == ids.index(GLFT_AUDIT_ID) - 1
        assert ids.index(GLFT_CHECK_ID) + 1 == ids.index(GATE_ID)
        if GLFT_W1.is_file():   # W1's own arm: the same three cells in the same order
            w1 = _byid(_load(GLFT_W1))
            wid = [c.get("id") for c in _load(GLFT_W1)["cells"]]
            assert wid[wid.index(E160_ID) - 1:wid.index(E160_ID) + 2] == [GLFT_ID, E160_ID, GLFT_AUDIT_ID]
    else:
        assert not {GLFT_ID, GLFT_AUDIT_ID, GLFT_CHECK_ID} & set(ids)
    if base in NLC_BASES:
        assert ids.index(NLC_ID) + 1 == ids.index(SWAP_ID), "NLC goes right before the swap cell"
    else:
        assert NLC_ID not in ids
    assert ids[ids.index(GATE_ID) + 1] == fix_ids[9] == "c3e82948", "the gate goes right before the parent's cell 9"
    kinds: dict[str, list[str]] = {}
    for c in nb["cells"]:
        cid, s = c.get("id"), _src(c)
        if cid == GATE_ID:
            assert s == GATE_CELL.strip("\n") + "\n"
            _gate_is_inert(s)
            k = "gate"
        elif cid in SRC0_IDS:
            assert s == _src(s0[cid]) and s != _src(fix[cid]), cid
            k = "src0 (= W18 swap-fix-src0)"
        elif cid == CONFIG_ID:
            assert s == _src(fix[cid]).replace(MODE_OLD, MODE_NEW) and s != _src(fix[cid])
            k = "COMMIT_MODE line"
        elif cid == SWAP_ID and base in SWAPB_BASES:
            if bcap:   # G4: swap-b v1's cell with exactly its cap line changed
                assert s == b_cap_text(_src(swb[cid]), bcap) and s != _src(fix[cid]), "swap-b cell (arm-b cap)"
                assert m0._code_lines_changed(_src(swb[cid]), s) == [
                    "-" + B_CAP_OLD.rstrip("\n"), "+" + B_CAP_NEW.replace("__B__", str(bcap)).rstrip("\n")]
                k = f"= casmi26-0527-swap-b v1, arm-b cap {bcap}"
            else:
                assert s == _src(swb[cid]) and s != _src(fix[cid]), "swap-b cell"
                k = "= casmi26-0527-swap-b v1"
        elif cid == NLC_ID:
            assert base in NLC_BASES and s == _src(nls[cid])
            k = "= casmi26-0527-nlc-swap v1"
        elif cid in (GLFT_ID, GLFT_AUDIT_ID):
            setup, audit, _ = glft_cells(glft)
            assert s == _src(setup if cid == GLFT_ID else audit), cid
            if w1:   # = W1's glft arm except the lines that name the checkpoint (W1 used the fold-1 file)
                d = m0._code_lines_changed(_src(w1[cid]), s)
                names = [_ck(x)[f] for x in ("ft", glft) for f in ("file", "sha256", "kernel")]
                assert all(any(x in ln for x in names) for ln in d), d
                assert (cid == GLFT_ID) == bool(d), (cid, d)
            k = f"W1 GL-ft cell ({glft}: {_ck(glft)['file']})"
        elif cid == GLFT_CHECK_ID:
            assert s == _src(glft_cells(glft)[2])
            _gate_is_inert(s)
            k = "GL-ft preflight (fast commit only)"
        else:
            assert s == _src(fix[cid]) and c["cell_type"] == fix[cid]["cell_type"], f"{cid} differs from swap-fix v1"
            k = "= casmi26-0527-swap-fix v1"
            if base in SWAPB_BASES and cid in swb:
                k += " (and = swap-b v1)" if s == _src(swb[cid]) else " (a W10 fix cell)"
        kinds.setdefault(k, []).append(cid)
    reads = commit_mode_reads(nb)
    bare = sorted({r.split(": ", 1)[1] for r in reads})
    assert bare == sorted(COMMIT_READS), bare
    for r in reads:   # every read except the assignment is short-circuited by IS_RERUN
        line = r.split(": ", 1)[1]
        if line != COMMIT_READS[0]:
            assert "IS_RERUN" in line and line.index("IS_RERUN") < line.index("COMMIT_MODE"), r
    if base in SWAPB_BASES:   # the W10 fix cells equal swap-fix v1; the rest equals swap-b v1
        fixcells = [cid for cid in kinds["= casmi26-0527-swap-fix v1 (a W10 fix cell)"]]
        assert sorted(fixcells) == sorted(["d87e690b", "3f782d85", "ba92f3e8"]), fixcells
        assert {DEDUP_ID, "w10-pre-uniq"} <= set(kinds["= casmi26-0527-swap-fix v1"]), kinds
    return {"cells": len(nb["cells"]), "kinds": {k: len(v) for k, v in kinds.items()},
            "changed": {k: v for k, v in kinds.items() if not k.startswith("= casmi26-0527-swap-fix v1")},
            "commit_mode_reads": len(reads), "gate_index": ids.index(GATE_ID)}


def fast_prefix(nb: dict, drop_glft: bool = False) -> list:
    """The cells a fast commit executes: everything up to and including the gate (optionally without the GL-ft
    preflight, which the glft arm runs right before its gate)."""
    k = [c.get("id") for c in nb["cells"]].index(GATE_ID)
    return [(c.get("id"), c["cell_type"], _src(c)) for c in nb["cells"][:k + 1]
            if not (drop_glft and c.get("id") == GLFT_CHECK_ID)]


def run_gate_locally(work: Path, sample: Path, rerun: bool = False) -> dict:
    """Execute OUR gate cell (only it) with stubs for the fork's globals and a fake IPython shell; returns what it did.
    Nothing third-party runs."""
    import pandas as pd
    work.mkdir(parents=True, exist_ok=True)
    comp = sample.parent

    class _Shell:
        input_transformers_cleanup: list = []

    shell = _Shell()
    shell.input_transformers_cleanup = []
    calls = []
    ids = pd.read_csv(sample, dtype=str).molecule_id.tolist()
    g = {"RUN_PIPELINE": rerun, "IS_RERUN": rerun, "COMMIT_MODE": "fast", "pd": pd, "hashlib": hashlib, "Path": Path,
         "COMP": comp, "ROOT": work, "SAMPLE_IDS": ids, "FROZEN_SHA256": "0" * 64, "MODULES": {"a": ""},
         "materialise_sources": lambda: calls.append("stage0") or str(work / "bundle"), "get_ipython": lambda: shell}
    exec(compile(GATE_CELL, GATE_ID, "exec"), g)
    skip = shell.input_transformers_cleanup
    return {"stage0": calls, "transformers": len(skip), "wrote": (work / "submission.csv").is_file(),
            "skipped_as": skip[0](["%%capture\n", "raise RuntimeError('x')\n"]) if skip else None}


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"rerun": rerun_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        sample = ROOT / "data" / "raw" / "sample_submission.csv"
        if sample.is_file():
            rep["gate_fast"] = run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    return rep


# --- Kaggle --------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    """The parents' push body (fork data sources, kernel sources, Docker image; private, internet off). The CPU copy
    is the same notebook text under the arm's own w19-fast-cpu-* slug with no accelerator."""
    a = ARMS[arm]
    nb = _load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    rerun_report(arm, nb)
    _, meta = mr.fork_notebook()
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [], "categoryIds": []}
    if a.get("glft"):
        import make_glft as mg
        body["kernelDataSources"].append(mg.CKPTS[a["glft"]]["kernel"])   # the checkpoint's public training kernel
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _save(body: dict) -> dict:
    d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
    problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                       "invalidKernelSources") if d.get(k)}
    if problems:
        kc.die(f"SaveKernel: {problems}")
    return d


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def _metadata(own: str, slug: str) -> None:
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, {len(pm.get('datasetDataSources') or [])} datasets, "
               f"kernels {pm.get('kernelDataSources')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")


def gpu_left() -> float:
    import kaggle_quota
    return float(kaggle_quota.quota()["gpu"]["left_h"])


def cpu_push(arm: str, own: str) -> int:
    body = _body(arm, own, cpu=True)
    d = _save(body)
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    _metadata(own, slug)
    return 0


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    a.retry_gpu_s = getattr(a, "retry_gpu_s", 3600.0)
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 15\n")
    d = _save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    _metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel every >= 300 s. A GPU run still RUNNING after ``--max-running-s`` (15 min) is reported
    (exit 2): Kaggle's CancelKernelSession needs a kernel session id that no public call returns (SaveKernel gives the
    ref, url, version number and kernel id; the status call gives status and failure message), so it cannot be
    stopped from here. The lease stays until the kernel ends."""
    slug = ARMS[arm]["cpu_slug" if cpu else "slug"]
    assert slug in OWN
    t0, t_run, last = time.time(), None, None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)[:200]
        st = st or "QUEUED"
        if st == "RUNNING" and t_run is None:
            t_run = time.time()
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if not cpu:
                _unlease(slug)
            break
        if not cpu and t_run is not None and time.time() - t_run > a.max_running_s:
            kc.say(f"  {slug} RUNNING for more than {a.max_running_s / 60:.0f} min: no public cancel call (needs a "
                   f"kernel session id); report to main, lease kept")
            return 2
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(300.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission\.csv|000-v66ag-proof\.json)$")


def fetch(own: str, slug: str, tag: str) -> Path:
    """submission.csv and the run log (with each line's time) into dist/kaggle/output/<slug>_<tag>/."""
    import requests
    assert slug in OWN
    dest = FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", {"userName": own, "kernelSlug": slug,
                                                                       "pageSize": 200})
    names = [f.get("fileName") or "" for f in d.get("files", []) or []]
    n = 0
    for f in d.get("files", []) or []:
        name = f.get("fileName") or ""
        if KEEP.match(name):
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / name).write_bytes(r.content)
                n += 1
    raw = d.get("log") or ""
    try:
        items = json.loads(raw)
    except ValueError:
        items = []
    lines, t_end = [], 0.0
    for it in items if isinstance(items, list) else []:
        t = float(it.get("time") or 0.0)
        t_end = max(t_end, t)
        for ln in str(it.get("data", "")).splitlines():
            lines.append(f"{t:8.1f} {ln}")
    if not lines:
        lines = kc.log_text_lines(raw)
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    (dest / "output_files.json").write_text(json.dumps(sorted(names), indent=1) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {m0._rel(dest)}; {len(names)} output files; last log "
           f"time {t_end:.0f} s")
    for ln in lines:
        if "[w19]" in ln or "Traceback" in ln or "Error" in ln[:200]:
            kc.say("  " + ln[:400])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait", "fetch"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.25)
    p.add_argument("--max-running-s", type=float, default=15 * 60.0)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--timeout", type=float, default=3 * 3600.0)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
    p.add_argument("--version-tag", default="current")
    a = p.parse_args(argv)
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd == "notebook":
        for arm in arms:
            write(arm)
        return 0
    if a.cmd == "smoke":
        for arm in arms:
            kc.say(f"smoke OK {arm}: " + json.dumps(smoke(arm), default=str)[:3000])
        return 0
    own = kc.owner(a.owner)
    if a.cmd == "cpu-push":
        for arm in arms:
            cpu_push(arm, own)
        return 0
    if len(arms) != 1:
        p.error(f"{a.cmd} needs one --arm")
    arm = arms[0]
    if a.cmd == "push":
        return push(arm, own, a)
    if a.cmd in ("cpu-wait", "wait"):
        return wait(arm, own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
