"""G9: two src0 W19 fast-commit arms with the stock GLACIER + ICEBERG open vote after NLC (built on main's request
12-08 20:35 UTC; it does not override G9's KILL, docs/G9_GLICE_VOTE.md section 7).

Arms (private, GPU T4, internet off, final 2's Docker image, data sources and kernel sources)::

    fix-nlc-vote-swap-src0    casmi26-0527-fix-nlc-vote-swap-src0    A1 as pre-registered: final 2 (swap + fix + NLC,
                              src0) with the vote cell right after NLC: STRAT -> NLC -> vote -> swap a15 -> dedup -> proof
    fix-nlc-vote-noswap-src0  casmi26-0527-fix-nlc-vote-noswap-src0  the same with the sanpier swap OFF by G11's
                              one-line switch (scripts/make_noswap.py switch_text: the swap cell's run guard
                              ``if False and ...``; the cell only defines): STRAT -> NLC -> vote -> swap (off) -> dedup
                              -> proof. = G11's casmi26-0527-fix-nlc-noswap-src0 + the vote cell.

Each notebook = final 2's fast notebook (``make_fast.build('swap-fix-nlc-src0')``, the W19 build whose rerun path
make_fast proves equal to smoke-validated parents) plus one new cell ``g9-glice-vote`` (and, for noswap, G11's switch
in the swap cell). ``rerun_report`` asserts that every other cell is byte-identical to final 2's, and the noswap arm
cell for cell equal to G11's no-swap twin plus the vote cell. Nothing in make_fast.py or make_noswap.py is edited
(G10 and G11 own them); this script imports them.

The vote cell = settings + scripts/hj_cell.py's fusion helpers (verbatim, extracted by name) + scripts/g9_vote_cell.py
(the driver) + the call. It reads the e160 cell's own member scores (_C2_E160_STATE), so it mounts and loads nothing.

Commands::

    python scripts/make_g9_vote.py notebook --arm ARM|all
    python scripts/make_g9_vote.py smoke --arm ARM|all        # rerun_report + src0 scan + static checks + gate stubs
    python scripts/make_g9_vote.py parity                     # the cell, executed on bank-np / bank v1 / G8's bank,
                                                              # equals scripts/g9_glice_vote.py's vote on every list
    python scripts/make_g9_vote.py cpu-push --arm ARM|all     # CPU copy (own g9-* slug), no GPU lease
    python scripts/make_g9_vote.py cpu-wait|cpu-fetch --arm ARM [--fetch] [--version-tag vN]
    python scripts/make_g9_vote.py push --arm ARM [--wait --fetch] [--min-gpu-h 0.3] [--requeue 2 --queued-exit-s 330]
    python scripts/make_g9_vote.py wait|fetch --arm ARM [--version-tag vN]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import pprint
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mfast  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = mfast.OUT_DIR                      # dist/kaggle/fast (our own files there: <slug>.ipynb)
FETCH_DIR = mfast.FETCH_DIR
LEASE_DIR = mfast.LEASE_DIR
PUSH_LOG = OUT_DIR / "g9_pushes.jsonl"
AGENT = "g9-vote"
HJ_CELL = ROOT / "scripts" / "hj_cell.py"
DRIVER = ROOT / "scripts" / "g9_vote_cell.py"
VOTE_ID = "g9-glice-vote"
REF_ARM = "swap-fix-nlc-src0"                # make_fast's final 2
NLC_ID, SWAP_ID, DEDUP_ID, GATE_ID = mfast.NLC_ID, mfast.SWAP_ID, mfast.DEDUP_ID, mfast.GATE_ID

ARMS = {
    "fix-nlc-vote-swap-src0": {
        "slug": "casmi26-0527-fix-nlc-vote-swap-src0", "title": "CASMI26 0527 fix nlc vote swap src0", "swap": True,
        "cpu_slug": "g9-fast-cpu-vote-swap", "cpu_title": "G9 fast cpu vote swap",
        "config": "swap_fix_1234_nlc_glicevote_src0",
        "message": "final 2 + stock GLACIER + ICEBERG open vote after NLC (z-sum RRF W 0.5, q 0.5 margin lock; G9 A1 as "
                   "pre-registered): 0527 swap + bug-fix bundle + NLC + vote, src0; fast commit"},
    "fix-nlc-vote-noswap-src0": {
        "slug": "casmi26-0527-fix-nlc-vote-noswap-src0", "title": "CASMI26 0527 fix nlc vote noswap src0", "swap": False,
        "cpu_slug": "g9-fast-cpu-vote-noswap", "cpu_title": "G9 fast cpu vote noswap",
        "config": "swap_fix_1234_nlc_glicevote_noswap_src0",
        "message": "final 2 without the sanpier swap cell + stock GLACIER + ICEBERG open vote after NLC (z-sum RRF W 0.5, "
                   "q 0.5 margin lock): 0527 bug-fix bundle + NLC + vote, src0; fast commit"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}

# hj_cell.py's fusion helpers the cell uses (verbatim, in hj_cell's order) and the imports they need
HJ_NAMES = ("_HJ_FORK_KEYS", "_HJFail", "_hj_num", "_hj_sha_file", "_hj_zscores", "_hj_family_ranks", "_hj_fuse",
            "_hj_orders", "_hj_fork_margin", "_hj_quantile", "_hj_fork_scores", "_hj_list", "_hj_library_max",
            "_hj_check")
HJ_IMPORTS = ("import hashlib as _hj_hashlib", "import json as _hj_json", "import math as _hj_math",
              "import os as _hj_os")


# --- the cell --------------------------------------------------------------------------------------------------------

def hj_helpers() -> str:
    """The HJ_NAMES definitions of scripts/hj_cell.py, verbatim (source segments), in file order."""
    src = HJ_CELL.read_text(encoding="utf-8")
    tree = ast.parse(src)
    lines = src.splitlines()
    for imp in HJ_IMPORTS:
        assert imp in lines, imp
    out, seen = [], []
    for node in tree.body:
        name = None
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            name = node.name
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        if name in HJ_NAMES:
            assert not getattr(node, "decorator_list", None), name
            out.append(ast.get_source_segment(src, node))
            seen.append(name)
    assert sorted(seen) == sorted(HJ_NAMES), set(HJ_NAMES) - set(seen)
    return "\n".join(HJ_IMPORTS) + "\n\n" + "\n\n\n".join(out) + "\n"


def driver_defaults() -> dict:
    tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "G9V_DEFAULTS":
            return ast.literal_eval(node.value)
    raise AssertionError("G9V_DEFAULTS not found")


CALL = (
    "\n# ----- call (generated) -----\n"
    "G9V_STATE = _g9v_run({_k: globals()[_k] for _k in G9V_DEFAULTS},\n"
    "                     work=str(globals().get('ROOT', '/kaggle/working')),\n"
    "                     is_rerun=bool(_hj_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False)),\n"
    "                     lib_extra=globals().get('LIB_MAX'), nb_t0=globals().get('NB_T0'),\n"
    "                     fork_state=globals().get('_C2_E160_STATE'))\n"
)


def cell_source(cfg: dict | None = None) -> str:
    """Settings (G9V_DEFAULTS, overridable for tests only) + hj_cell helpers + the driver + the call."""
    full = dict(driver_defaults(), **(cfg or {}))
    head = ["# ===== Ours (G9): GLACIER + ICEBERG open vote: settings (generated by scripts/make_g9_vote.py; edit here "
            "only) ====="]
    for k, v in full.items():
        head.append(f"{k} = {pprint.pformat(v, width=110)}")
    helpers = ("# ----- fusion helpers: scripts/hj_cell.py, verbatim (the DreaMS cell's code in the scored #15 / #16 "
               "arms) -----\n" + hj_helpers())
    src = "\n".join(head) + "\n\n" + helpers + "\n\n" + DRIVER.read_text(encoding="utf-8").rstrip("\n") + "\n" + CALL
    _lint(src)
    return src


def _lint(src: str) -> None:
    for bad in ("/home/", "/root/", "—", "requests", "urllib", "socket", "subprocess", "os.system", "Popen",
                "COMMIT_MODE", "pc_src_mask", "src_mask"):
        assert bad not in src, f"cell contains {bad!r}"
    assert not re.search(r"(?<![.\w])(exec|eval)\(", src), "cell calls exec/eval"
    compile(src, VOTE_ID, "exec")


# --- build -----------------------------------------------------------------------------------------------------------

def _ids(nb: dict) -> list:
    return [c.get("id") for c in nb["cells"]]


def add_vote(nb: dict) -> dict:
    """The vote cell right after the NLC cell (before the swap cell or, without it, the dedup cell)."""
    out = json.loads(json.dumps(nb))
    ids = _ids(out)
    assert VOTE_ID not in ids and ids.count(NLC_ID) == 1
    out["cells"].insert(ids.index(NLC_ID) + 1, mr._code(cell_source(), VOTE_ID))
    return out


def swap_off(nb: dict) -> dict:
    """G11's no-swap switch (scripts/make_noswap.py switch_text, imported): the swap cell's run guard becomes
    ``if False and __name__ != 'c2_test':``, so the cell only defines (G11 section 2: nothing later reads its globals
    or files)."""
    import make_noswap as mns
    out = json.loads(json.dumps(nb))
    ids = _ids(out)
    assert ids.count(SWAP_ID) == 1
    k = ids.index(SWAP_ID)
    out["cells"][k]["source"] = mns.switch_text(mfast._src(out["cells"][k]))
    return out


def final2() -> dict:
    """make_fast's final 2 fast notebook (rebuilt; its own rerun_report run here)."""
    nb = mfast.build(REF_ARM)
    mfast.rerun_report(REF_ARM, nb)
    return nb


def build(arm: str) -> dict:
    a = ARMS[arm]
    nb = mfast.base_notebook(mfast.ARMS[REF_ARM]["base"])   # final 2's src0 notebook, before the fast patch
    nb = add_vote(nb)
    if not a["swap"]:
        nb = swap_off(nb)
    nb = mfast.add_fast_gate(nb)
    vs = cell_source()
    nb["metadata"]["w19_fast"] = {"arm": arm, "slug": a["slug"], "base": "swap-fix-nlc", "gate_cell": GATE_ID,
                                  "gate_index": _ids(nb).index(GATE_ID),
                                  "gate_sha16": hashlib.sha256(mfast.GATE_CELL.strip("\n").encode()).hexdigest()[:16],
                                  "commit_mode": "fast", "glft": None, "git": mr._git_commit()}
    nb["metadata"]["g9_vote"] = {"cell": VOTE_ID, "swap": a["swap"], "after": NLC_ID,
                                 "cell_sha16": hashlib.sha256(vs.encode()).hexdigest()[:16],
                                 "builder": "scripts/make_g9_vote.py", "ref": mfast.ARMS[REF_ARM]["slug"]}
    return nb


def path_of(arm: str) -> Path:
    return OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"


def write(arm: str) -> Path:
    nb = build(arm)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = path_of(arm)
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(p)}: {len(nb['cells'])} cells, gate at {nb['metadata']['w19_fast']['gate_index']}, vote "
           f"at {_ids(nb).index(VOTE_ID)} ({p.stat().st_size / 1e6:.2f} MB)")
    return p


def notebook_of(arm: str) -> dict:
    p = path_of(arm)
    return mfast._load(p) if p.is_file() else build(arm)


def code_sha16(nb: dict) -> str:
    return hashlib.sha256("".join(mfast._src(c) for c in nb["cells"] if c["cell_type"] == "code").encode()
                          ).hexdigest()[:16]


# --- structural proof ------------------------------------------------------------------------------------------------

def rerun_report(arm: str, nb: dict | None = None, ref: dict | None = None) -> dict:
    """Every cell equals final 2's fast notebook (source, id, type), except the vote cell (= cell_source(), right
    after NLC, before the swap cell) and, for noswap, the swap cell with G11's switch (and then the notebook minus the
    vote cell equals G11's no-swap twin of the same final 2); COMMIT_MODE is read exactly as in final 2. Raises
    otherwise."""
    import make_noswap as mns
    nb = nb if nb is not None else notebook_of(arm)
    ref = ref if ref is not None else final2()
    swap = ARMS[arm]["swap"]
    rid, ids = _ids(ref), _ids(nb)
    want = list(rid)
    want.insert(want.index(NLC_ID) + 1, VOTE_ID)
    assert ids == want, "cell order: final 2 + the vote cell right after NLC"
    assert ids[ids.index(VOTE_ID) + 1] == SWAP_ID and ids[ids.index(SWAP_ID) + 1] == DEDUP_ID
    assert ids.index(GATE_ID) < ids.index(NLC_ID), "the vote runs only in the rerun (after the gate)"
    rc = mfast._byid(ref)
    same = 0
    for c in nb["cells"]:
        cid = c.get("id")
        if cid == VOTE_ID:
            assert mfast._src(c) == cell_source() and c["cell_type"] == "code", "vote cell text"
            continue
        r = rc[cid]
        assert c["cell_type"] == r["cell_type"], cid
        if cid == SWAP_ID and not swap:
            assert mfast._src(c) == mns.switch_text(mfast._src(r)) != mfast._src(r), "swap cell: G11's switch only"
            mns._guard_is_off(mfast._src(c))
            continue
        assert mfast._src(c) == mfast._src(r), f"{cid} differs from final 2"
        same += 1
    if not swap:   # = G11's no-swap twin of this final 2, plus the vote cell
        g11 = mns.build(ref)
        sig = lambda n: [(x.get("id"), x["cell_type"], mfast._src(x)) for x in n["cells"] if x.get("id") != VOTE_ID]  # noqa: E731
        assert sig(nb) == sig(g11), "noswap arm minus the vote cell differs from G11's no-swap twin"
    reads = mfast.commit_mode_reads(nb)
    assert sorted(reads) == sorted(mfast.commit_mode_reads(ref)), "COMMIT_MODE reads differ from final 2"
    assert mfast.fast_prefix(nb) == mfast.fast_prefix(ref), "the cells a fast commit runs differ from final 2's"
    return {"cells": len(nb["cells"]), "equal_to_final2": same, "vote_index": ids.index(VOTE_ID),
            "gate_index": ids.index(GATE_ID), "next_after_vote": ids[ids.index(VOTE_ID) + 1],
            "swap": "on" if swap else "off (G11 switch)", "commit_mode_reads": len(reads), "code_sha16": code_sha16(nb)}


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"rerun": rerun_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    sample = ROOT / "data" / "raw" / "sample_submission.csv"
    if sample.is_file():
        with tempfile.TemporaryDirectory() as td:
            rep["gate_fast"] = mfast.run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = mfast.run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    return rep


# --- the cell on bank dumps (parity with the offline replay) ----------------------------------------------------------

def bank_inputs(bank_dir: Path, work: Path) -> dict:
    """The cell's inputs as the kernel has them right after NLC, from a bank output directory: submission.csv = the
    NLC lists, frozen_candidate_evidence.parquet, LIB_MAX and the e160 export (six scorer dicts + audit status)."""
    work.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(bank_dir / "bank_lists_nlc.csv", work / "submission.csv")
    shutil.copyfile(bank_dir / "frozen_candidate_evidence.parquet", work / "frozen_candidate_evidence.parquet")
    st = json.loads((bank_dir / "bank_e160_state.json").read_text())
    dump = json.loads((bank_dir / "bank_dump.json").read_text())
    keys = {"v10": "_v10_out", "v9": "_v9_out", "cp": "_cp_out", "v11": "_v11_out", "ice": "_ice_out", "gl": "_gl_out"}
    state = {keys[k]: v for k, v in st["scorers"].items()}
    state["_audit"] = {"status": (st.get("audit") or {}).get("status")}
    return {"lib_extra": (dump.get("library_max") or {}).get("LIB_MAX") or {}, "fork_state": state}


def run_cell(work: Path, inputs: dict, is_rerun: bool = True, cfg: dict | None = None, nb_t0=None) -> dict:
    """Execute the vote cell text (exactly as built, settings overridable) with the fork's globals stubbed."""
    import os
    g = {"__name__": "g9_vote_local", "ROOT": work, "IS_RERUN": is_rerun, "LIB_MAX": inputs.get("lib_extra"),
         "NB_T0": nb_t0, "_C2_E160_STATE": inputs.get("fork_state")}
    old = os.environ.pop("KAGGLE_IS_COMPETITION_RERUN", None)   # IS_RERUN alone says which run this is
    try:
        exec(compile(cell_source(cfg), VOTE_ID, "exec"), g)  # noqa: S102 - our own generated cell
    finally:
        if old is not None:
            os.environ["KAGGLE_IS_COMPETITION_RERUN"] = old
    return g


def parity_one(name: str, bank_dir: Path, truth: Path | None = None, test: Path | None = None) -> dict:
    import g9_glice_vote as gv
    import eval_w4_bank as ew
    B = gv.bank(name, bank_dir if name not in gv.TRUTHS else None, truth, test)
    nlc = gv.nlc_lists(B)
    V, info = gv.vote(B, nlc)
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        inp = bank_inputs(bank_dir, w)
        t0 = time.time()
        g = run_cell(w, inp, is_rerun=True, nb_t0=time.time())
        secs = time.time() - t0
        st = g["G9V_STATE"]
        out = ew.read_lists(w / "submission.csv")
        lm = g["_hj_library_max"](str(w), inp["lib_extra"])
    mids = sorted(B.lists)
    diff = [m for m in mids if list(out.get(m, [])) != list(V[m])]
    lm_diff = [m for m in mids if abs(lm.get(m, 0.0) - B.lm.get(m, 0.0)) > 1e-12]
    r1 = sum(out[m][0] != nlc[m][0] for m in mids)
    return {"bank": name, "lists": len(mids), "equal": len(mids) - len(diff), "diff": diff[:10], "lm_diff": lm_diff[:10],
            "status": st.get("status"), "eligible": st.get("n_eligible"), "counts": st.get("counts"),
            "offline_locked": len(info["locked"]), "offline_eligible": len(info["eligible"]), "r1_changed": r1,
            "thr": st.get("lock", {}).get("thr"), "offline_thr": round(float(info["thr"]), 6),
            "seconds_exec": round(secs, 2), "seconds_cell": st.get("seconds")}


PARITY_BANKS = (("np", FETCH_DIR / "casmi26-0527-bank-np_v1", None, None),
                ("v1", FETCH_DIR / "casmi26-0527-bank-v1_v1", None, None),
                ("g8", FETCH_DIR / "casmi26-0527-bank-npcv_v1", ROOT / "data/processed/bank_np/run222/bank_truth.parquet",
                 ROOT / "data/processed/bank_np/run222/bank_test.parquet"))


def parity() -> list:
    out = []
    for name, d, truth, test in PARITY_BANKS:
        if not (d / "bank_e160_state.json").is_file():
            kc.say(f"  {name}: {m0._rel(d)} missing, skipped")
            continue
        r = parity_one(name, d, truth, test)
        kc.say(f"  parity {json.dumps(r, default=str)}")
        assert not r["diff"] and not r["lm_diff"], r
        out.append(r)
    return out


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def _body(arm: str, own: str, cpu: bool) -> dict:
    """Final 2's push body (fork data sources, kernel sources, Docker image; private, internet off). The CPU copy is
    the same notebook text under the arm's own g9-fast-cpu-* slug with no accelerator."""
    a = ARMS[arm]
    nb = mfast._load(write(arm))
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
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with PUSH_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    body = _body(arm, own, cpu=True)
    d = mfast._save(body)
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mfast._metadata(own, slug)
    return 0


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mfast.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    a.retry_gpu_s = getattr(a, "retry_gpu_s", 3600.0)
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 5\n")
    d = mfast._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mfast._metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def delete_own(own: str, slug: str) -> None:
    """Delete one of OUR kernels (AGENT_RULES: only our own, only when QUEUED > 5 min with a free slot)."""
    assert slug in OWN
    kc.say(f"  DeleteKernel {own}/{slug}: "
           f"{kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def push_requeue(arm: str, own: str, a: argparse.Namespace) -> int:
    """push --wait; a run still QUEUED after --queued-exit-s while gpu_slots shows a free slot is deleted and re-pushed
    fresh (at most --requeue times); otherwise keep waiting."""
    import gpu_slots
    import make_swap as ms
    slug = ARMS[arm]["slug"]
    a.wait = True
    for k in range(a.requeue + 1):
        rc = push(arm, own, a)
        if rc != 3:
            return rc
        busy = ms._busy_others(own, slug)
        if len(busy) < gpu_slots.MAX_SLOTS and k < a.requeue:
            kc.say(f"  QUEUED with a free slot ({len(busy)}/{gpu_slots.MAX_SLOTS} busy {busy}): delete and re-push")
            delete_own(own, slug)
            time.sleep(30)
            continue
        a.queued_exit_s = 0.0
        return wait(arm, own, "current", a, cpu=False)
    return 3


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel every >= 300 s (make_fast.wait for our slugs: lease removed at the end of a GPU run; a GPU
    run RUNNING past --max-running-s is reported, exit 2)."""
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
                try:
                    (LEASE_DIR / slug).unlink()
                except FileNotFoundError:
                    pass
            break
        if not cpu and t_run is not None and time.time() - t_run > a.max_running_s:
            kc.say(f"  {slug} RUNNING for more than {a.max_running_s / 60:.0f} min; report to main, lease kept")
            return 2
        if a.queued_exit_s and st == "QUEUED" and time.time() - t0 > a.queued_exit_s:
            kc.say(f"  {slug} still QUEUED after {time.time() - t0:.0f} s (exit 3)")
            return 3
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(300.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, slug: str, tag: str) -> Path:
    """make_fast.fetch for our own slugs (submission.csv and the timed log into dist/kaggle/output/<slug>_<tag>/)."""
    assert slug in OWN
    saved = set(mfast.OWN)
    try:
        mfast.OWN.add(slug)
        return mfast.fetch(own, slug, tag)
    finally:
        mfast.OWN.clear()
        mfast.OWN.update(saved)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "parity", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait",
                                   "fetch"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.3)
    p.add_argument("--max-running-s", type=float, default=15 * 60.0)
    p.add_argument("--queued-exit-s", type=float, default=0.0)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--timeout", type=float, default=3 * 3600.0)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
    p.add_argument("--version-tag", default="current")
    p.add_argument("--requeue", type=int, default=0)
    a = p.parse_args(argv)
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd == "notebook":
        for arm in arms:
            write(arm)
        return 0
    if a.cmd == "smoke":
        ref = final2()
        for arm in arms:
            rep = smoke(arm)
            rep["rerun"] = rerun_report(arm, notebook_of(arm), ref)
            kc.say(f"smoke OK {arm}: " + json.dumps(rep, default=str)[:3000])
        return 0
    if a.cmd == "parity":
        parity()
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
        return push_requeue(arm, own, a) if a.requeue else push(arm, own, a)
    if a.cmd in ("cpu-wait", "wait"):
        return wait(arm, own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
