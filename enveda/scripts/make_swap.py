"""Swap arms: sanpier's public 0.531 "neural rank-1 swap" ported onto our 0.527 fork.

Source: data/external/kaggle_notebooks/sanpier__casmi26-lb-0-531-neural-rank-1-swap.ipynb (docs/PUBLIC_FRONTIER_1207C.md
section 3.1). Static diff against kozykappa's public 0.527 (= our fork, code sha256 b1f4fd08ffe2e0d1):

- cell 36 (e160, packed): ONE added line in the ``finally:`` block that exports the e160 locals (``_v10_out``, ``_v9_out``,
  ``_cp_out``, ``_v11_out``, ``_ice_out``, ``_gl_out``, ``_audit``, ...) as ``_C2_E160_STATE``;
- one code cell (their cell 41) after STRAT, before the proof cell: the swap (C2_ARM 'a', C2_CAP 15);
- equivalent edit, not taken: analog_core.py's TOP_NEIGHBOURS default 8 -> 12 in the packed sources, with the
  ``ac.TOP_NEIGHBOURS = 12`` override and its print removed from cell 32 (our fork sets 12 in cell 32);
- markdown only otherwise.

Arms (both private, GPU T4, internet off, the fork's Docker image and data sources):

    casmi26-0527-swap      fork + export line + the swap cell verbatim after STRAT (sanpier's placement)
    casmi26-0527-nlc-swap  the casmi26-0527-nlc notebook (fork + NLC cell after the proof cell) + export line +
                           the swap cell verbatim after NLC

The swap cell is byte-identical to sanpier's (sha256 pinned). In a commit (visible test, IS_RERUN False) it is a dry
run: submission.csv stays as the fork wrote it, the would-be result goes to c2_real_dryrun.csv (library guard open),
and a code error raises (the kernel then ERRORs). It logs ``[c2a] swap written: fires N`` / ``NO CHANGE`` / ``commit
dry run ok ... would fire N`` itself.

Variants (built, not pushed; the cell text patched in marked places, see ``swap_cell_source``):

    casmi26-0527-swap-b    docs/FABLE_GOLD_1207.md lever 1: arm a unchanged (cap 15) AND arm b writes (ICE-covered
                           lists, ranked by the e160 fused margin, fused > 0) with 6-of-6 agreement: ICE and GL both
                           present and, with V10, V9, CP and V11, all above the leader; cap 10. Kill: arm b precision
                           < 0.65 on bank v1 (eval_arbiter_bank.py), or > 20 fires (``check``; 0 is fine: the commit
                           is a smoke dry run)
    casmi26-0527-swap-a25  arm a with cap 25 (low priority)

Reuse from other builders (importable, no side effects)::

    import make_swap
    nb = make_swap.add_swap(nb)                     # any notebook JSON of the fork lineage: e160 export line (once)
                                                    # + the swap cell appended LAST
    nb = make_swap.add_swap(nb, arm="b6")           # swap-b; or cap=25, or at=<index>

GPU leases (docs/AGENT_RULES.md): push waits until ``scripts/gpu_slots.py`` shows a free slot (polls every >= 180 s),
writes logs/gpu_lease/<slug> before SaveKernel and deletes it when the kernel ends.

Commands::

    python scripts/make_swap.py notebook --arm swap|nlc-swap|swap-b|swap-a25
    python scripts/make_swap.py push --arm swap [--wait --fetch] [--after SLUG,SLUG]
    python scripts/make_swap.py wait --arm swap --fetch [--version-tag v1]
    python scripts/make_swap.py status|fetch|check --arm swap [--version-tag v1]
"""

from __future__ import annotations

import argparse
import base64
import collections
import hashlib
import json
import re
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_nlc_cell as mn  # noqa: E402
import make_rrf as mr  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "swap"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
SANPIER_NB = ROOT / "data" / "external" / "kaggle_notebooks" / "sanpier__casmi26-lb-0-531-neural-rank-1-swap.ipynb"
SANPIER_CELL = 41
SANPIER_E160 = 37
SWAP_CELL_SHA = "d89dd2323e1c1b3efe2259c8df3b8b3a8a49fb753655a872983976f652afb6b6"
SWAP_CELL_ID = "c2-swap"
NLC_NB = ROOT / "dist" / "kaggle" / "nlc" / "casmi26-0527-nlc.ipynb"
ARMS = {"swap": {"slug": "casmi26-0527-swap", "title": "CASMI26 0527 swap", "base": "fork", "arm": "a", "cap": None,
                 "max_fire": 15, "ref": FETCH_DIR / "casmi26-kozykappa-0527-fork"},
        "nlc-swap": {"slug": "casmi26-0527-nlc-swap", "title": "CASMI26 0527 nlc swap", "base": "nlc", "arm": "a",
                     "cap": None, "max_fire": 15, "ref": FETCH_DIR / "casmi26-0527-nlc_v1"},
        "swap-b": {"slug": "casmi26-0527-swap-b", "title": "CASMI26 0527 swap b", "base": "fork", "arm": "b6",
                   "cap": None, "max_fire": 25, "kill_fires": (0, 20), "ref": FETCH_DIR / "casmi26-kozykappa-0527-fork"},
        "swap-a25": {"slug": "casmi26-0527-swap-a25", "title": "CASMI26 0527 swap a25", "base": "fork", "arm": "a",
                     "cap": 25, "max_fire": 25, "ref": FETCH_DIR / "casmi26-kozykappa-0527-fork"}}
LEASE_DIR = ROOT / "logs" / "gpu_lease"
EXPORT_ANCHOR = "    finally:\n        open(str(_root / f'{_TAG}_audit.json'), 'w').write(_ig_json.dumps(_audit, indent=2))\n"
OWN = {a["slug"] for a in ARMS.values()}


# --- sources ---------------------------------------------------------------------------------------------------

def _sanpier() -> dict:
    return json.loads(SANPIER_NB.read_text(encoding="utf-8"))


CAP_LINE = "C2_CAP = {'a': 15, 'b': 15, 'c': 25}.get(C2_ARM, 25)"
AB_PATCHES = (   # arms a and b both write, each with sanpier's own cap (their domains are disjoint: ICE-blind / covered)
    ("C2_ARM = 'a'\n", "C2_ARM = 'ab'   # ours (variant): arms a and b both write, each capped as below\n"),
    (CAP_LINE, "C2_CAPS = {'a': 15, 'b': 15, 'c': 25}   # ours (variant): per-arm caps\nC2_CAP = 15"),   # [1]: caps
    ("        assert C2_ARM in ('a', 'b', 'c'), C2_ARM\n", "        assert C2_ARM in ('a', 'b', 'c', 'ab'), C2_ARM\n"),
    ("                if arm == C2_ARM or not rerun:\n", "                if arm in C2_ARM or not rerun:\n"),
    ("            fires[arm], stats[arm] = e[:C2_CAP], dict(s, eligible=len(e), fired=min(len(e), C2_CAP))\n",
     "            fires[arm], stats[arm] = e[:C2_CAPS.get(arm, C2_CAP)], dict(s, eligible=len(e), fired=min(len(e), C2_CAPS.get(arm, C2_CAP)))\n"),
    ("        sel = fires[C2_ARM]\n", "        sel = [e for _c2a in C2_ARM for e in fires[_c2a]]   # ours (variant): a then b\n"),
)


AGREE_OLD = ("            if not all(_c2m.isfinite(x) for x in rc) or not all(x > y for x, y in zip(rc, rl)):\n"
             "                continue\n")
B6_PATCHES = (   # swap-b (docs/FABLE_GOLD_1207.md lever 1): arm a unchanged (cap 15); arm b also writes, cap 10, and
                 # only where ALL SIX scorers rank the challenger above the leader (ICE and GL both present and agreeing)
    AB_PATCHES[0],
    (CAP_LINE, "C2_CAPS = {'a': 15, 'b': 10, 'c': 25}   # ours (swap-b): per-arm caps\n"
               "C2_B_AGREE = 6   # ours (swap-b): arm b needs ICE, GL, V10, V9, CP and V11 all above the leader\nC2_CAP = 15"),
    *AB_PATCHES[2:],
    (AGREE_OLD, AGREE_OLD + "            if arm == 'b' and C2_B_AGREE == 6 and not (has_i and has_g and _c2_f(di.get(c)) > _c2_f(di.get(lead))"
                            " and _c2_f(dg.get(c)) > _c2_f(dg.get(lead))):   # ours (swap-b): 6 of 6\n"
                            "                continue\n"),
)
VARIANTS = {"ab": AB_PATCHES, "b6": B6_PATCHES}


BANK_FIRES_OLD = "            fires[arm], stats[arm] = e[:C2_CAP"
BANK_FIRES_LINE = ("            g.setdefault('_C2_BANK_ALL', {})[arm] = [dict(_x) for _x in e]   "
                   "# ours (bank): every eligible list of every arm, uncapped, for the offline harness\n")


def swap_cell_source(arm: str = "a", cap: int | None = None, bank: bool = False) -> str:
    """sanpier's cell 41 verbatim (arm 'a', cap None), or a variant: arm 'b6' (swap-b: B6_PATCHES), 'ab' (a and b,
    15 each), or another arm-a cap.
    ``bank``: one added line keeps every arm's full eligible list in the global ``_C2_BANK_ALL`` (bank kernel only)."""
    s = mr._src(_sanpier()["cells"][SANPIER_CELL])
    assert hashlib.sha256(s.encode()).hexdigest() == SWAP_CELL_SHA, "sanpier swap cell changed"
    if arm in VARIANTS:
        for old, new in VARIANTS[arm]:
            assert s.count(old) == 1, old[:60]
            s = s.replace(old, new)
    elif arm != "a":
        raise ValueError(f"arm {arm!r}")
    if cap is not None:
        assert arm == "a" and s.count(CAP_LINE) == 1
        s = s.replace(CAP_LINE, f"C2_CAP = {int(cap)}   # ours (variant): sanpier's arm a cap is 15")
    if bank:
        assert s.count(BANK_FIRES_OLD) == 1
        s = s.replace(BANK_FIRES_OLD, BANK_FIRES_LINE + BANK_FIRES_OLD)
    for bad in ("requests", "urllib", "socket", "subprocess", "http", "os.system", "Popen", "__import__", "/tmp",
                "shutil", "rmtree", "unlink", "environ", "exec(", "eval("):
        assert bad not in s, f"swap cell contains {bad!r}"
    compile(s, "c2_swap", "exec")
    return s


def export_line() -> str:
    """The one line sanpier added to the e160 cell (taken from their packed cell, checked against our fork's)."""
    fork, _ = mr.fork_notebook()
    _, ours = mr.unpack_e160(mr._src(fork["cells"][mr.E160_INDEX]))
    _, theirs = mr.unpack_e160(mr._src(_sanpier()["cells"][SANPIER_E160]))
    a, b = ours.split("\n"), theirs.split("\n")
    assert len(b) == len(a) + 1
    i = next(j for j in range(len(a)) if a[j] != b[j])
    assert a[i:] == b[i + 1:] and a[:i] == b[:i]
    line = b[i]
    assert line.startswith("        globals()['_C2_E160_STATE'] = dict(filter(") and a[i - 1] == "    finally:"
    return line + "\n"


def has_export(cell_src: str) -> bool:
    return "_C2_E160_STATE" in mr.unpack_e160(cell_src)[1]


def patch_e160_cell(cell_src: str) -> str:
    """A packed e160 cell (the fork's, or one already patched, e.g. with the W4 dumps) with sanpier's export line
    added in its finally: block. From the fork's own cell the decoded source equals sanpier's exactly (checked)."""
    _, src = mr.unpack_e160(cell_src)
    assert src.count(EXPORT_ANCHOR) == 1, "export anchor"
    assert "_C2_E160_STATE" not in src, "export line already present"
    line = export_line()
    new_src = src.replace(EXPORT_ANCHOR, "    finally:\n" + line + EXPORT_ANCHOR[len("    finally:\n"):])
    fork, _ = mr.fork_notebook()
    if src == mr.unpack_e160(mr._src(fork["cells"][mr.E160_INDEX]))[1]:
        _, theirs = mr.unpack_e160(mr._src(_sanpier()["cells"][SANPIER_E160]))
        assert new_src == theirs, "patched e160 differs from sanpier's"
    compile(new_src, "e160_swap", "exec")
    blob = base64.b64encode(zlib.compress(new_src.encode("utf-8"), 9)).decode()
    assert zlib.decompress(base64.b64decode(blob)).decode("utf-8") == new_src
    lines = cell_src.split("\n")
    i = [j for j, ln in enumerate(lines) if ln.startswith(f"{mr.E160_VAR} = '")]
    assert len(i) == 1
    lines[i[0]] = f"{mr.E160_VAR} = '{blob}'"
    h0, h1 = (hashlib.sha256(x.encode()).hexdigest()[:16] for x in (src, new_src))
    lines.insert(1, f"# ours (swap): packed source = the fork's (sha256 {h0}) plus sanpier's one export line in the "
                    f"finally: block (sha256 {h1} = sanpier 0.531's e160; scripts/make_swap.py). Lists unchanged.")
    return "\n".join(lines)


def _clean(nb: dict) -> dict:
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = mr._src(c)
    return out


def add_swap(nb: dict, arm: str = "a", cap: int | None = None, at: int | None = None, bank: bool = False) -> dict:
    """Any notebook JSON of the fork lineage -> a copy with sanpier's e160 export line (added once; an e160 cell that
    already has it is kept) and the swap cell (``swap_cell_source(arm, cap)``) inserted at ``at`` (default: LAST)."""
    out = _clean(nb)
    idx = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and f"{mr.E160_VAR} = '" in c["source"]]
    assert len(idx) == 1, f"{len(idx)} e160 cells"
    if any(c.get("id") == SWAP_CELL_ID for c in out["cells"]):
        raise ValueError("notebook already has the swap cell")
    e160 = out["cells"][idx[0]]
    if not has_export(e160["source"]):
        e160["source"] = patch_e160_cell(e160["source"])
    cell = mr._code(swap_cell_source(arm, cap, bank), SWAP_CELL_ID)
    out["cells"].insert(len(out["cells"]) if at is None else at, cell)
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    return out


def build(arm: str) -> dict:
    fork, _ = mr.fork_notebook()
    n = len(fork["cells"])
    A = ARMS[arm]
    if A["base"] == "fork":
        out = _clean(fork)
        assert "_strat()" in out["cells"][mr.STRAT_INDEX]["source"]
        assert "000-v66ag-proof.json" in out["cells"][mr.STRAT_INDEX + 1]["source"]
        out["cells"].insert(mr.STRAT_INDEX + 1, mr._code(swap_cell_source(A["arm"], A["cap"]), SWAP_CELL_ID))
        fork_cells = out["cells"][:mr.STRAT_INDEX + 1] + out["cells"][mr.STRAT_INDEX + 2:]
        at = mr.STRAT_INDEX + 1
    else:
        nlc = json.loads(NLC_NB.read_text(encoding="utf-8"))   # the notebook pushed as casmi26-0527-nlc
        out = _clean(nlc)
        assert len(out["cells"]) == n + 1 and out["cells"][n].get("id") == mn.CELL_ID
        out["cells"].append(mr._code(swap_cell_source(A["arm"], A["cap"]), SWAP_CELL_ID))
        fork_cells = out["cells"][:n]
        at = n + 1
    e160 = out["cells"][mr.E160_INDEX]
    assert e160["cell_type"] == "code" and f"{mr.E160_VAR} = '" in e160["source"]
    e160["source"] = patch_e160_cell(e160["source"])
    changed = [i for i, (a, b) in enumerate(zip(fork_cells, fork["cells"])) if mr._src(a) != mr._src(b)]
    assert changed == [mr.E160_INDEX], changed
    assert mr._src(out["cells"][at]) == swap_cell_source(A["arm"], A["cap"])
    out.setdefault("metadata", {})["swap"] = {"arm": A["arm"], "cap": A["cap"],
        "fork": f"{mr.FORK_OWNER}/{mr.FORK_SLUG}", "fork_code_sha256": mr.code_sha(fork), "fork_cells": n,
        "patched_fork_cells": [mr.E160_INDEX], "swap_cell_index": at, "nlc_cell_index": n if A["base"] == "nlc" else None,
        "source": "sanpier/casmi26-lb-0-531-neural-rank-1-swap cell 41 verbatim (C2_ARM 'a', C2_CAP 15) + e160 export line",
        "swap_cell_sha256": SWAP_CELL_SHA, "git": mr._git_commit()}
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    return out


def write(arm: str) -> Path:
    nb = build(arm)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells, swap cell at {nb['metadata']['swap']['swap_cell_index']}, "
           f"cell {mr.E160_INDEX} patched ({path.stat().st_size / 1e6:.2f} MB)")
    return path


# --- Kaggle ----------------------------------------------------------------------------------------------------

def _body(arm: str, own: str) -> tuple[dict, dict, dict]:
    a = ARMS[arm]
    path = write(arm)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = mr.fork_notebook()
    assert a["title"].lower().replace(" ", "-") == a["slug"]
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body, meta, nb


def _log(arm: str, d: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": ARMS[arm]["slug"], "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def _busy_others(own: str, slug: str) -> dict[str, str]:
    """Our casmi GPU kernels RUNNING or QUEUED (scripts/gpu_slots.py), this one excluded."""
    import gpu_slots
    try:
        return {s: st for s, st in gpu_slots.busy_kernels(own).items() if s != slug}
    except kc.KaggleError as exc:
        kc.say(f"  (gpu_slots failed: {exc})")
        return {"?": "unknown", "??": "unknown"}


def _wait_slot(own: str, slug: str, a: argparse.Namespace) -> None:
    import gpu_slots
    t0 = time.time()
    while True:
        busy = _busy_others(own, slug)
        if len(busy) < gpu_slots.MAX_SLOTS:
            kc.say(f"  gpu_slots: {len(busy)}/{gpu_slots.MAX_SLOTS} busy {busy} - free slot")
            return
        if time.time() - t0 > a.retry_gpu_s:
            kc.die(f"no free GPU slot after {a.retry_gpu_s:.0f} s ({busy})")
        kc.say(f"  gpu_slots: both slots busy {busy} - wait ({time.time() - t0:.0f} s)")
        time.sleep(max(180.0, a.poll_s))


def _lease(slug: str, minutes: int = 60) -> None:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"swap-agent {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {minutes}\n")


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def wait_requeue(own: str, arm: str, body: dict, a: argparse.Namespace, ver):
    """Wait for a terminal status (poll every ``--poll-s`` >= 180 s). If OUR kernel sits QUEUED over ``--requeue-s``
    while a GPU slot is free (fewer than 2 other GPU kernels RUNNING), delete it and save it again (our slugs only)."""
    slug = ARMS[arm]["slug"]
    assert slug in OWN
    t0, t_q, last, n_req = time.time(), time.time(), None, 0
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {own}/{slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last, t_q = st, time.time()
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            return st, ver
        if st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue:
            busy = _busy_others(own, slug)
            if len(busy) >= 2:
                kc.say(f"  queued {time.time() - t_q:.0f} s, no free slot ({busy}): keep waiting")
                t_q = time.time()
            else:
                n_req += 1
                kc.say(f"  queued {time.time() - t_q:.0f} s with a free slot ({busy}): delete {own}/{slug} "
                       f"and save it again ({n_req}/{a.max_requeue})")
                try:
                    kc.rpc("kernels.KernelsApiService", "DeleteKernel", {"userName": own, "kernelSlug": slug})
                except kc.KaggleError as exc:
                    kc.say(f"  DeleteKernel failed ({exc}); keep waiting")
                    t_q = time.time()
                    continue
                time.sleep(30)
                d = mr._save(body, argparse.Namespace(**{**vars(a), "yield_to": "", "yield_versions": ""}), own)
                ver = d.get("versionNumber")
                kc.say(f"  re-pushed {d.get('ref')} version {ver}")
                _log(arm, d)
                t_q, last = time.time(), None
        if time.time() - t0 > a.timeout:
            raise kc.KaggleError(f"kernel {own}/{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, a.poll_s))


def _after(own: str, slugs: list[str], a: argparse.Namespace) -> None:
    """Wait (polling every >= 180 s, at most ``--retry-gpu-s``) until one of ``slugs`` is in a terminal state."""
    t0 = time.time()
    while time.time() - t0 < a.retry_gpu_s:
        st = {}
        for s in slugs:
            try:
                st[s] = kc.kernel_status(own, s)[0] or "QUEUED"
            except kc.KaggleError as exc:
                st[s] = f"? ({exc})"
        done = [s for s, x in st.items() if x in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED")]
        if done:
            kc.say(f"  {done} finished ({st}) - pushing")
            return
        kc.say(f"  waiting for one of {st} to finish ({time.time() - t0:.0f} s)")
        time.sleep(max(180.0, a.poll_s))


def push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    body, meta, nb = _body(a.arm, own)
    if a.after:
        _after(own, [x for x in a.after.split(",") if x], a)
    slug = ARMS[a.arm]["slug"]
    _wait_slot(own, slug, a)
    _lease(slug)
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    _log(a.arm, d)
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": ARMS[a.arm]["slug"]})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, docker pinned {pm.get('dockerImage') == meta.get('dockerImage')}, "
               f"{len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    st, ver = wait_requeue(own, a.arm, body, a, ver)
    kc.say(f"kernel {own}/{ARMS[a.arm]['slug']} v{ver}: {st}")
    if a.fetch and st == "COMPLETE":
        return check(a.arm, fetch(own, a.arm, f"v{ver}"))
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission[^/]*\.csv|c2[a-z_]*\.(json|csv)|nlc_report\.json|e160_[a-z0-9_]+_audit\.json|"
                  r"000-v66ag-proof\.json)$")


def fetch(own: str, arm: str, tag: str) -> Path:
    import requests
    slug = ARMS[arm]["slug"]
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
            if KEEP.match(name):
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    (dest / f"{slug}.log.json").write_text(log_text or "")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[c2", "[nlc]", "[strat]")):
            kc.say("  " + line[:1500])
    return dest


def _lists(p: Path) -> dict[str, list[str]]:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(s).split(";") if t] for m, s in zip(df.molecule_id, df.smiles)}


def swap_shape(before: dict[str, list[str]], after: dict[str, list[str]]) -> tuple[list, list]:
    """Changed lists: (mid, challenger's old rank) when after = [chal, old leader] + the rest in order; else a problem."""
    ok, bad = [], []
    assert list(before) == list(after)
    for m in before:
        b, a = before[m], after[m]
        if a == b:
            continue
        if (len(a) == len(b) and collections.Counter(a) == collections.Counter(b) and len(a) >= 2 and a[1] == b[0]
                and a[0] in b[1:] and a == [a[0], b[0]] + [t for t in b[1:] if t != a[0]]):
            ok.append((m, b.index(a[0]) + 1))
        else:
            bad.append(m)
    return ok, bad


def check(arm: str, dest: Path) -> int:
    """submission.csv valid; vs the reference output (fork / nlc_v1) and vs the dry-run file: only swap-shaped
    changes (challenger to rank 1, old leader to rank 2, the rest in order), at most the arm's cap of lists."""
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    probs = mn.validate(sub, ROOT / "data" / "raw" / "sample_submission.csv")
    ok = not probs
    kc.say(f"submission.csv: {'OK' if not probs else 'FAIL ' + '; '.join(probs)}")
    cur = _lists(sub)
    ref_p = ARMS[arm]["ref"] / "submission.csv"
    if ref_p.is_file():
        ref = _lists(ref_p)
        if list(ref) == list(cur):
            sw, bad = swap_shape(ref, cur)
            kc.say(f"vs {ref_p.parent.name}/submission.csv: {len(sw)} swap-shaped changes (challenger ranks "
                   f"{collections.Counter(r for _, r in sw)}), {len(bad)} other changed lists {bad[:5]}")
            ok &= len(sw) <= ARMS[arm]["max_fire"]
            if bad:
                kc.say("  (other changes: run-to-run differences of the fork, not the swap cell; see the pre-swap file)")
        else:
            kc.say(f"vs {ref_p.parent.name}: molecule order differs")
    pre = dest / "submission_pre_c2probe.csv"
    dry = dest / "c2_real_dryrun.csv"
    for name, other, direction in ((pre.name, pre, "pre->sub"), (dry.name, dry, "sub->dry")):
        if not other.is_file():
            continue
        x = _lists(other)
        b, a2 = (x, cur) if direction == "pre->sub" else (cur, x)
        sw, bad = swap_shape(b, a2)
        kc.say(f"{name} ({direction}): {len(sw)} swap-shaped changes (challenger ranks "
               f"{dict(collections.Counter(r for _, r in sw))}), {len(bad)} other changes")
        ok &= not bad and len(sw) <= ARMS[arm]["max_fire"]
    for p in sorted(dest.glob("c2*_real_audit.json")):
        au = json.loads(p.read_text())
        kc.say(f"{p.name}: rerun {au.get('rerun')}, written {au.get('written')}, changed {au.get('changed')}, "
               f"reason {au.get('reason')!r}, stats a {au.get('stats', {}).get('a')}")
    kf = ARMS[arm].get("kill_fires")
    if kf:
        au = [json.loads(p.read_text()) for p in sorted(dest.glob("c2*_real_audit.json"))]
        n = au[0].get("written") if au else None
        kill = n is None or not kf[0] <= n <= kf[1]
        kc.say(f"kill rule (fires on this run <= {kf[1]}): {n} -> {'KILL' if kill else 'keep'}")
        ok &= not kill
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "push", "wait", "status", "fetch", "check"))
    p.add_argument("--arm", required=True, choices=tuple(ARMS))
    p.add_argument("--owner", default=None)
    p.add_argument("--retry-gpu-s", type=float, default=8 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--requeue-s", type=float, default=300.0)
    p.add_argument("--max-requeue", type=int, default=3)
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--yield-to", default="", help="comma-separated slugs that go first: wait until one is pushed")
    p.add_argument("--yield-max-s", type=float, default=3600.0)
    p.add_argument("--yield-versions", default="")
    p.add_argument("--yield-until", default="")
    p.add_argument("--after", default="", help="push: first wait until one of these slugs is COMPLETE / ERROR")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    if a.cmd == "wait":     # resume watching the pushed kernel (never pushes unless a requeue is due)
        body, _, _ = _body(a.arm, own)
        st, ver = wait_requeue(own, a.arm, body, a, "current")
        kc.say(f"kernel {own}/{ARMS[a.arm]['slug']}: {st}")
        if a.fetch and st == "COMPLETE":
            try:
                v = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": ARMS[a.arm]["slug"]})["metadata"]["currentVersionNumber"]
            except (kc.KaggleError, KeyError):
                v = a.version_tag
            return check(a.arm, fetch(own, a.arm, f"v{v}"))
        return 0 if st == "COMPLETE" else 1
    if a.cmd == "status":
        kc.say(f"{own}/{ARMS[a.arm]['slug']}: {kc.kernel_status(own, ARMS[a.arm]['slug'])}")
        return 0
    if a.cmd == "fetch":
        fetch(own, a.arm, a.version_tag)
        return 0
    return check(a.arm, FETCH_DIR / f"{ARMS[a.arm]['slug']}_{a.version_tag}")


if __name__ == "__main__":
    sys.exit(main())
