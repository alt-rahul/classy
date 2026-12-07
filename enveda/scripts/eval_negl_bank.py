"""W6 NEG-GL offline judge: the cell's own ``_ng_apply`` (scripts/negl_cell.py) on a fetched fork bank run.

Reads the bank output with scripts/eval_bank_all.load_bank (the fork's final lists, the four jnliang score dicts
from w4_scores.json, library_max, truth) and GLACIER-PosNeg scores of the list candidates
(data/processed/negl/bank_gl_posneg_scores.parquet from ``make_negl.py bank-scores``; looked up by metric key, so
the bank items must have been built with ``negl_bank_inputs.py --lists`` from this run's lists). Applies the cell
exactly as the rerun would (scope: negative-only lists, library_max < 0.825; optionally dual lists too) over a grid
of NEGL_LAM and the rank-1 gate, and reports per setting: MRR@25 delta against the fork's lists (paired bootstrap 90%
interval), lists changed, rank-1 changes with truths gained / lost, and the GL coverage of the scope.

    python scripts/eval_negl_bank.py dist/kaggle/output/casmi26-0527-bank-v1_v1 [--scope neg|negdual] [--json out.json]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from casmi import paths  # noqa: E402

GL_SCORES = paths.PROCESSED / "negl" / "bank_gl_posneg_scores.parquet"
NEURAL = ("v10", "v9", "cp", "v11")          # = the cell's _NG_NEURAL (_v10_out, _v9_out, _cp_out, _v11_out)
GRID = [dict(NEGL_LAM=lam, NEGL_R1=r1) for lam in (0.5, 1.0, 1.5) for r1 in (False, True)]


def _cell():
    spec = importlib.util.spec_from_file_location("negl_cell_eval", ROOT / "scripts" / "negl_cell.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gl_by_key(path: Path, bank: str, ckpt: str | None = None) -> dict[str, dict[str, float]]:
    df = pd.read_parquet(path)
    df = df[df.bank == ("banknp" if bank == "np" else "bank")]
    if ckpt:
        df = df[df.ckpt == ckpt]
    g = df.groupby(["molecule_id", "mkey"]).score.mean()       # mean over checkpoints, as the cell
    out: dict[str, dict[str, float]] = {}
    for (m, k), v in g.items():
        out.setdefault(str(m), {})[str(k)] = float(v)
    return out


def run(d: Path, scope: str = "neg", gl_path: Path = GL_SCORES, n_boot: int = 5000, truth=None, test=None,
        keyfn=None) -> dict:
    import eval_bank_all as eba
    N = _cell()
    B = eba.load_bank(d, truth=truth, test=test, keyfn=keyfn)
    tst = pd.read_parquet(B.test_path, columns=["molecule_id", "ionization_mode"])
    neg = tst.assign(n=tst.ionization_mode.astype(str).str.lower().eq("negative")).groupby("molecule_id").n.agg(["all", "any"])
    neg_only = {str(m) for m, a in neg["all"].items() if a}
    anyneg = {str(m) for m, a in neg["any"].items() if a}
    pool = neg_only if scope == "neg" else anyneg
    targets = [m for m in B.mids if m in pool and B.lm.get(m, 0.0) < N.NEGL_DEFAULTS["NEGL_LIB_GUARD"]
               and len(B.lists.get(m) or []) >= 2]
    glk = gl_by_key(gl_path, B.bank)
    gl = {m: {s: glk.get(m, {}).get(B.key.get(s)) for s in B.lists[m][:25]} for m in targets}
    gl = {m: {s: v for s, v in d_.items() if v is not None} for m, d_ in gl.items()}
    N4 = [B.scores.get(n) or {} for n in NEURAL]
    formula = lambda s: B.form.get(s)
    key = lambda s: B.key.get(s)
    base_rr = np.array([eba.rr(B, B.lists[m], m) for m in targets])
    rep = {"dir": str(d), "bank": B.bank, "scope": scope, "targets": len(targets),
           "gl_covered": sum(1 for m in targets if len(gl.get(m) or {}) >= 2),
           "gl_cands": sum(len(gl.get(m) or {}) for m in targets),
           "base_mrr_scope": round(float(base_rr.mean()), 4) if len(targets) else None,
           "base_top1_scope": round(float((base_rr == 1.0).mean()), 4) if len(targets) else None, "arms": {}}
    for cfg in GRID:
        c = dict(N.NEGL_DEFAULTS, **cfg, NEGL_R1_CAP=10 ** 6)
        new, fired, st = N._ng_apply(B.lists, targets, gl, N4, formula, key, c)
        rr = np.array([eba.rr(B, new.get(m, B.lists[m]), m) for m in targets])
        diff = rr - base_rr
        lo, hi = eba.boot_ci(diff, n_boot) if len(diff) else (0.0, 0.0)
        gained = sum(1 for m, a, b in zip(targets, base_rr, rr) if b == 1.0 and a < 1.0)
        lost = sum(1 for m, a, b in zip(targets, base_rr, rr) if a == 1.0 and b < 1.0)
        name = f"lam{cfg['NEGL_LAM']}" + ("_r1" if cfg["NEGL_R1"] else "")
        rep["arms"][name] = dict(delta_mrr_scope=round(float(diff.mean()), 4) if len(diff) else 0.0,
                                 delta_mrr_bank=round(float(diff.sum()) / max(1, len(B.mids)), 5),
                                 ci90=[round(lo, 4), round(hi, 4)], changed=len(new), r1_fired=len(fired),
                                 r1_gained=gained, r1_lost=lost, stats=st)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--scope", choices=["neg", "negdual"], default="neg")
    ap.add_argument("--gl", default=str(GL_SCORES))
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    rep = run(Path(a.dir), a.scope, Path(a.gl))
    txt = json.dumps(rep, indent=1, default=str)
    print(txt)
    if a.json:
        Path(a.json).write_text(txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
