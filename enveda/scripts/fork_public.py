"""Fork a public competition notebook into a PRIVATE kernel under our account, unchanged.

Track A tooling (docs/ROADMAP.md 4.3): the best public notebook is our benchmark and fallback.
The fork keeps the original's code byte-identical and the same settings (datasets, kernel
sources, competition data, GPU machine shape, internet off, Docker image digest).

    python scripts/fork_public.py push --src kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12 \
        --slug casmi26-kozykappa-0527-fork [--wait --fetch]
    python scripts/fork_public.py status --slug casmi26-kozykappa-0527-fork
    python scripts/fork_public.py fetch --slug casmi26-kozykappa-0527-fork

The pulled source and metadata are saved under data/external/kaggle_notebooks/ (untrusted
third-party code: it only ever runs on Kaggle, never locally). Submission is left to
scripts/kaggle_submit.py (pacing rules).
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

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "data" / "external" / "kaggle_notebooks"
OUT_DIR = ROOT / "dist" / "kaggle" / "output"


def code_sha(nb: dict) -> str:
    h = hashlib.sha256()
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            src = c.get("source", "")
            h.update(("".join(src) if isinstance(src, list) else src).encode())
    return h.hexdigest()


def pull(src: str) -> tuple[dict, dict]:
    user, slug = src.split("/")
    d = kc.get_v1("kernels/pull", {"userName": user, "kernelSlug": slug})
    meta, nb = d["metadata"], json.loads(d["blob"]["source"])
    NB_DIR.mkdir(parents=True, exist_ok=True)
    (NB_DIR / f"{user}__{slug}.ipynb").write_text(json.dumps(nb))
    (NB_DIR / f"{user}__{slug}.meta.json").write_text(json.dumps(meta, indent=1))
    return meta, nb


def push(a: argparse.Namespace) -> None:
    meta, nb = pull(a.src)
    own = kc.owner()
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
    body = {"slug": f"{own}/{a.slug}", "newTitle": a.title or f"{a.slug}",
            "text": json.dumps(nb), "language": "python", "kernelType": "notebook",
            "isPrivate": True, "enableGpu": bool(meta.get("enableGpu")), "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta.get("datasetDataSources") or []),
            "competitionDataSources": list(meta.get("competitionDataSources") or [kc.COMPETITION]),
            "kernelDataSources": list(meta.get("kernelDataSources") or []),
            "modelDataSources": list(meta.get("modelDataSources") or []), "categoryIds": [],
            "machineShape": meta.get("machineShape") or ("NvidiaTeslaT4" if meta.get("enableGpu") else None)}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    body = {k: v for k, v in body.items() if v is not None}
    t0 = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        if problems and "session count" in str(problems.get("error", "")).lower() \
                and time.time() - t0 < a.retry_s:
            kc.say(f"  {problems['error']} - retry in 120 s")
            time.sleep(120)
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    kc.say(f"forked {a.src} (author version {meta.get('currentVersionNumber')}, code sha256 "
           f"{code_sha(nb)[:16]}) -> {d.get('ref')} version {d.get('versionNumber')}")
    kc.say(f"  {len(body['datasetDataSources'])} datasets, kernel sources {body['kernelDataSources']}, "
           f"GPU {body.get('enableGpu')} {body.get('machineShape')}, docker {'pinned' if 'dockerImage' in body else 'default'}")
    if a.wait:
        wait(a)


def wait(a: argparse.Namespace) -> None:
    own = kc.owner()
    st = kc.wait_kernel(own, a.slug)
    kc.say(f"kernel {own}/{a.slug}: {st}")
    if a.fetch:
        fetch(a)


def fetch(a: argparse.Namespace) -> None:
    own = kc.owner()
    dest = OUT_DIR / a.slug
    kc.kernel_output(own, a.slug, dest)
    sub = dest / "submission.csv"
    if not sub.exists():
        kc.die(f"no submission.csv in {dest}")
    import pandas as pd
    df = pd.read_csv(sub)
    n = df["smiles"].fillna("").str.split(";").str.len()
    kc.say(f"submission.csv: {len(df)} rows, {df['molecule_id'].nunique()} ids, guesses min {n.min()} max {n.max()}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("push", "status", "wait", "fetch"))
    p.add_argument("--src", help="public kernel ref owner/slug")
    p.add_argument("--slug", required=True, help="our private kernel slug")
    p.add_argument("--title")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--retry-s", type=float, default=3600)
    a = p.parse_args()
    if a.cmd == "push":
        if not a.src:
            kc.die("--src is required for push")
        push(a)
    elif a.cmd == "status":
        kc.say(str(kc.kernel_status(kc.owner(), a.slug)))
    elif a.cmd == "wait":
        wait(a)
    else:
        fetch(a)


if __name__ == "__main__":
    main()
