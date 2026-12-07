"""T3 probe B, input bundle for the GLACIER / ICEBERG Kaggle session.

Writes scripts/class3_probes/_out/t3_gl/ :
  gl_in.json       runner input (gl_runner.py / ice_runner.py format): one item per C3h molecule whose
                   truth is in the joint score's top 10: {"mid", "cands": top-10 SMILES, "spectra": [...]}
  gl_in_h1n1.json  the fork's GLACIER policy: real [M+H]+ spectra only when present, else the
                   [M+NH4]+ / [M-H2O+H]+ proxies re-labelled [M+H]+ (cell 36 _fw_proxy)
  rows.parquet     molecule_id, rank, ik14, smiles, score (joint, cross-fitted), is_truth, set, fold,
                   truth_ik14 (join key for the checkpoint's fold_identity)

    python scripts/class3_probes/t3_gl_input.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from casmi import paths

OUT = Path(__file__).resolve().parent / "_out"
PROTON, NH4, H2O, CUT = 1.007276, 18.033823, 18.010565, 1.5  # = cell 36 _FW_CUT


def spec(x):
    ce = x.collision_energy_ev
    return {"mz": [float(v) for v in x.ms2_mzs], "it": [float(v) for v in x.ms2_normalized_intensities],
            "prec": float(x.precursor_mz), "adduct": str(x.adduct), "mode": str(x.ionization_mode),
            "instrument": str(x.instrument_type), "ce_ev": [float(v) for v in ce] if ce is not None else [],
            "ce_orig": "" if x.collision_energy_orig is None else str(x.collision_energy_orig),
            "ce_units": "" if x.collision_energy_orig_units is None else str(x.collision_energy_orig_units)}


def proxy(sp):
    if sp["adduct"] == "[M+NH4]+":
        M = sp["prec"] - NH4; cut = M + PROTON - CUT
    elif sp["adduct"] == "[M-H2O+H]+":
        M = sp["prec"] + H2O - PROTON; cut = sp["prec"] - CUT
    else:
        return None
    k = [(m, i) for m, i in zip(sp["mz"], sp["it"]) if m < cut]
    if not k:
        return None
    out = dict(sp)
    out.update(mz=[a for a, _ in k], it=[b for _, b in k], prec=M + PROTON, adduct="[M+H]+", mode="positive")
    return out


def main():
    D = pd.read_parquet(OUT / "t3_rows_c3h.parquet")
    m = pd.read_parquet(paths.PROCESSED / "va_score" / "molecules.parquet")
    D = D.merge(m[["molecule_id", "set", "fold", "ik14"]].rename(columns={"ik14": "truth_ik14"}), on="molecule_id")
    V = paths.PROCESSED / "va" / "valpack"
    Q = pd.concat([pd.read_parquet(V / f"queries_{s}.parquet") for s in ("np_tims", "np_other")])
    Q = Q[Q.molecule_id.isin(set(D.molecule_id))]
    by = {k: [spec(x) for x in g.itertuples(index=False)] for k, g in Q.groupby("molecule_id")}
    items, items_h = [], []
    cov = h1 = 0
    for mid, g in D.sort_values(["molecule_id", "rank"]).groupby("molecule_id", sort=True):
        sp = by.get(mid, [])
        cands = list(g.smiles)
        items.append({"mid": mid, "cands": cands, "spectra": sp})
        pos = [s for s in sp if s["mode"].lower().startswith("pos")]
        real = [s for s in pos if s["adduct"] == "[M+H]+"]
        hp = real if real else [p for p in (proxy(s) for s in pos) if p is not None]
        items_h.append({"mid": mid, "cands": cands, "spectra": hp})
        cov += any(s["adduct"] in ("[M+H]+", "[M+Na]+") for s in pos)
        h1 += bool(hp)
    o = OUT / "t3_gl"
    o.mkdir(exist_ok=True)
    json.dump(items, open(o / "gl_in.json", "w"))
    json.dump(items_h, open(o / "gl_in_h1n1.json", "w"))
    D[["molecule_id", "rank", "ik14", "smiles", "score", "is_truth", "set", "fold", "truth_ik14"]].to_parquet(
        o / "rows.parquet", index=False)
    from rdkit import Chem
    hv = np.array([Chem.MolFromSmiles(s).GetNumHeavyAtoms() for s in D.smiles])
    nsp = np.array([sum(s["adduct"] in ("[M+H]+", "[M+Na]+") and s["mode"].lower().startswith("pos") for s in it["spectra"])
                    for it in items])
    print("molecules", len(items), "rows", len(D), "covered ([M+H]+ or [M+Na]+)", cov, "h1n1 policy covered", h1)
    print("covered spectra per molecule mean", nsp.mean().round(2), "-> upper bound predictions", int((nsp * D.groupby('molecule_id').size().sort_index().to_numpy()).sum()))
    print("heavy atoms: median", np.median(hv), "p90", np.percentile(hv, 90), "max", hv.max(), "> 60:", (hv > 60).mean().round(3), "> 100:", (hv > 100).mean().round(4))
    print("sets", D.drop_duplicates("molecule_id")["set"].value_counts().to_dict())
    print("truth rank 1 among covered: see rows.parquet; files:", [(p.name, p.stat().st_size) for p in sorted(o.iterdir())])


if __name__ == "__main__":
    main()
