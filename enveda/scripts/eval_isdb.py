"""W9 kill test: ISDB-LOTUS in-silico spectra (CFM-ID 4) as a second candidate source.

For each labelled panel molecule: is the truth in ISDB at all, what is its ISDB rank by entropy similarity among the
ISDB structures in the precursor mass window (polarity matched), and is it missing from a typical candidate list
while inside the ISDB top 10 (the kill statistic; FABLE_GOLD_1207 lever 5, stop under 3 percent of molecules).

Panels (all local, CPU):
- np_tims: the 250 enveda-np-examples (validation NP-TIMS, condition C2 lists: truth's own library spectra masked);
- np_other: 3,000 NP molecules with spectra from other libraries (validation NP-OTHER, C2 lists);
- bank: the 400 out-of-train timsTOF molecules of data/processed/bank (mostly drug-like); list = b1_bank_v1.csv.

Lists ("typical candidate list" proxies, per-molecule truth-in-top-25 from stored validation results):
r8final (our best own pipeline), b1_library_prior, b0_npdb_prior (prior only). The 0.527 fork's own bank run does
not exist yet, so these stand in for it.

Similarity: casmi.similarity.entropy_batch (our own numba code, weighted entropy) on spectra cleaned with
casmi.spectra.clean / clean_flat (PLAN 4.1 defaults). ISDB spectra are [M+H]+ / [M-H]- energySum; every query
adduct is matched to the ISDB spectra of its polarity, and the window is on the neutral mass.

    python scripts/eval_isdb.py [--isdb data/external/isdb_np] [--ppm 10] [--tol 0.01] [--panels np_tims,np_other,bank]

Writes data/processed/isdb/kill_<tag>.json, kill_<tag>_molecules.parquet and ext_isdb_<panel>.parquet (molecule_id,
key, score = max entropy over the molecule's spectra; the external-scorer format of scripts/eval_bank_all.py --ext).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi.adducts import TEST_ADDUCTS, neutral_mass  # noqa: E402
from casmi.config import Config  # noqa: E402
from casmi.similarity import entropy_batch  # noqa: E402
from casmi.spectra import clean, clean_flat  # noqa: E402

PROTON = 1.007276
VAL = ROOT / "data" / "processed" / "validation"
OUT = ROOT / "data" / "processed" / "isdb"


# ---------------------------------------------------------------- ISDB store
class Isdb:
    """Per polarity: neutral rows sorted by exact_mass, cleaned flat peaks, canonical and file keys."""

    def __init__(self, path: Path, cfg: Config):
        t0 = time.time()
        cols = ["inchikey14", "inchikey_file", "exact_mass", "charge", "polarity", "mz", "intensity", "smiles_canonical"]
        tab = pq.read_table(path / "isdb_spectra.parquet", columns=cols)
        meta = tab.select(["inchikey14", "inchikey_file", "exact_mass", "charge", "polarity", "smiles_canonical"]).to_pandas()
        self.all_keys = set(meta["inchikey14"]) | set(meta["inchikey_file"].str[:14])
        self.pol: dict[str, dict] = {}
        for pol, sign in (("pos", 1.0), ("neg", -1.0)):
            ch = meta["charge"].to_numpy()
            # neutral rows, plus the charge -1 neg rows (structure stored as the anion; 1,046 rows, over-represented
            # among phenolic / acidic NPs): their neutral mass is the anion mass plus a proton
            ok = (ch == 0) | ((ch == -1) & (pol == "neg"))
            sel = np.where((meta["polarity"].to_numpy() == pol) & ok)[0]
            m = meta.iloc[sel].reset_index(drop=True)
            m["exact_mass"] = m["exact_mass"].to_numpy() - m["charge"].to_numpy() * PROTON
            order = np.argsort(m["exact_mass"].to_numpy(), kind="stable")
            rows = sel[order]
            m = m.iloc[order].reset_index(drop=True)
            sub = tab.take(rows)
            mz_l = sub.column("mz").combine_chunks()
            in_l = sub.column("intensity").combine_chunks()
            off = np.asarray(mz_l.offsets, dtype=np.int64)
            off = off - off[0]
            mz = np.asarray(mz_l.flatten(), dtype=np.float64)
            it = np.asarray(in_l.flatten(), dtype=np.float64)
            assert mz.shape[0] == off[-1] == it.shape[0]
            prec = m["exact_mass"].to_numpy() + sign * PROTON
            cm, ci, co, _, _ = clean_flat(mz, it, off, prec, cfg)
            self.pol[pol] = {
                "mass": m["exact_mass"].to_numpy(),
                "key": m["inchikey14"].to_numpy(),
                "fkey": m["inchikey_file"].str[:14].to_numpy(),
                "smiles": m["smiles_canonical"].to_numpy(),
                "mz": cm, "int": ci, "off": co,
            }
        print(f"ISDB loaded: pos {len(self.pol['pos']['mass']):,}, neg {len(self.pol['neg']['mass']):,} rows "
              f"({time.time() - t0:.0f} s)", flush=True)

    def window(self, pol: str, M: float, ppm: float) -> np.ndarray:
        mass = self.pol[pol]["mass"]
        d = M * ppm * 1e-6
        lo = np.searchsorted(mass, M - d, "left")
        hi = np.searchsorted(mass, M + d, "right")
        return np.arange(lo, hi, dtype=np.int64)


def polarity_of(adduct: str) -> str:
    return "pos" if str(adduct).strip().endswith("+") else "neg"


def score_molecule(db: Isdb, spectra: pd.DataFrame, ppm: float, tol: float, cfg: Config) -> pd.DataFrame:
    """One row per ISDB canonical key seen in any of the molecule's windows: max / sum entropy over spectra."""
    parts = []
    for r in spectra.itertuples(index=False):
        ad = r.adduct if r.adduct in TEST_ADDUCTS else None
        if ad is None:
            continue
        pol = polarity_of(ad)
        M = neutral_mass(float(r.precursor_mz), ad)
        idx = db.window(pol, M, ppm)
        if idx.size == 0:
            continue
        qm, qi, _ = clean(np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float),
                          float(r.precursor_mz), cfg)
        if qm.size == 0:
            continue
        P = db.pol[pol]
        sc, nm = entropy_batch(qm, qi, P["mz"], P["int"], P["off"], idx, tol=tol, weighted=True)
        parts.append(pd.DataFrame({"key": P["key"][idx], "fkey": P["fkey"][idx], "smiles": P["smiles"][idx],
                                   "s": sc, "nm": nm, "spec": r.spectrum_id, "pol": pol}))
    if not parts:
        return pd.DataFrame(columns=["key", "fkey", "smiles", "smax", "ssum", "nspec"])
    d = pd.concat(parts, ignore_index=True)
    # tautomer duplicates of one canonical key: best row per (spectrum, key)
    d = d.sort_values(["spec", "key", "s"], ascending=[True, True, False], kind="stable").drop_duplicates(["spec", "key"])
    g = d.groupby("key", sort=True).agg(fkey=("fkey", "first"), smiles=("smiles", "first"), smax=("s", "max"),
                                         ssum=("s", "sum"), nspec=("s", "size")).reset_index()
    return g


def truth_rank(g: pd.DataFrame, tkeys: set[str], col: str) -> tuple[float, float]:
    """(expected rank of the truth among keys by ``col``, truth score); (nan, nan) if absent."""
    hit = g["key"].isin(tkeys) | g["fkey"].isin(tkeys)
    if not hit.any():
        return float("nan"), float("nan")
    s = g[col].to_numpy()
    ts = float(s[hit.to_numpy()].max())
    others = s[~hit.to_numpy()]
    rank = 1.0 + float((others > ts).sum()) + 0.5 * float((others == ts).sum())
    return rank, ts


# ---------------------------------------------------------------- panels
def load_panel(name: str) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, set[str]], pd.DataFrame]:
    """(queries, truth with molecule_id, truth keys per molecule, list flags per molecule)."""
    if name in ("np_tims", "np_other"):
        q = pd.read_parquet(VAL / f"queries_{name}.parquet")
        t = pd.read_parquet(VAL / f"truth_{name}.parquet")
        tk = pd.read_parquet(VAL / "truth_keys.parquet")
        tkm = {m: set(str(s).split(";")) for m, s in zip(tk["mkey"], tk["db_ik14"])}
        keys = {mid: ({ik, mk} | tkm.get(mk, set())) for mid, ik, mk in zip(t["molecule_id"], t["ik14"], t["mkey"])}
        setname = {"np_tims": "NP-TIMS", "np_other": "NP-OTHER"}[name]
        lists = {}
        for tag, f in (("r8final", "results_v2_r8final_all"), ("b1", "results_v2_v2_b1_library_prior_npsets_full"),
                       ("b0", "results_v2_v2_b0_npdb_prior_full")):
            r = pd.read_parquet(VAL / f"{f}.parquet")
            r = r[(r["set"] == setname) & (r["condition"] == "C2") & r["in_cell"]]
            lists[tag] = r.set_index("molecule_id")[["top25", "rank", "in_pool_any"]]
        lf = pd.DataFrame(index=t["molecule_id"])
        for tag, r in lists.items():
            lf[f"{tag}_top25"] = r["top25"].reindex(lf.index)
            lf[f"{tag}_rank"] = r["rank"].reindex(lf.index)
            lf[f"{tag}_pool"] = r["in_pool_any"].reindex(lf.index)
        return q, t, keys, lf.reset_index()
    if name == "bank":
        d = ROOT / "data" / "processed" / "bank"
        q = pd.read_parquet(d / "bank_test.parquet")
        t = pd.read_parquet(d / "bank_truth.parquet")
        keys = {mid: {a, b} for mid, a, b in zip(t["molecule_id"], t["ik14"], t["ik14_plain"])}
        lf = pd.DataFrame({"molecule_id": t["molecule_id"]})
        sub = pd.read_csv(d / "b1_bank_v1.csv")
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog("rdApp.*")
        top = {}
        for mid, s in zip(sub["molecule_id"], sub["smiles"]):
            ks = []
            for smi in str(s).split(";")[:25]:
                m = Chem.MolFromSmiles(smi)
                if m is not None:
                    ks.append(Chem.MolToInchiKey(m)[:14])
            top[mid] = ks
        lf["b1_top25"] = [bool(set(top.get(m, [])) & keys[m]) for m in lf["molecule_id"]]
        return q, t, keys, lf
    if name == "bank_np":
        d = ROOT / "data" / "processed" / "bank_np"
        q = pd.read_parquet(d / "bank_test.parquet")
        t = pd.read_parquet(d / "bank_truth.parquet")
        keys = {mid: {a, b} for mid, a, b in zip(t["molecule_id"], t["ik14"], t["ik14_plain"])}
        return q, t, keys, pd.DataFrame({"molecule_id": t["molecule_id"]})
    raise SystemExit(f"unknown panel {name}")


def run_panel(db: Isdb, name: str, ppm: float, tol: float, cfg: Config) -> tuple[dict, pd.DataFrame]:
    t0 = time.time()
    q, t, keys, lf = load_panel(name)
    rows, ext = [], []
    for mid, spectra in q.groupby("molecule_id", sort=True):
        tk = keys[mid]
        g = score_molecule(db, spectra, ppm, tol, cfg)
        if len(g):   # external-scorer rows for scripts/eval_bank_all.py --ext (both keys of every ISDB candidate)
            ext.append(pd.DataFrame({"molecule_id": mid, "key": g["key"], "score": g["smax"]}))
            alt = g[g["fkey"] != g["key"]]
            ext.append(pd.DataFrame({"molecule_id": mid, "key": alt["fkey"], "score": alt["smax"]}))
        rk, ts = truth_rank(g, tk, "smax")
        rk2, _ = truth_rank(g, tk, "ssum")
        top = g.sort_values(["smax", "key"], ascending=[False, True], kind="stable")
        s1 = float(top["smax"].iloc[0]) if len(top) else float("nan")
        s2 = float(top["smax"].iloc[1]) if len(top) > 1 else 0.0
        rows.append({"molecule_id": mid, "in_isdb": bool(tk & db.all_keys), "n_win": int(len(g)),
                     "truth_in_win": bool(np.isfinite(rk)), "isdb_rank": rk, "isdb_rank_sum": rk2,
                     "truth_score": ts, "top1_score": s1, "top2_score": s2,
                     "pols": ",".join(sorted(set(polarity_of(a) for a in spectra["adduct"]))),
                     "adducts": ",".join(sorted(set(spectra["adduct"])))})
    m = pd.DataFrame(rows).merge(lf, on="molecule_id", how="left")
    if "np_score" in t.columns:
        m = m.merge(t[["molecule_id", "np_score"]], on="molecule_id", how="left")
    n = len(m)
    r = m["isdb_rank"]
    out = {"panel": name, "n": n, "ppm": ppm, "tol": tol,
           "in_isdb": int(m["in_isdb"].sum()), "truth_in_window": int(m["truth_in_win"].sum()),
           "isdb_top1": int((r <= 1).sum()), "isdb_top3": int((r <= 3).sum()), "isdb_top10": int((r <= 10).sum()),
           "isdb_top10_sum_agg": int((m["isdb_rank_sum"] <= 10).sum()),
           "isdb_mrr25_all": float(np.where(r <= 25, 1.0 / r, 0.0).sum() / n),
           "median_window_keys": float(m["n_win"].median()), "seconds": round(time.time() - t0, 1)}
    for c in [c for c in m.columns if c.endswith("_top25")]:
        tag = c[:-6]
        known = m[c].notna()
        miss = known & (m[c] == False)  # noqa: E712
        out[f"list_{tag}"] = {
            "n_with_list": int(known.sum()),
            "list_miss": int(miss.sum()),
            "miss_and_in_isdb": int((miss & m["in_isdb"]).sum()),
            "miss_and_isdb_top10": int((miss & (r <= 10)).sum()),
            "miss_and_isdb_top3": int((miss & (r <= 3)).sum()),
            "miss_and_isdb_top1": int((miss & (r <= 1)).sum()),
            "share_miss_and_isdb_top10": float((miss & (r <= 10)).sum() / max(int(known.sum()), 1)),
        }
    print(json.dumps(out, indent=1), flush=True)
    if ext:
        e = pd.concat(ext, ignore_index=True).sort_values(["molecule_id", "key", "score"], ascending=[True, True, False])
        e = e.drop_duplicates(["molecule_id", "key"]).reset_index(drop=True)
        OUT.mkdir(parents=True, exist_ok=True)
        e.to_parquet(OUT / f"ext_isdb_{name}.parquet", index=False)
    return out, m


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--isdb", default=str(ROOT / "data" / "external" / "isdb_np"))
    ap.add_argument("--ppm", type=float, default=10.0)
    ap.add_argument("--tol", type=float, default=0.01)
    ap.add_argument("--panels", default="np_tims,np_other,bank,bank_np")
    ap.add_argument("--tag", default="v1")
    a = ap.parse_args()
    cfg = Config()
    db = Isdb(Path(a.isdb), cfg)
    OUT.mkdir(parents=True, exist_ok=True)
    res, mols = {}, []
    for p in a.panels.split(","):
        o, m = run_panel(db, p, a.ppm, a.tol, cfg)
        res[p] = o
        mols.append(m.assign(panel=p))
    (OUT / f"kill_{a.tag}.json").write_text(json.dumps(res, indent=1))
    pd.concat(mols, ignore_index=True).to_parquet(OUT / f"kill_{a.tag}_molecules.parquet", index=False)
    print("wrote", OUT / f"kill_{a.tag}.json")


if __name__ == "__main__":
    main()
