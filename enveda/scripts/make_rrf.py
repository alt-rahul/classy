"""W4 board probes: the 0.527 fork with list-wide rank fusion of its own scorers.

Builds derived notebooks from our private fork ``ograhulrajkumar/casmi26-kozykappa-0527-fork`` (byte-identical
to kozykappa's public 0.527 notebook, code sha256 b1f4fd08ffe2e0d1). Two changes, nothing else:

1. Cell 36 (e160: v10 / v9 / CrossPhys / v11 on every top-25 candidate, ICEBERG + GLACIER, same-formula
   fusion) keeps its packed form; its source is unpacked, two try/except blocks are inserted and it is packed
   again. Block 1, right after ``_v11_out`` is built, writes ``w4_scores.json`` (v10, v9, cp, v11: molecule_id ->
   SMILES -> score); block 2, after step 5 (ICEBERG / GLACIER), writes ``w4_icegl.json`` (ice, gl). The blocks
   only read locals and print one line each, so the cell's lists stay byte-identical.
2. One cell is inserted after STRAT (cell 38, the last stage that writes the lists) and before the proof cell
   39: the settings header generated here, the text of ``scripts/rrf_cell.py`` verbatim, and the call. With
   ``RRF_MODE='off'`` it leaves submission.csv untouched; every mode first copies it to
   ``submission_pre_rrf.csv`` and logs its sha256 (the byte-identity check against the unpatched fork).

Arms (``ARMS``)::

    nw   casmi26-0527-rrf-nw    RRF_MODE 'w4a'      W4-a, primary: non-weak non-library lists, ranks 2-25 fused,
                                                    rank 1 only to a candidate first in both families at base 2-3
    nw2  casmi26-0527-rrf-nw2   RRF_MODE 'nonweak'  W4-b: non-weak non-library lists, ungated (rank 1 included)
    all  casmi26-0527-rrf-all   RRF_MODE 'all'      weak lists included, ungated (prepared, push needs --allow-all)

Commands::

    python scripts/make_rrf.py notebook [--arm nw]           # writes dist/kaggle/rrf/<slug>.ipynb
    python scripts/make_rrf.py push --arm nw [--wait --fetch --retry-gpu-s 14400]
    python scripts/make_rrf.py status --arm nw
    python scripts/make_rrf.py fetch --arm nw [--version-tag v1]
    python scripts/make_rrf.py check --arm nw [--version-tag v1]   # validate + identity vs the fork's output

Private kernels, GPU T4, internet off, the fork's Docker image and data sources, COMMIT_MODE as in the fork
('smoke'). Never submits.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pprint
import re
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
HERE = Path(__file__).resolve().parent
OUT_DIR = ROOT / "dist" / "kaggle" / "rrf"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
FORK_OWNER = "ograhulrajkumar"
FORK_SLUG = "casmi26-kozykappa-0527-fork"
FORK_CODE_SHA = "b1f4fd08ffe2e0d1"
FORK_OUTPUT = FETCH_DIR / FORK_SLUG          # the unpatched fork's smoke-commit output (identity reference)
CELL_FILE = HERE / "rrf_cell.py"
E160_INDEX = 36
STRAT_INDEX = 38
E160_VAR = "_E160_CELL35_Z"

ARMS = {
    "nw": {"slug": "casmi26-0527-rrf-nw", "title": "CASMI26 0527 RRF nw", "cfg": {"RRF_MODE": "w4a", "RRF_W": 1.0}},
    "nw2": {"slug": "casmi26-0527-rrf-nw2", "title": "CASMI26 0527 RRF nw2",
            "cfg": {"RRF_MODE": "nonweak", "RRF_W": 1.0}},
    "all": {"slug": "casmi26-0527-rrf-all", "title": "CASMI26 0527 RRF all", "cfg": {"RRF_MODE": "all", "RRF_W": 1.0}},
}
GPU_SLUG_PREFIXES = ("casmi26-0527-va", "casmi26-0527-rrf", "casmi26-0527-bank", FORK_SLUG)
OWN_SLUGS = {x["slug"] for x in ARMS.values()} | {"casmi26-0527-bank", "casmi26-0527-bank-v1", "casmi26-0527-bank-np"}   # kernels this agent creates (requeue only these)

# --- cell 36 patch ------------------------------------------------------------------------------------------

DUMP_ANCHOR_1 = "        _audit['n_v11_scored'] = len(_v11_out)\n"
DUMP_BLOCK_1 = """\
        # ours (W4 dump 1/2): the four scorers' per-candidate scores for the RRF cell; reads locals only
        try:
            with open(str(_root / 'w4_scores.json'), 'w') as _w4_fh:
                _ig_json.dump({'v10': _v10_out, 'v9': _v9_out, 'cp': _cp_out, 'v11': _v11_out}, _w4_fh, default=float)
            print('[w4] w4_scores.json', {'v10': len(_v10_out), 'v9': len(_v9_out), 'cp': len(_cp_out), 'v11': len(_v11_out)}, flush=True)
        except Exception as _w4_e:
            print('[w4] dump 1 failed', repr(_w4_e), flush=True)
"""
DUMP_ANCHOR_2 = "        # 6. STRICT sum_lam = 1.00 5-Paradigm Same-Formula Fusion"
DUMP_BLOCK_2 = """\
        # ours (W4 dump 2/2): ICEBERG and GLACIER per-candidate scores for the RRF cell; reads locals only
        try:
            with open(str(_root / 'w4_icegl.json'), 'w') as _w4_fh:
                _ig_json.dump({'ice': _ice_out, 'gl': _gl_out}, _w4_fh, default=float)
            print('[w4] w4_icegl.json', {'ice': len(_ice_out), 'gl': len(_gl_out)}, flush=True)
        except Exception as _w4_e:
            print('[w4] dump 2 failed', repr(_w4_e), flush=True)

"""


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def code_sha(nb: dict) -> str:
    return hashlib.sha256("".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code").encode()).hexdigest()


def _code(text: str, cid: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cid, "metadata": {}, "outputs": [],
            "source": text.strip("\n") + "\n"}


def _git_commit() -> str:
    import subprocess
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def unpack_e160(cell_src: str) -> tuple[str, str]:
    """(the blob, the decoded source) of the packed cell 36."""
    m = re.search(rf"^{E160_VAR} = '([A-Za-z0-9+/=]+)'$", cell_src, re.M)
    assert m, "cell 36 blob not found"
    return m.group(1), zlib.decompress(base64.b64decode(m.group(1))).decode("utf-8")


def patch_e160_source(src: str) -> str:
    assert src.count(DUMP_ANCHOR_1) == 1, "anchor 1"
    assert src.count(DUMP_ANCHOR_2) == 1, "anchor 2"
    out = src.replace(DUMP_ANCHOR_1, DUMP_ANCHOR_1 + DUMP_BLOCK_1)
    out = out.replace(DUMP_ANCHOR_2, DUMP_BLOCK_2 + DUMP_ANCHOR_2)
    compile(out, "e160_patched", "exec")
    # nothing of the fork's source is removed or changed: deleting the two blocks gives it back
    assert out.replace(DUMP_BLOCK_1, "").replace(DUMP_BLOCK_2, "") == src
    return out


def patch_e160_cell(cell_src: str, extra=None, extra_note: str = "") -> str:
    """Unpack cell 36, insert the two dump blocks (plus ``extra(source)`` if given, bank kernel only), repack."""
    blob, src = unpack_e160(cell_src)
    new_src = patch_e160_source(src)
    if extra is not None:
        new_src = extra(new_src)
        compile(new_src, "e160_patched_extra", "exec")
    new_blob = base64.b64encode(zlib.compress(new_src.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(new_blob)).decode("utf-8") == new_src
    lines = cell_src.split("\n")
    i = [j for j, ln in enumerate(lines) if ln.startswith(f"{E160_VAR} = '")]
    assert len(i) == 1
    lines[i[0]] = f"{E160_VAR} = '{new_blob}'"
    h0, h1 = (hashlib.sha256(x.encode()).hexdigest()[:16] for x in (src, new_src))
    note = (f"# ours (W4): packed source = the fork's (sha256 {h0}) plus two try/except blocks that write "
            f"w4_scores.json and w4_icegl.json{extra_note} (sha256 {h1}; scripts/make_rrf.py). Lists unchanged.")
    lines.insert(1, note)
    return "\n".join(lines)


# --- RRF cell -----------------------------------------------------------------------------------------------

def cell_source(cfg: dict) -> str:
    """Settings header + scripts/rrf_cell.py verbatim + the call."""
    body = CELL_FILE.read_text(encoding="utf-8")
    from importlib import util
    spec = util.spec_from_file_location("rrf_cell_defaults", CELL_FILE)
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    full = dict(mod.RRF_DEFAULTS, **cfg)
    unknown = set(cfg) - set(mod.RRF_DEFAULTS)
    assert not unknown, unknown
    head = ["# ===== Ours (W4 RRF): settings (generated by scripts/make_rrf.py; edit here only) =====",
            f"# git {_git_commit()}"]
    for k, v in full.items():
        head.append(f"{k} = {pprint.pformat(v, width=110)}")
    call = (
        "\n# ----- call (generated) -----\n"
        "RRF_STATE = _rrf_run({_k: globals()[_k] for _k in RRF_DEFAULTS},\n"
        "                     work=_rrf_os.environ.get('RRF_WORK_DIR', str(globals().get('ROOT', '/kaggle/working'))),\n"
        "                     is_rerun=bool(_rrf_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False)),\n"
        "                     weak_fn=globals().get('_weak_group'), lib_extra=globals().get('LIB_MAX'),\n"
        "                     nb_t0=globals().get('NB_T0'))\n"
    )
    # the header comes first, then the file (its RRF_DEFAULTS does not touch the RRF_* names set above)
    return "\n".join(head) + "\n\n" + body.rstrip("\n") + "\n" + call


def fork_notebook(refresh: bool = False) -> tuple[dict, dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_p, meta_p = OUT_DIR / "fork.ipynb", OUT_DIR / "fork.meta.json"
    if refresh or not nb_p.is_file() or not meta_p.is_file():
        d = kc.get_v1("kernels/pull", {"userName": FORK_OWNER, "kernelSlug": FORK_SLUG})
        nb_p.write_text(json.dumps(json.loads(d["blob"]["source"]), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        meta_p.write_text(json.dumps(d["metadata"], indent=1) + "\n")
    nb = json.loads(nb_p.read_text(encoding="utf-8"))
    meta = json.loads(meta_p.read_text())
    h = code_sha(nb)
    if not h.startswith(FORK_CODE_SHA):
        kc.die(f"fork code sha256 {h[:16]} != expected {FORK_CODE_SHA} (fork changed?)")
    return nb, meta


def build(cfg: dict, nb: dict | None = None) -> dict:
    if nb is None:
        nb, _ = fork_notebook()
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    e160 = out["cells"][E160_INDEX]
    assert e160["cell_type"] == "code" and f"{E160_VAR} = '" in e160["source"], "cell 36 is not e160"
    assert "(STRAT)" in out["cells"][STRAT_INDEX]["source"] and "_strat()" in out["cells"][STRAT_INDEX]["source"]
    assert "000-v66ag-proof.json" in out["cells"][STRAT_INDEX + 1]["source"]
    e160["source"] = patch_e160_cell(e160["source"])
    out["cells"].insert(STRAT_INDEX + 1, _code(cell_source(cfg), "w4-rrf"))
    n = len(nb["cells"])
    assert len(out["cells"]) == n + 1
    fork_cells = out["cells"][:STRAT_INDEX + 1] + out["cells"][STRAT_INDEX + 2:]
    changed = [i for i, (a, b) in enumerate(zip(fork_cells, nb["cells"])) if _src(a) != _src(b)]
    assert changed == [E160_INDEX], changed
    out.setdefault("metadata", {})["w4_rrf"] = {
        "fork": f"{FORK_OWNER}/{FORK_SLUG}", "fork_code_sha256": code_sha(nb), "fork_cells": n,
        "patched_fork_cells": [E160_INDEX], "inserted_cell_index": STRAT_INDEX + 1, "cfg": cfg,
        "commit_mode": "fork default (smoke)", "git": _git_commit()}
    return out


def write(arm: str) -> Path:
    a = ARMS[arm]
    nb = build(a["cfg"])
    src = _src(nb["cells"][STRAT_INDEX + 1])
    for bad in ("/home/", "/root/", "—"):
        if bad in src or bad in DUMP_BLOCK_1 + DUMP_BLOCK_2:
            kc.die(f"inserted code contains {bad!r}")
    compile(src, "w4_rrf_cell", "exec")
    path = OUT_DIR / f"{a['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells (fork + RRF cell at {STRAT_INDEX + 1}, "
           f"cell {E160_INDEX} patched), cfg {a['cfg']}, {path.stat().st_size / 1e6:.2f} MB")
    return path


# --- Kaggle ---------------------------------------------------------------------------------------------------

def gpu_sessions(own: str) -> dict[str, str]:
    """Status of our GPU kernels this project knows by slug prefix (va-insert*, rrf*, the fork)."""
    out = {}
    try:
        ks = kc.rpc("kernels.KernelsApiService", "ListKernels",
                    {"group": "PROFILE", "user": own, "pageSize": 50, "sortBy": "DATE_CREATED"}).get("kernels", [])
    except kc.KaggleError as exc:
        kc.say(f"  (kernel list failed: {exc})")
        return out
    for k in ks:
        slug = (k.get("ref") or "").split("/")[-1]
        if slug.startswith(GPU_SLUG_PREFIXES):
            try:
                out[slug] = kc.kernel_status(own, slug)[0] or "?"
            except kc.KaggleError as exc:
                out[slug] = f"? ({exc})"
    return out


def push(a: argparse.Namespace) -> int:
    arm = ARMS[a.arm]
    if a.arm == "all" and not a.allow_all:
        kc.die("arm 'all' is prepared only; pushing it needs --allow-all (coordinator's go)")
    own = kc.owner(a.owner)
    path = write(a.arm)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = fork_notebook()
    assert arm["title"].lower().replace(" ", "-") == arm["slug"]
    body = {"slug": f"{own}/{arm['slug']}", "newTitle": arm["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    kc.say(f"GPU kernels now: {gpu_sessions(own)}")
    d = _save(body, a, own)
    ver = d.get("versionNumber")
    _log_push(a, d, meta, own)
    if not a.wait:
        return 0
    t0 = time.time()
    st, ver = wait_requeue(own, arm["slug"], body, a, ver, meta)
    kc.say(f"kernel {own}/{arm['slug']} v{ver}: {st} after {time.time() - t0:.0f} s")
    if a.fetch and st == "COMPLETE":
        dest = fetch(own, arm["slug"], f"v{ver}")
        return check(dest)
    return 0 if st == "COMPLETE" else 1


def _own_slugs(own: str) -> set[str] | None:
    try:
        ks = kc.rpc("kernels.KernelsApiService", "ListKernels",
                    {"group": "PROFILE", "user": own, "pageSize": 50, "sortBy": "DATE_CREATED"}).get("kernels", [])
    except kc.KaggleError as exc:
        kc.say(f"  (kernel list failed: {exc})")
        return None
    return {(k.get("ref") or "").split("/")[-1] for k in ks}


def _save(body: dict, a: argparse.Namespace, own: str) -> dict:
    """SaveKernel, retried while the account's 2 batch GPU sessions are taken. With ``--yield-to``, first wait
    (at most ``--yield-max-s``) until one of those higher-priority kernels has been pushed, so that this push
    does not take the slot they are waiting for."""
    t_try = time.time()
    yields = [s for s in str(getattr(a, "yield_to", "") or "").split(",") if s]
    while yields and time.time() - t_try < float(getattr(a, "yield_max_s", 0.0)):
        have = _own_slugs(own)
        if have is not None and any(s in have for s in yields):
            kc.say(f"  {[s for s in yields if s in have]} pushed - going ahead")
            break
        kc.say(f"  yielding to {yields} (not pushed yet) - check again in {a.retry_every_s:.0f} s "
               f"({time.time() - t_try:.0f} s waited); GPU kernels: {gpu_sessions(own)}")
        time.sleep(a.retry_every_s)
    vreq = {}
    for part in str(getattr(a, "yield_versions", "") or "").split(","):
        if "=" in part:
            slug, n = part.split("=")
            vreq[slug.strip()] = int(n)
    until = getattr(a, "yield_until", "") or ""
    t_until = (time.mktime(time.strptime(until, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone) if until else t_try + 3600.0
    while vreq and time.time() < t_until:
        cur = {}
        for slug in vreq:
            try:
                cur[slug] = int(kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]
                                .get("currentVersionNumber") or 0)
            except (kc.KaggleError, KeyError, TypeError, ValueError):
                cur[slug] = 0
        if all(cur[sl] >= n for sl, n in vreq.items()):
            kc.say(f"  versions {cur} reach {vreq} - going ahead")
            break
        kc.say(f"  yielding for versions {vreq} (now {cur}, until {until or '1 h'}) - check again in "
               f"{a.retry_every_s:.0f} s ({time.time() - t_try:.0f} s waited)")
        time.sleep(a.retry_every_s)
    n_busy = 0
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        busy = "session count" in str(problems.get("error", "")).lower()
        if busy and time.time() - t_try < a.retry_gpu_s:
            n_busy += 1     # the GPU listing costs ~10 API calls: only every 10th retry (HTTP 429 under load)
            kc.say(f"  {problems['error']} - retry in {a.retry_every_s:.0f} s ({time.time() - t_try:.0f} s waited)"
                   + (f"; GPU kernels: {gpu_sessions(own)}" if n_busy % 10 == 1 else ""))
            time.sleep(a.retry_every_s)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    return d


def _log_push(a: argparse.Namespace, d: dict, meta: dict, own: str) -> None:
    arm = ARMS.get(a.arm) or {"slug": str(d.get("ref", "")).split("/")[-1], "cfg": {"bank": True}}
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": a.arm, "slug": arm["slug"], "version": ver, "cfg": arm["cfg"],
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": arm["slug"]})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, "
               f"{len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")


def wait_requeue(own: str, slug: str, body: dict, a: argparse.Namespace, ver, meta: dict):
    """Wait for a terminal status. Kaggle quirk: a pushed GPU kernel can stay QUEUED (empty status) without GPU
    time while counting toward the session cap; after ``--requeue-s`` queued, delete OUR kernel (rrf slugs only)
    and save it again under the same slug (at most ``--max-requeue`` times)."""
    assert slug in OWN_SLUGS, slug
    t0, t_q, last, n_req = time.time(), time.time(), None, 0
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {own}/{slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
            t_q = time.time()
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            return st, ver
        if st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue:
            import gpu_slots
            try:
                busy = {s: v for s, v in gpu_slots.busy_kernels(own).items() if s != slug}
            except kc.KaggleError as exc:
                busy = {"?": str(exc)[:60], "??": ""}
            if len(busy) >= gpu_slots.MAX_SLOTS:     # GPU leases: requeue only when a slot is free
                kc.say(f"  queued {time.time() - t_q:.0f} s, no free slot ({busy}): keep waiting")
                t_q = time.time()
                time.sleep(180)
                continue
            n_req += 1
            kc.say(f"  queued {time.time() - t_q:.0f} s: delete {own}/{slug} and save it again ({n_req}/{a.max_requeue})")
            try:
                kc.say(f"  DeleteKernel: {kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
            except kc.KaggleError as exc:
                kc.say(f"  DeleteKernel failed ({exc}); keep waiting")
                t_q = time.time()
                continue
            time.sleep(30)
            d = _save(body, argparse.Namespace(**{**vars(a), "yield_to": "", "yield_versions": ""}), own)  # no yield
            ver = d.get("versionNumber")
            _log_push(a, d, meta, own)
            t_q, last = time.time(), None
        if time.time() - t0 > a.timeout:
            raise kc.KaggleError(f"kernel {own}/{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, float(getattr(a, "poll_s", 180.0))))   # poll Kaggle at most every 180 s


KEEP = re.compile(r"^(submission[^/]*\.csv|rrf_audit\.json|w4_[a-z]+\.json|e160_[a-z0-9_]+_audit\.json|"
                  r"000-v66ag-proof\.json)$")


def fetch(own: str, slug: str, tag: str) -> Path:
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
            if not KEEP.match(name):
                continue
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / name).write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[rrf]", "[w4]", "[strat]")):
            kc.say("  " + line[:1500])
    return dest


def check(dest: Path) -> int:
    """submission.csv shape (400 rows, unique ids, 1-25 guesses), the RRF log, and byte identity of the
    pre-RRF lists with the unpatched fork's smoke output."""
    import pandas as pd
    ok = True
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    df = pd.read_csv(sub, dtype=str, keep_default_na=False)
    n_g = df["smiles"].map(lambda x: len([t for t in x.split(";") if t]))
    shape_ok = (len(df) == 400 and df["molecule_id"].is_unique and n_g.between(1, 25).all()
                and list(df.columns) == ["molecule_id", "smiles"])
    kc.say(f"submission.csv: {len(df)} rows, {df['molecule_id'].nunique()} ids, guesses {n_g.min()}..{n_g.max()} "
           f"-> {'OK' if shape_ok else 'FAIL'}")
    ok &= shape_ok
    sample = ROOT / "data" / "raw" / "sample_submission.csv"
    if sample.is_file():
        ids = set(pd.read_csv(sample, dtype=str).molecule_id)
        same = ids == set(df.molecule_id)
        kc.say(f"ids match data/raw/sample_submission.csv: {same}")
        ok &= same
    aud = dest / "rrf_audit.json"
    if aud.is_file():
        st = json.loads(aud.read_text())
        kc.say(f"rrf_audit: status {st.get('status')!r}, mode {st.get('mode')}, exercise {st.get('exercise')}, "
               f"reordered {st.get('reordered')}, leaders_changed {st.get('leaders_changed')}, counts {st.get('counts')}")
        ok &= str(st.get("status", "")).startswith(("applied", "off"))
    else:
        kc.say("FAIL: no rrf_audit.json")
        ok = False
    for name in ("w4_scores.json", "w4_icegl.json"):
        p = dest / name
        if p.is_file():
            d = json.loads(p.read_text())
            kc.say(f"{name}: " + ", ".join(f"{k} {len(v)} molecules / {sum(len(x) for x in v.values())} cands"
                                           for k, v in d.items()))
        else:
            kc.say(f"FAIL: no {name}")
            ok = False
    # identity: the patched fork's lists (pre-RRF) against the unpatched fork's smoke output
    pairs = [("submission_pre_rrf.csv", "submission.csv"), ("submission_pre_strat.csv", "submission_pre_strat.csv"),
             ("submission_pre_e160.csv", "submission_pre_e160.csv"),
             ("submission_pre_overlay.csv", "submission_pre_overlay.csv")]
    for ours, ref in pairs:
        a, b = dest / ours, FORK_OUTPUT / ref
        if a.is_file() and b.is_file():
            same = a.read_bytes() == b.read_bytes()
            kc.say(f"identity {ours} == fork {ref}: {same}")
            if ours == "submission_pre_rrf.csv":
                ok &= same
        else:
            kc.say(f"identity {ours}: missing ({a.is_file()}, {b.is_file()})")
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "status", "fetch", "check", "pull-fork", "gpu"))
    p.add_argument("--arm", default=None, choices=tuple(ARMS), help="default: every arm (notebook), nw (others)")
    p.add_argument("--owner", default=None)
    p.add_argument("--allow-all", action="store_true", help="allow pushing the 'all' arm")
    p.add_argument("--retry-gpu-s", type=float, default=4 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--timeout", type=float, default=6 * 3600.0)
    p.add_argument("--requeue-s", type=float, default=20 * 60.0, help="queued this long: delete and re-create ours")
    p.add_argument("--max-requeue", type=int, default=3)
    p.add_argument("--yield-to", default="", help="comma-separated slugs that go first: wait until one is pushed")
    p.add_argument("--yield-max-s", type=float, default=3600.0, help="give up yielding after this long")
    p.add_argument("--yield-versions", default="", help="slug=N,...: wait until every slug has version >= N")
    p.add_argument("--yield-until", default="", help="UTC deadline for --yield-versions, e.g. 2026-12-07T16:00:00Z")
    p.add_argument("--version-tag", default="latest")
    a = p.parse_args(argv)
    if a.cmd == "pull-fork":
        fork_notebook(refresh=True)
        return 0
    if a.cmd == "notebook":
        for arm in (a.arm,) if a.arm else tuple(ARMS):
            write(arm)
        return 0
    a.arm = a.arm or "nw"
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    if a.cmd == "gpu":
        kc.say(str(gpu_sessions(own)))
        return 0
    slug = ARMS[a.arm]["slug"]
    if a.cmd == "status":
        st, msg = kc.kernel_status(own, slug)
        kc.say(f"{own}/{slug}: {st} {msg}")
        return 0
    if a.cmd == "fetch":
        dest = fetch(own, slug, a.version_tag)
        return check(dest)
    return check(FETCH_DIR / f"{slug}_{a.version_tag}")


if __name__ == "__main__":
    sys.exit(main())
