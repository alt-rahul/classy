"""T3 probe, step 2: seed-differential site localisation features for top-k VA window rows.

Input: _out/t3_rows_{world}.parquet and _out/t3_anchors_{world}.pkl (t3_prep.py).
For each (row, anchor, edit): the anchor's library spectra are annotated with bond-disconnection
fragments of the anchor (bridges and ring-bond pairs, one or two cut units, H shifts -3..+3);
each annotated anchor peak is looked up in the query unshifted and shifted by the edit's mass
delta; fragments holding the edit site should be shifted, fragments without it unshifted.

Output _out/t3_site_{world}.parquet, one line per (molecule, row, anchor, rule, site, adduct class).

    nice -n 10 python scripts/class3_probes/t3_site.py --world c3h --jobs 3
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
from casmi import paths  # noqa: E402
from casmi.adducts import ELECTRON_MASS, PROTON_MASS, element_mass  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
H = element_mass("H")
CLASS = {"[M+H]+": "pH", "[M+NH4]+": "pH", "[M-H2O+H]+": "pH", "[M-2H2O+H]+": "pH",
         "[M+Na]+": "pNa", "[M+K]+": "pK",
         "[M-H]-": "nH", "[M+CH2O2-H]-": "nH", "[M+Cl]-": "nH", "[M-H2O-H]-": "nH", "[M+C2H4O2-H]-": "nH"}
CARRIER = {"pH": (PROTON_MASS,), "pNa": (element_mass("Na") - ELECTRON_MASS, PROTON_MASS),
           "pK": (element_mass("K") - ELECTRON_MASS, PROTON_MASS), "nH": (-PROTON_MASS,)}
G: dict = {}


def tol(mz):
    return np.maximum(0.005, 10e-6 * np.asarray(mz, np.float64))


def merge_peaks(specs, min_rel=0.01):
    """specs: [(mz, int, precursor)] -> merged (mz, w) below the precursor, w = sqrt(rel int),
    sum 1. Peaks within 5 mDa are merged (max intensity)."""
    ms, xs = [], []
    for mz, it, prec in specs:
        mz = np.asarray(mz, np.float64); it = np.asarray(it, np.float64)
        ok = (mz < prec - 0.5) & (it > 0)
        if not ok.any():
            continue
        mz, it = mz[ok], it[ok] / it[ok].max()
        ok = it >= min_rel
        ms.append(mz[ok]); xs.append(it[ok])
    if not ms:
        return None
    mz = np.concatenate(ms); it = np.concatenate(xs)
    o = np.argsort(mz); mz, it = mz[o], it[o]
    grp = np.r_[0, np.cumsum(np.diff(mz) > 0.005)]
    n = grp[-1] + 1
    mx = np.zeros(n); np.maximum.at(mx, grp, it)
    sm = np.bincount(grp, weights=mz * it, minlength=n) / np.maximum(np.bincount(grp, weights=it, minlength=n), 1e-12)
    w = np.sqrt(mx)
    return sm, w / w.sum()


def fragments(mol):
    """Atom bit masks and neutral masses of bond-disconnection fragments (one or two cut units)."""
    n = mol.GetNumAtoms()
    am = np.array([a.GetMass() if False else 0.0 for a in mol.GetAtoms()])
    from rdkit.Chem import Descriptors  # noqa: F401
    pt = G["pt"]
    am = np.array([pt.GetMostCommonIsotopeMass(a.GetAtomicNum()) + a.GetTotalNumHs() * H for a in mol.GetAtoms()])
    adj = [0] * n
    bonds = []
    for b in mol.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        adj[i] |= 1 << j; adj[j] |= 1 << i
        bonds.append((i, j, b.IsInRing(), b.GetIdx()))
    full = (1 << n) - 1

    def flood(start, cut):
        seen = 1 << start
        front = seen
        while front:
            nxt = 0
            f = front
            while f:
                low = f & -f
                i = low.bit_length() - 1
                a = adj[i]
                for (x, y) in cut:
                    if i == x:
                        a &= ~(1 << y)
                    elif i == y:
                        a &= ~(1 << x)
                nxt |= a
                f ^= low
            front = nxt & ~seen
            seen |= front
        return seen

    units = []
    for i, j, ring, _ in bonds:
        if not ring:
            s = flood(i, ((i, j),))
            if s != full:
                units.append(s)
    ri = mol.GetRingInfo()
    seen_pairs = set()
    for ring in ri.BondRings():
        rb = [(mol.GetBondWithIdx(k).GetBeginAtomIdx(), mol.GetBondWithIdx(k).GetEndAtomIdx()) for k in ring]
        if len(rb) > 8:
            continue
        for x in range(len(rb)):
            for y in range(x + 1, len(rb)):
                key = (ring[x], ring[y]) if ring[x] < ring[y] else (ring[y], ring[x])
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                s = flood(rb[x][0], (rb[x], rb[y]))
                if s != full:
                    units.append(s)
    units = sorted(set(min(u, full ^ u) for u in units))
    masks = {full}
    for u in units:
        masks.add(u); masks.add(full ^ u)
    if len(units) <= 220:
        sides = [(u, full ^ u) for u in units]
        for x in range(len(sides)):
            a0, a1 = sides[x]
            for y in range(x + 1, len(sides)):
                b0, b1 = sides[y]
                for s in (a0 & b0, a0 & b1, a1 & b0, a1 & b1):
                    if s:
                        masks.add(s)
    masks = sorted(masks)
    nb = (n + 7) // 8
    arr = np.frombuffer(b"".join(m.to_bytes(nb, "little") for m in masks), np.uint8).reshape(-1, nb)
    bits = np.unpackbits(arr, axis=1, bitorder="little")[:, :n].astype(bool)
    mass = bits @ am
    keep = bits.sum(1) >= 2
    return bits[keep], mass[keep]


def annotate(pmz, fmass, carriers):
    """[(peak index, fragment indices)] for anchor peaks explained by a fragment."""
    o = np.argsort(fmass)
    fs = fmass[o]
    out = {}
    for c in carriers:
        for h in range(-3, 4):
            t = pmz - c - h * H
            tl = tol(pmz)
            lo = np.searchsorted(fs, t - tl); hi = np.searchsorted(fs, t + tl)
            for p in np.flatnonzero(hi > lo):
                out.setdefault(int(p), []).append(o[lo[p]:hi[p]])
    return {p: np.unique(np.concatenate(v)) for p, v in out.items()}


def has_peak(qmz, mz):
    """bool per mz: the query has a peak within tolerance; and the matched query index (-1)."""
    i = np.searchsorted(qmz, mz)
    best = np.full(len(mz), -1)
    ok = np.zeros(len(mz), bool)
    for d in (0, -1):
        j = np.clip(i + d, 0, len(qmz) - 1)
        m = np.abs(qmz[j] - mz) <= tol(mz)
        best = np.where(m & ~ok, j, best)
        ok |= m
    return ok, best


def work(task):
    from rdkit import Chem
    mid, qspecs, anchors = task
    t0 = time.perf_counter()
    L = G["lib"]
    q = {}
    for cls, specs in qspecs.items():
        r = merge_peaks(specs)
        if r is not None:
            q[cls] = r
    out = []
    cache = {}
    n_anch = set()
    for a in anchors:
        sidx = a["struct_idx"]
        if sidx not in cache:
            mol = Chem.Mol(a["mol"])
            s0, s1 = L["spec_start"][sidx], L["spec_end"][sidx]
            by = {}
            for i in range(s0, s1):
                cls = CLASS.get(L["adduct"][i])
                if cls is None or cls not in q or L["n"][i] > 4:
                    pass
                if cls is None or cls not in q:
                    continue
                o0, o1 = L["off"][i], L["off"][i + 1]
                by.setdefault(cls, []).append((L["mz"][o0:o1], L["int"][o0:o1], L["prec"][i]))
            ap = {}
            fr = None
            for cls, specs in by.items():
                if len(specs) > 40:
                    specs = specs[:40]
                r = merge_peaks(specs)
                if r is None or len(r[0]) < 3:
                    continue
                if fr is None:
                    fr = fragments(mol)
                ann = annotate(r[0], fr[1], CARRIER[cls])
                ap[cls] = (r[0], r[1], ann)
            cache[sidx] = (fr, ap)
        fr, ap = cache[sidx]
        if not ap:
            continue
        n_anch.add(sidx)
        bits = fr[0]
        S = np.zeros(bits.shape[1], bool); S[a["site"]] = True
        R = np.zeros(bits.shape[1], bool); R[a["removed"]] = True
        SR = S | R
        e_sh = (bits[:, SR].all(1)) if SR.any() else np.zeros(len(bits), bool)
        if R.any():
            e_un = ~bits[:, R].any(1)
        else:
            e_un = ~bits[:, S].any(1)
        d = a["dmass"]
        for cls, (pmz, pw, ann) in ap.items():
            qmz, qw = q[cls]
            un, ju = has_peak(qmz, pmz)
            if abs(d) > 1e-3:
                sh, js = has_peak(qmz, pmz + d)
            else:
                sh, js = np.zeros(len(pmz), bool), np.full(len(pmz), -1)
            f = dict(a_sh=0.0, b_sh=0.0, a_un=0.0, b_un=0.0, w_ann=0.0, a_lost=0.0)
            for p, fi in ann.items():
                cs, cu = float(e_sh[fi].mean()), float(e_un[fi].mean())
                f["w_ann"] += pw[p]
                if sh[p] and not un[p]:
                    f["a_sh"] += pw[p] * cs; f["b_sh"] += pw[p] * cu
                elif un[p] and not sh[p]:
                    f["a_un"] += pw[p] * cu; f["b_un"] += pw[p] * cs
                elif not un[p] and not sh[p]:
                    f["a_lost"] += pw[p]
            jq = np.unique(np.r_[ju[un], js[sh]])
            out.append({"molecule_id": mid, "ik14": a["ik14"], "struct_idx": sidx, "rule": a["rule"],
                        "site": ",".join(map(str, a["site"])), "cls": cls, "dmass": d, "tmax": a["tmax"],
                        "n_peaks": len(pmz), "m_sh": float(pw[sh & ~un].sum()), "m_un": float(pw[un & ~sh].sum()),
                        "m_both": float(pw[un & sh].sum()), "q_exp": float(qw[jq].sum()) if len(jq) else 0.0, **f})
    return mid, out, time.perf_counter() - t0, len(n_anch), len({a["struct_idx"] for a in anchors})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="c3h")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    from rdkit import Chem
    G["pt"] = Chem.GetPeriodicTable()
    D = pd.read_parquet(OUT / f"t3_rows_{a.world}.parquet")
    anchors = pickle.load(open(OUT / f"t3_anchors_{a.world}.pkl", "rb"))
    by_mol: dict = {}
    for r in anchors:
        by_mol.setdefault(r["molecule_id"], []).append(r)
    mids = sorted(D.molecule_id.unique())
    if a.limit:
        mids = mids[:a.limit]
    V = paths.PROCESSED / "va" / "valpack"
    Q = pd.concat([pd.read_parquet(V / f"queries_{s}.parquet", columns=["molecule_id", "ms2_mzs",
                   "ms2_normalized_intensities", "adduct", "precursor_mz"]) for s in ("np_tims", "np_other")])
    Q = Q[Q.molecule_id.isin(set(mids))]
    qs: dict = {}
    for x in Q.itertuples(index=False):
        cls = CLASS.get(x.adduct)
        if cls is not None:
            qs.setdefault(x.molecule_id, {}).setdefault(cls, []).append(
                (np.asarray(x.ms2_mzs, np.float64), np.asarray(x.ms2_normalized_intensities, np.float64),
                 float(x.precursor_mz)))
    Ld = paths.PROCESSED / "library"
    meta = pd.read_parquet(Ld / "meta.parquet", columns=["adduct", "precursor_mz", "n_peaks"])
    st = pd.read_parquet(Ld / "structures.parquet", columns=["struct_idx", "spec_start", "spec_end"])
    assert (st.struct_idx.to_numpy() == np.arange(len(st))).all()
    G["lib"] = {"adduct": meta["adduct"].astype(object).to_numpy(), "prec": meta["precursor_mz"].to_numpy(),
                "n": meta["n_peaks"].to_numpy(), "spec_start": st.spec_start.to_numpy(),
                "spec_end": st.spec_end.to_numpy(), "off": np.load(Ld / "offsets.npy", mmap_mode="r"),
                "mz": np.load(Ld / "peaks_mz.npy", mmap_mode="r"), "int": np.load(Ld / "peaks_int.npy", mmap_mode="r")}
    tasks = [(m, qs.get(m, {}), by_mol.get(m, [])) for m in mids]
    rows, times, na, nt = [], [], [], []
    with Pool(a.jobs) as pool:
        for i, (mid, out, dt, n1, n2) in enumerate(pool.imap_unordered(work, tasks, chunksize=4)):
            rows.extend(out); times.append(dt); na.append(n1); nt.append(n2)
            if (i + 1) % 100 == 0:
                print(i + 1, len(tasks), len(rows), f"cpu/mol {np.mean(times):.2f}s wall {time.time() - t0:.0f}s", flush=True)
    F = pd.DataFrame(rows).sort_values(["molecule_id", "ik14", "struct_idx", "rule", "site", "cls"], kind="mergesort")
    F.to_parquet(OUT / f"t3_site_{a.world}.parquet", index=False)
    print(f"done rows {len(F)} molecules {F.molecule_id.nunique()} of {len(tasks)}; cpu per molecule mean "
          f"{np.mean(times):.2f}s median {np.median(times):.2f}s p95 {np.percentile(times, 95):.2f}s; anchors with usable "
          f"spectrum {np.sum(na)} of {np.sum(nt)}; wall {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
