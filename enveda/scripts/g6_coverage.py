"""G6 coverage map: where does the truth fall out of the 0.527 fork's candidate funnel?

Data only (no kernel, no third-party code). Inputs:
- the fork's bank runs (scripts/make_rrf_bank.py / make_bank_np.py outputs): bank_lists_final.csv and every stage
  snapshot, frozen_candidate_evidence.parquet (the frozen base's top 25 with its sub-channel ranks), w4_lists.json;
- the W13 window kernel output (w13_window_scores.parquet, w13_targets.parquet: every structure-database row of the
  fork's databases within 10 ppm (pool, PubChem tier + delta + growth) or 15 ppm (LOTUS / NPAtlas knowledge table) of
  the target neutral mass, for bank v1 and bank np);
- the bank truths (data/processed/bank, data/processed/bank_np).

Funnel levels per molecule (truth matched on the metric key; window rows on the database InChIKey14, then on the
metric key of same-formula rows for the remainder):
  L0 in_db       truth in PubChem or an NP database (bank truth flags)
  L1 mass        truth's exact mass within 10 ppm of the fork's target (T or the offset-corrected Tc)
  L2 window      truth row present in the fork's DB window (by source: pool, PubChem tier, delta, growth, NP table)
  L3 seen        truth in any list the fork produced (every stage snapshot, the scorers' top 25, frozen evidence)
  L4 final25     truth in the final top 25 (bank_lists_final.csv)
  L5 rank1

    python scripts/g6_coverage.py run [--out data/processed/g6]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

OUT = ROOT / "dist" / "kaggle" / "output"
BANK_RUNS = {"v1": OUT / "casmi26-0527-bank-v1_vcurrent", "np": OUT / "casmi26-0527-bank-np_v1"}
WIN = OUT / "w13-dreams-window-both_v1"
PPM, PPM_NP = 10.0, 15.0
SRC_BITS = {"pool": 1, "np_table": 2, "pubchem": 4, "delta": 8, "growth": 16}
FINAL = "bank_lists_final.csv"


def _rank(lst, keymap, tk):
    for i, s in enumerate(lst or []):
        if keymap.get(s) == tk:
            return i + 1
    return None


def fork_side(bank: str) -> tuple[pd.DataFrame, object]:
    import eval_bank_all as eba
    B = eba.load_bank(BANK_RUNS[bank], bank=bank, keep_ext_ref=True)
    fin = B.layers.get(FINAL) or B.lists
    ev = pd.read_parquet(BANK_RUNS[bank] / "frozen_candidate_evidence.parquet")
    ev["molecule_id"] = ev.molecule_id.astype(str)
    evg = {m: g for m, g in ev.groupby("molecule_id")}
    rows = []
    for m in B.mids:
        tk = B.tkey.get(m)
        r_fin = _rank(fin.get(m), B.key, tk)
        r_base = _rank(B.lists.get(m), B.key, tk)
        seen_layers = [nm for nm, lay in B.layers.items() if _rank(lay.get(m), B.key, tk)]
        in_top25 = _rank(B.top25.get(m), B.key, tk) is not None
        in_pool = tk in B.pool.get(m, set())
        g = evg.get(m)
        ch = {}
        if g is not None and tk is not None:
            hit = g[g.metric_key == tk]
            if len(hit):
                h = hit.iloc[0]
                ch = dict(ev_rank=int(h.baseline_rank), ev_main=int(h.main_rank), ev_pubchem=int(h.pubchem_rank),
                          ev_engine2=int(h.engine2_rank), ev_prefusion=int(h.prefusion_rank))
        rows.append(dict(molecule_id=m, tkey=tk, final_rank=r_fin, base_rank=r_base,
                         seen=bool(seen_layers or in_top25 or in_pool or r_fin), n_layers_seen=len(seen_layers),
                         in_frozen25=in_pool, group=B.group(m), all_pos=B.all_pos.get(m), npq=m in B.npq, **ch))
    return pd.DataFrame(rows), B


def window_side(bank: str, truth: pd.DataFrame) -> pd.DataFrame:
    import pyarrow.parquet as pq
    tg = pd.read_parquet(WIN / "w13_targets.parquet")
    tg = tg[tg.bank == bank].set_index("molecule_id")
    t = pq.read_table(WIN / "w13_window_scores.parquet", columns=["molecule_id", "smiles", "mkey", "src", "np_bits",
                                                                  "ppm_u", "ppm_c", "bank"],
                      filters=[("bank", "==", bank)]).to_pandas()
    t["molecule_id"] = t.molecule_id.astype(str)
    t["src"] = t.src.astype(int)
    db = (t.src & 29) > 0
    t = t[(db & ((t.ppm_c.abs() <= PPM) | (t.ppm_u.abs() <= PPM)))
          | (~db & ((t.ppm_c.abs() <= PPM_NP) | (t.ppm_u.abs() <= PPM_NP)))]
    grp = {m: g for m, g in t.groupby("molecule_id")}
    rows = []
    for r in truth.itertuples():
        m = str(r.molecule_id)
        keys = {k for k in (r.ik14, getattr(r, "ik14_plain", None)) if isinstance(k, str)}
        T = float(tg["T"].get(m, np.nan)) if m in tg.index else np.nan
        Tc = float(tg.Tc.get(m, np.nan)) if m in tg.index else np.nan
        ppm_t = (float(r.mono_mass) - T) / T * 1e6 if np.isfinite(T) else np.nan
        ppm_tc = (float(r.mono_mass) - Tc) / Tc * 1e6 if np.isfinite(Tc) else np.nan
        g = grp.get(m)
        d = dict(molecule_id=m, T=T, truth_ppm_u=ppm_t, truth_ppm_c=ppm_tc, in_targets=m in tg.index,
                 n_window=0 if g is None else len(g),
                 n_pubchem=int(tg.n_pubchem.get(m, 0)) if m in tg.index else 0,
                 n_pool=int(tg.n_pool.get(m, 0)) if m in tg.index else 0,
                 win_src=0, win_npb=0, win_how=None, win_smiles=None)
        if g is not None:
            hit = g[g.mkey.isin(keys)]
            if len(hit):
                d.update(win_src=int(np.bitwise_or.reduce(hit.src.to_numpy())),
                         win_npb=int(np.bitwise_or.reduce(hit.np_bits.astype(int).to_numpy())), win_how="dbkey",
                         win_smiles=str(hit.smiles.iloc[0]))
        rows.append(d)
    df = pd.DataFrame(rows)
    return df, grp


def metric_key_rescan(df: pd.DataFrame, grp: dict, truth: pd.DataFrame) -> pd.DataFrame:
    """Truths not found by database key: look for a window row with the same formula whose metric key (stereo off,
    canonical tautomer, InChIKey14) equals the truth's (tautomer / drawing differences)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from casmi.metric import mkeys
    RDLogger.DisableLog("rdApp.*")
    tf = dict(zip(truth.molecule_id.astype(str), truth.formula))
    tk = dict(zip(truth.molecule_id.astype(str), truth.ik14))
    for i, r in df[(df.win_how.isna()) & (df.n_window > 0)].iterrows():
        g = grp[r.molecule_id]
        form = []
        for s in g.smiles.astype(str):
            m = Chem.MolFromSmiles(s)
            form.append(CalcMolFormula(m) if m is not None else None)
        same = g[np.asarray([f == tf[r.molecule_id] for f in form])]
        df.loc[i, "n_same_formula"] = len(same)
        if not len(same):
            continue
        ks = mkeys(list(same.smiles.astype(str)), n_jobs=3)
        for s, k, src, nb in zip(same.smiles.astype(str), ks, same.src, same.np_bits):
            if k == tk[r.molecule_id]:
                df.loc[i, ["win_src", "win_npb", "win_how", "win_smiles"]] = [int(src), int(nb), "mkey", s]
                break
    return df


def level_table(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    lv = [("L0 in PubChem or NP DB", df.in_db),
          ("L0a in PubChem", df.in_pubchem),
          ("L1 mass within 10 ppm of T or Tc", (df.truth_ppm_u.abs() <= PPM) | (df.truth_ppm_c.abs() <= PPM)),
          ("L1b mass within 5 ppm of T or Tc", (df.truth_ppm_u.abs() <= 5) | (df.truth_ppm_c.abs() <= 5)),
          ("L2 truth row in the fork's DB window", df.win_src > 0),
          ("L2p via PubChem tier / delta / growth", (df.win_src & 28) > 0),
          ("L2c via the pool (train + COCONUT)", (df.win_src & 1) > 0),
          ("L2n via the NP table only", df.win_src == 2),
          ("L3 seen in any fork list", df.seen),
          ("L4 in the final top 25", df.final_rank.notna()),
          ("L4a in the frozen base top 25", df.in_frozen25),
          ("L5 rank 1", df.final_rank == 1)]
    return pd.DataFrame([dict(level=a, n=int(b.sum()), share=float(b.sum()) / n) for a, b in lv])


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for bank in ("v1", "np"):
        fork, B = fork_side(bank)
        truth = pd.read_parquet(ROOT / "data" / "processed" / ("bank" if bank == "v1" else "bank_np") / "bank_truth.parquet")
        truth["molecule_id"] = truth.molecule_id.astype(str)
        truth = truth[truth.molecule_id.isin(set(fork.molecule_id))]
        win, grp = window_side(bank, truth)
        win = metric_key_rescan(win, grp, truth)
        df = fork.merge(win, on="molecule_id", how="left").merge(
            truth[["molecule_id", "formula", "mono_mass", "in_pubchem", "in_np", "np_score"]], on="molecule_id")
        df["in_db"] = df.in_pubchem.astype(bool) | df.in_np.astype(bool)
        df["mrr"] = [1.0 / r if r == r and r else 0.0 for r in df.final_rank]
        df.to_parquet(out / f"g6_funnel_{bank}.parquet", index=False)
        lt = level_table(df)
        res[bank] = dict(n=len(df), mrr=float(df.mrr.mean()), levels=lt.to_dict("records"))
        print(f"== bank {bank} (n {len(df)}, final MRR {df.mrr.mean():.4f})")
        print(lt.to_string(index=False))
    (out / "g6_levels.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", type=Path, default=ROOT / "data" / "processed" / "g6")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
