"""H1: the public 0.532 notebook as our own src-free W19 fast-commit arms (docs/H1_532.md).

The public 0.532 family (cosmorin's "How to Reach Silver" v1, banany338's "0.532 explained" v8, mizeroluckygall,
raunakdey07) is sanpier's 0.531 notebook with ONE added code cell, cosmorin's Iter17 "12-architecture" ranks 2-25
fusion (cell ``ae3e92ec`` in banany338's copy, right after the sanpier swap cell, before the proof cell), and ONE added
dataset, ``cosmorin/casmi26-neon-3neural-scorers`` (8 neural checkpoints + the fusion modules the cell imports).
banany338's and cosmorin's code cells are byte-identical (code sha256 94673a6c); banany338's copy is the base because
every cell has an id.

COMPLIANCE FLAG (docs/H1_532.md section 2): the 8 checkpoints have no public training code (cosmorin's provenance note
says so in plain words), so every arm here fails AGENT_RULES "no third-party model weights without their original
training code". Built at main's request so the user can decide; not finals material under the current rules.

Arms (private, GPU T4, internet off; banany338's 24 datasets = the fork's 23 + the neon pack, the fork's Docker image
and kernel source)::

    h532         casmi26-h532-src0          the 0.532 notebook + src0 (make_src0.apply_src0) + the W19 gate
    h532-noswap  casmi26-h532-noswap-src0   h532 with the sanpier swap cell inert (make_noswap.switch_text)
    h532-fix     casmi26-h532-fix-src0      h532 + the W10 bug-fix bundle 1-4 (make_fix.apply_fixes)

Each also gets ``h1-neon-check`` right before the gate: a fast-commit-only preflight (body ``if not RUN_PIPELINE:``)
that proves on Kaggle that the neon files the Iter17 cell resolves are mounted (sizes and module sha256 = dataset v11)
and that its four modules import. Every later cell is skipped by the gate in the commit, so the Iter17 cell's first
run is the scoring rerun, where it is fail-closed (any error keeps the 0.531 submission.csv).

Commands::

    python3 scripts/make_h532.py notebook [--arm ARM|all]
    python3 scripts/make_h532.py smoke [--arm ...]
    python3 scripts/make_h532.py cpu-push --arm ARM|all
    python3 scripts/make_h532.py push --arm ARM [--wait --fetch]
    python3 scripts/make_h532.py wait|cpu-wait|fetch|cpu-fetch --arm ARM [--version-tag vN]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mfa  # noqa: E402
import make_fix as mf  # noqa: E402
import make_noswap as mn  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
NBS = ROOT / "data" / "external" / "kaggle_notebooks"
SRC_NB = NBS / "banany338__casmi26-0-532-explained-small-experiments.ipynb"       # v8, pulled 12-13 18:20 UTC
SRC_META = NBS / "banany338__casmi26-0-532-explained-small-experiments.meta.json"
COSMO_NB = NBS / "cosmorin__how-to-reach-silver-casmi26-0-532-reproduction.ipynb"  # v1 (the original 0.532)
SANPIER_NB = NBS / "sanpier__casmi26-lb-0-531-neural-rank-1-swap.ipynb"           # v2 (0.531)
SRC_CODE_SHA = "94673a6c818b18f854d55fb1455b0c199a6c8fa68285815a3af46451668b49b0"  # banany338 v8 = cosmorin v1
SANPIER_CODE_SHA = "06ff793c7f883ac85500ccca251818d6b0b3f63b76f060d2b7b4b63410ec3342"
OUT_DIR = ROOT / "dist" / "kaggle" / "h532"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "h1-532"
TAG = "ours (H1, scripts/make_h532.py)"

NEON_ID, SWAP_ID, PROOF_ID, CONFIG_ID = "ae3e92ec", "980bde9d", "fb53a375", "cfb27552"
CHECK_ID = "h1-neon-check"
NEON_DS = "cosmorin/casmi26-neon-3neural-scorers"
# files the Iter17 cell resolves (dataset v11 listing, bytes); modules also sha256-pinned (static copies in
# data/external/neon_scripts_v11/, read, never executed locally)
NEON_CKPTS = {"em_fpformer_v1.pt": 168207317, "specconv_fp_v1.pt": 172931374, "cross_attn_v3.pt": 32828300,
              "isoset_crossattn_v2.pt": 61915185, "molgraph_2d_v2.pt": 75301463, "atompeak_bridge_v1.pt": 23564098,
              "fragdiff_v2.pt": 236820071, "fragdiff_bridge_v1.pt": 42769356}
NEON_MODS = {"neon_5neural_fusion.py": "fde22eff4a45b84a657f0148b767c1d76b39ad5b4d34ebb33feebf2b98f0cf1f",
             "neon4_isoset_fusion.py": "8793372cde496166fd534af81431a709547570c895f6077c88be8f07c262bb1a",
             "neon5_molgraph_fusion.py": "bd2067b94df863d485d97770762af5311df507a9d5df1f9621ad2dcc13e6db54",
             "neon6_fragdiff_fusion.py": "6d43c0c1778c40e89bd36ca8dcf96769113fc48e846f7b620f8de265210284ab"}

ARMS = {
    "h532": {"slug": "casmi26-h532-src0", "title": "CASMI26 h532 src0", "cpu_slug": "h1-cpu-h532",
             "cpu_title": "H1 cpu h532", "config": "h532_src0", "swap": True, "fixes": (),
             "message": "public 0.532 (sanpier 0.531 + cosmorin Iter17 ranks 2-25 fusion), src0 (no PubChem "
                        "source-group column); fast commit"},
    "h532-noswap": {"slug": "casmi26-h532-noswap-src0", "title": "CASMI26 h532 noswap src0",
                    "cpu_slug": "h1-cpu-h532-noswap", "cpu_title": "H1 cpu h532 noswap", "config": "h532_noswap_src0",
                    "swap": False, "fixes": (),
                    "message": "public 0.532 with the sanpier rank-1 swap OFF (Iter17 fusion kept), src0; fast commit"},
    "h532-fix": {"slug": "casmi26-h532-fix-src0", "title": "CASMI26 h532 fix src0", "cpu_slug": "h1-cpu-h532-fix",
                 "cpu_title": "H1 cpu h532 fix", "config": "h532_fix_1234_src0", "swap": True, "fixes": (1, 2, 3, 4),
                 "message": "public 0.532 + our W10 bug-fix bundle (fixes 1-4), src0; fast commit"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}
SOURCE_LIMIT = 1 << 20   # SaveKernel answers HTTP 400 above about 1 MiB of notebook text (seen 12-13)

CHECK_CELL = r'''
# ===== ours (H1, scripts/make_h532.py): Iter17 neon preflight =====
# Fast commit only (inert when RUN_PIPELINE: the scoring rerun and a smoke commit skip it). The gate in the next cell
# skips every later cell in a fast commit, so the Iter17 cell (after the swap) first runs in the scoring rerun, where
# it is fail-closed. This preflight shows in the commit that the files it resolves are mounted: the 8 checkpoints in
# the directory of the shortest em_fpformer_v1.pt path (its rule), with dataset v11's sizes; its 4 modules (first
# rglob hit, its rule) with the pinned sha256, and that they import; casmi/fpnet6.py and a v2 fp_bits.npy. Any
# failure raises: the fast commit ends ERROR.
if not RUN_PIPELINE:
    import hashlib as _h1_hl, importlib.util as _h1_iu
    _h1_inp = Path('/kaggle/input')
    _h1_ck = __CKPTS__
    _h1_md = __MODS__
    _h1_em = sorted([p for p in _h1_inp.rglob('em_fpformer_v1.pt') if p.is_file()], key=lambda p: len(str(p)))
    assert _h1_em, 'neon preflight: em_fpformer_v1.pt not mounted'
    _h1_dir = _h1_em[0].parent
    _h1_bad = {n: (_h1_dir / n).stat().st_size if (_h1_dir / n).is_file() else None
               for n, sz in _h1_ck.items() if not (_h1_dir / n).is_file() or (_h1_dir / n).stat().st_size != sz}
    assert not _h1_bad, ('neon preflight: checkpoints', str(_h1_dir), _h1_bad)
    _h1_mods = {}
    for _h1_n, _h1_sha in _h1_md.items():
        _h1_hits = list(_h1_inp.rglob(_h1_n))
        assert _h1_hits, ('neon preflight: module missing', _h1_n)
        _h1_d = _h1_hl.sha256(_h1_hits[0].read_bytes()).hexdigest()
        assert _h1_d == _h1_sha, ('neon preflight: module sha256', _h1_n, _h1_d)
        _h1_sp = _h1_iu.spec_from_file_location('h1_check_' + _h1_n[:-3], str(_h1_hits[0]))
        _h1_m = _h1_iu.module_from_spec(_h1_sp)
        _h1_sp.loader.exec_module(_h1_m)
        _h1_mods[_h1_n] = len([k for k in vars(_h1_m) if not k.startswith('__')])
    _h1_fp = sorted([p for p in _h1_inp.rglob('fpnet6.py') if p.is_file()], key=lambda p: len(str(p)))
    assert _h1_fp and (_h1_fp[0].parent.parent / 'casmi' / 'chem.py').is_file(), 'neon preflight: casmi/fpnet6.py'
    _h1_fb = [p for p in _h1_inp.rglob('fp_bits.npy') if p.is_file() and 'v2' in str(p)]
    assert _h1_fb, 'neon preflight: no v2 fp_bits.npy'
    print(f'[h1] neon preflight ok: {len(_h1_ck)} checkpoints in {_h1_dir}, modules {_h1_mods}, '
          f'casmi code {_h1_fp[0].parent.parent}, fp_bits {sorted(_h1_fb, key=lambda p: len(str(p)))[0]}', flush=True)
'''


def _src(c: dict) -> str:
    return mr._src(c)


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def check_cell_text() -> str:
    out = CHECK_CELL.replace("__CKPTS__", repr(NEON_CKPTS)).replace("__MODS__", repr(NEON_MODS))
    compile(out, CHECK_ID, "exec")
    return out


def source_notebook() -> dict:
    """banany338's 0.532 notebook (code sha256 pinned), outputs cleared, nbformat 4.5 (every cell has an id).
    Asserts that its code cells are sanpier's 0.531 code cells plus the Iter17 cell between swap and proof."""
    nb = _load(SRC_NB)
    assert mr.code_sha(nb) == SRC_CODE_SHA, f"0.532 source changed: {mr.code_sha(nb)[:16]}"
    if COSMO_NB.is_file():
        assert mr.code_sha(_load(COSMO_NB)) == SRC_CODE_SHA, "cosmorin v1 differs from banany338 v8"
    out = json.loads(json.dumps(nb))
    out["nbformat"], out["nbformat_minor"] = 4, 5
    out["metadata"].pop("papermill", None)   # banany338's run record; with the per-cell run timestamps about 18 KB
    for c in out["cells"]:                   # (the fix arm is otherwise over Kaggle's 1 MiB source limit)
        c["source"], c["metadata"] = _src(c), {}
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
    ids = [c.get("id") for c in out["cells"]]
    assert all(ids) and len(set(ids)) == len(ids), "cell ids"
    code = [(c.get("id"), _src(c)) for c in out["cells"] if c["cell_type"] == "code"]
    if SANPIER_NB.is_file():
        sp = _load(SANPIER_NB)
        assert mr.code_sha(sp) == SANPIER_CODE_SHA
        spc = [_src(c) for c in sp["cells"] if c["cell_type"] == "code"]
        k = [i for i, (cid, _) in enumerate(code) if cid == NEON_ID]
        assert k == [len(code) - 2], "Iter17 cell is not the second-to-last code cell"
        assert [s for cid, s in code if cid != NEON_ID] == spc, "0.532 minus Iter17 != sanpier 0.531"
    assert ids.index(SWAP_ID) + 1 == ids.index(NEON_ID) and ids.index(NEON_ID) + 1 == ids.index(PROOF_ID)
    return out


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb = source_notebook()
    if a["fixes"]:
        nb = mf.apply_fixes(nb, a["fixes"])
    if not a["swap"]:
        (k,) = [i for i, c in enumerate(nb["cells"]) if c.get("id") == SWAP_ID]
        nb["cells"][k]["source"] = mn.switch_text(_src(nb["cells"][k]))
    nb = m0.apply_src0(nb)
    nb = mfa.add_fast_gate(nb)
    ids = [c.get("id") for c in nb["cells"]]
    nb["cells"].insert(ids.index(mfa.GATE_ID), mr._code(check_cell_text(), CHECK_ID))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    ids = [c.get("id") for c in nb["cells"]]
    nb["metadata"]["h1_532"] = {"arm": arm, "slug": a["slug"], "source": "banany338/casmi26-0-532-explained-small-"
                                "experiments v8 (code sha256 = cosmorin/how-to-reach-silver-casmi26-0-532-reproduction"
                                " v1)", "source_code_sha256": SRC_CODE_SHA, "swap": a["swap"],
                                "fixes": list(a["fixes"]), "gate_index": ids.index(mfa.GATE_ID),
                                "neon_dataset": NEON_DS, "git": mr._git_commit()}
    return nb


def write(arm: str) -> Path:
    nb = build(arm)
    for t in (CHECK_CELL,):
        for bad in ("—", "/home/", "/root/", "src_mask", "pc_src"):
            assert bad not in t, bad
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - 8192, f"{arm}: {n} bytes, Kaggle's source limit is {SOURCE_LIMIT}"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"pushed text {n} bytes; wrote {m0._rel(path)}: {len(nb['cells'])} cells, gate at {nb['metadata']['h1_532']['gate_index']}, "
           f"code sha256 {mr.code_sha(nb)[:16]} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def notebook_of(arm: str) -> dict:
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    return _load(path) if path.is_file() else build(arm)


# --- structural proof ------------------------------------------------------------------------------------------------

def diff_report(arm: str, nb: dict | None = None) -> dict:
    """Every cell equals the 0.532 source cell with the same id, except the intended edits; raises otherwise."""
    nb = nb if nb is not None else notebook_of(arm)
    a = ARMS[arm]
    src = source_notebook()
    sb = {c.get("id"): c for c in src["cells"]}
    s0, _ = m0.patch_notebook(src)
    s0b = {c.get("id"): c for c in s0["cells"]}
    src0_ids = {s0["metadata"]["src0"][k] for k in ("pinned_id", "e160_id", "docprior_id")}
    ids = [c.get("id") for c in nb["cells"]]
    fix_new = {mf.DEDUP_CELL_ID, mf.PREUNIQ_CELL_ID} if a["fixes"] else set()
    assert [i for i in ids if i not in {CHECK_ID, mfa.GATE_ID} | fix_new] == [c.get("id") for c in src["cells"]]
    assert ids.index(CHECK_ID) + 1 == ids.index(mfa.GATE_ID) and ids[ids.index(mfa.GATE_ID) + 1] == "c3e82948"
    if a["fixes"]:
        assert ids.index(NEON_ID) < ids.index(mf.DEDUP_CELL_ID) == ids.index(PROOF_ID) - 1
    else:
        assert ids.index(NEON_ID) + 1 == ids.index(PROOF_ID)
    kinds: dict[str, list] = {}
    fx = mf.apply_fixes(src, a["fixes"]) if a["fixes"] else src
    fxb = {c.get("id"): c for c in fx["cells"]}
    for c in nb["cells"]:
        cid, s = c.get("id"), _src(c)
        if cid == mfa.GATE_ID:
            assert s == mfa.GATE_CELL.strip("\n") + "\n"
            mfa._gate_is_inert(s)
            k = "W19 gate"
        elif cid == CHECK_ID:
            assert s == check_cell_text().strip("\n") + "\n"
            mfa._gate_is_inert(s)
            k = "neon preflight (fast commit only)"
        elif cid in src0_ids:
            want = _src(s0b[cid])
            assert s == want and s != _src(sb[cid]), cid
            k = "src0"
        elif cid == CONFIG_ID:
            assert s == _src(sb[cid]).replace(mfa.MODE_OLD, mfa.MODE_NEW) and s != _src(sb[cid])
            k = "COMMIT_MODE line"
        elif cid == SWAP_ID and not a["swap"]:
            assert s == mn.switch_text(_src(sb[cid]))
            assert m0._code_lines_changed(_src(sb[cid]), s) == ["-" + mn.SWITCH_OLD.rstrip("\n"),
                                                                "+" + mn.SWITCH_NEW.rstrip("\n")]
            k = "swap switched off (G11 line)"
        elif cid in fix_new or (cid in sb and a["fixes"] and _src(fxb[cid]) != _src(sb[cid])):
            assert s == _src(fxb[cid]), cid
            k = "W10 fix"
        else:
            assert s == _src(sb[cid]) and c["cell_type"] == sb[cid]["cell_type"], f"{cid} differs from the 0.532 source"
            k = "= 0.532 source"
        kinds.setdefault(k, []).append(cid)
    assert len(kinds["src0"]) == 3 and NEON_ID in kinds["= 0.532 source"]
    if a["fixes"]:
        assert sorted(kinds["W10 fix"]) == sorted(["d87e690b", "3f782d85", "ba92f3e8", mf.DEDUP_CELL_ID,
                                                    mf.PREUNIQ_CELL_ID]), kinds["W10 fix"]
    reads = mfa.commit_mode_reads(nb)
    for r in reads:   # every read except the assignment is short-circuited by IS_RERUN
        line = r.split(": ", 1)[1]
        assert line in mfa.COMMIT_READS, r
        if line != mfa.COMMIT_READS[0]:
            assert "IS_RERUN" in line and line.index("IS_RERUN") < line.index("COMMIT_MODE"), r
    return {"cells": len(nb["cells"]), "kinds": {k: len(v) for k, v in kinds.items()},
            "changed": {k: v for k, v in kinds.items() if k != "= 0.532 source"}, "commit_mode_reads": len(reads),
            "gate_index": ids.index(mfa.GATE_ID), "code_sha16": mr.code_sha(nb)[:16]}


def run_check_locally(root: Path, rerun: bool = False) -> dict:
    """Execute OUR preflight cell only, against a fake /kaggle/input tree (``root``), with stub modules."""
    text = check_cell_text().replace("Path('/kaggle/input')", f"Path({str(root)!r})")
    g = {"RUN_PIPELINE": rerun, "Path": Path}
    exec(compile(text, CHECK_ID, "exec"), g)
    return {"ran": "_h1_mods" in g, "mods": g.get("_h1_mods")}


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"diff": diff_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        sample = ROOT / "data" / "raw" / "sample_submission.csv"
        if sample.is_file():
            rep["gate_fast"] = mfa.run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = mfa.run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    rep["check_rerun"] = run_check_locally(Path("/nonexistent"), rerun=True)
    assert rep["check_rerun"] == {"ran": False, "mods": None}
    return rep


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    a = ARMS[arm]
    nb = _load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    diff_report(arm, nb)
    _, fmeta = mr.fork_notebook()
    meta = _load(SRC_META)
    assert set(meta["datasetDataSources"]) == set(fmeta["datasetDataSources"]) | {NEON_DS}
    assert meta["kernelDataSources"] == fmeta["kernelDataSources"] and meta["dockerImage"] == fmeta["dockerImage"]
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50 and slug in OWN
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(fmeta["competitionDataSources"]),
            "kernelDataSources": list(fmeta["kernelDataSources"]), "modelDataSources": [], "categoryIds": [],
            "dockerImage": fmeta["dockerImage"]}
    if not cpu:
        body["machineShape"] = fmeta.get("machineShape") or "NvidiaTeslaT4"
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    d = mfa._save(_body(arm, own, cpu=True))
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mfa._metadata(own, slug)
    return 0


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mfa.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    a.retry_gpu_s = getattr(a, "retry_gpu_s", 3600.0)
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 15\n")
    d = mfa._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mfa._metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def delete_own(own: str, slug: str) -> None:
    """Delete OUR kernel (the QUEUED > 5 min fix); refuses any slug this builder does not own."""
    assert slug in OWN, slug
    kc.rpc("kernels.KernelsApiService", "DeleteKernel", {"userName": own, "kernelSlug": slug})
    kc.say(f"deleted own kernel {own}/{slug}")


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    slug = ARMS[arm]["cpu_slug" if cpu else "slug"]
    assert slug in OWN
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)[:200]
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if not cpu:
                try:
                    (LEASE_DIR / slug).unlink()
                except FileNotFoundError:
                    pass
            break
        if time.time() - t0 > a.timeout:
            kc.say(f"{slug} still {st} after {a.timeout:.0f} s")
            return 3
        time.sleep(max(300.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, slug: str, tag: str) -> Path:
    assert slug in OWN
    mfa.OWN.add(slug)   # make_fast.fetch refuses slugs it does not know; ours are checked above
    dest = mfa.fetch(own, slug, tag)
    for ln in (dest / f"{slug}.log.txt").read_text().splitlines():
        if "[h1]" in ln:
            kc.say("  " + ln[:600])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait", "fetch",
                                   "delete"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--cpu", action="store_true", help="delete: the CPU copy")
    p.add_argument("--owner", default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.25)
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
    if a.cmd == "delete":
        delete_own(own, ARMS[arm]["cpu_slug" if a.cpu else "slug"])
        return 0
    if a.cmd in ("cpu-wait", "wait"):
        return wait(arm, own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
