"""G6 coverage map: where does the truth fall out of the 0.527 fork's candidate funnel?

Docs: docs/G6_COVERAGE.md. Data only: no kernel, no third-party code runs here. Inputs:
- the fork's bank runs (dist/kaggle/output/casmi26-0527-bank-v1_vcurrent, casmi26-0527-bank-np_v1): the final lists
  (bank_lists_final.csv), every stage snapshot, frozen_candidate_evidence.parquet, w4_lists.json, and the pre-cut
  channel files fetched once with `make_dreams_rescue.py fetch-extra` into <run>/w13extra (pc_lists.json = the
  PubChem channel's 25 per molecule; e004_candidate_inputs.json = prefusion / engine2 / pubchem / base_tail (Engine 1's
  top 60) / fusion_overflow; eng_lists.json; vt_lists.json; outsider_ours.parquet);
- the W13 window kernel output (w13_window_scores.parquet, w13_targets.parquet): every row of the fork's structure
  databases within 10 ppm (pool = train + COCONUT, PubChem tier + delta + growth) or 15 ppm (LOTUS / NPAtlas table) of
  the target neutral mass T or the offset-corrected Tc = T (1 - 1.5e-6);
- the bank truths (data/processed/bank, data/processed/bank_np/run222 for the 222 molecules bank-np ran).

Per molecule the truth is placed in one category (first match):
  A_noDB        not in PubChem or an NP database (bank truth flags): class-3-like
  in25          in the final top 25
  D_pc1-5       in the PubChem channel's top 5 (the only ranks the gated merge interleaves) but lost; split by the
                library shield (library_max >= 0.9: the merge leaves the list untouched and PubChem never enters)
  C_pc6-25      in the PubChem channel's 25 at ranks 6-25 only (not interleaved; outsider pool) and lost
  E_cut_late    in some other pre-cut list (Engine 1's top 60, engine 2's 40, prefusion, overflow, VT, outsiders)
  B_window_only in the database window but in no channel list (deep PubChem ranking loss)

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
TRUTH = {"v1": ROOT / "data" / "processed" / "bank" / "bank_truth.parquet",
         "np": ROOT / "data" / "processed" / "bank_np" / "run222" / "bank_truth.parquet"}
WIN = OUT / "w13-dreams-window-both_v1"
PPM, PPM_NP = 10.0, 15.0
LIB_SHIELD = 0.9          # frozen cell 43: lib_max >= LIB_TAU leaves the list untouched (no PubChem entry)
PC_SLOTS = 5              # frozen cell 43: the gated merge interleaves 5 PubChem-only candidates
FINAL = "bank_lists_final.csv"
CHANNELS = ("pre_rank", "eng_rank", "tail_rank", "ovf_rank", "vt_rank")
CATS = ("A_noDB", "in25", "D_pc1-5", "C_pc6-25", "E_cut_late", "B_window_only")


def _rank(lst, keymap, tk):
    for i, s in enumerate(lst or []):
        if keymap.get(s) == tk:
            return i + 1
    return None


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def category(r: dict) -> str:
    """Funnel category of one molecule (see the module docstring). Pure function of the row's fields."""
    if not r.get("in_db"):
        return "A_noDB"
    if np.isfinite(_num(r.get("final_rank"))):
        return "in25"
    pc = _num(r.get("pc_rank"))
    if np.isfinite(pc):
        return "D_pc1-5" if pc <= PC_SLOTS else "C_pc6-25"
    if isinstance(r.get("out_src"), str) or any(np.isfinite(_num(r.get(c))) for c in CHANNELS):
        return "E_cut_late"
    return "B_window_only"


# ------------------------------------------------------------------------------------------------- fork lists
def fork_side(bank: str) -> pd.DataFrame:
    import eval_bank_all as eba
    B = eba.load_bank(BANK_RUNS[bank], bank=bank, keep_ext_ref=True, truth=TRUTH[bank] if bank == "np" else None)
    fin = B.layers.get(FINAL) or B.lists
    ev = pd.read_parquet(BANK_RUNS[bank] / "frozen_candidate_evidence.parquet")
    ev["molecule_id"] = ev.molecule_id.astype(str)
    lm = ev.groupby("molecule_id").library_max.max().to_dict()
    evg = {m: g for m, g in ev.groupby("molecule_id")}
    rows = []
    for m in B.mids:
        tk = B.tkey.get(m)
        seen_layers = [nm for nm, lay in B.layers.items() if _rank(lay.get(m), B.key, tk)]
        ch = {}
        g = evg.get(m)
        if g is not None and tk is not None:
            hit = g[g.metric_key == tk]
            if len(hit):
                h = hit.iloc[0]
                ch = dict(ev_rank=int(h.baseline_rank), ev_main=int(h.main_rank), ev_pubchem=int(h.pubchem_rank),
                          ev_engine2=int(h.engine2_rank))
        rows.append(dict(molecule_id=m, tkey=tk, final_rank=_rank(fin.get(m), B.key, tk),
                         in_layers=bool(seen_layers), in_frozen25=tk in B.pool.get(m, set()),
                         lib_max=float(lm.get(m, 0.0)), group=B.group(m), all_pos=bool(B.all_pos.get(m)),
                         npq=m in B.npq, **ch))
    return pd.DataFrame(rows)


def channel_side(bank: str, df: pd.DataFrame) -> pd.DataFrame:
    """Truth ranks in the pre-cut channel lists (w13extra)."""
    from casmi.metric import mkeys
    x = BANK_RUNS[bank] / "w13extra"
    pc = json.loads((x / "pc_lists.json").read_text())
    e = json.loads((x / "e004_candidate_inputs.json").read_text())
    eng = json.loads((x / "eng_lists.json").read_text())
    vt = json.loads((x / "vt_lists.json").read_text())
    out = pd.read_parquet(x / "outsider_ours.parquet")
    out["molecule_id"] = out.molecule_id.astype(str)
    osrc = out.groupby(["molecule_id", "metric_key"]).source.apply(lambda s: ";".join(sorted(set(s)))).to_dict()

    def vts(m):
        v = vt.get(m) or {}
        return v.get("smiles", []) if isinstance(v, dict) else list(v)
    smi = set()
    for m in df.molecule_id:
        for blk in ("prefusion", "base_tail", "fusion_overflow"):
            smi.update(e[blk].get(m, []))
        smi.update(vts(m))
    smi = sorted(s for s in smi if isinstance(s, str) and s)
    km = dict(zip(smi, mkeys(smi, n_jobs=3)))

    def rk(keys, tk):
        return keys.index(tk) + 1 if tk in keys else None
    rows = []
    for m, tk in zip(df.molecule_id, df.tkey):
        p = pc.get(m) or {}
        rows.append(dict(molecule_id=m, pc_rank=rk(p.get("pc_keys", []), tk), pc_S=p.get("S"),
                         eng_rank=rk((eng.get(m) or {}).get("keys", []), tk),
                         pre_rank=rk([km.get(s) for s in e["prefusion"].get(m, [])], tk),
                         tail_rank=rk([km.get(s) for s in e["base_tail"].get(m, [])], tk),
                         ovf_rank=rk([km.get(s) for s in e["fusion_overflow"].get(m, [])], tk),
                         vt_rank=rk([km.get(s) for s in vts(m)], tk), out_src=osrc.get((m, tk))))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------- DB window
def window_side(bank: str, truth: pd.DataFrame) -> pd.DataFrame:
    import pyarrow.parquet as pq
    tg = pd.read_parquet(WIN / "w13_targets.parquet")
    tg = tg[tg.bank == bank].set_index("molecule_id")
    t = pq.read_table(WIN / "w13_window_scores.parquet",
                      columns=["molecule_id", "smiles", "mkey", "src", "np_bits", "ppm_u", "ppm_c", "bank"],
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
        ok = m in tg.index
        T = float(tg["T"][m]) if ok else np.nan
        Tc = float(tg["Tc"][m]) if ok else np.nan
        d = dict(molecule_id=m, T=T, truth_ppm_u=(float(r.mono_mass) - T) / T * 1e6,
                 truth_ppm_c=(float(r.mono_mass) - Tc) / Tc * 1e6,
                 n_window=0, n_pubchem=int(tg["n_pubchem"][m]) if ok else 0,
                 n_pool=int(tg["n_pool"][m]) if ok else 0, win_src=0, win_npb=0, win_how=None)
        g = grp.get(m)
        if g is not None:
            d["n_window"] = len(g)
            hit = g[g.mkey.isin(keys)]
            if len(hit):
                d.update(win_src=int(np.bitwise_or.reduce(hit.src.to_numpy())),
                         win_npb=int(np.bitwise_or.reduce(hit.np_bits.astype(int).to_numpy())), win_how="dbkey")
        rows.append(d)
    df = pd.DataFrame(rows)
    return metric_key_rescan(df, grp, truth)


def metric_key_rescan(df: pd.DataFrame, grp: dict, truth: pd.DataFrame) -> pd.DataFrame:
    """Truths not found by database key: a same-formula window row whose metric key (stereo off, canonical tautomer,
    InChIKey14) equals the truth's (drawing / tautomer / charge-form differences)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from casmi.metric import mkeys
    RDLogger.DisableLog("rdApp.*")
    tf = dict(zip(truth.molecule_id.astype(str), truth.formula))
    tk = dict(zip(truth.molecule_id.astype(str), truth.ik14))
    for i, r in df[df.win_how.isna() & (df.n_window > 0)].iterrows():
        g = grp[r.molecule_id]
        form = [CalcMolFormula(m) if m is not None else None for m in map(Chem.MolFromSmiles, g.smiles.astype(str))]
        same = g[np.asarray([f == tf[r.molecule_id] for f in form])]
        if not len(same):
            continue
        for s, k, src, nb in zip(same.smiles, mkeys(list(same.smiles.astype(str)), n_jobs=3), same.src, same.np_bits):
            if k == tk[r.molecule_id]:
                df.loc[i, ["win_src", "win_npb", "win_how"]] = [int(src), int(nb), "mkey"]
                break
    return df


# ------------------------------------------------------------------------------------------------- tables
def level_table(df: pd.DataFrame) -> list[dict]:
    n = len(df)
    lv = [("in PubChem or an NP database", df.in_db),
          ("truth mass within 10 ppm of T or Tc", (df.truth_ppm_u.abs() <= PPM) | (df.truth_ppm_c.abs() <= PPM)),
          ("truth row in the fork's DB window", df.win_src > 0),
          ("... via the PubChem tier / delta / growth", (df.win_src & 28) > 0),
          ("... via the pool (train + COCONUT)", (df.win_src & 1) > 0),
          ("in the PubChem channel's 25", df.pc_rank.notna()),
          ("in the PubChem channel's top 5", df.pc_rank <= PC_SLOTS),
          ("in Engine 1's top 60 (base_tail)", df.tail_rank.notna()),
          ("in any pre-cut list", df.cat != "B_window_only"),
          ("in the final top 25", df.final_rank.notna()),
          ("rank 1", df.final_rank == 1)]
    return [dict(level=a, n=int(b.sum()), share=round(float(b.sum()) / n, 4)) for a, b in lv]


def cat_table(df: pd.DataFrame) -> dict:
    out = {}
    strata = [("all", df), ("npq", df[df.npq]), ("weak", df[df.group == "weak"]), ("nonweak", df[df.group == "nonweak"]),
              ("lib", df[df.group == "lib"]), ("pos_only", df[df.all_pos]), ("has_neg", df[~df.all_pos])]
    for nm, g in strata:
        vc = g.cat.value_counts()
        out[nm] = dict(n=len(g), mrr=round(float(g.mrr.mean()), 4) if len(g) else None,
                       **{c: int(vc.get(c, 0)) for c in CATS},
                       D_shield=int(((g.cat == "D_pc1-5") & (g.lib_max >= LIB_SHIELD)).sum()))
    return out


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for bank in ("v1", "np"):
        fork = fork_side(bank)
        truth = pd.read_parquet(TRUTH[bank])
        truth["molecule_id"] = truth.molecule_id.astype(str)
        truth = truth[truth.molecule_id.isin(set(fork.molecule_id))]
        df = (fork.merge(channel_side(bank, fork), on="molecule_id")
              .merge(window_side(bank, truth), on="molecule_id")
              .merge(truth[["molecule_id", "formula", "mono_mass", "in_pubchem", "in_np", "np_score"]], on="molecule_id"))
        for c in ("pc_rank", "eng_rank", "pre_rank", "tail_rank", "ovf_rank", "vt_rank", "final_rank"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df["in_db"] = df.in_pubchem.astype(bool) | df.in_np.astype(bool)
        df["mrr"] = [1.0 / r if np.isfinite(r) else 0.0 for r in df.final_rank]
        df["cat"] = [category(r) for r in df.to_dict("records")]
        df.to_parquet(out / f"g6_funnel_{bank}.parquet", index=False)
        pc_hist = df.pc_rank.value_counts().sort_index()
        res[bank] = dict(n=len(df), mrr=round(float(df.mrr.mean()), 4), levels=level_table(df), categories=cat_table(df),
                         pc_rank_hist={int(k): int(v) for k, v in pc_hist.items()},
                         truth_abs_ppm_T=dict(zip(("p50", "p95", "p99", "max"),
                                                  np.round(np.nanpercentile(df.truth_ppm_u.abs(), [50, 95, 99, 100]), 2).tolist())),
                         truth_abs_ppm_Tc=dict(zip(("p50", "p95", "p99", "max"),
                                                   np.round(np.nanpercentile(df.truth_ppm_c.abs(), [50, 95, 99, 100]), 2).tolist())),
                         window_found_by=df.win_how.value_counts(dropna=False).rename(str).to_dict(),
                         n_pubchem_median=float(df.n_pubchem.median()), n_pool_median=float(df.n_pool.median()))
        print(f"== bank {bank} (n {len(df)}, final MRR {df.mrr.mean():.4f})")
        print(pd.DataFrame(res[bank]["levels"]).to_string(index=False))
        print(pd.DataFrame(res[bank]["categories"]).T.to_string())
    (out / "g6_levels.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", type=Path, default=ROOT / "data" / "processed" / "g6")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
