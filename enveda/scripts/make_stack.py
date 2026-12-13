"""H3 STACK: GL-ft drop-in + H1's KEEP1 ranks 2-25 fusion + MASS-TOP8 on both finals bases (docs/H3_MT8.md 9).

Arms (src0 W19 fast commits; private, GPU T4, internet off; the fork's Docker image, its 23 datasets + np4ens (H1's
sources), the fork's kernel source + the GL-ft checkpoint's public training kernel)::

    stack-f2      casmi26-h3-stack-f2-src0      H1's casmi26-h1-keep1-f2-src0 v1 (final 2 + KEEP1)
                                                + W1's GL-ft cells (as in casmi26-0527-swap-fix-nlc-glft-src0 v1)
                                                + H3's MASS-TOP8 cell
    stack-noswap  casmi26-h3-stack-noswap-src0  H1's casmi26-h1-keep1-noswap-src0 v1 (NOSWAP + KEEP1) + the same

Parents are H1's KEEP1 notebooks as pushed (v1), read from dist/kaggle/h1keep1/ and snapshotted once into
dist/kaggle/stack/parents/ (code sha256 pinned below), so later edits by H1 cannot change these arms. H1's script is
not imported or edited.

Edits (4 inserted cells, nothing else):
- ``w1-glft`` right before the e160 cell and ``w1-glft-audit`` right after it (make_fast.glft_cells('ft0'): W1's
  setup cell wraps gl_fuse.run_gl so both e160 GLACIER calls pass --ckpt glacier_timstof.pt, sha256 72b891f8, from
  hukumjailer/casmi26-timstof-glacier-fold0-np; fail-closed: stock GLACIER in the rerun if it does not apply);
- ``w19-glft-check`` (fast commit only) right before H1's ``h1-keep1-check``, which stays right before the W19 gate;
- ``h3-mass-top8`` (scripts/make_mt8.py cell_source) right after the W10 dedup, right before the proof cell.

Resulting order: ... GL-ft setup -> e160 -> GL-ft audit -> ... STRAT -> NLC -> swap (on / off) -> KEEP1 -> W10 dedup
-> MASS-TOP8 -> proof. ``diff_report`` proves: every H1 cell byte-identical; the stack minus H1's two cells and MT8
equals the GL-ft twin (with G11's switch for NOSWAP) cell for cell; the stack minus the GL-ft and H1 cells equals
H3's MT8 arm; COMMIT_MODE reads as H1's; the fast prefix is H1's plus the GL-ft preflight; size under Kaggle's limit.

Commands::

    python scripts/make_stack.py notebook|smoke --arm ARM|all
    python scripts/make_stack.py cpu-push --arm ARM|all ; python scripts/make_stack.py cpu-wait|cpu-fetch --arm ARM
    python scripts/make_stack.py push --arm ARM [--wait --fetch] [--requeue-s 480]
    python scripts/make_stack.py wait|fetch --arm ARM [--version-tag vN]

No pc_src_mask / src_mask, no NIST data, nothing third-party executed locally.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mf  # noqa: E402
import make_mt8 as mm  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "stack"
PARENT_DIR = OUT_DIR / "parents"
H1_DIR = ROOT / "dist" / "kaggle" / "h1keep1"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "h3-stack"
SOURCE_LIMIT = 1 << 20                       # Kaggle's notebook source limit (H1's measure)
NP4ENS_DS = "c0nn1e/casmi26-spectrum-scorer-np4ens"
GLFT = "ft0"
GLFT_TWIN = mf.OUT_DIR / "casmi26-0527-swap-fix-nlc-glft-src0.ipynb"
GLFT_TWIN_SHA = "bf2eaa64e70996049796c870fa8e9fe9afb115b0f6ffdf4b51a5e95ba5e4b43f"   # docs/ARTEFACTS.md (W19 table)
KEEP1_ID, H1CHECK_ID = "h1-keep1", "h1-keep1-check"
GLFT_IDS = (mf.GLFT_ID, mf.GLFT_AUDIT_ID, mf.GLFT_CHECK_ID)
MT8_ID, PROOF_ID, DEDUP_ID, SWAP_ID, E160_ID, GATE_ID = (mm.MT8_ID, mm.PROOF_ID, mf.DEDUP_ID, mf.SWAP_ID, mf.E160_ID,
                                                         mf.GATE_ID)

ARMS = {
    "stack-f2": {
        "slug": "casmi26-h3-stack-f2-src0", "title": "CASMI26 h3 stack f2 src0", "swap": True,
        "parent_slug": "casmi26-h1-keep1-f2-src0", "mt8_arm": "f2-mt8",
        "parent_sha": "8db1b8af87a05aa4f4821b904743249578f9d154d6e17741cc4155f705e1d476",
        "cpu_slug": "h3-stack-cpu-f2", "cpu_title": "H3 stack cpu f2",
        "config": "swap_fix_1234_nlc_glft0_keep1np4_mt8_src0",
        "message": "final 2 + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 "
                   "locked in both late cells: 0527 swap + bug-fix bundle + NLC, src0; fast commit (H3 stack)"},
    "stack-noswap": {
        "slug": "casmi26-h3-stack-noswap-src0", "title": "CASMI26 h3 stack noswap src0", "swap": False,
        "parent_slug": "casmi26-h1-keep1-noswap-src0", "mt8_arm": "noswap-mt8",
        "parent_sha": "66ddadea0a26e6a4a600d61f9e44bbe7f157c17b475e25e47d3d7ddb5cc69fa6",
        "cpu_slug": "h3-stack-cpu-noswap", "cpu_title": "H3 stack cpu noswap",
        "config": "fix_1234_nlc_noswap_glft0_keep1np4_mt8_src0",
        "message": "NOSWAP + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 "
                   "locked in both late cells: 0527 + bug-fix bundle + NLC, sanpier swap OFF, src0; fast commit (H3 stack)"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}


def _ids(nb: dict) -> list:
    return [c.get("id") for c in nb["cells"]]


def _sig(nb: dict, drop=()) -> list:
    return [(c.get("id"), c["cell_type"], mf._src(c)) for c in nb["cells"] if c.get("id") not in drop]


def parent(arm: str) -> dict:
    """H1's KEEP1 notebook as pushed (v1): our snapshot, taken once from dist/kaggle/h1keep1/; code sha256 pinned."""
    a = ARMS[arm]
    snap = PARENT_DIR / f"{a['parent_slug']}.ipynb"
    if not snap.is_file():
        src = H1_DIR / f"{a['parent_slug']}.ipynb"
        nb = mf._load(src)
        assert mr.code_sha(nb) == a["parent_sha"], f"H1 {a['parent_slug']}: code {mr.code_sha(nb)[:16]} != pinned"
        PARENT_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, snap)
    nb = mf._load(snap)
    assert mr.code_sha(nb) == a["parent_sha"], f"{snap.name}: code sha256 {mr.code_sha(nb)[:16]} != pinned"
    assert nb["metadata"]["h1_keep1"]["np4ens"] == f"{NP4ENS_DS} v5"
    return nb


def glft_twin() -> dict:
    nb = mf._load(GLFT_TWIN)
    assert mr.code_sha(nb) == GLFT_TWIN_SHA, "GL-ft twin code sha256"
    return nb


def build(arm: str, nb_parent: dict | None = None) -> dict:
    a = ARMS[arm]
    out = json.loads(json.dumps(nb_parent if nb_parent is not None else parent(arm)))
    ids = _ids(out)
    assert not set(GLFT_IDS + (MT8_ID,)) & set(ids)
    assert ids[-4:] == [SWAP_ID, KEEP1_ID, DEDUP_ID, PROOF_ID], ids[-4:]
    assert ids.index(H1CHECK_ID) + 1 == ids.index(GATE_ID)
    setup, audit, check = mf.glft_cells(GLFT)
    k = ids.index(E160_ID)
    out["cells"][k:k + 1] = [setup, out["cells"][k], audit]
    out["cells"].insert(_ids(out).index(H1CHECK_ID), check)
    out["cells"].insert(_ids(out).index(PROOF_ID), mr._code(mm.cell_source(), MT8_ID))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    out["metadata"]["h3_stack"] = {
        "slug": a["slug"], "parent": f"{a['parent_slug']} v1 (H1)", "parent_code_sha256": a["parent_sha"],
        "glft": {"ckpt": GLFT, **mf._ck(GLFT)}, "glft_twin": f"casmi26-0527-swap-fix-nlc-glft-src0 v1 ({GLFT_TWIN_SHA[:16]})",
        "mt8_cell_sha16": hashlib.sha256(mm.cell_source().encode()).hexdigest()[:16],
        "order": "GL-ft setup -> e160 -> GL-ft audit ... STRAT -> NLC -> swap -> KEEP1 -> W10 dedup -> MASS-TOP8 -> proof",
        "builder": "scripts/make_stack.py", "git": mr._git_commit()}
    return out


def path_of(arm: str) -> Path:
    return OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"


def write(arm: str) -> Path:
    nb = build(arm)
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - 8192, f"{arm}: {n} bytes, Kaggle's source limit is {SOURCE_LIMIT}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = path_of(arm)
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(p)}: {len(nb['cells'])} cells, code sha256 {mr.code_sha(nb)[:16]}, {n} bytes")
    return p


def notebook_of(arm: str) -> dict:
    p = path_of(arm)
    return mf._load(p) if p.is_file() else build(arm)


# --- structural proof ------------------------------------------------------------------------------------------------

def diff_report(arm: str, nb: dict | None = None) -> dict:
    import make_noswap as mns
    a = ARMS[arm]
    nb = nb if nb is not None else notebook_of(arm)
    p = parent(arm)
    ids, pid = _ids(nb), _ids(p)
    added = set(GLFT_IDS + (MT8_ID,))
    assert [i for i in ids if i not in added] == pid, "parent order"
    # placements
    assert ids.index(mf.GLFT_ID) + 1 == ids.index(E160_ID) == ids.index(mf.GLFT_AUDIT_ID) - 1
    assert ids.index(mf.GLFT_CHECK_ID) + 1 == ids.index(H1CHECK_ID) and ids.index(H1CHECK_ID) + 1 == ids.index(GATE_ID)
    assert ids[-5:] == [SWAP_ID, KEEP1_ID, DEDUP_ID, MT8_ID, PROOF_ID], ids[-5:]
    assert ids.index(GATE_ID) < ids.index(mf.GLFT_ID) < ids.index(KEEP1_ID) < ids.index(MT8_ID)
    # every H1 cell as a whole dict; the inserted cells' text
    byid = mf._byid(p)
    setup, audit, check = mf.glft_cells(GLFT)
    want = {mf.GLFT_ID: setup, mf.GLFT_AUDIT_ID: audit, mf.GLFT_CHECK_ID: check}
    for c in nb["cells"]:
        cid = c.get("id")
        if cid in want:
            assert c == want[cid], cid
        elif cid == MT8_ID:
            assert c["cell_type"] == "code" and mf._src(c) == mm.cell_source()
        else:
            assert c == byid[cid], f"{cid} differs from H1's notebook"
    mf._gate_is_inert(mf._src(check))
    # = the GL-ft twin (+ G11's switch for NOSWAP) + H1's two cells + MT8
    twin = glft_twin()
    if not a["swap"]:
        twin = json.loads(json.dumps(twin))
        k = _ids(twin).index(SWAP_ID)
        twin["cells"][k]["source"] = mns.switch_text(mf._src(twin["cells"][k]))
    assert _sig(nb, (KEEP1_ID, H1CHECK_ID, MT8_ID)) == _sig(twin), "stack minus KEEP1 / MT8 != GL-ft twin"
    # = H3's MT8 arm + GL-ft + H1's two cells
    assert _sig(nb, GLFT_IDS + (KEEP1_ID, H1CHECK_ID)) == _sig(mm.build(a["mt8_arm"])), "stack != MT8 arm + cells"
    md_p, md_n = dict(p["metadata"]), dict(nb["metadata"])
    assert set(md_n) - set(md_p) == {"h3_stack"} and not set(md_p) - set(md_n)
    md_n.pop("h3_stack")
    assert md_n == md_p, "notebook metadata: only h3_stack is added"
    bare = lambda n: sorted(r.split(": ", 1)[1] for r in mf.commit_mode_reads(n))  # noqa: E731
    assert bare(nb) == bare(p), "COMMIT_MODE readers changed"
    pre = [x for x in mf.fast_prefix(nb) if x[0] != mf.GLFT_CHECK_ID]
    assert pre == mf.fast_prefix(p), "fast prefix differs from H1's (GL-ft preflight aside)"
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - 8192, n
    return {"cells": len(nb["cells"]), "added": sorted(added), "bytes": n, "tail": ids[-5:],
            "fast_tail": ids[ids.index(GATE_ID) - 3:ids.index(GATE_ID) + 1], "parent_code_sha16": a["parent_sha"][:16],
            "code_sha16": mr.code_sha(nb)[:16]}


def twin_report() -> dict:
    """STACK-F2 and STACK-NOSWAP differ where their parents do (G11's swap switch) and in H1's KEEP1 cells (H1 built
    them from the same text; the KEEP1 text must be equal too)."""
    x, y = notebook_of("stack-f2"), notebook_of("stack-noswap")
    assert _ids(x) == _ids(y)
    diff = [c.get("id") for c, d in zip(x["cells"], y["cells"]) if mf._src(c) != mf._src(d)]
    assert diff == [SWAP_ID], diff
    return {"differ": diff}


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"diff": diff_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    sample = ROOT / "data" / "raw" / "sample_submission.csv"
    if sample.is_file():
        with tempfile.TemporaryDirectory() as td:
            rep["gate_fast"] = mf.run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = mf.run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    return rep


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    """H1's push body (the fork's 23 datasets + np4ens, the fork's kernel source, Docker image; private, internet off)
    plus the GL-ft checkpoint's training kernel (as make_fast's glft arm)."""
    a = ARMS[arm]
    nb = mf._load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    diff_report(arm, nb)
    _, meta = mr.fork_notebook()
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50 and slug in OWN
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix (gpu_slots counts it)"
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]) + [NP4ENS_DS],
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + [mf._ck(GLFT)["kernel"]],
            "modelDataSources": [], "categoryIds": [], "dockerImage": meta["dockerImage"]}
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    d = mf._save(_body(arm, own, cpu=True))
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mf._metadata(own, slug)
    return 0


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mf.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 10\n")
    d = mf._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mf._metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel every >= 300 s. A GPU run whose status stays '' / QUEUED past --requeue-s (480 s) is
    deleted (our slug only, status re-checked first) and pushed fresh, at most --max-requeue times."""
    slug = ARMS[arm]["cpu_slug" if cpu else "slug"]
    assert slug in OWN
    t0, t_q, last, n_req = time.time(), time.time(), None, 0
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)[:200]
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last, t_q = st, time.time()
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if not cpu:
                _unlease(slug)
            break
        if not cpu and st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue:
            if (kc.kernel_status(own, slug)[0] or "QUEUED") == "QUEUED":
                n_req += 1
                kc.say(f"  {slug} QUEUED for {time.time() - t_q:.0f} s: delete our own kernel + fresh push ({n_req})")
                kc.say(f"  DeleteKernel: "
                       f"{kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
                _log_push(arm, slug, ver, False, {"deleted": True})
                time.sleep(20)
                d = mf._save(_body(arm, own, cpu=False))
                ver = d.get("versionNumber")
                _log_push(arm, slug, ver, False, {"requeue": n_req})
                kc.say(f"  re-pushed {d.get('ref')} version {ver}")
                t_q, last = time.time(), None
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(300.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, slug: str, tag: str) -> Path:
    assert slug in OWN
    saved = set(mf.OWN)
    try:
        mf.OWN.add(slug)
        dest = mf.fetch(own, slug, tag)
    finally:
        mf.OWN.clear()
        mf.OWN.update(saved)
    for ln in (dest / f"{slug}.log.txt").read_text().splitlines():
        if "[h1]" in ln or "[glft]" in ln or "[w19] GL-ft" in ln or "Traceback" in ln:
            kc.say("  " + ln[:1500])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait", "fetch"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.3)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--requeue-s", type=float, default=480.0)
    p.add_argument("--max-requeue", type=int, default=2)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
    p.add_argument("--timeout", type=float, default=2 * 3600.0)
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
        if len(arms) == 2:
            kc.say(f"twin OK: {json.dumps(twin_report())}")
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
