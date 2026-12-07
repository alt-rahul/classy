"""W7 libswap: new public MS/MS library rows, searched with the 0.527 fork's own ExtLib rules (docs/W7_LIBRARIES.md).

The cell (scripts/libswap_cell.py) repeats the fork's Stage 7 ExtLib search (cell 17: sqrt cosine, greedy 0.015 Da,
>= 4 matched peaks, precursor 10 ppm + 0.002 Da, same polarity, match mass within 15 ppm, skip when the frozen
library_max >= 0.90) over the union of the fork's Sources A + B and the PRIVATE dataset ``casmi26-libswap`` (built by
scripts/build_libswap.py: public rows of structures in neither train nor Source A / B). It acts only when the best
union match comes from the new rows: cos >= 0.80 puts the match at rank 1 (old rank 1 to rank 2), 0.72 to 0.80 is a
rank-2 hedge. Commit run: dry run (libswap_dryrun.csv); rerun: writes submission.csv atomically.

Composable (no side effects on import)::

    import make_swaplib
    nb = make_swaplib.add_libswap(nb)                       # inserted before the proof cell (or LAST); once only
    sources = make_swaplib.add_dataset(sources, owner)      # + "<owner>/casmi26-libswap" in datasetDataSources

This builder never pushes a kernel. Commands::

    python scripts/make_swaplib.py notebook [--base swap|fork]      # dist/kaggle/swaplib/casmi26-0527-swap-lib.ipynb
    python scripts/make_swaplib.py offline --comp DIR --sub CSV --libswap DIR --ab DIR [DIR ...] --work DIR
                                   [--evidence PARQUET] [--rerun]   # run the cell locally (tests, FP checks)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CELL_PATH = Path(__file__).resolve().with_name("libswap_cell.py")
CELL_ID = "w7-libswap"
DATASET_SLUG = "casmi26-libswap"
PROOF_MARK = "000-v66ag-proof.json"
SLUG = "casmi26-0527-swap-lib"


def cell_source() -> str:
    return CELL_PATH.read_text(encoding="utf-8")


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def add_libswap(nb: dict, at: int | None = None) -> dict:
    """Notebook JSON of the fork lineage -> a copy with the libswap cell inserted at ``at`` (default: right before the
    last code cell that writes the proof file, else LAST). Refuses a notebook that already has the cell."""
    out = json.loads(json.dumps(nb))
    if any(c.get("id") == CELL_ID for c in out["cells"]):
        raise ValueError("notebook already has the libswap cell")
    if at is None:
        proof = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and PROOF_MARK in _src(c)]
        at = proof[-1] if proof else len(out["cells"])
    cell = {"cell_type": "code", "execution_count": None, "id": CELL_ID, "metadata": {}, "outputs": [],
            "source": cell_source()}
    out["cells"].insert(at, cell)
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    out.setdefault("metadata", {})["libswap"] = {"cell_index": at, "cell_id": CELL_ID, "dataset": DATASET_SLUG,
                                                 "cell": "scripts/libswap_cell.py"}
    return out


def add_dataset(sources: list[str], owner: str) -> list[str]:
    ref = f"{owner}/{DATASET_SLUG}"
    return list(sources) + ([] if ref in sources else [ref])


def build(base: str = "swap") -> dict:
    import make_rrf as mr
    if base == "swap":
        import make_swap
        nb = make_swap.build("swap")
    else:
        nb, _ = mr.fork_notebook()
    return add_libswap(nb)


def write(base: str) -> Path:
    import kaggle_common as kc
    nb = build(base)
    out_dir = kc.ENV_ROOT / "dist" / "kaggle" / "swaplib"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{SLUG if base == 'swap' else 'casmi26-0527-lib'}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {path}: {len(nb['cells'])} cells, libswap cell at {nb['metadata']['libswap']['cell_index']}")
    return path


def run_offline(comp: Path, sub: Path, libswap: Path, ab: list[Path], work: Path, evidence: Path | None = None,
                rerun: bool = False, **cfg) -> dict:
    """Run the cell on local files: ``work`` gets submission.csv (copied from ``sub``) and the evidence parquet; the
    input root holds symlinks to the libswap dataset and the Source A / B directories. Returns LIBSWAP_STATE."""
    import shutil
    import time
    work.mkdir(parents=True, exist_ok=True)
    inp = work / "_input"
    if inp.exists():
        shutil.rmtree(inp)
    inp.mkdir()
    os.symlink(libswap.resolve(), inp / "libswap")
    for i, d in enumerate(ab):
        os.symlink(d.resolve(), inp / f"{i}_{d.name}")
    shutil.copy(sub, work / "submission.csv")
    ev = work / "frozen_candidate_evidence.parquet"
    if ev.exists():
        ev.unlink()
    if evidence is not None:
        shutil.copy(evidence, ev)
    g = {"__name__": "__libswap_offline__", "ROOT": str(work), "INPUT": str(inp), "COMP": str(comp),
         "IS_RERUN": bool(rerun), "NB_T0": time.time()}
    g.update(cfg)
    exec(compile(cell_source(), str(CELL_PATH), "exec"), g)
    return g["LIBSWAP_STATE"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "offline"))
    p.add_argument("--base", default="swap", choices=("swap", "fork"))
    p.add_argument("--comp", type=Path)
    p.add_argument("--sub", type=Path)
    p.add_argument("--libswap", type=Path)
    p.add_argument("--ab", type=Path, nargs="*", default=[])
    p.add_argument("--work", type=Path)
    p.add_argument("--evidence", type=Path)
    p.add_argument("--rerun", action="store_true")
    p.add_argument("--no-vs-ab", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "notebook":
        write(a.base)
        return 0
    cfg = {"LIBSWAP_VS_AB": False} if a.no_vs_ab else {}
    st = run_offline(a.comp, a.sub, a.libswap, a.ab, a.work, a.evidence, a.rerun, **cfg)
    print(json.dumps({k: v for k, v in st.items() if k != "hits"}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
