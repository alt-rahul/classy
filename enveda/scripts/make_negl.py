"""W6 NEG-GL: GLACIER-PosNeg on the negative-only lists, as a cell after the swap cell (docs/W6_NEGATIVE.md).

The cell is scripts/negl_cell.py verbatim plus a settings line and a call. Arm ``negl`` (kernel casmi26-0527-swap-negl):
the swap arm's notebook (scripts/make_swap.py build('swap'), code sha256 pinned to casmi26-0527-swap v1 as pushed)
with the cell inserted right after the swap cell, before the proof cell. Kernel source: hukumjailer's public
GLACIER-PosNeg fine-tune (kernel output, checkpoint sha256 pinned in CKPTS); the fold-1 run is added when it is public
and pinned.

Bank job (kernel w6-negl-bank-cpu, CPU, no GPU lease; no "casmi" prefix, so scripts/gpu_slots.py does not count
it): GLACIER-PosNeg scores of the bank items built by scripts/negl_bank_inputs.py (private dataset
casmi-w6-negl-bank: the negative spectra of every bank molecule, the truth plus same-formula decoys, later the fork's
own bank lists); ``bank-scores`` writes W5's external-scorer parquets (molecule_id, mkey, score) for
scripts/eval_bank_all.py --ext and a standalone report.

Commands::

    python scripts/make_negl.py notebook
    python scripts/make_negl.py push [--wait] [--fetch]
    python scripts/make_negl.py status | wait [--fetch] | fetch [--tag v1] | check [--tag v1]
    python scripts/make_negl.py bank-publish --message M | bank-notebook | bank-push [--wait] | bank-wait [--fetch]
    python scripts/make_negl.py bank-fetch [--tag v1] | bank-scores [--tag v1]

Private kernels, internet off, the fork's Docker image. Never submits. GPU lease per docs/AGENT_RULES.md.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

ROOT = kc.ENV_ROOT
sys.path.insert(0, str(ROOT / "src"))
OUT_DIR = ROOT / "dist" / "kaggle" / "negl"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
CELL_PY = ROOT / "scripts" / "negl_cell.py"
AGENT = "w6-negl"
CELL_ID = "w6-negl"
SWAP_CODE_SHA = "596f4f3d6b4ee64b"          # casmi26-0527-swap v1 as pushed 2026-12-07 14:17 UTC
CKPTS = {   # file -> (kernel source, sha256); downloaded and compared with the stock ckpt/glacier.pt on 12-07
    "glacier_posneg_fold0.pt": ("hukumjailer/casmi26-glacier-posneg-fold0",
                                "c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528"),
}
ARM = {"slug": "casmi26-0527-swap-negl", "title": "CASMI26 0527 swap negl", "minutes": 75}
BANK = {"slug": "w6-negl-bank-cpu", "title": "W6 negl bank cpu", "dataset": "casmi-w6-negl-bank",
        "budget_s": 6 * 3600.0}
BANK_IN = ROOT / "data" / "processed" / "negl" / "bank_inputs"
BANK_OUT = ROOT / "data" / "processed" / "negl"
KEEP = re.compile(r"^(submission\.csv|submission_pre_(c2probe|negl)\.csv|c2_real_dryrun\.csv|c2a_real_audit\.json|"
                  r"negl_(dryrun\.csv|audit\.json|scores\.json)|000-v66ag-proof\.json|"
                  r"negl_bank_[a-z0-9_]+\.json|negl_bank_work/[a-z0-9_]+/out\.json\.meta\.json)$")

CALL = r'''
NEGL = dict(NEGL_DEFAULTS, NEGL_CKPTS=__CKPTS__)
if NEGL['NEGL_MODE'] != 'off':
    try:
        _ng_run(NEGL, str(globals().get('ROOT', '/kaggle/working')))
    except Exception:
        _ng_tb.print_exc()
        if not (bool(_ng_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))):
            raise
        print('[negl] failed: submission.csv as the cells above left it', flush=True)
'''

BANK_CALL = r'''
from pathlib import Path as _ng_P
NEGL = dict(NEGL_DEFAULTS, NEGL_CKPTS=__CKPTS__)
_ng_items_p = sorted(_ng_P('/kaggle/input').rglob('negl_items.json'), key=lambda p: len(str(p)))
assert _ng_items_p, 'casmi-w6-negl-bank not mounted'
_ng_bank(NEGL, str(_ng_items_p[0]), '/kaggle/working', budget_s=__BUDGET__)
'''


def _ckpt_map() -> dict:
    return {f: sha for f, (_, sha) in CKPTS.items()}


def cell_source() -> str:
    src = CELL_PY.read_text(encoding="utf-8")
    assert "\u2014" not in src
    return src.rstrip("\n") + "\n\n" + CALL.replace("__CKPTS__", repr(_ckpt_map())).strip("\n") + "\n"


def bank_source() -> str:
    src = CELL_PY.read_text(encoding="utf-8")
    return (src.rstrip("\n") + "\n\n" + BANK_CALL.replace("__CKPTS__", repr(_ckpt_map()))
            .replace("__BUDGET__", repr(BANK["budget_s"])).strip("\n") + "\n")


# --- notebooks -------------------------------------------------------------------------------------------------

def build() -> dict:
    import make_rrf as mr
    import make_swap as ms
    nb = ms.build("swap")
    assert mr.code_sha(nb)[:16] == SWAP_CODE_SHA, mr.code_sha(nb)[:16]
    ids = [c.get("id") for c in nb["cells"]]
    at = ids.index(ms.SWAP_CELL_ID) + 1
    assert at == len(nb["cells"]) - 1 and "000-v66ag-proof.json" in mr._src(nb["cells"][at]), "proof cell not last"
    nb["cells"].insert(at, mr._code(cell_source(), CELL_ID))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(mr._src(c), c.get("id", "?"), "exec")
    nb["metadata"]["negl"] = {"cell_index": at, "after": ms.SWAP_CELL_ID, "swap_code_sha256_16": SWAP_CODE_SHA,
                              "ckpts": {f: {"kernel": k, "sha256": s} for f, (k, s) in CKPTS.items()},
                              "cell_py": "scripts/negl_cell.py", "git": mr._git_commit()}
    return nb


def bank_build() -> dict:
    import make_rrf as mr
    return {"cells": [mr._code(bank_source(), "w6-negl-bank")], "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


def _write(nb: dict, name: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{name}.ipynb"
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {p.relative_to(ROOT)}: {len(nb['cells'])} cells ({p.stat().st_size / 1e6:.2f} MB)")
    return p


# --- Kaggle ----------------------------------------------------------------------------------------------------

def _fork_meta() -> dict:
    import make_rrf as mr
    return mr.fork_notebook()[1]


def _body(slug: str, title: str, nb: dict, gpu: bool, datasets: list[str], kernels: list[str], comps: list) -> dict:
    meta = _fork_meta()
    assert title.lower().replace(" ", "-") == slug
    body = {"slug": f"{kc.owner(None)}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": gpu, "enableTpu": False, "enableInternet": False,
            "datasetDataSources": datasets, "competitionDataSources": comps, "kernelDataSources": kernels,
            "modelDataSources": [], "categoryIds": []}
    if gpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _save(body: dict) -> dict:
    d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
    problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources", "invalidCompetitionSources",
                                       "invalidKernelSources") if d.get(k)}
    if problems:
        kc.die(f"SaveKernel: {problems}")
    own, slug = body["slug"].split("/")
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} {d.get('url', '')}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": slug, "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU {pm.get('enableGpu')} "
               f"{pm.get('machineShape')}, {len(pm.get('datasetDataSources') or [])} datasets, kernels {pm.get('kernelDataSources')}")
        assert pm.get("isPrivate") is True, "kernel is not private"
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    return d


def _lease(slug: str, minutes: int) -> None:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {minutes}\n")


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def _slot_free() -> bool:
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gpu_slots.py"), "--free"], capture_output=True, text=True)
    kc.say("  gpu_slots: " + (r.stdout.strip().splitlines() or ["?"])[-1])
    return r.returncode == 0


def push(a: argparse.Namespace) -> int:
    import make_rrf as mr
    nb = build()
    _write(nb, ARM["slug"])
    meta = _fork_meta()
    kernels = list(meta.get("kernelDataSources") or []) + sorted({k for k, _ in CKPTS.values()})
    body = _body(ARM["slug"], ARM["title"], nb, True, list(meta["datasetDataSources"]), kernels,
                 list(meta["competitionDataSources"]))
    t0 = time.time()
    while not _slot_free():
        if time.time() - t0 > a.max_wait_s:
            kc.die("no free GPU slot")
        time.sleep(max(180.0, a.poll_s))
    _lease(ARM["slug"], ARM["minutes"])
    try:
        d = _save(body)
    except BaseException:
        _unlease(ARM["slug"])
        raise
    kc.say(f"  code sha256 {mr.code_sha(nb)[:16]}")
    if not a.wait:
        return 0
    st = wait(ARM["slug"], a.poll_s, lease=True)
    if a.fetch and st == "COMPLETE":
        return check(fetch(ARM["slug"], f"v{d.get('versionNumber')}"))
    return 0 if st == "COMPLETE" else 1


def wait(slug: str, poll_s: float = 180.0, timeout_s: float = 10 * 3600.0, lease: bool = False) -> str:
    own = kc.owner(None)
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  {own}/{slug}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if lease:
                _unlease(slug)
            return st
        if time.time() - t0 > timeout_s:
            return st
        time.sleep(max(180.0, poll_s))


def fetch(slug: str, tag: str) -> Path:
    import requests
    own = kc.owner(None)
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
                    out = dest / name
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[negl", "[c2a]")):
            kc.say("  " + line[:1500])
    return dest


def _lists(p: Path) -> dict[str, list[str]]:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(s).split(";") if t] for m, s in zip(df.molecule_id, df.smiles)}


def validate(p: Path) -> list[str]:
    """400 rows, ids = sample_submission (same order), 1-25 non-empty SMILES per row, no NaN."""
    import pandas as pd
    probs = []
    df = pd.read_csv(p, dtype=str)
    ss = pd.read_csv(ROOT / "data" / "raw" / "sample_submission.csv", dtype=str)
    if list(df.columns) != ["molecule_id", "smiles"]:
        return [f"columns {list(df.columns)}"]
    if df.isna().any().any():
        probs.append(f"{int(df.isna().sum().sum())} NaN cells")
    if len(df) != 400 or len(df) != len(ss):
        probs.append(f"{len(df)} rows")
    if list(df.molecule_id) != list(ss.molecule_id):
        probs.append("molecule_id differs from the sample submission (set or order)")
    n_g = df.smiles.fillna("").map(lambda x: len([t for t in x.split(";") if t]))
    n_raw = df.smiles.fillna("").map(lambda x: len(x.split(";")))
    if not n_g.between(1, 25).all() or (n_g != n_raw).any():
        probs.append(f"guesses outside 1..25 or empty entries (min {n_g.min()}, max {n_g.max()})")
    return probs


def check(dest: Path) -> int:
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    probs = validate(sub)
    ok = not probs
    kc.say(f"submission.csv: {'OK' if ok else 'FAIL ' + '; '.join(probs)}")
    cur = _lists(sub)
    dry = dest / "negl_dryrun.csv"
    if dry.is_file():
        pd_ = validate(dry)
        x = _lists(dry)
        changed = [m for m in cur if x.get(m) != cur[m]]
        same_ms = all(collections.Counter(x[m]) == collections.Counter(cur[m]) for m in changed)
        r1 = [m for m in changed if x[m][0] != cur[m][0]]
        kc.say(f"negl_dryrun.csv: {'OK' if not pd_ else 'FAIL ' + '; '.join(pd_)}; {len(changed)} lists differ from "
               f"submission.csv ({len(r1)} at rank 1), multisets kept: {same_ms}")
        ok &= not pd_ and same_ms
    else:
        kc.say("no negl_dryrun.csv (the cell aborted before scoring: see negl_audit.json)")
    au_p = dest / "negl_audit.json"
    if au_p.is_file():
        au = json.loads(au_p.read_text())
        sc = au.get("scoring") or {}
        kc.say(f"negl_audit: rerun {au.get('rerun')}, neg_only {au.get('neg_only')}, dual {au.get('dual')}, targets "
               f"{au.get('targets')}, to_score {au.get('to_score')}, scored mols {sc.get('mols_scored')} cands "
               f"{sc.get('cands_scored')}, ckpts {json.dumps(sc.get('ckpts'), default=str)[:600]}, apply {au.get('apply')}, "
               f"probe {au.get('probe_apply')}, changed {au.get('changed')}, reason {au.get('reason')!r}")
    else:
        kc.say("FAIL: no negl_audit.json")
        ok = False
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


# --- bank ------------------------------------------------------------------------------------------------------

def bank_push(a: argparse.Namespace) -> int:
    nb = bank_build()
    _write(nb, BANK["slug"])
    own = kc.owner(None)
    datasets = [f"{own}/{BANK['dataset']}", "ahmedberatozer/casmi26-glacier", "ahmedberatozer/casmi26-iceberg",
                "metric/rdkit-2026-3-3-wheel"]
    kernels = sorted({k for k, _ in CKPTS.values()})
    gpu = bool(a.gpu)
    if gpu:
        while not _slot_free():
            time.sleep(max(180.0, a.poll_s))
        _lease(BANK["slug"], 45)
    body = _body(BANK["slug"], BANK["title"], nb, gpu, datasets, kernels, [])
    d = _save(body)
    if not a.wait:
        return 0
    st = wait(BANK["slug"], a.poll_s, lease=gpu)
    if st == "COMPLETE":
        fetch(BANK["slug"], f"v{d.get('versionNumber')}")
    return 0 if st == "COMPLETE" else 1


def bank_publish(message: str) -> int:
    """New version of the private bank-items dataset (after ``negl_bank_inputs.py [--lists ...]``)."""
    import subprocess
    cmd = [sys.executable, str(ROOT / "scripts" / "kaggle_publish.py"), "--name", BANK["dataset"],
           "--src", str(BANK_IN / "negl_items.json"), "--src", str(BANK_IN / "negl_items_manifest.json"), "--message", message]
    return subprocess.run(cmd).returncode


def _mrr(rank: float) -> float:
    return 1.0 / rank if rank <= 25 else 0.0


def bank_scores(tag: str) -> int:
    """Fetched raw outputs -> W5 external-scorer parquets + a standalone report (GL rank of the truth among the items'
    candidates; ties count against the truth)."""
    import pandas as pd
    src = FETCH_DIR / f"{BANK['slug']}_{tag}"
    cands = pd.read_parquet(BANK_IN / "cands.parquet")
    cands["mid"] = cands.bank + ":" + cands.molecule_id
    rows = []
    for f in sorted(src.glob("negl_bank_glacier_*.json")):
        ck = f.stem.replace("negl_bank_", "")
        raw = json.loads(f.read_text())
        for mid, d in raw.items():
            for smi, v in (d or {}).items():
                if v is not None and math.isfinite(float(v)):
                    rows.append((mid, smi, ck, float(v)))
    if not rows:
        kc.die(f"no scores in {src}")
    sc = pd.DataFrame(rows, columns=["mid", "smiles", "ckpt", "score"])
    df = cands.merge(sc, on=["mid", "smiles"], how="inner")
    BANK_OUT.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["mid"]).to_parquet(BANK_OUT / "bank_gl_posneg_scores.parquet", index=False)
    rep = {"tag": tag, "rows": len(df), "ckpts": sorted(df.ckpt.unique())}
    for ck, g in df.groupby("ckpt"):
        fold = int(ck.split("fold")[-1]) if "fold" in ck else -9
        for bank, gb in g.groupby("bank"):
            w5 = gb.groupby(["molecule_id", "mkey"], as_index=False).score.max()
            w5.to_parquet(BANK_OUT / f"negl_{bank}_{ck}.parquet", index=False)
            honest = gb if bank == "bank" else gb[gb.fold == fold]
            if bank != "bank":
                hw = honest.groupby(["molecule_id", "mkey"], as_index=False).score.max()
                hw.to_parquet(BANK_OUT / f"negl_{bank}_{ck}_honest.parquet", index=False)
            for name, sub in (("all", gb), ("honest", honest)):
                res, pairs = collections.defaultdict(list), collections.Counter()
                for (mid, pol), gm in sub.groupby(["molecule_id", "polarity"]):
                    t = gm[gm.is_truth]
                    if t.empty:
                        continue
                    ts = t.score.max()
                    others = gm[~gm.is_truth].groupby("mkey").score.max()
                    sd = float(gm.groupby("mkey").score.max().std(ddof=0)) or 1.0
                    for o in others:                                # the cell's rank-1 gate as a pairwise call
                        d = ts - o
                        for thr in (0.02, 0.05, 0.10):
                            if abs(d) >= thr and abs(d) / sd >= 1.0:
                                pairs[(thr, d > 0)] += 1
                    r = 1 + int((others >= ts).sum())
                    rr = 1.0 / (1 + int((others > ts).sum()) + 0.5 * int((others == ts).sum()))
                    res[pol].append((r, len(others) + 1, rr))
                    res["all"].append((r, len(others) + 1, rr))
                rep[f"{ck}/{bank}/{name}"] = {k: dict(n=len(v), mrr=round(sum(_mrr(x[0]) for x in v) / len(v), 4),
                                                       top1=round(sum(x[0] == 1 for x in v) / len(v), 4),
                                                       rand_mrr=round(sum(sum(1.0 / i for i in range(1, min(n, 25) + 1)) / n
                                                                          for _, n, _ in v) / len(v), 4),
                                                       med_cands=sorted(n for _, n, _ in v)[len(v) // 2])
                                              for k, v in res.items() if v}
                rep[f"{ck}/{bank}/{name}"]["gate_pairs"] = {
                    f"d>={thr}&z>=1": dict(n=pairs[(thr, True)] + pairs[(thr, False)],
                                           truth_higher=round(pairs[(thr, True)] / max(1, pairs[(thr, True)] + pairs[(thr, False)]), 4))
                    for thr in (0.02, 0.05, 0.10)}
    (BANK_OUT / "bank_gl_posneg_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["notebook", "push", "status", "wait", "fetch", "check", "bank-notebook", "bank-push",
                                   "bank-status", "bank-wait", "bank-fetch", "bank-scores", "bank-publish"])
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--gpu", action="store_true", help="bank-push: on a GPU (lease); default CPU")
    p.add_argument("--tag", default="v1")
    p.add_argument("--message", default="W6 negl bank items")
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--max-wait-s", type=float, default=6 * 3600.0)
    a = p.parse_args(argv)
    a.poll_s = max(180.0, a.poll_s)
    if a.cmd == "notebook":
        _write(build(), ARM["slug"])
        return 0
    if a.cmd == "push":
        return push(a)
    if a.cmd in ("status", "bank-status"):
        slug = ARM["slug"] if a.cmd == "status" else BANK["slug"]
        kc.say(f"{slug}: {kc.kernel_status(kc.owner(None), slug)}")
        return 0
    if a.cmd == "wait":
        st = wait(ARM["slug"], a.poll_s, lease=True)
        return check(fetch(ARM["slug"], a.tag)) if (a.fetch and st == "COMPLETE") else (0 if st == "COMPLETE" else 1)
    if a.cmd == "bank-wait":
        st = wait(BANK["slug"], a.poll_s)
        if st == "COMPLETE" and a.fetch:
            fetch(BANK["slug"], a.tag)
        return 0 if st == "COMPLETE" else 1
    if a.cmd == "fetch":
        return check(fetch(ARM["slug"], a.tag))
    if a.cmd == "check":
        return check(FETCH_DIR / f"{ARM['slug']}_{a.tag}")
    if a.cmd == "bank-notebook":
        _write(bank_build(), BANK["slug"])
        return 0
    if a.cmd == "bank-push":
        return bank_push(a)
    if a.cmd == "bank-fetch":
        fetch(BANK["slug"], a.tag)
        return 0
    if a.cmd == "bank-scores":
        return bank_scores(a.tag)
    if a.cmd == "bank-publish":
        return bank_publish(a.message)
    return 2


if __name__ == "__main__":
    sys.exit(main())
