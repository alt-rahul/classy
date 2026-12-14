"""H3 GM arms: GL-ft drop-in + MASS-TOP8, without KEEP1, on four bases (docs/H3_MT8.md section 10).

KEEP1 with np4ens read -0.002 on both bases on the board (12-13 #22, #23); GL-ft read +0.001 (#21). These arms keep
GL-ft and add the MT8 cell. src0 W19 fast commits; private, GPU T4, internet off; the GL-ft twin's data sources (the
fork's datasets, competition, kernel source and Docker image, plus the GL-ft checkpoint's public training kernel
hukumjailer/casmi26-timstof-glacier-fold0-np; no np4ens)::

    gm-f2          casmi26-h3-gm-f2-src0          the GL-ft twin casmi26-0527-swap-fix-nlc-glft-src0 v1 (final 2 +
                                                  GL-ft, submitted) + MT8. Minus MT8 = the twin byte for byte.
    gm-noswap      casmi26-h3-gm-noswap-src0      NOSWAP casmi26-0527-fix-nlc-noswap-src0 v1 + GL-ft cells + MT8
                                                  (= STACK-NOSWAP minus H1's KEEP1 cells).
    gm-ref         casmi26-h3-gm-ref-src0         REF casmi26-0527-swap-fix-src0-fast v1 (no NLC) + GL-ft cells + MT8
                                                  (= H4's casmi26-h4-stack-ref-src0 minus H1's KEEP1 cells).
    gm-ref-noswap  casmi26-h3-gm-ref-noswap-src0  REF with G11's one-line swap switch (make_noswap.switch_text) +
                                                  GL-ft cells + MT8 (no NLC, no swap).

Inserted cells (make_fast.glft_cells('ft0'), as in the twin; make_mt8.cell_source()):
- ``w1-glft`` right before the e160 cell, ``w1-glft-audit`` right after it;
- ``w19-glft-check`` (fast commit only) right before the W19 gate;
- ``h3-mass-top8`` right before the proof cell (after the W10 dedup: the last list writer).

Every input notebook is pinned by code sha256 and snapshotted once into dist/kaggle/gm/parents/. H1's, H4's and
G11's scripts and files are not edited (make_noswap is imported for its switch text only).

Commands::

    python3 scripts/make_gm.py notebook|smoke --arm ARM|all
    python3 scripts/make_gm.py cpu-push --arm ARM|all ; python3 scripts/make_gm.py cpu-wait|cpu-fetch --arm ARM
    python3 scripts/make_gm.py push --arm ARM [--wait --fetch] [--requeue-s 480]
    python3 scripts/make_gm.py wait|fetch --arm ARM [--version-tag vN]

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
import make_noswap as mns  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "gm"
PARENT_DIR = OUT_DIR / "parents"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
AGENT = "h3-gm"
SOURCE_LIMIT = 1 << 20
MARGIN = 8192
GLFT = "ft0"

# input notebooks as pushed (code sha256 pinned)
INPUTS = {
    "twin": ("casmi26-0527-swap-fix-nlc-glft-src0", mf.OUT_DIR,
             "bf2eaa64e70996049796c870fa8e9fe9afb115b0f6ffdf4b51a5e95ba5e4b43f"),   # GL-ft twin v1 (submitted #21)
    "noswap": ("casmi26-0527-fix-nlc-noswap-src0", mns.OUT_DIR, mm.NOSWAP_SHA),       # NOSWAP v1 (G11)
    "ref": ("casmi26-0527-swap-fix-src0-fast", mf.OUT_DIR,
            "1eb1deff3445bd127974fcfc261c78ad63c21bb51cb48f8f5b9814a361d4bef0"),        # REF v1 (W19)
    "stack-f2": ("casmi26-h3-stack-f2-src0", ROOT / "dist" / "kaggle" / "stack",
                 "e90c699ccfc133c1e484ca44200bb59d97b2409e362dc3ce8e689b1f82908313"),   # H3 STACK-F2 v1
    "stack-noswap": ("casmi26-h3-stack-noswap-src0", ROOT / "dist" / "kaggle" / "stack",
                     "9cf053ace688121cac9a535c1fdce7e1d5e9dd93d8aa43459c809ae7c7a9b2c2"),  # H3 STACK-NOSWAP v1
    "h4-stack-ref": ("casmi26-h4-stack-ref-src0", ROOT / "dist" / "kaggle" / "h4",
                     "296de8069c5cdd6614b8ae7a3c6b5ca24d504da886dfee532d6eed10cfdc5440"),  # H4 STACK-REF v1
}

GLFT_IDS = (mf.GLFT_ID, mf.GLFT_AUDIT_ID, mf.GLFT_CHECK_ID)
KEEP1_IDS = ("h1-keep1", "h1-keep1-check")
MT8_ID, PROOF_ID, DEDUP_ID, SWAP_ID, NLC_ID, E160_ID, GATE_ID = (mm.MT8_ID, mm.PROOF_ID, mf.DEDUP_ID, mf.SWAP_ID,
                                                                 mf.NLC_ID, mf.E160_ID, mf.GATE_ID)

ARMS = {
    "gm-f2": {
        "slug": "casmi26-h3-gm-f2-src0", "title": "CASMI26 h3 gm f2 src0", "base": "twin", "switch": False,
        "cpu_slug": "h3-gm-cpu-f2", "cpu_title": "H3 gm cpu f2", "config": "swap_fix_1234_nlc_glft0_mt8_src0",
        "message": "final 2 + GL-ft drop-in + MASS-TOP8 (= GL-ft twin #21 + MT8, rank 1 locked): 0527 swap + "
                   "bug-fix bundle + NLC, src0; fast commit (H3 gm-f2)"},
    "gm-noswap": {
        "slug": "casmi26-h3-gm-noswap-src0", "title": "CASMI26 h3 gm noswap src0", "base": "noswap",
        "switch": False, "cpu_slug": "h3-gm-cpu-noswap", "cpu_title": "H3 gm cpu noswap",
        "config": "fix_1234_nlc_noswap_glft0_mt8_src0",
        "message": "NOSWAP + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 bug-fix bundle + NLC, sanpier swap OFF, "
                   "src0; fast commit (H3 gm-noswap)"},
    "gm-ref": {
        "slug": "casmi26-h3-gm-ref-src0", "title": "CASMI26 h3 gm ref src0", "base": "ref", "switch": False,
        "cpu_slug": "h3-gm-cpu-ref", "cpu_title": "H3 gm cpu ref", "config": "swap_fix_1234_glft0_mt8_src0",
        "message": "REF + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 swap + bug-fix bundle, no NLC, src0; "
                   "fast commit (H3 gm-ref)"},
    "gm-ref-noswap": {
        "slug": "casmi26-h3-gm-ref-noswap-src0", "title": "CASMI26 h3 gm ref noswap src0", "base": "ref",
        "switch": True, "cpu_slug": "h3-gm-cpu-ref-noswap", "cpu_title": "H3 gm cpu ref noswap",
        "config": "fix_1234_noswap_glft0_mt8_src0",
        "message": "REF with the sanpier swap OFF + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 bug-fix bundle, "
                   "no NLC, no swap, src0; fast commit (H3 gm-ref-noswap)"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}


def _ids(nb: dict) -> list:
    return [c.get("id") for c in nb["cells"]]


def _sig(nb: dict, drop=()) -> list:
    return [(c.get("id"), c["cell_type"], mf._src(c)) for c in nb["cells"] if c.get("id") not in drop]


def _dump(x) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def inp(name: str) -> dict:
    """An input notebook as pushed: snapshotted once into dist/kaggle/gm/parents/, code sha256 pinned."""
    slug, d, sha = INPUTS[name]
    snap = PARENT_DIR / f"{slug}.ipynb"
    if not snap.is_file():
        src = d / f"{slug}.ipynb"
        nb = mf._load(src)
        assert mr.code_sha(nb) == sha, f"{slug}: code {mr.code_sha(nb)[:16]} != pinned {sha[:16]}"
        PARENT_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, snap)
    nb = mf._load(snap)
    assert mr.code_sha(nb) == sha, f"{snap.name}: code sha256 {mr.code_sha(nb)[:16]} != pinned {sha[:16]}"
    return nb


def _mt8_cell() -> dict:
    return mr._code(mm.cell_source(), MT8_ID)


def _switch(nb: dict) -> None:
    (k,) = [i for i, c in enumerate(nb["cells"]) if c.get("id") == SWAP_ID]
    nb["cells"][k]["source"] = mns.switch_text(mf._src(nb["cells"][k]))


def _add_glft(nb: dict) -> None:
    ids = _ids(nb)
    assert not set(GLFT_IDS) & set(ids)
    setup, audit, check = mf.glft_cells(GLFT)
    k = ids.index(E160_ID)
    nb["cells"][k:k + 1] = [setup, nb["cells"][k], audit]
    nb["cells"].insert(_ids(nb).index(GATE_ID), check)


def build(arm: str) -> dict:
    a = ARMS[arm]
    out = json.loads(json.dumps(inp(a["base"])))
    ids = _ids(out)
    assert MT8_ID not in ids and not set(KEEP1_IDS) & set(ids)
    assert ids[-3:] == [SWAP_ID, DEDUP_ID, PROOF_ID], ids[-3:]
    if a["base"] != "twin":
        _add_glft(out)
    if a["switch"]:
        _switch(out)
    out["cells"].insert(_ids(out).index(PROOF_ID), _mt8_cell())
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    slug, _, sha = INPUTS[a["base"]]
    out["metadata"]["h3_gm"] = {
        "arm": arm, "slug": a["slug"], "base": f"{slug} v1", "base_code_sha256": sha,
        "glft": {"ckpt": GLFT, **mf._ck(GLFT)}, "g11_switch": a["switch"],
        "mt8_cell_sha16": hashlib.sha256(mm.cell_source().encode()).hexdigest()[:16],
        "order": "GL-ft setup -> e160 -> GL-ft audit ... STRAT -> " + ("NLC -> " if NLC_ID in ids else "")
                 + ("swap (off)" if a["switch"] or a["base"] == "noswap" else "swap") + " -> W10 dedup -> MASS-TOP8 -> proof",
        "builder": "scripts/make_gm.py", "git": mr._git_commit()}
    return out


def path_of(arm: str) -> Path:
    return OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"


def write(arm: str) -> Path:
    nb = build(arm)
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - MARGIN, f"{arm}: {n} bytes, Kaggle's source limit is {SOURCE_LIMIT}"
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
    a = ARMS[arm]
    nb = nb if nb is not None else notebook_of(arm)
    base = inp(a["base"])
    ids, bids = _ids(nb), _ids(base)
    added = {MT8_ID} | (set() if a["base"] == "twin" else set(GLFT_IDS))
    assert [i for i in ids if i not in added] == bids, "base order"
    # placements
    assert ids.index(mf.GLFT_ID) + 1 == ids.index(E160_ID) == ids.index(mf.GLFT_AUDIT_ID) - 1
    assert ids.index(mf.GLFT_CHECK_ID) + 1 == ids.index(GATE_ID)
    assert ids[-4:] == [SWAP_ID, DEDUP_ID, MT8_ID, PROOF_ID], ids[-4:]
    assert ids.index(GATE_ID) < ids.index(mf.GLFT_ID) < ids.index(SWAP_ID) < ids.index(MT8_ID)
    assert not set(KEEP1_IDS) & set(ids)
    # base cells as whole dicts (the switched swap cell: only its source differs, by G11's text); inserted cells' text
    byid = mf._byid(base)
    setup, audit, check = mf.glft_cells(GLFT)
    want = {mf.GLFT_ID: setup, mf.GLFT_AUDIT_ID: audit, mf.GLFT_CHECK_ID: check}
    for c in nb["cells"]:
        cid = c.get("id")
        if cid == MT8_ID:
            assert c == _mt8_cell(), cid
        elif cid in want and a["base"] != "twin":
            assert c == want[cid], cid
        elif cid == SWAP_ID and a["switch"]:
            b = dict(byid[cid])
            assert mf._src(c) == mns.switch_text(mf._src(b))
            assert {k: v for k, v in c.items() if k != "source"} == {k: v for k, v in b.items() if k != "source"}
        else:
            assert c == byid[cid], f"{cid} differs from the base notebook"
    mf._gate_is_inert(mf._src(check))
    # metadata: only h3_gm added
    md_b, md_n = dict(base["metadata"]), dict(nb["metadata"])
    assert set(md_n) - set(md_b) == {"h3_gm"} and not set(md_b) - set(md_n)
    md_n.pop("h3_gm")
    assert md_n == md_b, "notebook metadata: only h3_gm is added"
    bare = lambda n: sorted(r.split(": ", 1)[1] for r in mf.commit_mode_reads(n))  # noqa: E731
    assert bare(nb) == bare(base), "COMMIT_MODE readers changed"
    pre = [x for x in mf.fast_prefix(nb) if x[0] != mf.GLFT_CHECK_ID]
    assert pre == [x for x in mf.fast_prefix(base) if x[0] != mf.GLFT_CHECK_ID], "fast prefix differs from the base's"
    # the arm-specific identities
    twin = inp("twin")
    rep = {}
    if arm == "gm-f2":
        bare_nb = json.loads(json.dumps(nb))
        bare_nb["cells"] = [c for c in bare_nb["cells"] if c.get("id") != MT8_ID]
        bare_nb["metadata"].pop("h3_gm")
        assert _dump(bare_nb) == _dump(twin), "gm-f2 minus MT8 != the GL-ft twin"
        assert _sig(nb) == _sig(inp("stack-f2"), KEEP1_IDS), "gm-f2 != STACK-F2 minus KEEP1"
        assert _sig(nb, GLFT_IDS) == _sig(mm.build("f2-mt8")), "gm-f2 minus GL-ft != F2-MT8"
        rep["identities"] = ["minus MT8 = GL-ft twin (byte for byte)", "= STACK-F2 minus KEEP1", "minus GL-ft = F2-MT8"]
    elif arm == "gm-noswap":
        tw = json.loads(json.dumps(twin))
        _switch(tw)
        assert _sig(nb, (MT8_ID,)) == _sig(tw), "gm-noswap minus MT8 != GL-ft twin + G11 switch"
        assert _sig(nb) == _sig(inp("stack-noswap"), KEEP1_IDS), "gm-noswap != STACK-NOSWAP minus KEEP1"
        assert _sig(nb, GLFT_IDS) == _sig(mm.build("noswap-mt8")), "gm-noswap minus GL-ft != NOSWAP-MT8"
        rep["identities"] = ["minus MT8 = GL-ft twin + G11 switch", "= STACK-NOSWAP minus KEEP1",
                             "minus GL-ft = NOSWAP-MT8"]
    elif arm == "gm-ref":
        assert _sig(nb) == _sig(inp("h4-stack-ref"), KEEP1_IDS), "gm-ref != H4 STACK-REF minus KEEP1"
        assert _sig(nb) == _sig(build("gm-f2"), (NLC_ID,)), "gm-ref != gm-f2 minus NLC"
        rep["identities"] = ["= H4 STACK-REF minus KEEP1", "= gm-f2 minus the NLC cell"]
    elif arm == "gm-ref-noswap":
        r = build("gm-ref")
        assert _ids(r) == ids
        diff = [c.get("id") for c, d in zip(nb["cells"], r["cells"]) if mf._src(c) != mf._src(d)]
        assert diff == [SWAP_ID], diff
        rep["identities"] = ["= gm-ref with G11's switch in c2-swap (only that cell differs)"]
    n = len(json.dumps(nb).encode())
    assert n < SOURCE_LIMIT - MARGIN, n
    rep.update({"cells": len(nb["cells"]), "added": sorted(added), "bytes": n, "tail": ids[-4:],
                "fast_tail": ids[ids.index(GATE_ID) - 2:ids.index(GATE_ID) + 1],
                "base": INPUTS[a["base"]][0], "code_sha16": mr.code_sha(nb)[:16]})
    return rep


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
    """The GL-ft twin's push body: the fork's datasets, competition, kernel source and Docker image, plus the GL-ft
    checkpoint's public training kernel; private, internet off."""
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
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + [mf._ck(GLFT)["kernel"]],
            "modelDataSources": [], "categoryIds": []}
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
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
        if "[glft]" in ln or "[w19]" in ln or "Traceback" in ln:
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
