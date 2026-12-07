"""W12: our own DreaMS-GINE weights (finals eligibility).

Builds private Kaggle notebooks that re-run hukumjailer's public DreaMS-GINE training chain under our account. The
author's notebooks are carried cell for cell: the setup cell and the source cell (it writes the backbone, the GINE
encoder, the model, the data preparation and the trainer) stay byte-identical and are pinned by sha256. Only the
two run cells (prepare, train) of the full-train jobs change their arguments, and the full-train GINE job patches 5
lines of the trainer in the kernel (FULL_PATCH, each anchor asserted once). Nothing third-party runs on this
machine: the sources are read as text (json, ast.parse), never executed or imported.

Jobs (GPU T4 x2, private, internet off; slugs start with casmi so that scripts/gpu_slots.py counts them):
    v3-full       stage A from the DreaMS SSL checkpoint, all identity folds (author's v3 fold-1 notebook; run cells:
                  val_fold -1, version w12_dreams_v3_full)
    v3-f1         stage A as published (fold 1 held out), the author's notebook verbatim
    gine-full     stage B (adds the 4-layer GINE graph tower), all identity folds, warm start = our v3-full
    gine-full-hj  stage B, all identity folds, warm start = hukumjailer's public v3 fold-1 checkpoint (no stage A)
    gine-f0       stage B as published, fold 0 held out, warm start = hukumjailer's v2 (fold-0 notebook verbatim)
    gine-f1       stage B as published, fold 1 held out, warm start = hukumjailer's v3 (fold-1 notebook verbatim)
    gine-f1-own   stage B fold 1 verbatim, warm start = our v3-f1 (the published fold-1 chain re-run from SSL)
Nothing is held out of the full-train jobs except what the author's prepare step always drops: the 250 structures
of the np-examples panel (and any NIST-tagged row: none in train.parquet).

CPU (no GPU, no lease): ``bank-notebook`` / ``bank-push`` / ``bank-fetch`` score the bank v1 lists with our finished
models in a private CPU kernel (w12-dgown-bank-cpu) built from W2's bank-scoring cells (scripts/make_hjrrf.py) and
scripts/hj_cell.py; each model gets its own key (dgF, dgH, dgR0, dgR1, dgS1), pinned by the sha256 of the
config.json that ``fetch`` downloaded. The output feeds ``scripts/eval_dreams_bank.py --extra``.

Usage::

    python scripts/make_dg_train.py validate                      # build every job, check pins and the patch
    python scripts/make_dg_train.py notebook --job gine-full
    python scripts/make_dg_train.py push --job v3-full --after-verdict [--wait --fetch]
    python scripts/make_dg_train.py fetch --job gine-full --version-tag v1
    python scripts/make_dg_train.py bank-notebook --jobs gine-full,gine-f1 [--tags v1,v1]
    python scripts/make_dg_train.py bank-push --jobs gine-full,gine-f1 [--wait --fetch]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
SRC_DIR = ROOT / "data" / "external" / "kaggle_notebooks"      # the author's notebooks (GetKernel source + meta)
OUT_DIR = ROOT / "dist" / "kaggle" / "dg_train"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "W12"
AUTHOR = "hukumjailer"

# The author's notebooks as read (GetKernel source, versions W2 audited in docs/W2_HJ_RRF.md section 2).
SRC = {
    "v3-f1": {"kernel": "casmi26-dreams-v3-fold1-isomer-hardened", "version": 1,
              "sha256": "7fbd147542069eba16c38feb99a1c1ff180821596cba9d70a6b90313a45780c6"},
    "gine-f0": {"kernel": "casmi26-dreams-gine-fold0", "version": 2,
                "sha256": "1c8bff47b57aa8ae9a1aa65a270516a0210d70624fee3593f513cbcbc352ebe2"},
    "gine-f1": {"kernel": "casmi26-dreams-gine-fold1", "version": 4,
                "sha256": "22a91a9f1f472e0a4ff9c3248b50e7a1c8ace7a8a45dd9ea1c9f72deae54e2e1"},
}
# sha256 (utf-8) of the files the source cell writes; the three model modules equal scripts/hj_cell.py _HJ_CODE_PINS,
# so the cell accepts our output directories.
FILE_PINS = {
    "dreams_backbone.py": "dc71d73817ee64a7d1a66ba9fd2af5820d23a3066570bc2ca74ae5b4195937cd",
    "gine_encoder.py": "8847b056af5c926828ea1c1b12ad3cbf45184524f782e23d157be3ef70c66500",
    "dreams_gine_model.py": "7101916432bf10280b5958621fc837013ab49e6e002bc4a127d4cbbd814ee6df",
    "gine-f1/train_dreams_gine.py": "5cf94e4670c62ea1af3c96bc761c916cd068ca250f56692fb7297615ad92c0eb",
}
SSL_DATASET = "ahmedberatozer/casmi26-dreams-ssl-readiness-v1"   # official DreaMS ssl_model.ckpt (sha checked in-kernel)
HJ_V2 = f"{AUTHOR}/casmi26-dreams-v2-isomer-hardened-dual-encoder"
HJ_V3 = f"{AUTHOR}/casmi26-dreams-v3-fold1-isomer-hardened"

FULL_OUT = {"gine-full": ("dreams_gine_full_scorer", "w12_dreams_gine_full_v1"),
            "gine-full-hj": ("dreams_gine_fullhj_scorer", "w12_dreams_gine_fullhj_v1")}
# job -> source notebook, kind, slug, output directory, warm-start kernel (None / own job / author kernel), minutes
JOBS = {
    "v3-full": {"src": "v3-f1", "stage": "A", "full": True, "out": "dreams_v3_scorer", "base": None, "min": 185},
    "v3-f1": {"src": "v3-f1", "stage": "A", "full": False, "out": "dreams_v3_scorer", "base": None, "min": 185},
    "gine-full": {"src": "gine-f1", "stage": "B", "full": True, "out": FULL_OUT["gine-full"][0],
                  "base": ("own", "v3-full"), "min": 170},
    "gine-full-hj": {"src": "gine-f1", "stage": "B", "full": True, "out": FULL_OUT["gine-full-hj"][0],
                     "base": ("hj", HJ_V3), "min": 170},
    "gine-f0": {"src": "gine-f0", "stage": "B", "full": False, "out": "dreams_gine_scorer", "base": ("hj", HJ_V2),
                "min": 170},
    "gine-f1": {"src": "gine-f1", "stage": "B", "full": False, "out": "dreams_gine_fold1_scorer",
                "base": ("hj", HJ_V3), "min": 170},
    "gine-f1-own": {"src": "gine-f1", "stage": "B", "full": False, "out": "dreams_gine_fold1_scorer",
                    "base": ("own", "v3-f1"), "min": 170},
}
for _j, _d in JOBS.items():
    _d["slug"] = f"casmi26-w12-dg-{_j}"
    _d["title"] = _d["slug"].replace("-", " ")
# bank-scoring key of each finished stage-B job (scripts/eval_dreams_bank.py --extra reads these columns)
KEYS = {"gine-full": "dgF", "gine-full-hj": "dgH", "gine-f0": "dgR0", "gine-f1": "dgR1", "gine-f1-own": "dgS1"}
BANK_CPU = {"slug": "w12-dgown-bank-cpu", "title": "w12 dgown bank cpu"}

# Full-train patch of the author's fold-1 GINE trainer (old, new); applied in the kernel after the source cell.
# 1-3: identity of the run (version, no held-out fold, output directory); 4: without a held-out fold the trainer's
# validation set is empty and its assert stops the run, so a fixed in-sample monitor of 2,000 NP spectra takes its
# place (it prints the learning curve; it is optimistic and decides nothing); 5: the final weights are the SWA
# average of epochs 12-16 (the author's winner on both published folds), not the in-sample best epoch.
_VAL_OLD = '    val_rows = np.where((spec_df["fold"].values == val_fold) & (spec_df["is_np"].values))[0]\n'
_VAL_NEW = _VAL_OLD + (
    '    if val_fold < 0:  # W12 full-train: no held-out fold; in-sample NP monitor (2,000 spectra), decides nothing\n'
    '        val_rows = np.sort(np.random.default_rng(int(CFG["seed"]) + 7).choice(\n'
    '            np.where(spec_df["is_np"].values)[0], size=2000, replace=False))\n')
_WIN_OLD = '        if full_swa["val_comb_mrr25"] >= full_best["val_comb_mrr25"]:\n'
_WIN_NEW = '        if val_fold < 0 or full_swa["val_comb_mrr25"] >= full_best["val_comb_mrr25"]:\n'


def full_patch(job: str) -> list[tuple[str, str]]:
    out_dir, version = FULL_OUT[job]
    return [('    "version": "dreams_gine_fold0_v1",\n', f'    "version": "{version}",\n'),
            ('    "val_identity_fold": 1,\n', '    "val_identity_fold": -1,\n'),
            ('    "output": "/kaggle/working/dreams_gine_fold1_scorer",\n', f'    "output": "/kaggle/working/{out_dir}",\n'),
            (_VAL_OLD, _VAL_NEW),
            (_WIN_OLD, _WIN_NEW)]


# --- the author's notebooks (text only) -------------------------------------------------------------------------

def _sha(b: bytes | str) -> str:
    return hashlib.sha256(b.encode("utf-8") if isinstance(b, str) else b).hexdigest()


def source_nb(src: str) -> tuple[dict, dict]:
    """(notebook, meta) of the author's notebook, sha256-checked against SRC."""
    s = SRC[src]
    p = SRC_DIR / f"{AUTHOR}__{s['kernel']}.ipynb"
    if not p.is_file():
        kc.die(f"{p} missing: run `python scripts/make_dg_train.py pull-src` (GetKernel, text only)")
    raw = p.read_bytes()
    if _sha(raw) != s["sha256"]:
        kc.die(f"{p.name}: sha256 {_sha(raw)[:16]} != pinned {s['sha256'][:16]} (the author changed the notebook)")
    meta = json.loads((SRC_DIR / f"{AUTHOR}__{s['kernel']}.meta.json").read_text(encoding="utf-8"))
    return json.loads(raw), meta


def _text(cell: dict) -> str:
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


def written_files(nb: dict) -> dict[str, str]:
    """file name -> text that the source cell (index 2) writes with (W / name).write_text('...'): parsed, not run."""
    out = {}
    for node in ast.walk(ast.parse(_text(nb["cells"][2]))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "write_text"
                and isinstance(node.func.value, ast.BinOp) and isinstance(node.func.value.right, ast.Constant)
                and node.args and isinstance(node.args[0], ast.Constant)):
            out[str(node.func.value.right.value)] = str(node.args[0].value)
    return out


def _author_cell(cell: dict, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": _text(cell)}


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def _md(text: str, cid: str) -> dict:
    return {"cell_type": "markdown", "id": cid, "metadata": {}, "source": text.strip("\n") + "\n"}


def _replace_once(text: str, pairs: list[tuple[str, str]], what: str) -> str:
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            raise AssertionError(f"{what}: anchor found {n} times: {old!r}")
        text = text.replace(old, new)
    return text


def run_cells(job: str, nb: dict) -> tuple[str, str]:
    """The author's prepare and train cells, with the full-train arguments where the job needs them."""
    j = JOBS[job]
    c3, c4 = _text(nb["cells"][3]), _text(nb["cells"][4])
    if not j["full"]:
        return c3, c4
    if j["stage"] == "A":
        c3 = _replace_once(c3, [("n_peaks=60, val_fold=1, n_workers=4,", "n_peaks=60, val_fold=-1, n_workers=4,")],
                           f"{job} prepare cell")
        c4 = _replace_once(c4, [("res = train_dreams_v3_model.main()",
                                 "res = train_dreams_v3_model.main({'val_identity_fold': -1, "
                                 "'version': 'w12_dreams_v3_full'})")], f"{job} train cell")
        return c3, c4
    out_dir = j["out"]
    c3 = _replace_once(c3, [("out_dir='/kaggle/working/dreams_gine_fold1_scorer', n_peaks=60, val_fold=1,",
                             f"out_dir='/kaggle/working/{out_dir}', n_peaks=60, val_fold=-1,")], f"{job} prepare cell")
    if c4.count("/kaggle/working/dreams_gine_fold1_scorer") != 2:
        raise AssertionError(f"{job} train cell: output path not found twice")
    c4 = c4.replace("/kaggle/working/dreams_gine_fold1_scorer", f"/kaggle/working/{out_dir}")
    return c3, c4


def patch_cell(job: str, trainer_sha: str) -> str:
    pairs = full_patch(job)
    return f"""\
# ===== W12 full-train patch of the author's trainer (generated by scripts/make_dg_train.py; see its FULL_PATCH note)
import hashlib as _w12_h, json as _w12_j
from pathlib import Path as _W12P
_w12_p = _W12P('/kaggle/working/train_dreams_gine.py')
_w12_src = _w12_p.read_text(encoding='utf-8')
_w12_sha0 = _w12_h.sha256(_w12_src.encode('utf-8')).hexdigest()
assert _w12_sha0 == {trainer_sha!r}, 'the author trainer text is not the pinned one'
_W12_PATCH = {pairs!r}
for _w12_old, _w12_new in _W12_PATCH:
    assert _w12_src.count(_w12_old) == 1, _w12_old
    _w12_src = _w12_src.replace(_w12_old, _w12_new)
compile(_w12_src, 'train_dreams_gine.py', 'exec')
_w12_p.write_text(_w12_src, encoding='utf-8')
_w12_info = {{'trainer_sha_before': _w12_sha0, 'trainer_sha_after': _w12_h.sha256(_w12_src.encode('utf-8')).hexdigest(),
             'patches': len(_W12_PATCH)}}
_W12P('/kaggle/working/w12_patch.json').write_text(_w12_j.dumps(_w12_info, indent=1))
print('[w12-train] patch', _w12_j.dumps(_w12_info), flush=True)
"""


def audit_cell(job: str) -> str:
    j = JOBS[job]
    return f"""\
# ===== W12 audit (generated by scripts/make_dg_train.py): hashes of the sources and the exported model
import hashlib as _w12_h, json as _w12_j, os as _w12_os, time as _w12_t
from pathlib import Path as _W12P
def _w12_sha(p):
    h = _w12_h.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
_w12_w = _W12P('/kaggle/working')
_w12_out = _w12_w / {j['out']!r}
_w12_au = {{'job': {job!r}, 'stage': {j['stage']!r}, 'full_train': {j['full']!r}, 'git': {_git()!r},
           'elapsed_s': round(_w12_t.time() - W12_T0, 1),
           'sources': {{p.name: _w12_sha(p) for p in sorted(_w12_w.glob('*.py'))}},
           'out_files': {{p.name: _w12_sha(p) for p in sorted(_w12_out.iterdir()) if p.is_file()}},
           'inputs': sorted(str(p.relative_to('/kaggle/input')) for p in _W12P('/kaggle/input').glob('*/*'))[:60]}}
try:
    import torch as _w12_torch
    _w12_au['gpus'] = [_w12_torch.cuda.get_device_name(i) for i in range(_w12_torch.cuda.device_count())]
except Exception as _w12_e:  # noqa: BLE001
    _w12_au['gpus'] = str(_w12_e)
_w12_tr = _w12_out / 'training_result.json'
if _w12_tr.is_file():
    _w12_r = _w12_j.loads(_w12_tr.read_text())
    _w12_au['result'] = {{k: _w12_r.get(k) for k in ('winner', 'final_winner', 'runtime_s', 'runtime_seconds',
                                                    'epoch0', 'full_val_2000_best', 'full_val_2000_swa')}}
(_w12_w / 'w12_train_audit.json').write_text(_w12_j.dumps(_w12_au, indent=1, default=str))
print('[w12-train]', _w12_j.dumps({{k: v for k, v in _w12_au.items() if k not in ('inputs',)}}, default=str), flush=True)
"""


def _git() -> str:
    import make_rrf as mr
    return mr._git_commit()


def header(job: str) -> str:
    j, s = JOBS[job], SRC[JOBS[job]["src"]]
    base = {None: "the official DreaMS SSL checkpoint (Zenodo 10997887, sha256 checked by the author's prepare step)",
            "own": f"our job {j['base'][1] if j['base'] else ''} (kernel casmi26-w12-dg-{j['base'][1] if j['base'] else ''})",
            "hj": f"{j['base'][1] if j['base'] else ''} (public)"}[j["base"][0] if j["base"] else None]
    held = "nothing (all identity folds); the np-examples panel keys are dropped as always" if j["full"] else (
        "identity fold " + ("0" if job == "gine-f0" else "1") + ", as published")
    return f"""\
# W12: DreaMS-GINE training re-run under our account ({job})

- Source: {AUTHOR}/{s['kernel']} version {s['version']} (notebook sha256 {s['sha256'][:16]}), public. The setup
  cell and the source cell are the author's, byte for byte.
- Stage {j['stage']}; warm start: {base}.
- Held out: {held}.
- Output: /kaggle/working/{j['out']} (final_model.pt, config.json, the three model modules), w12_train_audit.json.
- Data: competition train.parquet, the dmitriigluzdov identity folds, NP knowledge table and NP panel (exclusion
  only); no NIST row (the author's regex filter removes none). Built by scripts/make_dg_train.py (git {_git()}).
"""


def build(job: str) -> dict:
    j = JOBS[job]
    nb, _ = source_nb(j["src"])
    cells = [_md(header(job), "w12-md"), _code("import time\nW12_T0 = time.time()", "w12-t0"),
             _author_cell(nb["cells"][1], "hj-setup"), _author_cell(nb["cells"][2], "hj-sources")]
    if j["full"] and j["stage"] == "B":
        cells.append(_code(patch_cell(job, FILE_PINS["gine-f1/train_dreams_gine.py"]), "w12-patch"))
    c3, c4 = run_cells(job, nb)
    cells += [_code(c3, "hj-prepare") if j["full"] else _author_cell(nb["cells"][3], "hj-prepare"),
              _code(c4, "hj-train") if j["full"] else _author_cell(nb["cells"][4], "hj-train"),
              _code(audit_cell(job), "w12-audit")]
    return {"cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "w12_dg_train": {"job": job, "source": f"{AUTHOR}/{SRC[j['src']]['kernel']}",
                                          "source_version": SRC[j["src"]]["version"], "git": _git()}},
            "nbformat": 4, "nbformat_minor": 5}


def validate_job(job: str, nb: dict | None = None) -> dict:
    """Offline checks (no third-party code runs): source pins, the author's cells unchanged, the full-train patch
    applies to the pinned trainer text and the result parses, our cells compile, no em-dash in our text."""
    j = JOBS[job]
    src_nb, meta = source_nb(j["src"])
    nb = nb or build(job)
    files = written_files(src_nb)
    for fn in ("dreams_backbone.py", "gine_encoder.py", "dreams_gine_model.py"):
        if fn in files and _sha(files[fn]) != FILE_PINS[fn]:
            raise AssertionError(f"{job}: {fn} differs from scripts/hj_cell.py _HJ_CODE_PINS")
    by_id = {c["id"]: c for c in nb["cells"]}
    for cid, k in (("hj-setup", 1), ("hj-sources", 2)):
        assert _text(by_id[cid]) == _text(src_nb["cells"][k]), f"{job}: {cid} is not the author's cell"
    if not j["full"]:
        for cid, k in (("hj-prepare", 3), ("hj-train", 4)):
            assert _text(by_id[cid]) == _text(src_nb["cells"][k]), f"{job}: {cid} is not the author's cell"
    rep = {"job": job, "slug": j["slug"], "cells": len(nb["cells"]), "files": sorted(files)}
    if j["full"] and j["stage"] == "B":
        tr = files["train_dreams_gine.py"]
        assert _sha(tr) == FILE_PINS["gine-f1/train_dreams_gine.py"], f"{job}: trainer text changed"
        patched = _replace_once(tr, full_patch(job), f"{job} trainer")
        ast.parse(patched)
        rep["trainer_sha_after"] = _sha(patched)
        assert '"val_identity_fold": -1,' in patched and FULL_OUT[job][0] in patched
    for c in nb["cells"]:
        if c["id"].startswith("w12-") or (j["full"] and c["id"] in ("hj-prepare", "hj-train")):
            if c["cell_type"] == "code":
                compile(_text(c), c["id"], "exec")
            assert "\u2014" not in _text(c), f"{job}: em-dash in {c['id']}"
        else:
            ast.parse(_text(c))
    if j["full"]:
        txt = _text(by_id["hj-prepare"])
        assert "val_fold=-1" in txt, f"{job}: prepare not full"
    rep["datasets"] = _datasets(job, meta)
    rep["kernels"] = _kernels(job, "OWNER")
    return rep


def write(job: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb = build(job)
    p = OUT_DIR / f"{JOBS[job]['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=True) + "\n", encoding="ascii")   # escapes the author's em-dashes
    return p


# --- Kaggle ------------------------------------------------------------------------------------------------------

def _datasets(job: str, meta: dict | None = None) -> list[str]:
    meta = meta or source_nb(JOBS[job]["src"])[1]
    ds = list(meta.get("datasetDataSources") or [])
    if JOBS[job]["stage"] == "A":
        assert SSL_DATASET in ds, ds
    return ds


def _kernels(job: str, own: str) -> list[str]:
    b = JOBS[job]["base"]
    if b is None:
        return []
    return [f"{own}/{JOBS[b[1]]['slug']}"] if b[0] == "own" else [b[1]]


def _body(job: str, own: str) -> dict:
    import make_rrf as mr
    j = JOBS[job]
    nb = json.loads(write(job).read_text(encoding="ascii"))
    _, meta = source_nb(j["src"])
    _, fork = mr.fork_notebook()
    assert len(j["slug"]) <= 50 and j["slug"].startswith("casmi")
    body = {"slug": f"{own}/{j['slug']}", "newTitle": j["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": _datasets(job, meta),
            "competitionDataSources": list(meta.get("competitionDataSources") or fork["competitionDataSources"]),
            "kernelDataSources": _kernels(job, own), "modelDataSources": [], "categoryIds": [],
            "machineShape": "NvidiaTeslaT4"}
    if fork.get("dockerImage"):
        body["dockerImage"] = fork["dockerImage"]      # the image the author's kernels and our fork run on
    return body


def _install_429() -> None:
    import make_dreams_arm as mda
    kc._retrying = mda._retrying_429


def push(a: argparse.Namespace) -> int:
    if not a.after_verdict:
        kc.die("GPU budget: no push before the bank v1 verdict and main's go (pass --after-verdict then)")
    import make_rrf as mr
    import make_swap as ms
    own = kc.owner(a.owner)
    j = JOBS[a.job]
    if j["base"] and j["base"][0] == "own":
        st, _ = kc.kernel_status(own, JOBS[j["base"][1]]["slug"])
        if st != "COMPLETE":
            kc.die(f"{a.job} warm-starts from {j['base'][1]}, which is {st}: push that first")
    body = _body(a.job, own)
    ms._wait_slot(own, j["slug"], a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / j["slug"]).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {j['min']}\n")
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4 x2, about {j['min']} min)")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"job": a.job, "slug": j["slug"], "version": ver,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    if not a.wait:
        return 0
    st = _wait(own, j["slug"], a)
    try:
        (LEASE_DIR / j["slug"]).unlink()
    except FileNotFoundError:
        pass
    if a.fetch and st == "COMPLETE":
        fetch(own, j["slug"], j["out"], f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def _wait(own: str, slug: str, a: argparse.Namespace) -> str:
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        if st != last:
            kc.say(f"  {slug}: {st} after {time.time() - t0:.0f} s {msg or ''}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            return st
        time.sleep(max(180.0, a.poll_s))


SMALL = ("config.json", "config_used.json", "training_result.json", "split_audit.json", "compliance_report.json",
         "input_paths.json", "w12_train_audit.json", "w12_patch.json", "hj_bank_scores.parquet",
         "hj_bank_audit.json")


def fetch(own: str, slug: str, out_dir: str | None, tag: str) -> Path:
    """The small files of a finished kernel (no model weights) and its log."""
    import requests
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
            if ".." in name or Path(name).name not in SMALL:
                continue
            if out_dir and "/" in name and not name.startswith(out_dir + "/"):
                continue
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / Path(name).name).write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest}")
    for line in lines:
        if line.startswith(("[w12-train]", "[hjbank]", "FULL 2000", "EP ", "EPOCH 0", "DONE_DREAMS", "PREPARE")):
            kc.say("  " + line[:600])
    return dest


def pull_src(a: argparse.Namespace) -> int:
    """GetKernel source + meta of the three author notebooks (text only; checked against the pins on use)."""
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    for s in SRC.values():
        p = SRC_DIR / f"{AUTHOR}__{s['kernel']}.ipynb"
        if p.is_file() and not a.force:
            continue
        d = kc.rpc("kernels.KernelsApiService", "GetKernel", {"userName": AUTHOR, "kernelSlug": s["kernel"]})
        p.write_text((d.get("blob") or {}).get("source") or "")
        (SRC_DIR / f"{AUTHOR}__{s['kernel']}.meta.json").write_text(json.dumps(d.get("metadata") or {}, indent=1))
        ok = _sha(p.read_bytes()) == s["sha256"]
        kc.say(f"{s['kernel']}: {'pinned version' if ok else 'CHANGED since the audit (sha mismatch)'}")
    return 0


# --- bank scoring of our models (CPU) ------------------------------------------------------------------------------

def bank_models(jobs: list[str], tags: list[str]) -> dict[str, dict]:
    """key -> {job, dir, pin}: the pin is the sha256 of the fetched config.json of that job's run."""
    out, seen = {}, {}
    for job, tag in zip(jobs, tags):
        if job not in KEYS:
            kc.die(f"{job}: only stage-B jobs score ({sorted(KEYS)})")
        cj = FETCH_DIR / f"{JOBS[job]['slug']}_{tag}" / "config.json"
        if not cj.is_file():
            kc.die(f"{cj} missing: fetch the finished {job} run first")
        pin = _sha(cj.read_bytes())
        d = JOBS[job]["out"]
        if (d, pin) in seen:
            kc.die(f"{job} and {seen[(d, pin)]} have the same directory and config: score them in separate kernels")
        seen[(d, pin)] = job
        out[KEYS[job]] = {"job": job, "dir": d, "pin": pin, "tag": tag}
    return out


def bank_notebook(models: dict[str, dict]) -> dict:
    """W2's bank-scoring cells (make_hjrrf.bank_notebook: setup, bank lists, scoring) around scripts/hj_cell.py with
    our models as the only family members, each pinned by its config.json sha256."""
    import make_hjrrf as mh
    w2 = {c["id"]: c for c in mh.bank_notebook()["cells"]}
    keys = tuple(sorted(models))
    head, _ = mh.cell_settings({"HJ_MODE": "free", "HJ_BUDGET_S": 5 * 3600.0, "HJ_DEVICE": "cpu",
                                "HJ_FAMILIES": (("dreams", keys),),
                                "HJ_MODEL_DIRS": {k: models[k]["dir"] for k in keys}})
    body = mh.CELL_FILE.read_text(encoding="utf-8")
    pins = {k: models[k]["pin"] for k in keys}
    pin_cell = (f"# ===== W12: our DreaMS-GINE models (config.json sha256 of the fetched runs)\n"
                f"_HJ_CFG_PINS.update({pins!r})\n"
                f"print('[w12-bank] models', {json.dumps({k: (v['job'], v['dir']) for k, v in models.items()})!r}, flush=True)\n")
    cells = [w2["w2-b1"], w2["w2-b2"], _code(head + "\n\n" + body, "w12-b3"), _code(pin_cell, "w12-pins"),
             w2["w2-b4"]]
    for c in cells:
        compile(_text(c), c["id"], "exec")
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"},
                                         "w12_dg_bank": {k: {kk: v[kk] for kk in ("job", "tag")} for k, v in
                                                         models.items()}},
            "nbformat": 4, "nbformat_minor": 5}


def bank_push(a: argparse.Namespace, models: dict) -> int:
    import make_hjrrf as mh
    import make_rrf as mr
    own = kc.owner(a.owner)
    nb = bank_notebook(models)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{BANK_CPU['slug']}.ipynb").write_text(json.dumps(nb, indent=1) + "\n")
    _, fork = mr.fork_notebook()
    b = mh.BANKS["bank"]
    body = {"slug": f"{own}/{BANK_CPU['slug']}", "newTitle": BANK_CPU["title"], "text": json.dumps(nb),
            "language": "python", "kernelType": "notebook", "isPrivate": True, "enableGpu": False,
            "enableTpu": False, "enableInternet": False,
            "datasetDataSources": ["metric/rdkit-2026-3-3-wheel", b["dataset"]],
            "competitionDataSources": list(fork["competitionDataSources"]),
            "kernelDataSources": [b["kernel"]] + [f"{own}/{JOBS[v['job']]['slug']}" for v in models.values()],
            "modelDataSources": [], "categoryIds": []}
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (CPU, no GPU lease)")
    if not a.wait:
        return 0
    st = _wait(own, BANK_CPU["slug"], a)
    if a.fetch and st == "COMPLETE":
        bank_fetch(own, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def bank_fetch(own: str, tag: str) -> Path:
    import make_hjrrf as mh
    dest = fetch(own, BANK_CPU["slug"], None, tag)
    if (dest / "hj_bank_scores.parquet").is_file():
        mh.add_mkey(dest)
    return dest


# --- CLI ---------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "validate", "push", "fetch", "bank-notebook", "bank-push",
                                   "bank-fetch", "pull-src"))
    p.add_argument("--job", default=None, choices=tuple(JOBS))
    p.add_argument("--jobs", default="", help="bank-*: comma-separated stage-B jobs")
    p.add_argument("--tags", default="", help="bank-*: fetch tags per job (default v1 each)")
    p.add_argument("--owner", default=None)
    p.add_argument("--after-verdict", action="store_true", help="required for a GPU push (GPU budget rule)")
    p.add_argument("--retry-gpu-s", type=float, default=8 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--version-tag", default="v1")
    a = p.parse_args(argv)
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    if a.cmd not in ("notebook", "validate", "bank-notebook"):
        _install_429()
    if a.cmd == "validate":
        for job in JOBS:
            path = write(job)
            nb = json.loads(path.read_text(encoding="ascii"))
            kc.say(f"{job}: {json.dumps(validate_job(job, nb))} -> {path.relative_to(ROOT)} ({_sha(path.read_bytes())[:16]})")
        return 0
    if a.cmd == "pull-src":
        return pull_src(a)
    if a.cmd.startswith("bank-"):
        own = None
        if a.cmd == "bank-fetch":
            bank_fetch(kc.owner(a.owner), a.version_tag)
            return 0
        jobs = [s for s in a.jobs.split(",") if s]
        tags = [s for s in a.tags.split(",") if s] or ["v1"] * len(jobs)
        if not jobs or len(tags) != len(jobs):
            p.error("--jobs (and as many --tags) required")
        models = bank_models(jobs, tags)
        if a.cmd == "bank-notebook":
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            path = OUT_DIR / f"{BANK_CPU['slug']}.ipynb"
            path.write_text(json.dumps(bank_notebook(models), indent=1) + "\n")
            kc.say(f"wrote {path.relative_to(ROOT)}: models {models} {own or ''}".rstrip())
            return 0
        return bank_push(a, models)
    if not a.job:
        p.error(f"{a.cmd} needs --job")
    if a.cmd == "notebook":
        kc.say(f"wrote {write(a.job).relative_to(ROOT)}")
        return 0
    if a.cmd == "push":
        return push(a)
    fetch(kc.owner(a.owner), JOBS[a.job]["slug"], JOBS[a.job]["out"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
