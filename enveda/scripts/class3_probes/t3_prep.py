"""T3 probe, step 1: top-k window rows of the joint score and their library anchors.

For every C3h (or C3e) molecule whose truth is among the top-k rows of the cross-fitted joint
score (window [-4,8] ppm), find the library structures WITH spectra that make a top-k row by
one VA rule ("anchors": generalised seeds), with the edit site on the anchor.

Masking: C3h excludes the truth's ik14 group and every Tanimoto >= 0.75 neighbour
(c3h_neighbours.parquet); C3e excludes the truth's group only.

Output scripts/class3_probes/_out/t3_rows_{world}.parquet (top-k rows with SMILES) and
t3_anchors_{world}.pkl (list of dicts: molecule_id, row ik14, struct_idx, rule, dmass,
site (atom indices of the anchor mol), removed (atom indices lost by the edit), mol binary).

    nice -n 10 python scripts/class3_probes/t3_prep.py --world c3h --k 10 --jobs 3
"""
from __future__ import annotations

import argparse
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from casmi import paths  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
G: dict = {}


def top_rows(world: str, k: int) -> pd.DataFrame:
    O = pd.read_parquet(paths.PROCESSED / "va_score" / "oof_scores.parquet",
                        columns=["molecule_id", "ik14", "virtual", "is_truth", "world", "window", "score",
                                 "n_seeds", "ppm"])
    D = O[(O.world == world) & (O.window == "[-4,8]")].drop(columns=["world", "window"])
    D = D.sort_values(["molecule_id", "score", "ik14"], ascending=[True, False, True], kind="mergesort")
    D["rank"] = D.groupby("molecule_id").cumcount() + 1
    D = D[D["rank"] <= k]
    keep = set(D.loc[D.is_truth, "molecule_id"])
    return D[D.molecule_id.isin(keep)].reset_index(drop=True)


def add_smiles(D: pd.DataFrame) -> pd.DataFrame:
    from casmi import va
    m = pd.read_parquet(paths.PROCESSED / "va_score" / "molecules.parquet")
    tr = pd.concat([pd.read_parquet(paths.PROCESSED / "validation" / f"truth_{s}.parquet",
                                    columns=["molecule_id", "smiles", "mono_mass"]) for s in ("np_tims", "np_other")])
    tsmi = dict(zip(tr.molecule_id, tr.smiles))
    tmass = dict(zip(tr.molecule_id, tr.mono_mass))
    qs = dict(zip(m.molecule_id, m.q_sim))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    smi, mass = [], []
    for mid, g in D.groupby("molecule_id", sort=False):
        q = qs[mid]
        t = tier.window(q / (1 + 10.6e-6), q / (1 - 10.6e-6))
        lut = {}
        if t is not None and t.num_rows:
            df = t.to_pandas()
            lut = {k_: (s, mm) for k_, s, mm in zip(df.ik14, df.smiles, df.mono_mass)}
        for ik, virt in zip(g.ik14, g.virtual):
            if virt:
                smi.append(tsmi[mid]); mass.append(tmass[mid])
            else:
                s = lut.get(ik, (None, np.nan))
                smi.append(s[0]); mass.append(s[1])
    D = D.assign(smiles=smi, mono_mass=mass)
    return D


def _init():
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")


def _fp(mol):
    from rdkit.Chem import rdFingerprintGenerator as fg
    if "gen" not in G:
        G["gen"] = fg.GetMorganGenerator(radius=2, fpSize=2048)
    return G["gen"].GetFingerprint(mol)


def run_sites(mol, rule):
    """[(product ik14, site atoms, removed atoms)] of one rule on the anchor mol."""
    from rdkit import Chem, rdBase
    from casmi import generate as gen
    rxn = gen._reaction(rule.smarts)
    out = []
    n = mol.GetNumAtoms()
    with rdBase.BlockLogs():
        try:
            outs = rxn.RunReactants((mol,), 300)
        except Exception:  # noqa: BLE001
            return out
        seen = set()
        for tup in outs:
            p = tup[0]
            kept, site = set(), set()
            for a in p.GetAtoms():
                if a.HasProp("react_atom_idx"):
                    i = a.GetIntProp("react_atom_idx")
                    kept.add(i)
                    if a.HasProp("old_mapno"):
                        site.add(i)
            removed = set(range(n)) - kept
            try:
                q = gen._sanitize(p, mol)
                if q is None:
                    continue
                smi = gen._smiles(q)
                if "." in smi:
                    continue
                key = (smi, tuple(sorted(site)), tuple(sorted(removed)))
                if key in seen:
                    continue
                seen.add(key)
                ik = Chem.MolToInchiKey(Chem.MolFromSmiles(smi))[:14]
            except Exception:  # noqa: BLE001
                continue
            out.append((ik, sorted(site), sorted(removed)))
    return out


def work(task):
    """task: (molecule_id, [(row ik14, row smiles, row mass)], excluded ik14 set)."""
    from rdkit import Chem, DataStructs
    from casmi import generate as gen
    mid, rows, excl = task
    L, dm, rules = G["lib"], G["dm"], G["rules"]
    lm = L["mono_mass"]
    rfp = []
    for ik, smi, mass in rows:
        mol = Chem.MolFromSmiles(smi) if smi else None
        rfp.append(_fp(mol) if mol is not None else None)
    row_iks = {r[0] for r in rows}
    masses = sorted({round(r[2], 4) for r in rows if r[2] == r[2]})
    cand: dict[int, set] = {}
    for M in masses:
        for c, d in enumerate(dm):
            t = M - d
            lo, hi = np.searchsorted(lm, [t - 6e-4, t + 6e-4])
            for j in range(lo, hi):
                cand.setdefault(j, set()).add(c)
    res = []
    n_c = n_t = 0
    fps_ok = [f for f in rfp if f is not None]
    for j, codes in sorted(cand.items()):
        if L["ik14"][j] in excl or L["ik14"][j] in row_iks:
            continue
        n_c += 1
        mol = G["molcache"].get(j)
        if mol is None:
            mol = gen.prepare_seed(L["smiles"][j])
            if mol is None or mol.GetNumHeavyAtoms() > 90:
                continue
        sims = DataStructs.BulkTanimotoSimilarity(_fp(mol), fps_ok)
        if not sims or max(sims) < G["tmin"]:
            continue
        n_t += 1
        binm = None
        for c in sorted(codes):
            for ik, site, removed in run_sites(mol, rules[c]):
                if ik in row_iks:
                    if binm is None:
                        binm = mol.ToBinary()
                    res.append({"molecule_id": mid, "ik14": ik, "struct_idx": int(L["struct_idx"][j]),
                                "anchor_ik14": L["ik14"][j], "rule": c, "dmass": float(dm[c]),
                                "site": site, "removed": removed, "mol": binm, "tmax": float(max(sims))})
    return mid, res, n_c, n_t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="c3h")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--tmin", type=float, default=0.4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    D = add_smiles(top_rows(a.world, a.k))
    D.to_parquet(OUT / f"t3_rows_{a.world}.parquet", index=False)
    print("rows", len(D), "molecules", D.molecule_id.nunique(), "no smiles", int(D.smiles.isna().sum()),
          f"{time.time() - t0:.0f}s", flush=True)
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_va_insert as vi
    from casmi import va
    m = pd.read_parquet(paths.PROCESSED / "va_score" / "molecules.parquet")
    near: dict[str, set] = {}
    if a.world == "c3h":
        nb = pd.read_parquet(paths.PROCESSED / "validation" / "c3h_neighbours.parquet")
        for mk, v in zip(nb["mkey"].astype(str), nb["ik14"]):
            if isinstance(v, str) and v:
                near.setdefault(mk, set()).update(v.split(";"))
    excl = {x.molecule_id: set(str(x.ik14_group).split(";")) | {x.ik14} | near.get(str(x.mkey), set())
            for x in m.itertuples(index=False)}
    st = pd.read_parquet(paths.PROCESSED / "library" / "structures.parquet",
                         columns=["ik14", "smiles", "mono_mass", "struct_idx", "n_spectra"])
    st = st[st.n_spectra > 0].sort_values("mono_mass", kind="mergesort").reset_index(drop=True)
    G["lib"] = {c: st[c].to_numpy() for c in st.columns}
    G["dm"] = vi._rule_delta_mass()
    G["rules"] = va.va_rules()
    G["tmin"] = a.tmin
    G["molcache"] = {}
    tasks = []
    for mid, g in D.groupby("molecule_id", sort=True):
        tasks.append((mid, list(zip(g.ik14, g.smiles, g.mono_mass)), excl[mid]))
    if a.limit:
        tasks = tasks[:a.limit]
    res, nc, nt = [], 0, 0
    with Pool(a.jobs, initializer=_init) as pool:
        for i, (mid, r, c, t) in enumerate(pool.imap_unordered(work, tasks, chunksize=4)):
            res.extend(r); nc += c; nt += t
            if (i + 1) % 100 == 0:
                print(i + 1, len(tasks), "anchor-rows", len(res), "cands", nc, "after tanimoto", nt,
                      f"{time.time() - t0:.0f}s", flush=True)
    res.sort(key=lambda r: (r["molecule_id"], r["ik14"], r["struct_idx"], r["rule"], r["site"]))
    with open(OUT / f"t3_anchors_{a.world}.pkl", "wb") as f:
        pickle.dump(res, f)
    A = pd.DataFrame([{k: v for k, v in r.items() if k != "mol"} for r in res])
    print("done: anchor rows", len(A), "molecules with any", A.molecule_id.nunique() if len(A) else 0,
          "cands/mol", nc / max(len(tasks), 1), "after T", nt / max(len(tasks), 1), f"{time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
