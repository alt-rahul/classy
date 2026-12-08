"""G8: the HONEST NP bank (docs/G8_HONEST_BANK.md).

bank-np (casmi26-0527-bank-np_v1, 222 np-examples) is leak-inflated: the e160 cell's four jnliang scorers load the
Stage-2 ``final_*`` checkpoints, refit on 100% of train.parquet, which holds the np-examples. jnliang's training-code
dataset (jnliang/casmi26-scorers-training-code, CC0) publishes the Stage-1 CV exclusion lists: TimNP-CV-500 (206
np-examples + 294 enveda-180 NPs) never entered the Stage-1 checkpoints (``best_validation_*.pt``,
``v7_g_xinst_best/``), which ship in the same scorer datasets the fork mounts.

What this script does (no third-party code runs locally; the jnliang kits run only inside our own Kaggle kernels):

- ``cv_subst``: the CV substitution of the decoded e160 source (exact one-time text edits): V10 loads only
  ``best_validation_v10_fwdfrag.pt`` (the CV-only branch of its 2-seed blend), V9 ``best_validation_v9_fwdfrag.pt``,
  V7 CrossPhys ``best_validation_crossphys.pt`` on the ``v7_g_xinst_best`` backbone (the pair it was trained on),
  V11 only ``best_validation_v11_isomercross.pt`` (the CV-only branch of its 0.6 / 0.4 blend). Every loaded file is
  sha256-checked against jnliang's checkpoint_configs.json and a guard refuses any ``final`` checkpoint.
- ``rescore``: CPU kernels ``g8-npcv-{mode}-p{part}`` that run the bank-np kernel's own e160 source (decoded from the
  pushed bank-np notebook) through step 3 only (the four jnliang scorers), on exactly the candidate lists bank-np's
  scorers saw (``top25_by_mid`` of its bank_e160_state.json: the pre-e160 top 25 plus the AN2 analog), with the bank's
  own test rows. Mode ``cv`` = the substitution; mode ``final`` = unchanged checkpoints (parity control against
  bank-np's dumped dicts). Everything upstream of e160 and its steps 4 / 5 (formula consensus, ICEBERG, GLACIER) do
  not read these checkpoints, so they are taken from bank-np unchanged.
- ``assemble``: the honest bank directory ``dist/kaggle/output/casmi26-0527-bank-npcv_v1``: bank-np's files, with the
  four scorer dicts replaced by the CV ones (bank_e160_state.json, w4_scores.json) and every list from e160 step 6 on
  replayed with the exact chain W20 verified (make_iceft.e160_replay -> STRAT -> NLC -> swap arm a15; 222 / 222 equal
  to the kernel at every stage), plus ``data/processed/bank_np/cv178`` (the 178 run molecules in TimNP-CV-500).
- ``replay``: the stage tables and arm deltas on the honest bank (scripts/g4_caps.py, eval_bank_np, w20 chain), with
  module constants pointed at the honest directory (the scripts themselves unchanged).
- ``notebook``: the full bank-kernel variant (scripts/make_bank_np.py's notebook with the CV substitution in the e160
  cell), for a GPU run (e.g. after the 12-12 quota reset); ``make_src0.py check`` must print CHECK OK.

Commands::

    python scripts/g8_honest_bank.py lists                  # TimNP-CV-500 vs bank-np, writes data/processed/bank_np/cv178
    python scripts/g8_honest_bank.py build --mode cv --part 0 --nparts 2 [--smoke 4]
    python scripts/g8_honest_bank.py push --mode cv --part 0 --nparts 2 [--smoke 4]
    python scripts/g8_honest_bank.py wait --mode cv --part 0 [--smoke 4] [--fetch]
    python scripts/g8_honest_bank.py fetch --mode cv --part 0 [--smoke 4]
    python scripts/g8_honest_bank.py validate --mode cv --part 0 [--smoke 4]   # dump checks (+ parity in mode final)
    python scripts/g8_honest_bank.py assemble [--nparts 2]
    python scripts/g8_honest_bank.py parity [--nparts 2]     # CPU-final dicts through the chain vs the kernel
    python scripts/g8_honest_bank.py replay [--boot 5000] [--json OUT]   # arms x MassSpecGym split, b-cap doses, stages
    python scripts/g8_honest_bank.py notebook               # full-run variant + src0 check
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import shutil
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
OWNER = "ograhulrajkumar"
OUT = ROOT / "dist" / "kaggle" / "output"
BANKNP = OUT / "casmi26-0527-bank-np_v1"
HONEST_DIR = OUT / "casmi26-0527-bank-npcv_v1"
BANKNP_NB = ROOT / "dist" / "kaggle" / "w15" / "casmi26-0527-bank-np.ipynb"
NB_DIR = ROOT / "dist" / "kaggle" / "g8"
NP_DIR = ROOT / "data" / "processed" / "bank_np"
CV_DIR = NP_DIR / "cv178"
JN_DIR = ROOT / "data" / "external" / "jnliang_training_code"   # lists + checkpoint_configs.json only (data)
E160_VAR = "_E160_CELL35_Z"
BANK_KERNEL = f"{OWNER}/casmi26-0527-bank-np"
BANK_DATASET = f"{OWNER}/casmi-bank-np-v1"
DATASETS = ["jnliang/casmi26-scorer-v10-fwdfrag", "jnliang/casmi26-scorer-v11-isomercross",
            "jnliang/casmi26-scorer-v7-crossphys", "jnliang/casmi26-scorer-v7-xinst", "jnliang/casmi26-scorer-v9-fwdfrag",
            "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
            "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets", "dmitriigluzdov/casmi26-pubchem-popularity-prior",
            "metric/rdkit-2026-3-3-wheel", BANK_DATASET]
# jnliang/casmi26-scorers-training-code checkpoint_configs.json (12-08 13:14 UTC), the checkpoints e160 loads
PINS = {
    "best_validation_v10_fwdfrag.pt": "40ca55569984f443db3ce755ef4120185a815a920b7b7013771056d1d7b4bef1",
    "final_v10_fwdfrag.pt": "64275fe972a2e47180866d695f7bcdc7dbbd5bb87d8fbc3f99e1a8b5496198db",
    "best_validation_v9_fwdfrag.pt": "91940b298ffe43403a4d17e0d21a9bc215da7d77b5b867e6ad96dda110573d6d",
    "final_v9_fwdfrag.pt": "34824f223cb349bab5bd91ffdf481815bfca3820a4fdf2e80da37a541c0fdd72",
    "best_validation_crossphys.pt": "4dbb878cd5a96796d942cc83afd95644162fc75996b7e7fc3b73447659a6ce4a",
    "final_crossphys.pt": "c9743ffea68bb8e5e417ea3e7e5b80b51632c61713ab308c7d34789b1c71e818",
    "v7_g_xinst_best/final_model.pt": "cbdf2c17900fb5a5d83b47e62928a8edad23dfbdd4b29ba79d7f7b2ab2bf0764",
    "v7_g_xinst_final/final_model.pt": "ade221248aa58a2dafc3cc0db2a51b2ddc9aaa32a4b82177a20ad266f4b676ce",
    "best_validation_v11_isomercross.pt": "27684f92915a71ce9d622b65e98faa0aaabf8b40fdf83780b2c1ef1c96380147",
    "final_v11_isomercross.pt": "ff2ef465549a6812c7b823d01d06474e59b4373890b56f5160241bb92d0a9410",
}
TAG = "# ours (G8 honest NP bank, scripts/g8_honest_bank.py)"

# --- 1. the CV substitution (exact one-time edits of the decoded e160 source) ------------------------------------

CV_SUBST = (
    ("        _v10_hits = sorted(_ig_glob.glob('/kaggle/input/**/final_v10_fwdfrag.pt', recursive=True))\n"
     "        _v10_cv_hits = sorted(_ig_glob.glob('/kaggle/input/**/best_validation_v10_fwdfrag.pt', recursive=True))\n",
     f"        {TAG}: Stage-1 CV twins only (TimNP-CV-500 never seen)\n"
     "        _v10_hits = sorted(_ig_glob.glob('/kaggle/input/**/best_validation_v10_fwdfrag.pt', recursive=True))\n"
     "        _v10_cv_hits = []   # V10: the CV-only branch of the FINAL + CV blend\n"),
    ("        _v9_hits = sorted(_ig_glob.glob('/kaggle/input/**/final_v9_fwdfrag.pt', recursive=True))\n",
     "        _v9_hits = sorted(_ig_glob.glob('/kaggle/input/**/best_validation_v9_fwdfrag.pt', recursive=True))\n"),
    ("        _cp_hits = sorted(_ig_glob.glob('/kaggle/input/**/final_crossphys.pt', recursive=True))\n",
     "        _cp_hits = sorted(_ig_glob.glob('/kaggle/input/**/best_validation_crossphys.pt', recursive=True))\n"),
    ("        _v7g_hits = sorted(_ig_glob.glob('/kaggle/input/**/v7_g_xinst_final/final_model.pt', recursive=True))\n",
     "        _v7g_hits = sorted(_ig_glob.glob('/kaggle/input/**/v7_g_xinst_best/final_model.pt', recursive=True))   # CrossPhys CV head's backbone\n"),
    ("        _v11_fn_hits = sorted(_ig_glob.glob('/kaggle/input/**/final_v11_isomercross.pt', recursive=True))\n",
     "        _v11_fn_hits = []   # V11: the CV-only branch of the 0.60 CV + 0.40 FINAL blend\n"),
)
PIN_ANCHOR = "        _audit['n_v11_seeds'] = len(_v11_ckpts)\n"
PIN_BLOCK = f"""        {TAG}: every scorer checkpoint this cell loads, sha256 against jnliang's checkpoint_configs.json
        _g8_pins = __PINS__
        _g8_load = [_p for _p in _v10_ckpts] + [_v9_hits[0], _cp_hits[0], _v7g_hits[0]] + [_p for _p, _w in _v11_ckpts]
        _g8_seen = {{}}
        for _g8_p in _g8_load:
            _g8_k = next((k for k in _g8_pins if str(_g8_p).endswith('/' + k)), None)
            assert _g8_k is not None, ('unpinned checkpoint', _g8_p)
            _g8_h = __import__('hashlib').sha256(open(_g8_p, 'rb').read()).hexdigest()
            assert _g8_h == _g8_pins[_g8_k], ('checkpoint sha256 differs', _g8_p, _g8_h)
            _g8_seen[_g8_k] = _g8_h
        _g8_mode = __MODE__
        if _g8_mode == 'cv':
            assert not any(('final_v' in k or 'xinst_final' in k or 'final_crossphys' in k) for k in _g8_seen), _g8_seen
        _audit['g8_checkpoints'] = sorted(_g8_seen)
        print('[g8] scorer checkpoints', _g8_mode, sorted(_g8_seen), flush=True)
"""
# rescore kernel only: score exactly the lists bank-np's scorers saw, then stop after step 3 (the w4 dump)
TOP25_ANCHOR = "        _dev = 'cuda' if _ig_torch.cuda.is_available() else 'cpu'\n"
TOP25_BLOCK = f"""        {TAG}: the candidate lists of bank-np's e160 step 3 (its dumped top25_by_mid: pre-e160 top 25 + AN2
        # analog), restricted to this part's molecules; nothing else of the cell's input changes what step 3 scores
        _g8_t25 = globals()['G8_TOP25']
        _g8_ok = sum(1 for _m in _g8_t25 if _m in _top25_by_mid and list(_top25_by_mid[_m])[:25] == list(_g8_t25[_m])[:25])
        print('[g8] top25 from the submission equal to bank-np on the first 25:', _g8_ok, 'of', len(_g8_t25), flush=True)
        _top25_by_mid = {{_m: list(_g8_t25[_m]) for _m in sorted(_g8_t25)}}
        _audit['g8_lists'] = len(_top25_by_mid)
"""
STOP_ANCHOR = "            print('[w4] dump 1 failed', repr(_w4_e), flush=True)\n"
STOP_BLOCK = f"""        {TAG}: stop after step 3 (steps 4-6 do not depend on the four checkpoints; replayed offline)
        _audit['status'] = 'g8_stopped_after_step3'
        _audit['g8_seconds'] = round(_ig_time.time() - _t0, 1)
        return
"""


def _src(c: dict) -> str:
    return "".join(c["source"]) if isinstance(c["source"], list) else c["source"]


def _once(text: str, old: str, new: str, what: str) -> str:
    n = text.count(old)
    assert n == 1, (what, n, old[:90])
    return text.replace(old, new)


def e160_cell_index(nb: dict) -> int:
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and f"{E160_VAR} = '" in _src(c)]
    assert len(hits) == 1, hits
    return hits[0]


def unpack(cell_src: str) -> str:
    m = re.search(rf"^{E160_VAR} = '([A-Za-z0-9+/=]+)'$", cell_src, re.M)
    assert m, "e160 blob not found"
    return zlib.decompress(base64.b64decode(m.group(1))).decode("utf-8")


def repack(cell_src: str, new_src: str, note: str) -> str:
    compile(new_src, "e160_g8", "exec")
    blob = base64.b64encode(zlib.compress(new_src.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == new_src
    lines = cell_src.split("\n")
    i = [j for j, ln in enumerate(lines) if ln.startswith(f"{E160_VAR} = '")]
    assert len(i) == 1
    lines[i[0]] = f"{E160_VAR} = '{blob}'"
    lines.insert(1, note)
    return "\n".join(lines)


def banknp_e160_source() -> str:
    """The e160 source exactly as the bank-np kernel ran it (fork + W4 dumps + bank lists dump + src0 FC patch)."""
    nb = json.loads(BANKNP_NB.read_text(encoding="utf-8"))
    return unpack(_src(nb["cells"][e160_cell_index(nb)]))


def pin_block(mode: str) -> str:
    return PIN_BLOCK.replace("__PINS__", repr(PINS)).replace("__MODE__", repr(mode))


def cv_subst(src: str, mode: str = "cv") -> str:
    """Decoded e160 source -> the honest (mode 'cv') or the unchanged-checkpoint (mode 'final') source; both pin and
    log every checkpoint they load."""
    assert mode in ("cv", "final")
    out = src
    if mode == "cv":
        for old, new in CV_SUBST:
            out = _once(out, old, new, "cv_subst")
    out = _once(out, PIN_ANCHOR, PIN_ANCHOR + pin_block(mode), "pin")
    compile(out, "e160_g8_cv", "exec")
    return out


def rescore_source(mode: str) -> str:
    s = cv_subst(banknp_e160_source(), mode)
    s = _once(s, TOP25_ANCHOR, TOP25_BLOCK + TOP25_ANCHOR, "top25")
    s = _once(s, STOP_ANCHOR, STOP_ANCHOR + STOP_BLOCK, "stop")
    compile(s, "e160_g8_rescore", "exec")
    return s


# --- 2. the rescore kernel (CPU) --------------------------------------------------------------------------------

SETUP = r'''
# ===== ours (G8 honest NP bank, scripts/g8_honest_bank.py): rescore bank-np's e160 lists with __MODE__ checkpoints =====
# Inputs: bank-np kernel output (submission_pre_e160.csv = e160's input, bank_e160_state.json = the lists its scorers
# saw, frozen evidence, bank_dump.json LIB_MAX), casmi-bank-np-v1 (bank_test.parquet: the queries), the five jnliang
# scorer datasets, the e160 cell's other step-1 assets. The e160 source below is bank-np's own (decoded from the pushed
# notebook) with the edits listed in docs/G8_HONEST_BANK.md; it runs steps 1-3 and stops. No truth is read here.
import hashlib, importlib.metadata, json, os, shutil, subprocess, sys, time
from pathlib import Path
import pandas as pd
G8_T0 = time.time()
# the fork's main process runs on the official-metric RDKit 2026.3.3 (frozen cell 2 installs it from the offline wheel;
# bank-np's nlc_report.json records rdkit 2026.03.3): the same install here, before the e160 source imports rdkit
try:
    _rd = importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:
    _rd = ''
if _rd.replace('.03.', '.3.') != '2026.3.3':
    _tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
    _whl = sorted(Path('/kaggle/input').rglob(f'rdkit-2026.3.3-{_tag}-*.whl'))
    assert _whl, f'RDKit 2026.3.3 offline wheel for {_tag} missing'
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', str(_whl[0])],
                          env={**os.environ, 'PYTHONHASHSEED': '0'})
from rdkit import rdBase
assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
G8_MODE, G8_PART, G8_NPARTS, G8_SMOKE = __MODE_R__, __PART__, __NPARTS__, __SMOKE__
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
def _bk(name):
    hits = [p for p in INP.rglob(name) if 'casmi26-0527-bank-np' in str(p)]
    assert hits, name
    return first(hits)
st_p, pre_p, ev_p, dump_p = (_bk(n) for n in ('bank_e160_state.json', 'submission_pre_e160.csv',
                                               'frozen_candidate_evidence.parquet', 'bank_dump.json'))
SHA = {p.name: hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in (st_p, pre_p, ev_p)}
assert SHA['bank_e160_state.json'] == __STATE_SHA__, SHA
assert SHA['submission_pre_e160.csv'] == __PRE_SHA__, SHA
state = json.load(open(st_p))
mids_all = sorted(state['top25_by_mid'])
assert len(mids_all) == __NLISTS__, len(mids_all)
mids = [m for i, m in enumerate(mids_all) if i % G8_NPARTS == G8_PART]
if G8_SMOKE:
    mids = [m for m in __SMOKE_MIDS__ if m in set(mids_all)]
G8_TOP25 = {m: list(state['top25_by_mid'][m]) for m in mids}
del state
ROOT = W / f'g8_{G8_MODE}'
ROOT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(pre_p, ROOT / 'submission.csv')
shutil.copyfile(ev_p, ROOT / 'frozen_candidate_evidence.parquet')
LIB_MAX = {str(k): float(v) for k, v in ((json.load(open(dump_p)).get('library_max') or {}).get('LIB_MAX') or {}).items()
           if v is not None}
test_p = first(INP.rglob('bank_test.parquet'))
COMP = W / 'g8_comp'
COMP.mkdir(exist_ok=True)
_t = pd.read_parquet(test_p)
_t = _t[_t.molecule_id.astype(str).isin(set(mids_all))]   # the bank-np run's 222 molecules, file order kept
_t.to_parquet(COMP / 'test.parquet', index=False)
os.environ['KAGGLE_IS_COMPETITION_RERUN'] = '1'
IS_RERUN = True
NB_T0 = time.time()
print('[g8] setup', dict(mode=G8_MODE, part=G8_PART, nparts=G8_NPARTS, smoke=G8_SMOKE, lists=len(G8_TOP25),
                         test_rows=len(_t), lib_max=len(LIB_MAX), sha=SHA, cpu=os.cpu_count(),
                         rdkit=rdBase.rdkitVersion), flush=True)
del _t
'''

RUN = r'''
G8_SRC = __SRC__
assert hashlib.sha256(G8_SRC.encode()).hexdigest() == __SRC_SHA__
exec(compile(G8_SRC, 'e160_g8_' + G8_MODE, 'exec'), globals())
'''

DUMP = r'''
# ===== ours (G8): the four scorer dicts of this part -> g8_scores_<mode>_p<part>.json =====
import torch
aud = json.load(open(ROOT / 'e160_0524_strat_k1_6p_h1n1_audit.json'))
sc = json.load(open(ROOT / 'w4_scores.json'))
assert aud.get('status') == 'g8_stopped_after_step3', aud.get('status')
miss = {k: sorted(set(G8_TOP25) - set(v)) for k, v in sc.items()}
out = {'mode': G8_MODE, 'part': G8_PART, 'nparts': G8_NPARTS, 'smoke': G8_SMOKE, 'mids': sorted(G8_TOP25),
       'scores': sc, 'audit': aud, 'missing': miss, 'inputs_sha256': SHA, 'torch': torch.__version__,
       'device': 'cuda' if torch.cuda.is_available() else 'cpu', 'threads': torch.get_num_threads(),
       'seconds': round(time.time() - G8_T0, 1)}
name = f'g8_scores_{G8_MODE}_p{G8_PART}' + ('_smoke' if G8_SMOKE else '') + '.json'
json.dump(out, open(W / name, 'w'), default=float)
shutil.rmtree(COMP, ignore_errors=True)
print('[g8] done', name, json.dumps({'lists': len(G8_TOP25), 'scored': {k: len(v) for k, v in sc.items()},
                                     'missing': {k: len(v) for k, v in miss.items()}, 'seconds': out['seconds'],
                                     'checkpoints': aud.get('g8_checkpoints'), 'g8_seconds': aud.get('g8_seconds')}), flush=True)
'''

SMOKE_MIDS = ("m_007b8d", "m_00b205", "m_11cd41", "m_347036", "m_a3d31f", "m_cad76c")


def slug(mode: str, part: int, smoke: int) -> str:
    return f"g8-npcv-{mode}-p{part}" + ("-smoke" if smoke else "")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def rescore_notebook(mode: str, part: int, nparts: int, smoke: int = 0) -> dict:
    st = json.loads((BANKNP / "bank_e160_state.json").read_text())
    mids_all = sorted(st["top25_by_mid"])
    smoke_mids = [m for m in SMOKE_MIDS if m in set(mids_all)][:smoke] if smoke else []
    src = rescore_source(mode)
    setup = (SETUP.replace("__MODE__", mode).replace("__MODE_R__", repr(mode)).replace("__PART__", str(part))
             .replace("__NPARTS__", str(nparts)).replace("__SMOKE__", str(int(smoke)))
             .replace("__STATE_SHA__", repr(_sha(BANKNP / "bank_e160_state.json")))
             .replace("__PRE_SHA__", repr(_sha(BANKNP / "submission_pre_e160.csv")))
             .replace("__NLISTS__", str(len(mids_all))).replace("__SMOKE_MIDS__", repr(tuple(smoke_mids))))
    run = RUN.replace("__SRC__", repr(src)).replace("__SRC_SHA__", repr(hashlib.sha256(src.encode()).hexdigest()))
    cells = [_code(setup, "g8-setup"), _code(run, "g8-e160"), _code(DUMP, "g8-dump")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
        for bad in ("/home/", "/root/", chr(0x2014)):
            assert bad not in c["source"] or c["id"] == "g8-e160", (c["id"], bad)
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"},
                                         "g8": {"mode": mode, "part": part, "nparts": nparts, "smoke": smoke,
                                                "e160_sha256": hashlib.sha256(src.encode()).hexdigest()}},
            "nbformat": 4, "nbformat_minor": 4}


def write_rescore(mode: str, part: int, nparts: int, smoke: int = 0) -> Path:
    nb = rescore_notebook(mode, part, nparts, smoke)
    NB_DIR.mkdir(parents=True, exist_ok=True)
    p = NB_DIR / f"{slug(mode, part, smoke)}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size / 1e6:.2f} MB), e160 sha256 {nb['metadata']['g8']['e160_sha256'][:16]}")
    return p


def _fork_meta() -> dict:
    return json.loads((ROOT / "dist" / "kaggle" / "rrf" / "fork.meta.json").read_text()) if (
        ROOT / "dist" / "kaggle" / "rrf" / "fork.meta.json").is_file() else {}


def push_rescore(mode: str, part: int, nparts: int, smoke: int = 0, retry_s: float = 3 * 3600.0) -> dict:
    p = write_rescore(mode, part, nparts, smoke)
    nb = json.loads(p.read_text(encoding="utf-8"))
    sl = slug(mode, part, smoke)
    meta = _fork_meta()
    body = {"slug": f"{OWNER}/{sl}", "newTitle": sl.replace("-", " ").upper().replace("G8 NPCV", "G8 npcv"),
            "text": json.dumps(nb), "language": "python", "kernelType": "notebook", "isPrivate": True,
            "enableGpu": False, "enableTpu": False, "enableInternet": False, "datasetDataSources": DATASETS,
            "competitionDataSources": [], "kernelDataSources": [BANK_KERNEL], "modelDataSources": [],
            "categoryIds": []}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    t0 = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                           "invalidKernelSources") if d.get(k)}
        if "session count" in str(problems.get("error", "")).lower() and time.time() - t0 < retry_s:
            kc.say(f"  {problems['error']} - retry in 300 s ({time.time() - t0:.0f} s waited)")
            time.sleep(300)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    NB_DIR.mkdir(parents=True, exist_ok=True)
    with (NB_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": sl, "version": d.get("versionNumber"), "mode": mode, "part": part,
                             "nparts": nparts, "smoke": smoke,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    pm = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": sl})["metadata"]
    kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU {pm.get('enableGpu')}, "
           f"docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, {len(pm.get('datasetDataSources') or [])} "
           f"datasets, kernels {pm.get('kernelDataSources')}")
    assert pm.get("isPrivate") is True and pm.get("enableInternet") is False and pm.get("enableGpu") is False
    return d


KEEP = re.compile(r"^(g8_scores_[a-z]+_p\d+(_smoke)?\.json)$")


def wait_rescore(sl: str, poll_s: float = 300.0, timeout_s: float = 11 * 3600.0) -> str:
    import make_glft as mg
    mg.OWNER = OWNER
    return mg.wait_out(sl, re.compile(r"^g8_scores_.*\.json$"), poll_s=max(300.0, poll_s), timeout_s=timeout_s)


def fetch_rescore(sl: str) -> Path:
    import make_glft as mg
    mg.OWNER = OWNER
    dest = OUT / f"{sl}_v1"
    return mg.fetch(sl, dest, KEEP)


def load_part(mode: str, part: int, smoke: int = 0) -> dict:
    d = OUT / f"{slug(mode, part, smoke)}_v1"
    f = d / (f"g8_scores_{mode}_p{part}" + ("_smoke" if smoke else "") + ".json")
    return json.loads(f.read_text())


def _corr(a: list[float], b: list[float]) -> float:
    import numpy as np
    if len(a) < 3:
        return float("nan")
    return float(np.corrcoef(np.array(a, float), np.array(b, float))[0, 1])


def validate(mode: str, part: int, smoke: int = 0) -> dict:
    """Dump checks: every list scored by all four scorers, the same candidate keys as bank-np's dicts, the right
    checkpoints; mode 'final' also the parity against bank-np's own dicts (GPU fp16 there, CPU fp32 here)."""
    import numpy as np
    from scipy.stats import spearmanr
    D = load_part(mode, part, smoke)
    st = json.loads((BANKNP / "bank_e160_state.json").read_text())
    rep = {"mode": mode, "part": part, "smoke": smoke, "lists": len(D["mids"]), "seconds": D["seconds"],
           "device": D["device"], "threads": D["threads"], "torch": D["torch"],
           "checkpoints": D["audit"].get("g8_checkpoints"), "g8_seconds": D["audit"].get("g8_seconds"),
           "missing": {k: len(v) for k, v in D["missing"].items()}}
    want_cv = {"best_validation_v10_fwdfrag.pt", "best_validation_v9_fwdfrag.pt", "best_validation_crossphys.pt",
               "v7_g_xinst_best/final_model.pt", "best_validation_v11_isomercross.pt"}
    want_final = {"final_v10_fwdfrag.pt", "best_validation_v10_fwdfrag.pt", "final_v9_fwdfrag.pt", "final_crossphys.pt",
                  "v7_g_xinst_final/final_model.pt", "best_validation_v11_isomercross.pt", "final_v11_isomercross.pt"}
    rep["checkpoints_ok"] = set(rep["checkpoints"] or []) == (want_cv if mode == "cv" else want_final)
    keys_ok, par = 0, {}
    for k in ("v10", "v9", "cp", "v11"):
        a_all, b_all, rho, none_mis = [], [], [], 0
        for m in D["mids"]:
            ours, ref = D["scores"][k].get(m) or {}, st["scorers"][k].get(m) or {}
            keys_ok += set(ours) == set(ref)
            xs = [(ours[s], ref[s]) for s in ref if s in ours and ours[s] is not None and ref[s] is not None]
            none_mis += sum((ours.get(s) is None) != (ref.get(s) is None) for s in ref)
            if xs:
                a, b = zip(*xs)
                a_all += a
                b_all += b
                if len(xs) >= 3 and np.std(a) > 0 and np.std(b) > 0:
                    rho.append(spearmanr(a, b).correlation)
        par[k] = {"pearson_all": round(_corr(a_all, b_all), 5),
                  "median_abs_diff": round(float(np.median(np.abs(np.array(a_all) - np.array(b_all)))), 6) if a_all else None,
                  "per_list_spearman_median": round(float(np.median(rho)), 4) if rho else None,
                  "lists_spearman_below_0.9": int(sum(r < 0.9 for r in rho)), "none_pattern_mismatch": none_mis}
    rep["candidate_keys_equal_bank_np"] = f"{keys_ok} / {4 * len(D['mids'])}"
    rep["vs_bank_np_dicts"] = par    # mode final: parity; mode cv: how far the honest scorers move
    return rep


# --- 3. TimNP-CV-500 vs bank-np, the cv178 subset -----------------------------------------------------------------

def lists(write: bool = True) -> dict:
    import pandas as pd
    cv = pd.read_csv(JN_DIR / "timnp_cv500_inchikey14.csv")
    ex = pd.read_csv(JN_DIR / "cv_excluded_train_inchikey14.csv")
    t = pd.read_parquet(NP_DIR / "run222" / "bank_truth.parquet")
    te = pd.read_parquet(NP_DIR / "run222" / "bank_test.parquet")
    cvk, exk = set(cv.inchikey14), set(ex.inchikey14)
    t["in_timnp"] = t.ik14.isin(cvk) | t.ik14_plain.isin(cvk)
    t["in_cv_excluded"] = t.ik14.isin(exk) | t.ik14_plain.isin(exk)
    keep = t[t.in_timnp]
    excl = [ln.strip() for ln in (NP_DIR / "bank_exclude_ik14.txt").read_text().split() if ln.strip()]
    full = pd.read_parquet(NP_DIR / "bank_truth.parquet")   # all 250 np-examples (the 28 heavy ones were not run)
    own = set(full.ik14) | set(full.ik14_plain)
    rep = {"timnp_cv500": len(cv), "timnp_np_examples": int(cv.is_enveda_np_examples.sum()),
           "timnp_enveda180": int((cv.is_enveda_np_examples == 0).sum()), "cv_excluded": len(ex),
           "cv_excluded_roles": ex.cv_holdout_role.value_counts().to_dict(),
           "run222_in_timnp": int(t.in_timnp.sum()), "run222_in_cv_excluded": int(t.in_cv_excluded.sum()),
           "bank250_mass_gt600_in_timnp": None, "cv178_spectra": int(te.molecule_id.isin(set(keep.molecule_id)).sum()),
           "bank_exclude_twins_not_own": sorted(set(excl) - own),
           "twins_in_cv_excluded": sorted((set(excl) - own) & exk)}
    heavy = full[full.mono_mass > 600]
    rep["bank250_mass_gt600_in_timnp"] = int((heavy.ik14.isin(cvk) | heavy.ik14_plain.isin(cvk)).sum())
    if write:
        CV_DIR.mkdir(parents=True, exist_ok=True)
        keep.drop(columns=["in_timnp", "in_cv_excluded"]).to_parquet(CV_DIR / "bank_truth.parquet", index=False)
        te[te.molecule_id.isin(set(keep.molecule_id))].to_parquet(CV_DIR / "bank_test.parquet", index=False)
        rep["written"] = str(CV_DIR.relative_to(ROOT))
    return rep


# --- 4. assemble the honest bank directory --------------------------------------------------------------------------

NEURAL = ("v10", "v9", "cp", "v11")
REPLAYED = ("submission_pre_strat.csv", "submission_pre_rrf.csv", "bank_lists_fork.csv", "submission_pre_nlc.csv",
            "bank_lists_nlc.csv", "submission_pre_c2probe.csv", "bank_lists_final.csv", "submission.csv",
            "bank_e160_state.json", "w4_scores.json", "bank_swap_all.json")
STAGE_FILES = {"e160": ("submission_pre_strat.csv",),
               "fork": ("submission_pre_rrf.csv", "bank_lists_fork.csv", "submission_pre_nlc.csv"),
               "nlc": ("bank_lists_nlc.csv", "submission_pre_c2probe.csv"),
               "final": ("bank_lists_final.csv", "submission.csv")}


def merged(mode: str, nparts: int) -> dict:
    """{scorer: {mid: {smiles: score}}} over the parts of ``mode``; every bank-np list exactly once."""
    out = {k: {} for k in NEURAL}
    seen = set()
    for p in range(nparts):
        D = load_part(mode, p)
        assert D["mode"] == mode and D["nparts"] == nparts and not D["smoke"], (D["mode"], D["nparts"], D["smoke"])
        assert not (set(D["mids"]) & seen)
        seen |= set(D["mids"])
        for k in NEURAL:
            for m in D["mids"]:
                out[k][m] = D["scores"][k].get(m) or {}
    st = json.loads((BANKNP / "bank_e160_state.json").read_text())
    assert seen == set(st["top25_by_mid"]), (len(seen), len(st["top25_by_mid"]))
    return out


class Chain:
    """bank-np's tail after e160, replayed for any four-scorer dicts (W20's verified chain: make_iceft.e160_replay ->
    STRAT -> NLC (eval_bank_all.step_nlc) -> swap arm a15 (eval_stack_hj.swap_lists))."""

    def __init__(self):
        import eval_bank_all as eb
        import eval_bank_np as enp
        import eval_w4_bank as ew
        import make_iceft as mi
        enp._use(enp.RUN_DIR)
        self.eb, self.ew, self.mi = eb, ew, mi
        self.B = eb.load_bank(BANKNP, "np")
        self.st = json.loads((BANKNP / "bank_e160_state.json").read_text())
        self.pre = ew.read_lists(BANKNP / "submission_pre_e160.csv")
        self.post = ew.read_lists(BANKNP / "submission_pre_strat.csv")
        self.weak = set(json.loads((BANKNP / "bank_dump.json").read_text())["weak"]["weak_group"])
        self.form: dict = {}
        self.inp = mi.e160_input(self.st, self.post, self.form)

    def run(self, neural: dict) -> dict:
        import dataclasses
        import eval_stack_hj as es
        sc = dict(self.st["scorers"], **{k: neural[k] for k in NEURAL})
        st = dict(self.st, scorers=sc)
        rep = self.mi.e160_replay(st, sc["ice"], self.inp, self.form)
        e160 = {m: rep[m] + self.post[m][25:] for m in self.post}
        fork = {m: (self.pre[m] if m in self.weak else e160[m]) for m in self.post}
        nlc = self.eb.step_nlc(self.B, fork, {})
        B2 = dataclasses.replace(self.B, scores=dict(self.B.scores, **{k: neural[k] for k in NEURAL}))
        final, fired, _ = es.swap_lists(B2, nlc, es.SWAPS["swap_a15"])
        return {"e160": e160, "fork": fork, "nlc": nlc, "final": final, "fired": sorted(fired), "B": B2}

    def kernel(self) -> dict:
        r = self.ew.read_lists
        return {"e160": self.post, "fork": r(BANKNP / "bank_lists_fork.csv"), "nlc": r(BANKNP / "bank_lists_nlc.csv"),
                "final": r(BANKNP / "bank_lists_final.csv")}


def _write_lists(path: Path, lists: dict, order_from: Path) -> None:
    import pandas as pd
    ref = pd.read_csv(order_from, dtype=str, keep_default_na=False)
    col = ref.columns[1]
    ref[col] = [";".join(lists[str(m)]) for m in ref.iloc[:, 0].astype(str)]
    ref.to_csv(path, index=False)


def assemble(nparts: int = 2) -> dict:
    import eval_arbiter_bank as ea
    cv = merged("cv", nparts)
    C = Chain()
    kern = C.kernel()
    own = C.run({k: C.st["scorers"][k] for k in NEURAL})            # bank-np's own dicts: must equal the kernel
    rep = {"self_check_kernel_dicts": {s: sum(own[s][m] == kern[s][m] for m in kern[s]) for s in kern},
           "n_lists": len(kern["final"])}
    assert all(v == rep["n_lists"] for v in rep["self_check_kernel_dicts"].values()), rep
    fin_parts = [p for p in range(nparts) if (OUT / f"{slug('final', p, 0)}_v1").is_dir()]
    if len(fin_parts) == nparts:                                      # parity control: CPU final dicts
        fd = merged("final", nparts)
        Rf = C.run(fd)
        rep["parity_cpu_final_vs_kernel"] = {s: sum(Rf[s][m] == kern[s][m] for m in kern[s]) for s in kern}
        rep["parity_cpu_final_vs_kernel"]["rank1_final"] = sum(Rf["final"][m][0] == kern["final"][m][0] for m in kern["final"])
    R = C.run(cv)
    rep["honest_lists_changed_vs_bank_np"] = {s: sum(R[s][m] != kern[s][m] for m in kern[s]) for s in kern}
    rep["honest_rank1_changed_vs_bank_np"] = {s: sum(R[s][m][0] != kern[s][m][0] for m in kern[s]) for s in kern}
    rep["swap_a15_fired"] = {"bank_np": own["fired"], "honest": R["fired"]}
    if HONEST_DIR.exists():
        shutil.rmtree(HONEST_DIR)
    shutil.copytree(BANKNP, HONEST_DIR)
    for stage, names in STAGE_FILES.items():
        for n in names:
            _write_lists(HONEST_DIR / n, R[stage], BANKNP / n)
    st = json.loads((BANKNP / "bank_e160_state.json").read_text())
    st["scorers"].update({k: cv[k] for k in NEURAL})
    st["g8"] = {"note": "four jnliang scorers rescored with the Stage-1 CV checkpoints (scripts/g8_honest_bank.py)",
                "source": [f"{slug('cv', p, 0)}_v1" for p in range(nparts)]}
    (HONEST_DIR / "bank_e160_state.json").write_text(json.dumps(st))
    (HONEST_DIR / "w4_scores.json").write_text(json.dumps({k: cv[k] for k in NEURAL}))
    B = R["B"]
    allf = {}
    for arm in ("a", "b"):
        e, _ = ea.sanpier_arm(arm, R["nlc"], B.scores, B.lm, B.form, B.key)
        allf[arm] = e
    allf["c"] = ea.sanpier_arm_c(R["nlc"], HONEST_DIR, B.key)
    (HONEST_DIR / "bank_swap_all.json").write_text(json.dumps(allf, default=float))
    for n in REPLAYED:
        assert (HONEST_DIR / n).is_file(), n
    rep["files_replayed"] = list(REPLAYED)
    rep["files_copied_from_bank_np"] = sorted(p.name for p in HONEST_DIR.iterdir() if p.name not in REPLAYED)
    rep["sha256"] = {n: _sha(HONEST_DIR / n) for n in REPLAYED}
    (HONEST_DIR / "g8_manifest.json").write_text(json.dumps(rep, indent=1, default=str))
    kc.say(json.dumps({k: v for k, v in rep.items() if k not in ("files_copied_from_bank_np", "sha256")}, default=str))
    return rep


def parity(nparts: int = 2) -> dict:
    """Parity control: bank-np's unchanged checkpoints rescored on CPU (mode final), replayed through the same chain,
    against the kernel's own lists (GPU fp16 there). Written into the honest bank's g8_manifest.json."""
    C = Chain()
    kern = C.kernel()
    Rf = C.run(merged("final", nparts))
    rep = {s: sum(Rf[s][m] == kern[s][m] for m in kern[s]) for s in kern}
    rep["rank1_final"] = sum(Rf["final"][m][0] == kern["final"][m][0] for m in kern["final"])
    rep["n_lists"] = len(kern["final"])
    rep["swap_a15_fired"] = Rf["fired"]
    man_p = HONEST_DIR / "g8_manifest.json"
    if man_p.is_file():
        man = json.loads(man_p.read_text())
        man["parity_cpu_final_vs_kernel"] = rep
        man_p.write_text(json.dumps(man, indent=1, default=str))
    kc.say(json.dumps(rep, default=str))
    return rep


# --- 5. the full bank-kernel variant (GPU run): bank-np's notebook with the CV substitution ---------------------------

FULL_SLUG, FULL_TITLE = "casmi26-0527-bank-npcv", "CASMI26 0527 bank npcv"
FULL_NB = NB_DIR / f"{FULL_SLUG}.ipynb"
FULL_LEASE_MIN = 240


def timnp_bank_ids() -> list[str]:
    """The np-examples of TimNP-CV-500 (206: the 178 run molecules of bank-np plus the 28 above 600 Da)."""
    import pandas as pd
    cvk = set(pd.read_csv(JN_DIR / "timnp_cv500_inchikey14.csv").inchikey14)
    t = pd.read_parquet(NP_DIR / "bank_truth.parquet")
    return sorted(t.molecule_id[t.ik14.isin(cvk) | t.ik14_plain.isin(cvk)].astype(str))


def full_notebook(ids: list[str] | None = None) -> tuple[dict, dict]:
    import make_bank_np as mbn
    import make_rrf_bank as mb
    mb.use_bank("np")
    nb = mb.build()
    cells = nb["cells"]
    assert cells[2].get("id") == "w4-bank-setup"
    keep = list(ids if ids is not None else timnp_bank_ids())
    cells[2]["source"] = mbn.patch_setup(_src(cells[2]), keep)
    mbn.patch_extlib(cells)
    mbn._frozen_edit(cells, mbn._patch_frozen_extref, "frozen cell 36 external-reference cache skips the bank structures")
    nb, status = mbn.apply_src0(nb)
    i = e160_cell_index(nb)
    c = nb["cells"][i]
    new = cv_subst(unpack(_src(c)), "cv")
    c["source"] = repack(_src(c), new, "# ours (G8 honest NP bank): e160 loads only the Stage-1 CV scorer checkpoints "
                         "(jnliang TimNP-CV-500 held out), sha256-pinned; scripts/g8_honest_bank.py cv_subst")
    for cc in nb["cells"]:
        if cc["cell_type"] == "code":
            compile(_src(cc), cc.get("id", "?"), "exec")
    meta = {"keep": len(keep), "src0": status, "e160_cell": i, "cv_subst": True,
            "e160_sha256": hashlib.sha256(new.encode()).hexdigest()}
    nb["metadata"].setdefault("w4_rrf", {}).setdefault("bank", {})["g8"] = meta
    return nb, meta


def write_full(ids: list[str] | None = None) -> Path:
    nb, meta = full_notebook(ids)
    NB_DIR.mkdir(parents=True, exist_ok=True)
    FULL_NB.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {FULL_NB.relative_to(ROOT)}: {len(nb['cells'])} cells, {FULL_NB.stat().st_size / 1e6:.2f} MB; {meta}")
    return FULL_NB


def push_full(a: argparse.Namespace) -> int:
    """GPU push of the full variant (docs/AGENT_RULES.md leases; scripts/gpu_slots.py --free must exit 0)."""
    import subprocess
    import make_bank_np as mbn
    import make_rrf as mr
    nb = json.loads(FULL_NB.read_text(encoding="utf-8"))
    st = (nb["metadata"].get("w4_rrf", {}).get("bank", {}).get("g8") or {})
    assert str(st.get("src0", "")).startswith("make_src0.") and st.get("cv_subst"), st
    chk = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_src0.py"), "check", str(FULL_NB)],
                         capture_output=True, text=True)
    if "CHECK OK" not in chk.stdout:
        kc.die("make_src0 check did not print CHECK OK")
    while subprocess.run([sys.executable, str(ROOT / "scripts" / "gpu_slots.py"), "--free"]).returncode != 0:
        kc.say("  GPU slots busy - check again in 180 s")
        time.sleep(180)
    body = mbn._body(OWNER, nb)
    body.update(slug=f"{OWNER}/{FULL_SLUG}", newTitle=FULL_TITLE)
    lease = ROOT / "logs" / "gpu_lease" / FULL_SLUG
    lease.parent.mkdir(parents=True, exist_ok=True)
    lease.write_text(f"G8 {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {FULL_LEASE_MIN}\n")
    a.yield_to, a.retry_gpu_s, a.retry_every_s, a.arm = "", 6 * 3600.0, 300.0, ""
    d = mr._save(body, a, OWNER)
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    with (NB_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": FULL_SLUG, "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    return 0


# --- 6. replay: point the unchanged eval scripts at the honest bank, and the arm table ----------------------------------

HJ_NP = OUT / "w2-hjbank-np-cpu_latest" / "hj_bank_scores.parquet"   # DreaMS scores of the bank-np lists (W2 CPU kernel)
HONEST95 = NP_DIR / "honest95" / "bank_truth.parquet"
BOARD = {  # public reads (docs/SUBMISSIONS.md), arm minus reference
    "#12 swap vs #7 fork": +0.004, "#14 swap-b vs #12 swap": 0.000, "#13 swap-fix vs #12 swap": 0.000,
    "#11 W4-a vs #7 fork": -0.004, "#15 swap-dreams vs #12 swap": -0.022, "#16 dreams-swapb-last vs #15 swap-dreams": +0.004,
}


def point_scripts_at(bank_dir: Path = HONEST_DIR, truth_dir: Path = CV_DIR) -> None:
    """Module constants of eval_bank_np / g4_caps / w20_dropin_parity / g5_own_scorer -> the honest bank (their code
    unchanged). Call before using them; truth_dir = the molecule subset (cv178: TimNP-CV-500 run molecules)."""
    import eval_bank_all as eb
    import eval_bank_np as enp
    enp.RUN_DIR = truth_dir
    enp._use(truth_dir)
    eb.BANK_DIRS["np"] = truth_dir
    import g4_caps as g4
    g4.BANKS = {"np": bank_dir}
    import w20_dropin_parity as w20
    w20.BANKNP = bank_dir
    w20.Chain.__init__.__defaults__ = (bank_dir,)
    import g5_own_scorer as g5
    g5.BANKNP, g5.RUN = bank_dir, truth_dir
    g5._BANK = None


def _compare(B, arm: dict, ref: dict, mids, n_boot: int) -> dict:
    import numpy as np
    import eval_bank_all as eb
    mids = [m for m in B.mids if m in set(mids)]
    a = np.array([eb.rr(B, arm[m], m) for m in mids])
    r = np.array([eb.rr(B, ref[m], m) for m in mids])
    d = a - r
    lo, hi = eb.boot_ci(d, n_boot)
    return {"n": len(mids), "arm_mrr": round(float(a.mean()), 4), "ref_mrr": round(float(r.mean()), 4),
            "delta": round(float(d.mean()), 4), "ci90": [round(lo, 4), round(hi, 4)],
            "gained": int(((a == 1.0) & (r < 1.0)).sum()), "lost": int(((r == 1.0) & (a < 1.0)).sum()),
            "lists_changed": int(sum(arm[m] != ref[m] for m in mids)), "improved": int((d > 1e-12).sum()),
            "worsened": int((d < -1e-12).sum())}


def stacks(bank_dir: Path, truth_dir: Path) -> tuple:
    """All replayable board stacks on one bank directory (lists over the truth subset)."""
    import eval_bank_all as eb
    import eval_bank_hj as eh
    import eval_stack_hj as es
    import eval_w4_bank as ew
    point_scripts_at(bank_dir, truth_dir)
    B = eb.load_bank(bank_dir, "np")
    # every arm runs on ALL the bank's lists, as the kernel does (caps, eligibility ranks and quantile locks are
    # computed over all 222 lists); only the scoring is restricted to the truth subset (_compare, arm_table)
    fork = {m: list(L) for m, L in B.lists.items()}
    nlc_all = ew.read_lists(bank_dir / "bank_lists_nlc.csv")
    nlc = {m: nlc_all[m] for m in fork}
    L = {"#7 fork": fork}
    L["#12 swap"], _, _ = es.swap_lists(B, fork, es.SWAPS["swap_a15"])
    L["#14 swap-b = final 1"], _, st1 = es.swap_lists(B, fork, es.SWAPS["swap_b6"])
    L["final 1 b15"], _, st1b = es.swap_lists(B, fork, (("a", 15, False), ("b", 15, True)))
    L["NLC"] = nlc
    L["final 2"], _, _ = es.swap_lists(B, nlc, es.SWAPS["swap_a15"])
    L["final 2 b15"], _, st2b = es.swap_lists(B, nlc, (("a", 15, False), ("b", 15, True)))
    L["#11 W4-a"] = eb.step_rrf(B, fork, {}, mode="w4a")
    if HJ_NP.is_file():
        S = eh.load_scores(HJ_NP)
        L["#15 swap-dreams"], _ = es.dreams_lists(B, S, L["#12 swap"])
        Dt, _ = es.dreams_lists(B, S, L["#12 swap"], lib_tail=True)
        L["#16 dreams-swapb-last"], _, _ = es.swap_lists(B, Dt, es.POST["ab6"])
    fired = {"final 1 (b6 cap 10)": st1, "final 1 b15": st1b, "final 2 b15": st2b}
    return B, L, fired


PAIRS = (  # (arm, reference, board key or None)
    ("#12 swap", "#7 fork", "#12 swap vs #7 fork"),
    ("#14 swap-b = final 1", "#12 swap", "#14 swap-b vs #12 swap"),
    ("#11 W4-a", "#7 fork", "#11 W4-a vs #7 fork"),
    ("#15 swap-dreams", "#12 swap", "#15 swap-dreams vs #12 swap"),
    ("#16 dreams-swapb-last", "#15 swap-dreams", "#16 dreams-swapb-last vs #15 swap-dreams"),
    ("final 2", "#12 swap", None),
    ("final 2", "#7 fork", None),
    ("final 1 b15", "#14 swap-b = final 1", None),
    ("final 2 b15", "final 2", None),
    ("final 2 b15", "#14 swap-b = final 1", None),
    ("final 1 b15", "final 2", None),
)


G9_SUBSETS = ROOT / "splits" / "g9_glice_subsets.csv"   # G9 (docs/G9_GLICE_VOTE.md 1.4): MassSpecGym fold per truth


def msg_split() -> dict[str, set]:
    """bank-np molecules by MassSpecGym exposure of the stock ICEBERG / GLACIER weights (G9): train fold vs the rest
    (val, test, absent)."""
    import pandas as pd
    d = pd.read_csv(G9_SUBSETS)
    d = d[d.bank == "np"]
    return {"msg_train": set(d.molecule_id[d.msg_fold == "train"].astype(str)),
            "off_train": set(d.molecule_id[d.msg_fold != "train"].astype(str)),
            "glice_honest": set(d.molecule_id[d.glice_honest.astype(bool)].astype(str))}


SPLITS = ("all", "msg_train", "off_train")


def arm_table(n_boot: int = 5000) -> dict:
    """The arm deltas on: bank-np as run (leaky, 222), bank-np on the cv178 molecules (leaky), the honest bank (cv178).
    The last two are the same molecules and the same upstream lists: the difference is the checkpoints only. Each pair
    is read on all molecules and split by G9's MassSpecGym exposure (train fold vs off-train)."""
    import pandas as pd
    out = {}
    cv_ids = set(pd.read_parquet(CV_DIR / "bank_truth.parquet").molecule_id.astype(str))
    sp = msg_split()
    import eval_bank_all as eb
    for name, d, tdir in (("bank-np 222 (leaky)", BANKNP, NP_DIR / "run222"),
                          ("bank-np cv178 (leaky)", BANKNP, CV_DIR),
                          ("honest cv178", HONEST_DIR, CV_DIR)):
        if not d.is_dir():
            continue
        B, L, fired = stacks(d, tdir)
        subs = {"all": set(B.mids), "msg_train": set(B.mids) & sp["msg_train"], "off_train": set(B.mids) & sp["off_train"]}
        res = {"n": {k: len(v) for k, v in subs.items()},
               "mrr": {k: round(sum(eb.rr(B, v[m], m) for m in B.mids) / len(B.mids), 4) for k, v in L.items()},
               "top1": {k: sum(eb.rr(B, v[m], m) == 1.0 for m in B.mids) for k, v in L.items()},
               "fired": fired, "pairs": {}}
        for arm, ref, bk in PAIRS:
            if arm in L and ref in L:
                rows = {k: _compare(B, L[arm], L[ref], subs[k], n_boot) for k in SPLITS}
                rows["board"] = BOARD.get(bk) if bk else None
                res["pairs"][f"{arm} vs {ref}"] = rows
        out[name] = res
        assert name == "bank-np 222 (leaky)" or set(B.mids) == cv_ids
    return out


def doses(bank_dir: Path, truth_dir: Path, n_boot: int = 5000) -> list[dict]:
    """G4's arm-b cap dose (scripts/g4_caps.py caps) on one bank, with every arm run on all the bank's lists (g4_caps
    restricts the lists to the truth subset first, which on a subset lets lower-margin lists take the cap); read on
    all molecules and by G9's MassSpecGym split."""
    import eval_stack_hj as es
    import eval_w4_bank as ew
    point_scripts_at(bank_dir, truth_dir)
    B, L, _ = stacks(bank_dir, truth_dir)
    sp = msg_split()
    fork = {m: list(v) for m, v in B.lists.items()}
    nlc_all = ew.read_lists(bank_dir / "bank_lists_nlc.csv")
    nlc = {m: nlc_all[m] for m in fork}
    out = []
    for chain, base, ref_spec in (("final 1", fork, (("a", 15, False), ("b", 10, True))),
                                  ("final 2", nlc, (("a", 15, False),))):
        ref, _, _ = es.swap_lists(B, base, ref_spec)
        for cap in (10, 12, 15, 20, 25, None):
            arm, _, st = es.swap_lists(B, base, (("a", 15, False), ("b", cap if cap else 10 ** 6, True)))
            for split, sub in (("all", set(B.mids)), ("msg_train", set(B.mids) & sp["msg_train"]),
                               ("off_train", set(B.mids) & sp["off_train"])):
                row = _compare(B, arm, ref, sub, n_boot)
                out.append({"chain": chain, "b_cap_per400": cap or "none", "split": split,
                            "b_cap_scaled": st["b6"]["cap"] if cap else "none",
                            "b_eligible": st["b6"]["eligible"], "b_fired": st["b6"]["fired"], **row})
    return out


def stage_rows(bank_dir: Path, truth_dir: Path) -> list[dict]:
    import eval_bank_all as eb
    import eval_bank_np as enp
    B, L, _ = stacks(bank_dir, truth_dir)
    return enp.stage_table(B, {f"offline: {k}": v for k, v in L.items() if k not in ("#7 fork", "NLC")})


def md_arms(r: dict) -> str:
    names = list(r)
    out = ["| arm vs reference | split | board | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
    for k in r[names[-1]]["pairs"]:
        for sp in SPLITS:
            cells = []
            for nm in names:
                x = (r[nm]["pairs"].get(k) or {}).get(sp)
                cells.append("-" if x is None else f"{x['delta']:+.4f} [{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] "
                             f"+{x['gained']}/-{x['lost']}")
            b = r[names[-1]]["pairs"][k].get("board") if sp == "all" else None
            out.append(f"| {k if sp == 'all' else ''} | {sp} | {'-' if b is None else f'{b:+.3f}'} | "
                       + " | ".join(cells) + " |")
    out += ["", "n per split: " + "; ".join(f"{nm}: " + ", ".join(f"{k} {v}" for k, v in r[nm]["n"].items())
                                            for nm in names), "",
            "| stack | " + " | ".join(f"{nm} MRR (top 1)" for nm in names) + " |", "|---|" + "---|" * len(names)]
    for k in r[names[-1]]["mrr"]:
        out.append(f"| {k} | " + " | ".join(f"{r[nm]['mrr'].get(k, float('nan')):.4f} ({r[nm]['top1'].get(k, '-')})"
                                           for nm in names) + " |")
    return "\n".join(out)


def md_doses(dd: dict) -> str:
    names = list(dd)
    out = ["| chain | arm-b cap per 400 (scaled) | split | " + " | ".join(f"{nm}: fired / eligible, delta [90% CI], rank 1"
                                                               for nm in names) + " |",
           "|---|---|---|" + "---|" * len(names)]
    for i, row in enumerate(dd[names[-1]]):
        cells = []
        for nm in names:
            x = dd[nm][i]
            cells.append(f"{x['b_fired']} / {x['b_eligible']}, {x['delta']:+.4f} [{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] "
                         f"+{x['gained']}/-{x['lost']}")
        out.append(f"| {row['chain']} | {row['b_cap_per400']} ({row['b_cap_scaled']}) | {row['split']} | "
                   + " | ".join(cells) + " |")
    return "\n".join(out)


# --- CLI ----------------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("lists", "build", "push", "wait", "fetch", "validate", "assemble", "parity",
                                    "replay", "notebook", "push-full"))
    ap.add_argument("--mode", choices=("cv", "final"), default="cv")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--nparts", type=int, default=2)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    if a.cmd == "lists":
        print(json.dumps(lists(), indent=1, default=str))
    elif a.cmd == "build":
        print(write_rescore(a.mode, a.part, a.nparts, a.smoke))
    elif a.cmd == "push":
        print(json.dumps(push_rescore(a.mode, a.part, a.nparts, a.smoke), default=str))
    elif a.cmd == "wait":
        sl = slug(a.mode, a.part, a.smoke)
        st = wait_rescore(sl)
        print("STATUS", st, flush=True)
        if a.fetch:
            print("fetched", fetch_rescore(sl), flush=True)
    elif a.cmd == "fetch":
        print(fetch_rescore(slug(a.mode, a.part, a.smoke)))
    elif a.cmd == "validate":
        print(json.dumps(validate(a.mode, a.part, a.smoke), indent=1, default=str))
    elif a.cmd == "assemble":
        assemble(a.nparts)
    elif a.cmd == "parity":
        parity(a.nparts)
    elif a.cmd == "replay":
        r = {"arms": arm_table(a.boot)}
        print(md_arms(r["arms"]))
        r["doses"] = {nm: doses(d, CV_DIR, a.boot) for nm, d in (("bank-np cv178 (leaky)", BANKNP),
                                                                    ("honest cv178", HONEST_DIR)) if d.is_dir()}
        r["stages"] = {nm: stage_rows(d, CV_DIR) for nm, d in (("bank-np cv178 (leaky)", BANKNP),
                                                               ("honest cv178", HONEST_DIR)) if d.is_dir()}
        print(md_doses(r["doses"]))
        if a.json:
            Path(a.json).parent.mkdir(parents=True, exist_ok=True)
            Path(a.json).write_text(json.dumps(r, indent=1, default=str))
    elif a.cmd == "notebook":
        write_full()
    elif a.cmd == "push-full":
        return push_full(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
