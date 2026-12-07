"""W12 DreaMS-only RRF arms: hukumjailer's fold-honest DreaMS-GINE (fold 0 + fold 1) in list-wide rank fusion with
the final lists of three board bases, with W12's robust setting (docs/W12_DREAMS.md).

The cell is W2's (scripts/hj_cell.py, inlined verbatim by ``make_hjrrf.cell_source``; imported, not edited) with
these settings::

    HJ_FAMILIES (('dreams', ('dg0', 'dg1')),)    DreaMS-GINE only (forward-MS2 out: single-channel MRR 0.318)
    HJ_W        {'dreams': 0.5}                  s = 1/(10 + base_pos) + 0.5/(10 + r_dreams)
    HJ_MODE     'mlock', HJ_MLOCK_Q 0.5          rank 1 kept on the half of THIS run's eligible lists with the
                                                 largest fork top-1 margin (mean z gap of the six e160 scorers);
                                                 quantile mode, so no bank threshold has to transfer to the test
Every run also writes submission_hj_free.csv (W 0.5, no lock = W2's primary 2) and submission_hj_agree.csv, so one
GPU run can be submitted under any of the three policies (scripts/kaggle_submit.py --file). The forward-MS2
models stay in HJ_MODEL_DIRS (and mounted): the cell imports forward_ms2_model.py from their directories even when
the family is unused; they are scored and ignored.

Arms (private, GPU T4, internet off; the base's Docker image and data sources + the four hukumjailer kernels)::

    swap      casmi26-0527-swap-dreams       make_swap.build('swap')      + the cell right after the swap cell
                                             (before the proof cell)
    nlc-swap  casmi26-0527-nlc-swap-dreams   make_swap.build('nlc-swap')  + the cell right after the swap cell
                                             (the last cell)
    swap-fix  casmi26-0527-swap-fix-dreams   make_fix.build('fix')        + the cell after W10's dedup cell (swap ->
                                             dedup -> DreaMS -> proof): the DreaMS cell cannot eat the dedup's time
                                             guard, and a permutation cannot bring a duplicate back

Each base is rebuilt by its own builder and checked cell for cell against the notebook pushed and validated under
that slug (dist/kaggle/swap, dist/kaggle/fix). Fail-closed is the cell's own: start guard 8.6 h (HJ_SESSION_END_S),
deadline min(start + 1,800 s, NB_T0 + 8.6 h + 600 s), library lists and lists outside 2-25 untouched, every other
list a permutation, any error / missing model / missing e160 export -> submission.csv byte-identical; the commit
(12 smoke lists) exercises the path and raises on error.

GPU budget (docs/AGENT_RULES.md): build and test only; ``push`` refuses without ``--after-verdict`` (main names the
arms that run after the bank v1 verdict) and follows the lease protocol (gpu_slots, logs/gpu_lease/<slug>).

Commands::

    python scripts/make_dreams_arm.py notebook [--arm swap|nlc-swap|swap-fix|all]
    python scripts/make_dreams_arm.py validate [--arm all]          # structure + offline smoke (no models)
    python scripts/make_dreams_arm.py push --arm swap --after-verdict [--wait --fetch]
    python scripts/make_dreams_arm.py fetch|check --arm swap [--version-tag v1]
    python scripts/make_dreams_arm.py cpu-push | cpu-fetch      # w12-dreams-cpu: the cell's CPU cost on 400 lists
                                                                # of 25 distinct train SMILES (no GPU, no lease)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fix as mf  # noqa: E402
import make_hjrrf as mh  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_swap as ms  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "dreams"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
CELL_ID = "w12-dreams"
AGENT = "W12"
LEASE_MIN = 75
CALL_MARK = "\n# ----- call (generated) -----\n"
SETTING = {"HJ_MODE": "mlock", "HJ_MLOCK_Q": 0.5, "HJ_W": {"dreams": 0.5},
           "HJ_FAMILIES": (("dreams", ("dg0", "dg1")),)}
ARMS = {
    "swap": {"slug": "casmi26-0527-swap-dreams", "title": "CASMI26 0527 swap dreams",
             "pushed": ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-swap.ipynb", "after": ms.SWAP_CELL_ID,
             "ref": FETCH_DIR / "casmi26-0527-swap_v1"},
    "nlc-swap": {"slug": "casmi26-0527-nlc-swap-dreams", "title": "CASMI26 0527 nlc swap dreams",
                 "pushed": ROOT / "dist" / "kaggle" / "swap" / "casmi26-0527-nlc-swap.ipynb", "after": ms.SWAP_CELL_ID,
                 "ref": FETCH_DIR / "casmi26-0527-nlc-swap_v1"},
    "swap-fix": {"slug": "casmi26-0527-swap-fix-dreams", "title": "CASMI26 0527 swap fix dreams",
                 "pushed": ROOT / "dist" / "kaggle" / "fix" / "casmi26-0527-swap-fix.ipynb", "after": mf.DEDUP_CELL_ID,
                 "ref": FETCH_DIR / "casmi26-0527-swap-fix_v1"},
}
OWN = {a["slug"] for a in ARMS.values()}
PROOF = "000-v66ag-proof.json"


def _cells(nb: dict) -> list[tuple[str, str | None]]:
    return [(mr._src(c), c.get("id")) for c in nb["cells"]]


def base_notebook(arm: str) -> dict:
    """The arm's base, rebuilt by its own builder and checked equal (code, ids) to the notebook pushed as that slug."""
    nb = ms.build("swap") if arm == "swap" else ms.build("nlc-swap") if arm == "nlc-swap" else mf.build("fix")
    pushed = ARMS[arm]["pushed"]
    if pushed.is_file():
        ref = json.loads(pushed.read_text(encoding="utf-8"))
        assert _cells(nb) == _cells(ref), f"{arm}: the builder no longer reproduces {pushed.name}"
    return nb


def cell_source(setting: dict | None = None) -> str:
    """W2's generated cell (settings header + scripts/hj_cell.py verbatim + the call), with W12's settings."""
    src = mh.cell_source(dict(SETTING if setting is None else setting))
    assert src.count(CALL_MARK) == 1
    return src.replace("# ===== Ours (W2 HJ-RRF): settings (generated by scripts/make_hjrrf.py; edit here only) =====",
                       "# ===== Ours (W2 HJ-RRF cell, W12 DreaMS-only arm): settings (generated by "
                       "scripts/make_dreams_arm.py; edit here only) =====", 1)


def build(arm: str, setting: dict | None = None) -> dict:
    a = ARMS[arm]
    nb = base_notebook(arm)
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.count(a["after"]) == 1 and CELL_ID not in ids
    at = ids.index(a["after"]) + 1
    nb["cells"].insert(at, mr._code(cell_source(setting), CELL_ID))
    full = dict(mh.cell_settings(dict(SETTING if setting is None else setting))[1])
    nb.setdefault("metadata", {})["w12_dreams"] = {
        "arm": arm, "slug": a["slug"], "cell_index": at, "after_cell": a["after"], "kernels": mh.HJ_KERNELS,
        "base": a["pushed"].name, "git": mr._git_commit(),
        "settings": {k: (json.loads(json.dumps(v)) if isinstance(v, (tuple, dict)) else v) for k, v in full.items()
                     if k in ("HJ_MODE", "HJ_K", "HJ_W", "HJ_W_BASE", "HJ_FAMILIES", "HJ_MLOCK_Q", "HJ_MLOCK_THR",
                              "HJ_LIB_TAU", "HJ_BUDGET_S", "HJ_SESSION_END_S")}}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    structure(nb, arm)
    return nb


def structure(nb: dict, arm: str) -> dict:
    """Cell order: e160 export before the swap cell, the DreaMS cell after the swap cell (and after the dedup cell in
    swap-fix), nothing that writes the lists after it except the proof cell; the base's cells unchanged."""
    ids = [c.get("id") for c in nb["cells"]]
    src = [mr._src(c) for c in nb["cells"]]
    i_d, i_s = ids.index(CELL_ID), ids.index(ms.SWAP_CELL_ID)
    i_e = [i for i, s in enumerate(src) if f"{mr.E160_VAR} = '" in s]
    i_strat = [i for i, s in enumerate(src) if "_strat()" in s and nb["cells"][i]["cell_type"] == "code"]
    i_proof = [i for i, s in enumerate(src) if PROOF in s]
    assert len(i_e) == 1 and ms.has_export(src[i_e[0]]) and i_e[0] < i_s < i_d, (i_e, i_s, i_d)
    assert len(i_strat) == 1 and i_strat[0] < i_s
    assert ids.count(CELL_ID) == 1 and ids.count(ms.SWAP_CELL_ID) == 1
    after = ids[i_d + 1:]
    if arm == "swap":
        assert i_d == i_s + 1 and after == [ids[i_proof[0]]], after
    elif arm == "nlc-swap":
        assert i_d == i_s + 1 == len(ids) - 1 and i_proof[0] < i_s
    else:
        i_x = ids.index(mf.DEDUP_CELL_ID)
        assert i_s + 1 == i_x and i_d == i_x + 1 and after == [ids[i_proof[0]]], (i_s, i_x, i_d, after)
    base = base_notebook(arm)
    assert _cells({"cells": [c for c in nb["cells"] if c.get("id") != CELL_ID]}) == _cells(base)
    s = src[i_d]
    for k, v in SETTING.items():
        assert f"{k} = " in s
    assert "fork_state=globals().get('_C2_E160_STATE')" in s and "nb_t0=globals().get('NB_T0')" in s
    return {"cells": len(ids), "dreams_index": i_d, "swap_index": i_s, "proof_index": i_proof[0], "after": after}


def write(arm: str) -> Path:
    nb = build(arm)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s = mr._src(nb["cells"][nb["metadata"]["w12_dreams"]["cell_index"]])
    for bad in ("\u2014", "/home/", "/root/"):
        assert bad not in s, bad
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    m = nb["metadata"]["w12_dreams"]
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells, DreaMS cell at {m['cell_index']} after "
           f"{m['after_cell']} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


# --- offline smoke: the generated cell with the scorer stubbed (no third-party code runs here) -------------------

def smoke(arm: str, tmp: Path) -> dict:
    """Execute the arm's generated cell twice in a fresh namespace on synthetic fork outputs, with _hj_score replaced
    by a stub (DreaMS ranks a challenger first): the commit path (exercise, raises on error) and the scoring-rerun path
    (quantile lock over the eligible lists); then the fail-closed paths (no e160 export, session guard, scorer
    error): submission.csv must stay byte-identical."""
    import random

    import pandas as pd
    nb = json.loads((OUT_DIR / f"{ARMS[arm]['slug']}.ipynb").read_text(encoding="utf-8")) \
        if (OUT_DIR / f"{ARMS[arm]['slug']}.ipynb").is_file() else build(arm)
    src = mr._src(nb["cells"][nb["metadata"]["w12_dreams"]["cell_index"]])
    body, call = src.split(CALL_MARK)
    rng = random.Random(0)
    mids = [f"m_{i:03d}" for i in range(40)]
    lists = {m: [f"C{'C' * j}N{i}" for j in range(rng.randint(3, 25))] for i, m in enumerate(mids)}
    lib = {m: (0.9 if i % 8 == 0 else 0.2) for i, m in enumerate(mids)}
    fork = {"_v10_out": {}, "_gl_out": {}}
    for i, m in enumerate(mids):
        gap = (i % 5) * 0.8
        fork["_v10_out"][m] = {s: (gap if j == 0 else -0.1 * j) for j, s in enumerate(lists[m])}
        fork["_gl_out"][m] = {s: (gap / 2 if j == 0 else -0.2 * j) for j, s in enumerate(lists[m])}

    def stub(ls, test_path, cfg, deadline, work, st):
        used = sorted({str(nm) for _, names in cfg["HJ_FAMILIES"] for nm in names})   # as the real _hj_score
        out = {k: {} for k in used}
        for m, c in ls.items():
            for k in out:
                # the base runner-up first for DreaMS, the base leader last: with W 0.5 the leader falls when
                # DreaMS ranks it 4th or worse (1/12 + 0.5/11 > 1/11 + 0.5/(10 + r) for r >= 4)
                out[k][m] = {s: (5.0 if j == 1 else -100.0 if j == 0 else -float(j)) for j, s in enumerate(c)}
        st["scored_lists"] = {k: len(v) for k, v in out.items()}
        return out

    def setup(d: Path) -> bytes:
        d.mkdir(parents=True, exist_ok=True)
        sub = pd.DataFrame({"molecule_id": mids, "smiles": [";".join(lists[m]) for m in mids]})
        sub.to_csv(d / "submission.csv", index=False)
        pd.DataFrame({"molecule_id": mids, "library_max": [lib[m] for m in mids]}).to_parquet(
            d / "frozen_candidate_evidence.parquet", index=False)
        (d / "test.parquet").write_bytes(b"stub")
        return (d / "submission.csv").read_bytes()

    def run(d: Path, rerun: bool, state, nb_t0, score=stub):
        g = {"__name__": "w12_smoke", "ROOT": d, "IS_RERUN": rerun, "LIB_MAX": {}, "NB_T0": nb_t0, "COMP": d,
             "_C2_E160_STATE": state}
        exec(compile(body, "w12_dreams_cell", "exec"), g)  # noqa: S102 - our generated cell (W2's hj_cell.py)
        g["_hj_score"] = score
        import os
        old = os.environ.pop("KAGGLE_IS_COMPETITION_RERUN", None)
        try:
            exec(compile(call, "w12_dreams_call", "exec"), g)  # noqa: S102
        finally:
            if old is not None:
                os.environ["KAGGLE_IS_COMPETITION_RERUN"] = old
        return g["HJ_STATE"]

    rep = {}
    d = tmp / "commit"
    before = setup(d)
    st = run(d, False, fork, time.time())
    assert st["status"] == "applied" and st["exercise"] and st["n_eligible"] == len(mids), st
    rep["commit"] = {k: st.get(k) for k in ("status", "n_eligible", "r1_changed", "mlock")}
    d = tmp / "rerun"
    before = setup(d)
    st = run(d, True, fork, time.time())
    assert st["status"] == "applied" and not st["exercise"], st
    n_open = sum(1 for m in mids if lib[m] < 0.825 and 2 <= len(lists[m]) <= 25)
    assert st["n_eligible"] == n_open and st["mlock"]["q"] == 0.5
    assert 0 < st["mlock"]["locked"] < n_open and st["W"] == {"dreams": 0.5} and "cover_fwd" not in st
    r1 = st["r1_changed"]
    assert r1["free"] == n_open and r1["mlock"] == n_open - st["mlock"]["locked"] and r1["agree"] == r1["free"], r1
    out = pd.read_csv(d / "submission.csv", dtype=str, keep_default_na=False)
    old = pd.read_csv(d / "submission_pre_hj.csv", dtype=str, keep_default_na=False)
    assert (d / "submission_pre_hj.csv").read_bytes() == before
    mlock = pd.read_csv(d / "submission_hj_mlock.csv", dtype=str, keep_default_na=False)
    assert out.equals(mlock)
    for m, a, b in zip(old.molecule_id, old.smiles, out.smiles):
        assert sorted(a.split(";")) == sorted(b.split(";"))
        if lib[m] >= 0.825:
            assert a == b
    for nm in ("free", "agree", "mlock"):
        assert (d / f"submission_hj_{nm}.csv").is_file()
    rep["rerun"] = {k: st.get(k) for k in ("status", "n_eligible", "n_lib", "r1_changed", "mlock", "cover_dreams")}
    for name, state, t0, score in (("no_export", None, time.time(), stub), ("session_guard", fork, 0.0, stub),
                                   ("scorer_error", fork, time.time(), lambda *a: 1 / 0)):
        d = tmp / name
        before = setup(d)
        st = run(d, True, state, t0, score)
        assert st["status"].startswith("kept"), (name, st["status"])
        assert (d / "submission.csv").read_bytes() == before, name
        rep[name] = st["status"]
    d = tmp / "commit_error"
    before = setup(d)
    try:
        run(d, False, None, time.time())
        raise AssertionError("the commit run must raise when the lock has no e160 export")
    except RuntimeError:
        pass
    assert (d / "submission.csv").read_bytes() == before
    rep["commit_error"] = "raised, file kept"
    return rep


# --- CPU timing kernel (no GPU, slug outside casmi*: scripts/gpu_slots.py does not count it) ----------------------

CPU_TEST = {"slug": "w12-dreams-cpu", "title": "w12 dreams cpu"}
CPU_C2 = """\
import random, time
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
NB_T0 = time.time()
COMP = next(p.parent for p in sorted(Path('/kaggle/input').rglob('test.parquet'), key=lambda p: len(str(p)))
            if 'enveda' in str(p).lower() or 'competitions' in str(p))
te = pd.read_parquet(COMP / 'test.parquet', columns=['molecule_id'])
mids = sorted(set(te.molecule_id.astype(str)))
smi = pq.read_table(COMP / 'train.parquet', columns=['normalized_smiles']).column(0).to_pylist()
pool = sorted({s for s in smi if isinstance(s, str) and s})
del smi
rng = random.Random(0)
cand = rng.sample(pool, 25 * len(mids))
W = Path('/kaggle/working/t400'); W.mkdir(parents=True, exist_ok=True)
sub = pd.DataFrame({'molecule_id': mids, 'smiles': [';'.join(cand[25 * i:25 * i + 25]) for i in range(len(mids))]})
sub.to_csv(W / 'submission.csv', index=False)
pd.DataFrame({'molecule_id': mids, 'library_max': 0.0}).to_parquet(W / 'frozen_candidate_evidence.parquet', index=False)
# a synthetic e160 export (two scorers, random scores) so that the quantile lock path runs
FAKE_E160 = {'_v10_out': {}, '_gl_out': {}}
for m, s in zip(sub.molecule_id, sub.smiles):
    for k in FAKE_E160:
        FAKE_E160[k][m] = {t: rng.gauss(0, 1) for t in s.split(';')}
print('lists', len(sub), 'unique SMILES', len(set(cand)), 'test spectra', len(te), 'train pool', len(pool), flush=True)
"""
CPU_C4 = """\
import json as _j
st = _hj_run({_k: globals()[_k] for _k in HJ_DEFAULTS}, work=str(W), is_rerun=True, nb_t0=NB_T0,
             test_path=str(COMP / 'test.parquet'), fork_state=FAKE_E160)
print('[w12cpu]', _j.dumps({k: st.get(k) for k in ('status', 'device', 'n_eligible', 'n_lists_with_spectra', 'n_smiles',
                                                 'n_smiles_ok', 'featurize_s', 'model_seconds', 'model_errors',
                                                 'cover_dreams', 'mlock', 'r1_changed', 'seconds')}, default=str),
      flush=True)
assert st['status'] == 'applied', st['status']
"""


def cpu_notebook() -> dict:
    """The arms' exact cell body and settings (budget raised to 2 h so the CPU timing completes) on 400 lists of 25
    distinct train SMILES (about 10,000 unique, as many as the real lists) with the visible test's spectra."""
    head, _ = mh.cell_settings(dict(SETTING, HJ_BUDGET_S=7200.0, HJ_SESSION_END_S=8.6 * 3600))
    body = mh.CELL_FILE.read_text(encoding="utf-8")
    c1 = mh.test_notebook()["cells"][0]["source"]
    cells = [mr._code(c1, "w12-c1"), mr._code(CPU_C2, "w12-c2"), mr._code(head + "\n\n" + body, "w12-c3"),
             mr._code(CPU_C4, "w12-c4")]
    for c in cells:
        compile(c["source"], c["id"], "exec")
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                        "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}


def cpu_push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    nb = cpu_notebook()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{CPU_TEST['slug']}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    _, meta = mr.fork_notebook()
    body = {"slug": f"{own}/{CPU_TEST['slug']}", "newTitle": CPU_TEST["title"], "text": json.dumps(nb),
            "language": "python", "kernelType": "notebook", "isPrivate": True, "enableGpu": False, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": ["metric/rdkit-2026-3-3-wheel"],
            "competitionDataSources": list(meta["competitionDataSources"]), "kernelDataSources": list(mh.HJ_KERNELS),
            "modelDataSources": [], "categoryIds": []}
    d = mr._save(body, a, own)
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no GPU lease)")
    return 0


def cpu_fetch(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    st, msg = kc.kernel_status(own, CPU_TEST["slug"])
    kc.say(f"{CPU_TEST['slug']}: {st} {msg or ''}")
    if st != "COMPLETE":
        return 1
    dest = FETCH_DIR / f"{CPU_TEST['slug']}_{a.version_tag}"
    dest.mkdir(parents=True, exist_ok=True)
    d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput",
               {"userName": own, "kernelSlug": CPU_TEST["slug"], "pageSize": 50})
    lines = kc.log_text_lines(d.get("log") or "")
    (dest / f"{CPU_TEST['slug']}.log.txt").write_text("\n".join(lines) + "\n")
    for line in lines:
        if line.startswith(("[w12cpu]", "[hj]", "lists ")):
            kc.say("  " + line[:2000])
    return 0


# --- Kaggle ------------------------------------------------------------------------------------------------------

def _retrying_429(fn, what: str, retries: int = 4):
    """kc._retrying, but an HTTP 429 waits 180 s before the next try (the project's 429 rule); other transient
    errors wait 30 s. Installed by main() for the Kaggle commands only, so importing this module changes nothing."""
    import requests
    for attempt in range(retries + 1):
        try:
            r = fn()
        except (requests.ConnectionError, requests.Timeout) as exc:
            if attempt == retries:
                raise kc.KaggleError(f"{what}: {type(exc).__name__}: {exc}") from None
            delay = 30.0
        else:
            if r.status_code not in (429, 500, 502, 503, 504) or attempt == retries:
                return r
            delay = 180.0 if r.status_code == 429 else 30.0
        kc.say(f"  {what}: retry in {delay:.0f} s")
        time.sleep(delay)
    raise AssertionError("unreachable")


def _body(arm: str, own: str) -> dict:
    a = ARMS[arm]
    nb = json.loads(write(arm).read_text(encoding="utf-8"))
    _, meta = mr.fork_notebook()
    assert a["title"].lower().replace(" ", "-") == a["slug"] and len(a["slug"]) <= 50
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]) + mh.HJ_KERNELS, "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def push(a: argparse.Namespace) -> int:
    if not a.after_verdict:
        kc.die("GPU budget: no push before the bank v1 verdict; main names the arms (pass --after-verdict then)")
    own = kc.owner(a.owner)
    slug = ARMS[a.arm]["slug"]
    body = _body(a.arm, own)
    ms._wait_slot(own, slug, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {LEASE_MIN}\n")
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": a.arm, "slug": slug, "version": ver,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    if not a.wait:
        return 0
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
            break
        time.sleep(max(180.0, a.poll_s))
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass
    if a.fetch and st == "COMPLETE":
        return check(a.arm, fetch(own, a.arm, f"v{ver}"))
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission[^/]*\.csv|hj_[a-z0-9_]*\.json|c2[a-z_]*\.(json|csv)|w10_[a-z_]+\.json|"
                  r"e160_[a-z0-9_]+_audit\.json|nlc_report\.json|000-v66ag-proof\.json)$")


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
            if KEEP.match(name) and ".." not in name:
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
        if line.startswith(("[hj]", "[c2", "[w10-dedup]", "[nlc]")):
            kc.say("  " + line[:1500])
    return dest


def check(arm: str, dest: Path) -> int:
    """W2's checks (make_hjrrf.check: valid submission, permutation of submission_pre_hj.csv, hj_audit status) plus:
    submission_pre_hj.csv identical to the base arm's own output (when fetched) and the quantile lock recorded."""
    rc = mh.check("hjrrf", dest)
    ok = rc == 0
    ref = ARMS[arm]["ref"] / "submission.csv"
    pre = dest / "submission_pre_hj.csv"
    if ref.is_file() and pre.is_file():
        same = ref.read_bytes() == pre.read_bytes()
        kc.say(f"identity submission_pre_hj.csv == {ref.parent.name}/submission.csv: {same}")
        ok &= same
    aud = dest / "hj_audit.json"
    if aud.is_file():
        au = json.loads(aud.read_text())
        kc.say(f"mlock {au.get('mlock')}, W {au.get('W')}, cover_dreams {au.get('cover_dreams')}")
        ok &= au.get("mode") == SETTING["HJ_MODE"] and (au.get("mlock") or {}).get("q") == SETTING["HJ_MLOCK_Q"]
    kc.say("W12 CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "validate", "push", "fetch", "check", "cpu-push", "cpu-fetch"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--after-verdict", action="store_true", help="required for push (GPU budget rule)")
    p.add_argument("--retry-gpu-s", type=float, default=8 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="v1")
    a = p.parse_args(argv)
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd not in ("notebook", "validate"):
        kc._retrying = _retrying_429
    if a.cmd == "cpu-push":
        return cpu_push(a)
    if a.cmd == "cpu-fetch":
        return cpu_fetch(a)
    if a.cmd == "notebook":
        for arm in arms:
            write(arm)
        return 0
    if a.cmd == "validate":
        import tempfile
        for arm in arms:
            path = write(arm)
            nb = json.loads(path.read_text(encoding="utf-8"))
            kc.say(f"{arm}: structure {structure(nb, arm)}")
            with tempfile.TemporaryDirectory() as td:
                kc.say(f"{arm}: smoke {json.dumps(smoke(arm, Path(td)), default=str)}")
        return 0
    if a.arm == "all":
        p.error(f"{a.cmd} needs one --arm")
    if a.cmd == "push":
        return push(a)
    if a.cmd == "fetch":
        return check(a.arm, fetch(kc.owner(a.owner), a.arm, a.version_tag))
    return check(a.arm, FETCH_DIR / f"{ARMS[a.arm]['slug']}_{a.version_tag}")


if __name__ == "__main__":
    sys.exit(main())
