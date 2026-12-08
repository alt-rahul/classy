"""G11: casmi26-0527-fix-nlc-noswap-src0 = final 2 without the sanpier swap (docs/G11_NOSWAP.md).

Parent: final 2 = casmi26-0527-swap-fix-nlc-src0 v1 (scripts/make_fast.py arm swap-fix-nlc-src0: the 0.527 fork + the
W10 bug-fix bundle + the NLC weak-tail rerank cell + the sanpier rank-1 swap cell (arm a), src0, W19 fast commit). The
notebook is read as pushed (dist/kaggle/fast/, code sha256 pinned below; if that file is missing, make_fast rebuilds
it and the same pin must hold). make_fast.py itself is not edited (G10 owns edits there now).

The one change: in the swap cell ``c2-swap`` the run guard ``if __name__ != 'c2_test':`` becomes
``if False and __name__ != 'c2_test':``. The cell still defines its constants and functions, but ``_c2_run()`` never
executes: no rank-1 swap, no c2a audit file, submission.csv stays as the NLC cell (and then the W10 dedup) left it.
Every other cell, the cell order, ids, outputs and cell metadata are byte-identical; the notebook metadata only gains
a ``g11_noswap`` record. ``diff_report`` proves this; ``nlc_independence`` proves that nothing outside the swap cell
reads a name or a file the swap cell makes (NLC runs before the swap cell; the W10 dedup and the V66AG proof cell
after it read neither).

Commands::

    python scripts/make_noswap.py notebook               # writes dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb
    python scripts/make_noswap.py smoke                  # diff_report + NLC independence + src0 scan + gate run (stubs)
    python scripts/make_noswap.py replay [--boot 5000]   # no-swap vs final 2 on bank-np and G8's honest bank (cv178)
    python scripts/make_noswap.py cpu-push               # CPU copy g11-noswap-cpu (no GPU lease)
    python scripts/make_noswap.py cpu-wait --fetch
    python scripts/make_noswap.py push [--wait --fetch] [--min-gpu-h 0.3]   # GPU fast commit (lease, gpu_slots)
    python scripts/make_noswap.py wait|fetch [--version-tag v1]

No pc_src_mask / src_mask, no NIST data, nothing third-party executed locally.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_fast as mf  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "noswap"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
LOG_DIR = ROOT / "logs" / "g11"
AGENT = "g11-noswap"

PARENT_ARM = "swap-fix-nlc-src0"                                   # make_fast arm of final 2
PARENT_SLUG = mf.ARMS[PARENT_ARM]["slug"]                          # casmi26-0527-swap-fix-nlc-src0
PARENT_NB = mf.OUT_DIR / f"{PARENT_SLUG}.ipynb"                    # as pushed (v1, 14:14 UTC 12-08; COMPLETE)
PARENT_CODE_SHA = "1dbedfc69b11d8db3506be1771c04488f8c9ff37c798506ae2fd17020ff05ba1"   # docs/ARTEFACTS.md (16): 1dbedfc69b11d8db

SLUG = "casmi26-0527-fix-nlc-noswap-src0"
TITLE = "CASMI26 0527 fix nlc noswap src0"
CPU_SLUG = "g11-noswap-cpu"
CPU_TITLE = "G11 noswap cpu"
CONFIG = "fix_1234_nlc_noswap_src0"
OWN = {SLUG, CPU_SLUG}

SWAP_ID, NLC_ID, DEDUP_ID, PROOF_ID = mf.SWAP_ID, mf.NLC_ID, mf.DEDUP_ID, "7b19f7a0"
SWITCH_OLD = "if __name__ != 'c2_test':\n"
SWITCH_NEW = ("if False and __name__ != 'c2_test':   # ours (G11 no-swap, scripts/make_noswap.py): the swap is OFF, arm "
              "a never runs (was: if __name__ != 'c2_test':); this cell only defines, submission.csv stays as the NLC "
              "cell left it\n")
# files the swap cell writes (c2{C2_ARM}_real_audit.json, c2_real_dryrun.csv, submission_pre_c2probe.csv, *.c2_tmp)
SWAP_FILES = re.compile(r"c2[abc]?_real_|c2\{C2_ARM\}_real|pre_c2probe|\.c2_tmp|c2_real_dryrun")


def code_sha(nb: dict) -> str:
    """sha256 of all code cells concatenated (= fork_public.code_sha; the identity docs/ARTEFACTS.md records)."""
    h = hashlib.sha256()
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            h.update(mf._src(c).encode())
    return h.hexdigest()


def parent() -> dict:
    """Final 2 as pushed: the dist notebook, or make_fast's rebuild if it is missing; the code sha256 pin must hold."""
    nb = mf._load(PARENT_NB) if PARENT_NB.is_file() else mf.build(PARENT_ARM)
    h = code_sha(nb)
    assert h == PARENT_CODE_SHA, f"final 2 code sha256 {h[:16]} != pinned {PARENT_CODE_SHA[:16]}"
    return nb


def switch_text(swap_src: str) -> str:
    assert swap_src.count(SWITCH_OLD) == 1 and swap_src.count("_c2_run()") == 1, "swap cell run-guard anchor"
    out = swap_src.replace(SWITCH_OLD, SWITCH_NEW)
    compile(out, SWAP_ID, "exec")
    return out


def build(nb_parent: dict | None = None) -> dict:
    out = json.loads(json.dumps(nb_parent if nb_parent is not None else parent()))
    (k,) = [i for i, c in enumerate(out["cells"]) if c.get("id") == SWAP_ID]
    out["cells"][k]["source"] = switch_text(mf._src(out["cells"][k]))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    out["metadata"]["g11_noswap"] = {
        "slug": SLUG, "parent": f"{PARENT_SLUG} v1 (final 2)", "parent_code_sha256": PARENT_CODE_SHA,
        "change": f"cell {SWAP_ID}: run guard off (one line); nothing else", "switch_sha16":
            hashlib.sha256(SWITCH_NEW.encode()).hexdigest()[:16], "git": mr._git_commit()}
    return out


def write() -> Path:
    nb = build()
    for bad in ("\u2014", "/home/", "/root/", "src_mask", "pc_src"):
        assert bad not in SWITCH_NEW, bad
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{SLUG}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(path)}: {len(nb['cells'])} cells, code sha256 {code_sha(nb)[:16]} "
           f"({path.stat().st_size / 1e6:.2f} MB)")
    return path


def notebook() -> dict:
    path = OUT_DIR / f"{SLUG}.ipynb"
    return mf._load(path) if path.is_file() else build()


# --- structural proof ----------------------------------------------------------------------------------------------

def _guard_is_off(src: str) -> ast.If:
    """The swap cell's only top-level ``if`` is the run guard and its test is ``False and ...`` (never true); every
    other top-level statement is an import, an assignment or a definition (nothing else runs)."""
    tree = ast.parse(src)
    ifs = [st for st in tree.body if isinstance(st, ast.If)]
    assert len(ifs) == 1 and tree.body[-1] is ifs[0], "one top-level if: the run guard, last"
    t = ifs[0].test
    assert isinstance(t, ast.BoolOp) and isinstance(t.op, ast.And), ast.dump(t)
    assert isinstance(t.values[0], ast.Constant) and t.values[0].value is False, ast.dump(t)
    ok = (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef, ast.ClassDef, ast.If)
    for st in tree.body:
        assert isinstance(st, ok), f"top-level {type(st).__name__} at line {st.lineno}"
    return ifs[0]


def diff_report(nb: dict, nb_parent: dict | None = None) -> dict:
    """The no-swap notebook equals final 2 except the swap cell's run guard (one code line) and the added
    ``g11_noswap`` metadata record; raises otherwise."""
    p = nb_parent if nb_parent is not None else parent()
    assert nb["nbformat"] == p["nbformat"] and nb["nbformat_minor"] == p["nbformat_minor"]
    assert [(c.get("id"), c["cell_type"]) for c in nb["cells"]] == [(c.get("id"), c["cell_type"]) for c in p["cells"]]
    changed = [c.get("id") for c, q in zip(nb["cells"], p["cells"]) if c != q]
    assert changed == [SWAP_ID], changed
    (k,) = [i for i, c in enumerate(nb["cells"]) if c.get("id") == SWAP_ID]
    sx, sy = mf._src(p["cells"][k]), mf._src(nb["cells"][k])
    x, y = dict(p["cells"][k]), dict(nb["cells"][k])
    x.pop("source"), y.pop("source")
    assert x == y, "swap cell: only the source may differ"
    lines = m0._code_lines_changed(sx, sy)
    assert lines == ["-" + SWITCH_OLD.rstrip("\n"), "+" + SWITCH_NEW.rstrip("\n")], lines
    assert sy == switch_text(sx)
    _guard_is_off(sy)
    md_p, md_n = dict(p["metadata"]), dict(nb["metadata"])
    assert set(md_n) - set(md_p) == {"g11_noswap"} and not set(md_p) - set(md_n)
    md_n.pop("g11_noswap")
    assert md_n == md_p, "notebook metadata: only g11_noswap is added"
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.index(NLC_ID) + 1 == ids.index(SWAP_ID) and ids[ids.index(SWAP_ID) + 1:] == [DEDUP_ID, PROOF_ID], ids[-4:]
    assert mf.fast_prefix(nb) == mf.fast_prefix(p), "the cells a fast commit runs changed"
    assert mf.commit_mode_reads(nb) == mf.commit_mode_reads(p)
    gate = [c for c in nb["cells"] if c.get("id") == mf.GATE_ID][0]
    assert mf._src(gate) == mf.GATE_CELL.strip("\n") + "\n"
    mf._gate_is_inert(mf._src(gate))
    return {"cells": len(nb["cells"]), "changed_cells": changed, "changed_lines": lines,
            "metadata_added": ["g11_noswap"], "parent_code_sha16": code_sha(p)[:16], "code_sha16": code_sha(nb)[:16],
            "gate_index": ids.index(mf.GATE_ID), "swap_index": ids.index(SWAP_ID), "nlc_index": ids.index(NLC_ID)}


def _names(text: str) -> set[str]:
    """Every identifier-like word of the text: code names, and names inside strings (globals().get('...')) and
    comments, so a string lookup of a swap global is caught too."""
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text))


def swap_defs(swap_src: str) -> set[str]:
    """Names the swap cell binds at module level (imports, assignments, functions, classes)."""
    out = set()
    for st in ast.parse(swap_src).body:
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            out |= {(a.asname or a.name).split(".")[0] for a in st.names}
        elif isinstance(st, ast.Assign):
            out |= {n.id for t in st.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
        elif isinstance(st, (ast.FunctionDef, ast.ClassDef)):
            out.add(st.name)
    return out


def nlc_independence(nb: dict) -> dict:
    """Nothing outside the swap cell reads what the swap cell makes. Over every decoded layer of every other cell (the
    frozen pipeline, packed bodies, NLC, the W10 dedup, the V66AG proof): no name the swap cell binds (except names
    every cell imports, e.g. module aliases the swap cell renames: it binds _c2* aliases only) and no file the swap
    cell writes. The NLC cell runs right before the swap cell, so at run time it cannot see the swap's outputs."""
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.index(NLC_ID) < ids.index(SWAP_ID) < ids.index(DEDUP_ID) < ids.index(PROOF_ID)
    swap_src = mf._src(nb["cells"][ids.index(SWAP_ID)])
    own = {n for n in swap_defs(swap_src) if re.match(r"_?[cC]2", n)}
    shared = swap_defs(swap_src) - own
    assert not shared, f"the swap cell binds non-c2 names: {sorted(shared)}"
    hits_names, hits_files, n_layers = [], [], 0
    for name, kind, text in m0.layers({"cells": [c for c in nb["cells"] if c.get("id") != SWAP_ID]}):
        if kind != "text":
            continue
        n_layers += 1
        used = _names(text) & own
        if used:
            hits_names.append((name, sorted(used)))
        for ln in text.split("\n"):
            if SWAP_FILES.search(ln) and len(ln) < 2000:
                hits_files.append((name, ln.strip()[:160]))
    # the e160 cell exports _C2_E160_STATE for the swap cell (written there, read only by the swap): not a swap output
    assert "_C2_E160_STATE" not in own
    assert not hits_names, hits_names
    assert not hits_files, hits_files
    nlc_src = mf._src(nb["cells"][ids.index(NLC_ID)])
    assert "_C2_E160_STATE" not in nlc_src and not (_names(nlc_src) & own)
    return {"swap_names": len(own), "layers_scanned": n_layers, "name_hits": 0, "file_hits": 0,
            "order": "STRAT -> NLC -> swap (off) -> W10 dedup -> proof"}


def run_swap_cell(src: str, rerun: bool) -> dict:
    """Execute the swap cell's text with __name__ '__main__' and the fork's globals absent (no NB_T0, no
    /kaggle/working): the parent's cell then tries to run the swap (KeyError NB_T0, raised in a commit, printed in a
    rerun); the no-swap cell only defines."""
    g = {"__name__": "__main__", "IS_RERUN": rerun}
    buf, err = io.StringIO(), None
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            exec(compile(src, SWAP_ID, "exec"), g)
        except Exception as exc:   # noqa: BLE001
            err = type(exc).__name__ + ": " + str(exc)[:80]
    return {"raised": err, "printed": buf.getvalue().strip()[-300:], "defined_run": callable(g.get("_c2_run"))}


def smoke() -> dict:
    nb = notebook()
    p = parent()
    rep = {"diff": diff_report(nb, p), "nlc_independence": nlc_independence(nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    sw_new = mf._src([c for c in nb["cells"] if c.get("id") == SWAP_ID][0])
    sw_old = mf._src([c for c in p["cells"] if c.get("id") == SWAP_ID][0])
    rep["swap_new_rerun"] = run_swap_cell(sw_new, rerun=True)
    rep["swap_new_commit"] = run_swap_cell(sw_new, rerun=False)
    rep["swap_old_commit"] = run_swap_cell(sw_old, rerun=False)
    assert rep["swap_new_rerun"] == rep["swap_new_commit"] == {"raised": None, "printed": "", "defined_run": True}
    assert (rep["swap_old_commit"]["raised"] or "").startswith("KeyError"), rep["swap_old_commit"]
    with tempfile.TemporaryDirectory() as td:
        sample = ROOT / "data" / "raw" / "sample_submission.csv"
        if sample.is_file():
            rep["gate_fast"] = mf.run_gate_locally(Path(td) / "fast", sample)
            rep["gate_rerun"] = mf.run_gate_locally(Path(td) / "rerun", sample, rerun=True)
            assert rep["gate_fast"]["transformers"] == 1 and rep["gate_fast"]["wrote"]
            assert rep["gate_rerun"] == {"stage0": [], "transformers": 0, "wrote": False, "skipped_as": None}
    return rep


# --- replay on the banks -------------------------------------------------------------------------------------------

BANK_V1 = FETCH_DIR / "casmi26-0527-bank-v1_v1"   # 400 drug-like molecules (information: leak status not established)


def _msg_sets(bank: str) -> dict[str, set]:
    """G9's MassSpecGym split (splits/g9_glice_subsets.csv) for one bank: train fold vs the rest (val, test, absent)."""
    import pandas as pd
    import g8_honest_bank as g8
    d = pd.read_csv(g8.G9_SUBSETS)
    d = d[d.bank == bank]
    return {"msg_train": set(d.molecule_id[d.msg_fold == "train"].astype(str)),
            "off_train": set(d.molecule_id[d.msg_fold != "train"].astype(str))}


def split_check() -> dict:
    """G9's per-molecule fold against the key table splits/g9_msg_ik14.csv.gz itself (metric key first, then ik14)."""
    import pandas as pd
    import g8_honest_bank as g8
    ik = pd.read_csv(ROOT / "splits" / "g9_msg_ik14.csv.gz", usecols=["ik14", "mkey", "fold"])
    folds = dict(zip(ik.ik14.astype(str), ik.fold.astype(str))) | dict(zip(ik.mkey.astype(str), ik.fold.astype(str)))
    out = {}
    for bank, sub in pd.read_csv(g8.G9_SUBSETS).groupby("bank"):
        chk = {str(m): folds.get(str(k), folds.get(str(i), "none")) for m, k, i in zip(sub.molecule_id, sub.mkey, sub.ik14)}
        mism = [m for m, f in zip(sub.molecule_id.astype(str), sub.msg_fold.astype(str))
                if (chk[m] == "train") != (f == "train")]
        out[bank] = {"molecules": len(chk), "train_by_table": sum(v == "train" for v in chk.values()),
                     "train_by_g9": int((sub.msg_fold == "train").sum()), "mismatch": mism}
    return out


def _read(B, L: dict, d: Path, sp: dict, n_boot: int) -> dict:
    import eval_bank_all as eb
    import eval_w4_bank as ew
    import g8_honest_bank as g8
    kf = ew.read_lists(d / "bank_lists_final.csv")
    kn = ew.read_lists(d / "bank_lists_nlc.csv")
    par = {"final2_eq_kernel_final": sum(L["final 2"][m] == kf[m] for m in L["final 2"]),
           "noswap_eq_kernel_nlc": sum(L["no-swap"][m] == kn[m] for m in L["no-swap"]), "lists": len(L["final 2"])}
    assert par["final2_eq_kernel_final"] == par["noswap_eq_kernel_nlc"] == par["lists"], par
    subs = {"all": set(B.mids), "msg_train": set(B.mids) & sp["msg_train"], "off_train": set(B.mids) & sp["off_train"]}
    assert subs["msg_train"] | subs["off_train"] == subs["all"]
    res = {"n": {k: len(v) for k, v in subs.items()}, "parity": par,
           "mrr": {k: round(sum(eb.rr(B, v[m], m) for m in B.mids) / len(B.mids), 4) for k, v in L.items()},
           "top1": {k: sum(eb.rr(B, v[m], m) == 1.0 for m in B.mids) for k, v in L.items()}, "pairs": {}}
    for arm, ref in (("no-swap", "final 2"), ("final 2", "#7 fork"), ("no-swap", "#7 fork")):
        res["pairs"][f"{arm} vs {ref}"] = {k: g8._compare(B, L[arm], L[ref], subs[k], n_boot) for k in g8.SPLITS}
    fired = sorted(m for m in L["final 2"] if L["final 2"][m] != L["no-swap"][m])
    res["swap_fires_all_lists"] = len(fired)
    res["swap_fires_scored"] = [
        {"mid": m, "split": "msg_train" if m in sp["msg_train"] else "off_train",
         "rr_noswap": round(eb.rr(B, L["no-swap"][m], m), 4), "rr_final2": round(eb.rr(B, L["final 2"][m], m), 4)}
        for m in fired if m in set(B.mids)]
    return res


def replay(n_boot: int = 5000, json_out: Path | None = None) -> dict:
    """No-swap (NLC lists) vs final 2 (NLC + swap arm a15) on bank-np as run (leaky, 222), bank-np on cv178 (leaky)
    and G8's honest bank (cv178, Stage-1 checkpoints), all molecules and by G9's MassSpecGym split; bank v1 (400) as
    information. The bank kernels ran the src0 base with NLC and swap but not the W10 fix bundle (upstream, not
    replayable), so these pairs read the swap's own effect on top of NLC. The no-swap lists are the kernel's own
    bank_lists_nlc.csv; final 2's replay must equal the kernel's bank_lists_final.csv (assemble's chain for the
    honest bank)."""
    import eval_bank_all as eb
    import eval_stack_hj as es
    import eval_w4_bank as ew
    import g8_honest_bank as g8
    out = {"split_check": split_check()}
    if BANK_V1.is_dir():   # first: g8.stacks repoints the np modules only, but keep v1 on untouched module state
        B = eb.load_bank(BANK_V1, "v1")
        fork = {m: list(v) for m, v in B.lists.items()}
        nlc_all = ew.read_lists(BANK_V1 / "bank_lists_nlc.csv")
        nlc = {m: nlc_all[m] for m in fork}
        f2, _, _ = es.swap_lists(B, nlc, es.SWAPS["swap_a15"])
        out["bank v1 400 (information)"] = _read(B, {"#7 fork": fork, "no-swap": nlc, "final 2": f2}, BANK_V1,
                                                 _msg_sets("v1"), n_boot)
    sp = _msg_sets("np")
    for name, d, tdir in (("bank-np 222 (leaky)", g8.BANKNP, g8.NP_DIR / "run222"),
                          ("bank-np cv178 (leaky)", g8.BANKNP, g8.CV_DIR),
                          ("honest cv178", g8.HONEST_DIR, g8.CV_DIR)):
        if not d.is_dir():
            out[name] = {"missing": str(d)}
            continue
        B, L, _ = g8.stacks(d, tdir)
        out[name] = _read(B, {"#7 fork": L["#7 fork"], "no-swap": L["NLC"], "final 2": L["final 2"]}, d, sp, n_boot)
    if json_out:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return out


def md_replay(r: dict) -> str:
    rows = ["| bank | pair | split | n | delta [90% CI] | rank 1 +/- | lists changed |", "|---|---|---|---|---|---|---|"]
    for bank, res in r.items():
        if bank == "split_check" or "pairs" not in res:
            continue
        for pair, by in res["pairs"].items():
            for s in ("all", "msg_train", "off_train"):
                x = by[s]
                if not x["n"]:
                    rows.append(f"| {bank} | {pair} | {s} | 0 | n/a | - | - |")
                    continue
                rows.append(f"| {bank} | {pair} | {s} | {x['n']} | {x['delta']:+.4f} [{x['ci90'][0]:+.4f}, "
                            f"{x['ci90'][1]:+.4f}] | +{x['gained']}/-{x['lost']} | {x['lists_changed']} |")
    return "\n".join(rows)


# --- Kaggle --------------------------------------------------------------------------------------------------------

def _body(own: str, cpu: bool) -> dict:
    """make_fast's push body for final 2 (the fork's data sources, kernel sources and Docker image; private, internet
    off; no extra mount). The CPU copy is the same notebook under g11-noswap-cpu with no accelerator."""
    nb = mf._load(write())
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    diff_report(nb)
    nlc_independence(nb)
    _, meta = mr.fork_notebook()
    slug, title = (CPU_SLUG, CPU_TITLE) if cpu else (SLUG, TITLE)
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


def _log_push(slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(own: str) -> int:
    d = mf._save(_body(own, cpu=True))
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(CPU_SLUG, d.get("versionNumber"), True)
    mf._metadata(own, CPU_SLUG)
    return 0


def _unlease() -> None:
    try:
        (LEASE_DIR / SLUG).unlink()
    except FileNotFoundError:
        pass


def push(own: str, a: argparse.Namespace) -> int:
    """GPU fast commit of OUR kernel: at least --min-gpu-h (0.3) GPU h left, a free slot (gpu_slots), a lease file."""
    import make_swap as ms
    body = _body(own, cpu=False)
    left = mf.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {SLUG}")
    a.retry_gpu_s = getattr(a, "retry_gpu_s", 3600.0)
    ms._wait_slot(own, SLUG, a)
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / SLUG).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 3\n")
    d = mf._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{SLUG})")
    _log_push(SLUG, ver, False, {"gpu_left_h_before": left})
    mf._metadata(own, SLUG)
    if not a.wait:
        return 0
    return wait(own, ver, a, cpu=False)


def wait(own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel every --poll-s (>= 300 s, AGENT_RULES). A GPU kernel QUEUED for more than --requeue-s
    (300 s) is deleted and pushed fresh (our slug only, at most --max-requeue times; PROGRESS 15:20 UTC 12-08)."""
    slug = CPU_SLUG if cpu else SLUG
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
                _unlease()
            break
        if not cpu and st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue:
            n_req += 1
            kc.say(f"  {slug} QUEUED for {time.time() - t_q:.0f} s: delete + fresh push ({n_req})")
            kc.say(f"  DeleteKernel: {kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
            _log_push(slug, ver, False, {"deleted": True})
            d = mf._save(_body(own, cpu=False))
            ver = d.get("versionNumber")
            _log_push(slug, ver, False, {"requeue": n_req})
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
    """submission.csv and the run log (with times) into dist/kaggle/output/<slug>_<tag>/ (our slugs only)."""
    import requests
    assert slug in OWN
    dest = FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", {"userName": own, "kernelSlug": slug,
                                                                       "pageSize": 200})
    names = [f.get("fileName") or "" for f in d.get("files", []) or []]
    n = 0
    for f in d.get("files", []) or []:
        if mf.KEEP.match(f.get("fileName") or ""):
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / f["fileName"]).write_bytes(r.content)
                n += 1
    raw = d.get("log") or ""
    try:
        items = json.loads(raw)
    except ValueError:
        items = []
    lines, t_end = [], 0.0
    for it in items if isinstance(items, list) else []:
        t = float(it.get("time") or 0.0)
        t_end = max(t_end, t)
        for ln in str(it.get("data", "")).splitlines():
            lines.append(f"{t:8.1f} {ln}")
    if not lines:
        lines = kc.log_text_lines(raw)
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    (dest / "output_files.json").write_text(json.dumps(sorted(names), indent=1) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {m0._rel(dest)}; {len(names)} output files; last log "
           f"time {t_end:.0f} s")
    for ln in lines:
        if "[w19]" in ln or "Traceback" in ln or "Error" in ln[:200]:
            kc.say("  " + ln[:400])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "replay", "cpu-push", "cpu-wait", "cpu-fetch", "push", "wait",
                                   "fetch"))
    p.add_argument("--owner", default=None)
    p.add_argument("--boot", type=int, default=5000)
    p.add_argument("--json", type=Path, default=LOG_DIR / "replay.json")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.3)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--requeue-s", type=float, default=300.0)
    p.add_argument("--max-requeue", type=int, default=2)
    p.add_argument("--retry-gpu-s", type=float, default=3600.0)
    p.add_argument("--timeout", type=float, default=3600.0)
    p.add_argument("--version-tag", default="current")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write()
        return 0
    if a.cmd == "smoke":
        kc.say("smoke OK: " + json.dumps(smoke(), default=str)[:4000])
        return 0
    if a.cmd == "replay":
        r = replay(a.boot, a.json)
        print(json.dumps(r["split_check"], default=str))
        print(md_replay(r))
        for bank, res in r.items():
            if isinstance(res, dict) and "swap_fires_scored" in res:
                print(bank, "mrr", res["mrr"], "top1", res["top1"], "parity", res["parity"])
                print("  swap fires (all lists)", res["swap_fires_all_lists"], "scored:", res["swap_fires_scored"])
        return 0
    own = kc.owner(a.owner)
    if a.cmd == "cpu-push":
        return cpu_push(own)
    if a.cmd == "push":
        return push(own, a)
    if a.cmd in ("cpu-wait", "wait"):
        return wait(own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, CPU_SLUG if a.cmd == "cpu-fetch" else SLUG, a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
