"""W1 GL-ft: the fine-tuned GLACIER checkpoint as a drop-in for the fork's e160 cell (docs/W1_GLACIER_FT.md).

Checkpoint: kernel output ``hukumjailer/casmi26-timstof-glacier-fold0`` (public, v7),
``timstof_glacier_fold1/glacier_timstof_fold1.pt`` (60,522,099 bytes, sha256 pinned below). GLACIER (MIT, MassSpecGym
pretraining) fine-tuned by the notebook's own trainer ``train_timstof_glacier.py`` on 858,867 positive train.parquet
spectra (identity fold 1 held out; the trainer asserts zero ``ingest_lib`` rows containing "nist"). Checked offline with
``torch.load(weights_only=True)``: the same 41 hyper_parameters and the same 264 state_dict tensors (names, shapes,
dtypes) as the stock ``ahmedberatozer/casmi26-glacier`` ``ckpt/glacier.pt``; 185 tensors differ.

Arm ``glft`` (kernel casmi26-0527-swap-glft): the swap arm's notebook as pushed (pulled from Kaggle, code sha256
pinned) plus

1. one cell right before the e160 cell: wraps ``gl_fuse.run_gl`` so that both e160 call sites pass
   ``--ckpt <fine-tuned file>`` to ``gl_runner.py`` (its own CLI option, used by ``load_model``). Fail-closed: a missing
   file, another sha256, other hyper_parameters or state_dict shapes leave run_gl stock (the commit run raises then);
2. one cell right after the e160 cell: writes ``glft_audit.json`` (the setup state and the GLACIER runner meta).

Nothing else changes; the GLACIER scores feed e160 step 6 (ranks 2-25, rank 1 locked) and the swap cell's state
export. The fine-tuned model has the same architecture, so the runtime is that of the stock run.

Bank job (kernel casmi26-glft-bank, GPU, a few minutes): GLACIER stock and fine-tuned scores of every candidate of
the bank kernel's final lists (``casmi26-0527-bank`` output ``submission.csv``, ``casmi-bank-v1`` spectra), e160's
H1N1 input policy, written to ``glft_bank_raw.parquet``; ``bank-scores`` adds the metric keys locally and writes
``data/processed/glft/bank_gl_scores.parquet``.

Commands::

    python scripts/make_glft.py notebook
    python scripts/make_glft.py push [--wait-slot] [--wait --fetch]
    python scripts/make_glft.py status | wait [--fetch] | fetch [--tag v1] | check [--tag v1]
    python scripts/make_glft.py bank-notebook | bank-push [--wait-slot] [--wait] | bank-fetch | bank-scores

Private kernels, GPU T4, internet off, the fork's Docker image. Never submits. GPU leases per docs/AGENT_RULES.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "glft"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "w1-glft"
OWNER = "ograhulrajkumar"

SWAP_SLUG = "casmi26-0527-swap"
SWAP_CODE_SHA = "596f4f3d6b4ee64b"          # casmi26-0527-swap v1 as pushed 2026-12-07 14:17 UTC
E160_VAR = "_E160_CELL35_Z"
# Checkpoints (downloaded, hashed and compared with ckpt/glacier.pt via torch.load(weights_only=True) on 12-07)
CKPTS = {
    "ft": {"kernel": "hukumjailer/casmi26-timstof-glacier-fold0", "file": "glacier_timstof_fold1.pt",
           "sha256": "6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb"},
    "pn": {"kernel": "hukumjailer/casmi26-glacier-posneg-fold0", "file": "glacier_posneg_fold0.pt",
           "sha256": "c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528"},
}

ARMS = {"glft": {"slug": "casmi26-0527-swap-glft", "title": "CASMI26 0527 swap glft", "minutes": 60, "ckpt": "ft"},
        "glpn": {"slug": "casmi26-0527-swap-glpn", "title": "CASMI26 0527 swap glpn", "minutes": 60, "ckpt": "pn"}}
BANK = {"slug": "casmi26-glft-bank", "title": "CASMI26 glft bank", "minutes": 30,
        "bank_kernel": f"{OWNER}/casmi26-0527-bank", "bank_dataset": f"{OWNER}/casmi-bank-v1"}

KEEP = re.compile(r"^(submission\.csv|submission_pre_(e160|strat|overlay|c2a?)\.csv|c2_real_dryrun\.csv|"
                  r"c2a?_real_audit\.json|glft_audit\.json|e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json|"
                  r"gl_work/gl_out\.json(\.meta\.json)?|ice_work/ice_out\.json\.meta\.json|glft_bank_[a-z_]+\.(parquet|json))$")


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def code_sha(nb: dict) -> str:
    return hashlib.sha256("".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code").encode()).hexdigest()


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


# --- the arm --------------------------------------------------------------------------------------------------

GLFT_CELL = r'''
# ===== ours (W1 GL-ft): fine-tuned GLACIER checkpoint for the e160 cell (scripts/make_glft.py) =====
# File: kernel output __KERNEL__, __FILE__ = GLACIER (MIT, MassSpecGym)
# fine-tuned on train.parquet spectra (no NIST rows) by that notebook's own trainer. Same 41
# hyper_parameters and 264 state_dict tensors as ckpt/glacier.pt. This cell wraps gl_fuse.run_gl so that both e160
# call sites pass '--ckpt <file>' to gl_runner.py. Fail-closed: missing file, other sha256, other hyper_parameters or
# tensor shapes -> run_gl stays stock (the commit run raises, the scoring rerun goes on with stock GLACIER).
GLFT_ON = True
GLFT_FILE = '__FILE__'
GLFT_SHA256 = '__SHA__'
GLFT_STATE = {'status': 'init'}


def _glft_setup():
    import hashlib, sys
    from pathlib import Path
    st = GLFT_STATE
    inp = Path('/kaggle/input')
    hits = sorted(inp.rglob(GLFT_FILE), key=lambda p: len(str(p)))
    gl_hits = sorted([p for p in inp.rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))
    if not hits or not gl_hits:
        st['status'] = f'skipped: {len(hits)} checkpoint(s), {len(gl_hits)} runner(s)'
        return
    ck, pkg = hits[0], gl_hits[0].parent                       # pkg = the e160 cell's _gl_pkg (same rule)
    h = hashlib.sha256()
    with open(ck, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 22), b''):
            h.update(b)
    st.update(ckpt=str(ck), pkg=str(pkg), sha256=h.hexdigest())
    if h.hexdigest() != GLFT_SHA256:
        st['status'] = 'skipped: sha256 mismatch'
        return
    import torch
    a = torch.load(str(pkg / 'ckpt' / 'glacier.pt'), map_location='cpu', weights_only=True)
    b = torch.load(str(ck), map_location='cpu', weights_only=True)
    hp = lambda c: {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    shp = lambda c: {k: (tuple(v.shape), str(v.dtype)) for k, v in c['state_dict'].items()}
    same_hp, same_sd = hp(a) == hp(b), shp(a) == shp(b)
    n_chg = sum(1 for k, v in a['state_dict'].items() if not torch.equal(v, b['state_dict'][k])) if same_sd else -1
    st.update(same_hp=same_hp, same_tensors=same_sd, n_tensors=len(b['state_dict']), n_changed=n_chg)
    del a, b
    if not (same_hp and same_sd and n_chg > 0):
        st['status'] = 'skipped: checkpoint does not match the stock architecture'
        return
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))
    import gl_fuse
    if getattr(gl_fuse, '_glft_orig', None) is None:
        gl_fuse._glft_orig = gl_fuse.run_gl
    _orig = gl_fuse._glft_orig

    def run_gl(pkg_dir, items, *args, extra_args=(), **kw):
        st['calls'] = st.get('calls', 0) + 1
        print(f'[glft] run_gl call {st["calls"]}: {len(items)} molecules, --ckpt {ck}', flush=True)
        return _orig(pkg_dir, items, *args, extra_args=list(extra_args) + ['--ckpt', str(ck)], **kw)

    gl_fuse.run_gl = run_gl
    st.update(status='applied', gl_fuse=str(getattr(gl_fuse, '__file__', '')))


if GLFT_ON:
    try:
        _glft_setup()
    except Exception as _glft_e:
        GLFT_STATE['status'] = f'error: {_glft_e!r}'
    print('[glft] setup', GLFT_STATE, flush=True)
    if GLFT_STATE.get('status') != 'applied':
        import os as _glft_os
        if not (bool(_glft_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))):
            raise RuntimeError(f"[glft] not applied in the commit run: {GLFT_STATE.get('status')}")
'''

GLFT_POST = r'''
# ===== ours (W1 GL-ft): audit of the fine-tuned GLACIER run (reads files only; lists unchanged) =====
try:
    import json as _glft_json, os as _glft_os2
    _glft_w = str(globals().get('ROOT', '/kaggle/working'))
    _glft_m = _glft_os2.path.join(_glft_w, 'gl_work', 'gl_out.json.meta.json')
    _glft_meta = _glft_json.load(open(_glft_m)) if _glft_os2.path.isfile(_glft_m) else {}
    _glft_a = dict(setup=GLFT_STATE, gl_meta={k: _glft_meta.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds', 'pred_per_s', 't_load')})
    _glft_json.dump(_glft_a, open(_glft_os2.path.join(_glft_w, 'glft_audit.json'), 'w'), indent=1, default=str)
    print('[glft] audit', _glft_json.dumps(_glft_a, default=str), flush=True)
except Exception as _glft_e2:
    print('[glft] audit failed', repr(_glft_e2), flush=True)
'''


def swap_notebook(refresh: bool = False) -> tuple[dict, dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_p, meta_p = OUT_DIR / "swap_base.ipynb", OUT_DIR / "swap_base.meta.json"
    if refresh or not nb_p.is_file() or not meta_p.is_file():
        d = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": SWAP_SLUG})
        nb_p.write_text(json.dumps(json.loads(d["blob"]["source"]), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        meta_p.write_text(json.dumps(d["metadata"], indent=1) + "\n")
    nb, meta = json.loads(nb_p.read_text(encoding="utf-8")), json.loads(meta_p.read_text())
    if not code_sha(nb).startswith(SWAP_CODE_SHA):
        kc.die(f"swap code sha256 {code_sha(nb)[:16]} != {SWAP_CODE_SHA} (swap notebook changed: rebuild on purpose)")
    return nb, meta


def build(arm: str) -> dict:
    nb, _ = swap_notebook()
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    idx = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and f"{E160_VAR} = '" in _src(c)]
    assert len(idx) == 1, idx
    i = idx[0]
    ck = CKPTS[ARMS[arm]["ckpt"]]
    sha = ck["sha256"]
    cell = GLFT_CELL.replace("__SHA__", sha).replace("__FILE__", ck["file"]).replace("__KERNEL__", ck["kernel"])
    for t in (cell, GLFT_POST):
        compile(t, "glft", "exec")
        for bad in ("/home/", "/root/", chr(0x2014)):
            assert bad not in t, bad
    out["cells"].insert(i + 1, _code(GLFT_POST, "w1-glft-audit"))
    out["cells"].insert(i, _code(cell, "w1-glft"))
    rest = out["cells"][:i] + out["cells"][i + 1:i + 2] + out["cells"][i + 3:]
    assert [_src(c) for c in rest] == [_src(c) for c in nb["cells"]], "only the two inserted cells may differ"
    out.setdefault("metadata", {})["w1_glft"] = {
        "base": f"{OWNER}/{SWAP_SLUG} (code sha256 {code_sha(nb)[:16]})", "inserted": [i, i + 2],
        "ckpt": f"{ck['kernel']} {ck['file']} sha256 {sha}"}
    return out


def write(arm: str) -> Path:
    nb = build(arm)
    p = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}: {len(nb['cells'])} cells, code sha256 {code_sha(nb)[:16]}, "
           f"{p.stat().st_size / 1e6:.2f} MB")
    return p


# --- Kaggle plumbing --------------------------------------------------------------------------------------------

def _busy() -> dict:
    import gpu_slots
    return gpu_slots.busy_kernels(kc.owner())


def wait_slot(poll_s: float = 180.0, max_s: float = 8 * 3600.0) -> None:
    t0 = time.time()
    while True:
        b = _busy()
        if len(b) < 2:
            kc.say(f"GPU slot free ({b})")
            return
        if time.time() - t0 > max_s:
            kc.die(f"no free GPU slot after {max_s:.0f} s: {b}")
        kc.say(f"  slots busy {b} - check again in {poll_s:.0f} s ({time.time() - t0:.0f} s waited)")
        time.sleep(max(poll_s, 180.0))


def _lease(slug: str, minutes: int) -> Path:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    p = LEASE_DIR / slug
    p.write_text(f"{AGENT} {time.strftime('%H:%M', time.gmtime())} {minutes}\n")
    return p


def save(slug: str, title: str, nb: dict, meta: dict, kernels: list[str], datasets: list[str] | None = None) -> dict:
    body = {"slug": f"{OWNER}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False,
            "datasetDataSources": list(datasets if datasets is not None else meta["datasetDataSources"]),
            "competitionDataSources": list(meta.get("competitionDataSources") or [kc.COMPETITION]),
            "kernelDataSources": kernels, "modelDataSources": [], "categoryIds": [],
            "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
    problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                       "invalidKernelSources") if d.get(k)}
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": slug, "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kernels": kernels}) + "\n")
    pm = kc.get_v1("kernels/pull", {"userName": OWNER, "kernelSlug": slug})["metadata"]
    kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU {pm.get('enableGpu')} "
           f"{pm.get('machineShape')}, docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, "
           f"{len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
    assert pm.get("isPrivate") is True and pm.get("enableInternet") is False
    return d


def wait(slug: str, poll_s: float = 180.0, timeout_s: float = 10 * 3600.0) -> str:
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(OWNER, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  {time.strftime('%H:%M:%S', time.gmtime())} kernel {slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            lease = LEASE_DIR / slug
            if lease.is_file() and lease.read_text().startswith(AGENT):
                lease.unlink()
                kc.say(f"  lease {lease.name} removed")
            return st
        if time.time() - t0 > timeout_s:
            kc.die(f"kernel {slug} still {st} after {timeout_s:.0f} s")
        time.sleep(max(poll_s, 180.0))


def fetch(slug: str, dest: Path, keep: re.Pattern = KEEP) -> Path:
    import requests
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": OWNER, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if not keep.match(name) or ".." in Path(name).parts:
                continue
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
        if line.startswith(("[glft]", "[c2a]", "[strat]")):
            kc.say("  " + line[:600])
    return dest


# --- validation and the diff against the plain swap arm ----------------------------------------------------------

def _lists(p: Path) -> dict:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(x).split(";") if t] for m, x in zip(df.molecule_id, df.smiles)}


def check(dest: Path, ref: Path | None) -> int:
    import pandas as pd
    ok = True
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    raw = pd.read_csv(sub, dtype=str)
    nan = int(raw.isna().sum().sum())
    df = raw.fillna("")
    n_g = df["smiles"].map(lambda x: len([t for t in x.split(";") if t]))
    ids = set(pd.read_csv(ROOT / "data" / "raw" / "sample_submission.csv", dtype=str).molecule_id)
    shape = dict(rows=len(df), unique_ids=int(df.molecule_id.nunique()), ids_eq_sample=set(df.molecule_id) == ids,
                 guesses_min=int(n_g.min()), guesses_max=int(n_g.max()), nan=nan,
                 columns=list(df.columns))
    good = (shape["rows"] == 400 and shape["unique_ids"] == 400 and shape["ids_eq_sample"] and shape["guesses_min"] >= 1
            and shape["guesses_max"] <= 25 and nan == 0 and shape["columns"] == ["molecule_id", "smiles"])
    kc.say(f"validation {shape} -> {'OK' if good else 'FAIL'}")
    ok &= good
    aud = dest / "glft_audit.json"
    if aud.is_file():
        a = json.loads(aud.read_text())
        kc.say(f"glft_audit: setup {a.get('setup', {}).get('status')}, calls {a.get('setup', {}).get('calls')}, "
               f"n_changed {a.get('setup', {}).get('n_changed')}, gl_meta {a.get('gl_meta')}")
        ok &= a.get("setup", {}).get("status") == "applied" and a.get("setup", {}).get("calls", 0) >= 1
    else:
        kc.say("FAIL: no glft_audit.json")
        ok = False
    for p in sorted(dest.glob("e160_*_audit.json")):
        e = json.loads(p.read_text())
        kc.say(f"{p.name}: " + ", ".join(f"{k} {e.get(k)}" for k in ("status", "n_ice_scored", "n_gl_scored",
                                                                       "n_5p_reranked", "n_pos_fused", "n_neg_fused")))
    if ref is not None and (ref / "submission.csv").is_file():
        A, B = _lists(sub), _lists(ref / "submission.csv")
        common = sorted(set(A) & set(B))
        r1 = sum(A[m][:1] != B[m][:1] for m in common)
        t5 = sum(A[m][:5] != B[m][:5] for m in common)
        t5set = sum(set(A[m][:5]) != set(B[m][:5]) for m in common)
        anyd = sum(A[m] != B[m] for m in common)
        real = sum(len(B[m]) > 1 for m in common)
        kc.say(f"diff vs {ref.name}: {len(common)} lists ({real} with more than one guess): rank 1 differs {r1}, "
               f"top-5 order differs {t5}, top-5 set differs {t5set}, any change {anyd}")
        ga, gb = dest / "gl_work" / "gl_out.json", ref / "gl_work" / "gl_out.json"
        if ga.is_file() and gb.is_file():
            fa, fb = json.loads(ga.read_text()), json.loads(gb.read_text())
            import numpy as np
            pairs = [(fa[m][s], fb[m][s]) for m in fa if m in fb for s in fa[m]
                     if s in fb[m] and fa[m][s] is not None and fb[m][s] is not None]
            if pairs:
                x = np.array(pairs, dtype=float)
                kc.say(f"GLACIER ft vs stock on the same candidates: {len(x)} pairs, identical {int((x[:, 0] == x[:, 1]).sum())}, "
                       f"mean ft {x[:, 0].mean():.4f} stock {x[:, 1].mean():.4f}, corr {np.corrcoef(x[:, 0], x[:, 1])[0, 1]:.3f}")
    else:
        kc.say(f"no reference output for the diff ({ref})")
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


# --- bank job ---------------------------------------------------------------------------------------------------

BANK_CELL = r'''
# ===== ours (W1 GL-ft bank job, scripts/make_glft.py): GLACIER stock vs fine-tuned scores on the bank's final lists =====
# Inputs: casmi-bank-v1 (bank_test.parquet, test schema), the casmi26-0527-bank kernel output (submission.csv = the
# fork's final 25-lists on the bank), the GLACIER / ICEBERG packages and the fine-tuned checkpoint. Every candidate of
# every final list is scored by gl_runner.py twice (stock ckpt/glacier.pt, then --ckpt fine-tuned) with the e160
# cell's GLACIER input policy (H1N1: real [M+H]+ spectra when present, else [M+NH4]+ / [M-H2O+H]+ proxies). No truth
# is read here.
import hashlib, json, math, os, sys, time
from pathlib import Path
import pandas as pd
T0 = time.time()
INP, W = Path('/kaggle/input'), Path('/kaggle/working')
CKPTS = __CKPTS__
first = lambda it: sorted(it, key=lambda p: len(str(p)))[0]
test_p = first(INP.rglob('bank_test.parquet'))
sub_p = first([p for p in INP.rglob('submission.csv') if 'casmi26-0527-bank' in str(p)])
gl_pkg = first([p for p in INP.rglob('gl_runner.py') if 'glacier' in str(p).lower()]).parent
ice_pkg = first([p for p in INP.rglob('fuse.py') if 'iceberg' in str(p).lower()]).parent
ckf = {}
for name, (fn, sha) in CKPTS.items():
    ckf[name] = first(INP.rglob(fn))
    h = hashlib.sha256(open(ckf[name], 'rb').read()).hexdigest()
    assert h == sha, (name, h)
print('[bank-glft] inputs', dict(test=str(test_p), sub=str(sub_p), gl_pkg=str(gl_pkg), ice_pkg=str(ice_pkg), ckpts={k: str(v) for k, v in ckf.items()}), flush=True)
for p in (str(gl_pkg), str(ice_pkg)):
    if p not in sys.path:
        sys.path.insert(0, p)
import gl_fuse, fuse as ice_fuse

FW_PROTON, FW_NH4, FW_H2O, FW_CUT = 1.007276, 18.033823, 18.010565, 1.5   # = e160 cell


def keep_below(sp, cut):
    k = [(float(m), float(i)) for m, i in zip(sp.get('mz') or [], sp.get('it') or []) if float(m) < cut]
    if not k or not any(i > 0 for _, i in k):
        return None
    return [m for m, _ in k], [i for _, i in k]


def proxy(sp):                                                          # = e160 _fw_proxy
    if not isinstance(sp, dict) or sp.get('mode') != 'positive':
        return None
    try:
        prec = float(sp['prec'])
    except Exception:
        return None
    if not math.isfinite(prec):
        return None
    ad = sp.get('adduct')
    if ad == '[M+NH4]+':
        M = prec - FW_NH4; cut = M + FW_PROTON - FW_CUT
    elif ad == '[M-H2O+H]+':
        M = prec + FW_H2O - FW_PROTON; cut = prec - FW_CUT
    else:
        return None
    k = keep_below(sp, cut)
    if k is None:
        return None
    out = dict(sp); out.update(mz=k[0], it=k[1], prec=M + FW_PROTON, adduct='[M+H]+', mode='positive')
    return out


def h1n1(items_cov, items_all):                                         # = e160 _fw_gl_items_h1n1
    out = []
    for ic, ia in zip(items_cov, items_all):
        assert ic['mid'] == ia['mid']
        sp = list(ic['spectra'])
        real_h = [s for s in ia['spectra'] if s.get('mode') == 'positive' and s.get('adduct') == '[M+H]+']
        prox = [p for p in (proxy(s) for s in ia['spectra']) if p is not None]
        out.append(dict(ic, spectra=real_h if real_h else prox))
    return out


def stage(pkg_dir, staging, kaggle_input):                              # = e160 _v9_stage_ice_pkg
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg = Path(pkg_dir); stg = Path(staging)
    whls = stg / 'wheels'; whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name != 'wheels':
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    winfo = lambda p: parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w); has_rd |= (nm == 'rdkit')
    if has_rd:
        return ()
    for w in sorted(Path(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
        if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
            (whls / w.name).symlink_to(w)
            return ('--any-rdkit',)
    return ('--any-rdkit',)


test = pd.read_parquet(test_p)
sub = pd.read_csv(sub_p, dtype=str, keep_default_na=False)
lists = {str(m): list(dict.fromkeys(t for t in str(x).split(';') if t))[:25] for m, x in zip(sub.molecule_id, sub.smiles)}
lists = {m: c for m, c in lists.items() if c}
items_cov = ice_fuse.build_ice_input(test, lists, covered_only=True)
items_all = ice_fuse.build_ice_input(test, lists, covered_only=False)
gl_items = h1n1(items_cov, items_all)
nspec = {it['mid']: len(it['spectra']) for it in gl_items}
print('[bank-glft] molecules', len(lists), 'candidates', sum(map(len, lists.values())), 'with GL spectra',
      sum(1 for v in nspec.values() if v), flush=True)
stg = W / 'gl_stage'
xargs = list(stage(ice_pkg, stg, '/kaggle/input'))
dev = 'cuda'
res = {}
for name, extra in [('gl_stock', [])] + [(n, ['--ckpt', str(p)]) for n, p in ckf.items()]:
    t1 = time.time()
    res[name] = gl_fuse.run_gl(str(gl_pkg), gl_items, workdir=str(W / name), device=dev, budget_s=3600.0,
                               site=str(W / 'ice_site'), wheels=str(stg / 'wheels'), extra_args=xargs + extra)
    print(f'[bank-glft] {name}: {sum(1 for v in res[name].values() if any(x is not None for x in v.values()))} molecules scored in {time.time() - t1:.0f} s', flush=True)
rows = []
for m, cands in lists.items():
    for r, s in enumerate(cands, 1):
        rows.append(dict(molecule_id=m, rank=r, smiles=s, n_gl_spectra=nspec.get(m, 0),
                         **{n: (res[n].get(m) or {}).get(s) for n in res}))
out = pd.DataFrame(rows)
out.to_parquet(W / 'glft_bank_raw.parquet', index=False)
meta = {}
for name in res:
    mp = W / name / 'gl_out.json.meta.json'
    meta[name] = {k: v for k, v in (json.load(open(mp)) if mp.is_file() else {}).items() if k not in ('log_tail', 'errors')}
meta.update(rows=len(out), scored={n: int(out[n].notna().sum()) for n in res}, seconds=round(time.time() - T0, 1))
json.dump(meta, open(W / 'glft_bank_meta.json', 'w'), indent=1, default=str)
print('[bank-glft] done', json.dumps(meta, default=str), flush=True)
assert all(v > 0 for v in meta['scored'].values()), meta['scored']
'''


def bank_build() -> dict:
    text = BANK_CELL.replace("__CKPTS__", repr({"gl_" + k: (v["file"], v["sha256"]) for k, v in CKPTS.items()}))
    compile(text, "bank_glft", "exec")
    for bad in ("/home/", "/root/", chr(0x2014)):
        assert bad not in text, bad
    nb = {"cells": [_code(text, "w1-glft-bank")], "metadata": {"kernelspec": {"display_name": "Python 3",
                                                                                "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 4}
    p = OUT_DIR / f"{BANK['slug']}.ipynb"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}")
    return nb


def bank_scores(tag: str = "v1") -> Path:
    """Local post-processing: metric keys (casmi.metric.mkey = tautomer-canonical InChIKey-14, as the metric) and
    plain ik14 for every row of glft_bank_raw.parquet."""
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import ik14, mkey
    src = FETCH_DIR / f"{BANK['slug']}_{tag}" / "glft_bank_raw.parquet"
    df = pd.read_parquet(src)
    df["metric_key"] = [mkey(s) for s in df.smiles]
    df["ik14"] = [ik14(s) for s in df.smiles]
    dest = ROOT / "data" / "processed" / "glft" / "bank_gl_scores.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    cols = ["molecule_id", "rank", "smiles", "metric_key", "ik14", "gl_ft", "gl_pn", "gl_stock", "n_gl_spectra"]
    df[cols].to_parquet(dest, index=False)
    kc.say(f"wrote {dest.relative_to(ROOT)}: {len(df)} rows, {df.molecule_id.nunique()} molecules, scored "
           + ", ".join(f"{c} {int(df[c].notna().sum())}" for c in ("gl_ft", "gl_pn", "gl_stock"))
           + f", no key {int(df.metric_key.isna().sum())}")
    return dest


# --- main -------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "wait", "fetch", "check",
                                   "bank-notebook", "bank-push", "bank-wait", "bank-fetch", "bank-scores"))
    p.add_argument("--wait-slot", action="store_true", help="poll gpu_slots (every 180 s) until a slot is free")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--tag", default="v1")
    p.add_argument("--arm", default="glft", choices=tuple(ARMS))
    p.add_argument("--ref", default=None, help="reference output dir for the diff (default: own fetch of the swap arm)")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    if a.cmd == "bank-notebook":
        bank_build()
        return 0
    if a.cmd == "bank-scores":
        bank_scores(a.tag)
        return 0
    arm = ARMS[a.arm]
    slug = BANK["slug"] if a.cmd.startswith("bank-") else arm["slug"]
    if a.cmd in ("push", "bank-push"):
        if a.cmd == "push":
            nb = json.loads(write(a.arm).read_text(encoding="utf-8"))
            _, meta = swap_notebook()
            kernels = list(meta.get("kernelDataSources") or []) + [CKPTS[arm["ckpt"]]["kernel"]]
            datasets = None
        else:
            nb = bank_build()
            _, meta = swap_notebook()
            kernels = [BANK["bank_kernel"]] + [v["kernel"] for v in CKPTS.values()]
            datasets = [BANK["bank_dataset"], "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
                        "metric/rdkit-2026-3-3-wheel"]
        if a.wait_slot:
            wait_slot()
        elif len(_busy()) >= 2:
            kc.die("both GPU slots are busy (use --wait-slot)")
        lease = _lease(slug, BANK["minutes"] if a.cmd == "bank-push" else arm["minutes"])
        kc.say(f"lease {lease.relative_to(ROOT)}: {lease.read_text().strip()}")
        try:
            title = BANK["title"] if a.cmd == "bank-push" else arm["title"]
            save(slug, title, nb, meta, kernels, datasets)
        except BaseException:
            lease.unlink(missing_ok=True)
            raise
        if not a.wait:
            return 0
        a.cmd = "bank-wait" if a.cmd == "bank-push" else "wait"
    if a.cmd in ("wait", "bank-wait"):
        st = wait(slug)
        if st != "COMPLETE" or not a.fetch:
            return 0 if st == "COMPLETE" else 1
        a.cmd = "bank-fetch" if a.cmd == "bank-wait" else "fetch"
    if a.cmd == "status":
        kc.say(str(kc.kernel_status(OWNER, slug)))
        return 0
    if a.cmd == "bank-fetch":
        fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        bank_scores(a.tag)
        return 0
    if a.cmd == "fetch":
        dest = fetch(slug, FETCH_DIR / f"{slug}_{a.tag}")
        ref = Path(a.ref) if a.ref else OUT_DIR / "ref" / f"{SWAP_SLUG}_{a.tag}"
        if not a.ref and not (ref / "submission.csv").is_file():
            st, _ = kc.kernel_status(OWNER, SWAP_SLUG)
            if st == "COMPLETE":
                fetch(SWAP_SLUG, ref)
        return check(dest, ref)
    if a.cmd == "check":
        ref = Path(a.ref) if a.ref else OUT_DIR / "ref" / f"{SWAP_SLUG}_{a.tag}"
        return check(FETCH_DIR / f"{slug}_{a.tag}", ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
