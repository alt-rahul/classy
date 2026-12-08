"""G7: false library hits vs a simulated true-hit control (docs/G7_FALSE_LIB.md, pre-registered in sections 1-2).

F (false hits): bank lists with library_max >= 0.825 (the truth is masked in the kernel, so the hit is another
structure). T (true-hit control): every bank list that holds the truth, with the truth moved to rank 1 (the library
hit IS the truth) and the rest kept in order. Features are library-independent: the e160 member scores
(bank_e160_state.json), formulas, training membership. The action of every rule: rank 2 to rank 1, leader to rank 2.

Commands::

    python scripts/g7_false_lib.py table      # writes data/processed/g7/g7_lists.parquet
    python scripts/g7_false_lib.py run        # selection on discovery, held-out read, all / honest-95 / per bank
                                               # -> logs/g7_false_lib.json and logs/g7_false_lib.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

OUT_DIR = ROOT / "data" / "processed" / "g7"
TABLE = OUT_DIR / "g7_lists.parquet"
LOG_JSON = ROOT / "logs" / "g7_false_lib.json"
LOG_MD = ROOT / "logs" / "g7_false_lib.md"
BANKS = {
    "np": dict(dir=ROOT / "dist/kaggle/output/casmi26-0527-bank-np_v1",
               truth=ROOT / "data/processed/bank_np/run222/bank_truth.parquet",
               exclude=ROOT / "data/processed/bank_np/bank_exclude_ik14.txt"),
    "v1": dict(dir=ROOT / "dist/kaggle/output/casmi26-0527-bank-v1_v1",
               truth=ROOT / "data/processed/bank/bank_truth.parquet", exclude=None),
}
LIB_GATE = 0.825
SC = ("ice", "gl", "v10", "v9", "cp", "v11")
NEU = ("v10", "v9", "cp", "v11")
LAMS_6 = dict(ice=.25, gl=.25, v10=.22, v9=.10, cp=.10, v11=.08)    # the swap cell's e160 weights
LAMS_5 = (.34, .26, .14, .14, .12)                                   # ICE or GL, V10, V9, CP, V11
LAMS_A = dict(v10=.48, v9=.22, cp=.16, v11=.14)                      # neither ICE nor GL
S_F, S_T = 0.085, 0.165          # shares of private molecules: false hits, true hits (G1 section 3; docs 2.3)
N_BOOT, SEED = 5000, 0


# --- chemistry -------------------------------------------------------------------------------------------------

def _chem():
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")
    fc, ic = {}, {}

    def formula(s):
        if s not in fc:
            m = Chem.MolFromSmiles(s) if s else None
            fc[s] = rdMolDescriptors.CalcMolFormula(m) if m is not None else None
        return fc[s]

    def ik14(s):
        if s not in ic:
            m = Chem.MolFromSmiles(s) if s else None
            try:
                ic[s] = Chem.MolToInchiKey(m)[:14] if m is not None else None
            except Exception:
                ic[s] = None
        return ic[s]
    return formula, ik14


def train_ik14() -> set:
    import pyarrow.parquet as pq
    f = pq.ParquetFile(ROOT / "data/raw/train.parquet")
    s = set()
    for rg in range(f.metadata.num_row_groups):
        s.update(f.read_row_group(rg, columns=["inchikey14"]).column(0).to_pylist())
    s.discard(None)
    return s


def split_of(mid: str) -> int:
    """0 = discovery, 1 = held-out (pre-registered, docs 2.1)."""
    return int(hashlib.md5(str(mid).encode()).hexdigest(), 16) % 2


# --- scorer features (same z and weights as the swap cell) ------------------------------------------------------

def _f(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return math.nan
    return v if math.isfinite(v) else math.nan


def _z(L, d):
    a = np.array([_f(d.get(s)) if d else math.nan for s in L], dtype=np.float64)
    ok = np.isfinite(a)
    if ok.sum() < 2:
        return {s: math.nan for s in L}
    sd = float(np.std(a[ok]))
    if sd < 1e-9:
        return {s: (0.0 if o else math.nan) for s, o in zip(L, ok)}
    mu = float(np.mean(a[ok]))
    return {s: ((float(v) - mu) / sd if o else math.nan) for s, v, o in zip(L, a, ok)}


def pair_features(L: list, lead: str, chal: str, S: dict, mid: str) -> dict:
    D = {k: ((S["scorers"].get(k) or {}).get(mid) or {}) for k in SC}
    has_i = any(v is not None for v in D["ice"].values())
    has_g = any(v is not None for v in D["gl"].values())
    r = {"has_ice": int(has_i), "has_gl": int(has_g)}
    Z = {k: _z(L, D[k]) for k in SC}
    for k in SC:
        a, b = _f(D[k].get(chal)), _f(D[k].get(lead))
        cov = math.isfinite(a) and math.isfinite(b)
        r[f"{k}_cov"], r[f"{k}_up"] = int(cov), int(cov and a > b)
        zc, zl = Z[k][chal], Z[k][lead]
        r[f"{k}_dz"] = (zc - zl) if (math.isfinite(zc) and math.isfinite(zl)) else math.nan
    cov = [k for k in SC if r[f"{k}_cov"]]
    r["n_cov"], r["n_up"] = len(cov), sum(r[f"{k}_up"] for k in cov)

    def dz0(k):
        zc, zl = Z[k][chal], Z[k][lead]
        return (zc if math.isfinite(zc) else 0.0) - (zl if math.isfinite(zl) else 0.0)
    if has_i and has_g:
        r["fused"] = sum(LAMS_6[k] * dz0(k) for k in SC)
    elif has_i or has_g:
        r["fused"] = sum(l * dz0(k) for l, k in zip(LAMS_5, ("ice" if has_i else "gl",) + NEU))
    else:
        r["fused"] = sum(LAMS_A[k] * dz0(k) for k in NEU)
    return r


# --- the table -------------------------------------------------------------------------------------------------

def build_table() -> pd.DataFrame:
    from casmi.metric import mkeys
    formula, ik14 = _chem()
    full = train_ik14()
    kc: dict = {}

    def keys(L):
        new = sorted({x for x in L if x not in kc})
        if new:
            kc.update(zip(new, mkeys(new, n_jobs=4)))
        return [kc[x] for x in L]

    rows = []
    for bank, cfg in BANKS.items():
        D = cfg["dir"]
        t = pd.read_parquet(cfg["truth"]).set_index("molecule_id")
        Ls = pd.read_csv(D / "bank_lists_final.csv", dtype=str, keep_default_na=False).set_index("molecule_id").smiles
        dump = json.loads((D / "bank_dump.json").read_text())
        S = json.loads((D / "bank_e160_state.json").read_text())
        lm, modes = dump["library_max"]["max_e160"], dump["ionization_modes"]
        weak = set(dump["weak"]["weak_group"])
        excl = set(cfg["exclude"].read_text().split()) if cfg["exclude"] else set()
        kern = full - excl                     # the kernel's training structures (bank-np masks the 265 bank keys)
        for mid in sorted(t.index):
            if mid not in Ls.index:
                continue
            L = list(dict.fromkeys(x for x in Ls[mid].split(";") if x))[:25]
            K = keys(L)
            tk = t.loc[mid, "ik14"]
            r = K.index(tk) + 1 if tk in K else 0
            mo = modes.get(mid, [])
            base = dict(bank=bank, mid=mid, split=split_of(mid), lib=float(lm.get(mid, 0.0)),
                        pol="pos" if mo == ["positive"] else ("neg" if mo == ["negative"] else "dual"),
                        weak=mid in weak, n=len(L), fold=int(t.loc[mid, "fold"]) if "fold" in t.columns else -1,
                        nps=float(t.loc[mid, "np_score"]), mass=float(t.loc[mid, "mono_mass"]))
            if len(L) >= 2 and base["lib"] >= LIB_GATE:           # F: a false library hit (truth masked)
                rows.append(dict(base, kind="F", rank=r, lib_masked=base["lib"],
                                 same=int(formula(L[0]) is not None and formula(L[0]) == formula(L[1]) and K[0] != K[1]),
                                 lead_mem=int(ik14(L[0]) in kern), r2_mem=int(ik14(L[1]) in kern),
                                 **pair_features(L, L[0], L[1], S, mid)))
            if r >= 1:                                              # T: the same list as a true hit
                Lt = [L[r - 1]] + [x for i, x in enumerate(L) if i != r - 1 and K[i] != tk]
                if len(Lt) >= 2:       # a true library hit passes the 0.825 gate by definition: lib 1.0
                    rows.append(dict(base, kind="T", rank=1, orig_rank=r, lib=1.0, lib_masked=base["lib"],
                                     same=int(formula(Lt[0]) is not None and formula(Lt[0]) == formula(Lt[1])),
                                     lead_mem=1, r2_mem=int(ik14(Lt[1]) in full),
                                     **pair_features(Lt, Lt[0], Lt[1], S, mid)))
    return pd.DataFrame(rows)


# --- rules (docs 2.2) ------------------------------------------------------------------------------------------

def rule_family() -> list[dict]:
    R = [dict(name="same", mem=False, agree=None, fused=None), dict(name="same+mem", mem=True, agree=None, fused=None)]
    for mem in (False, True):
        for agree in ("all", "m1"):
            for fu in (0.0, 0.5, 1.0):
                R.append(dict(name=f"same{'+mem' if mem else ''}+agree_{agree}+fused>={fu}", mem=mem, agree=agree,
                              fused=fu))
    return R


def fires(rule: dict, d: pd.DataFrame) -> np.ndarray:
    m = (d.lib >= LIB_GATE) & (d.same == 1)
    if rule["mem"]:
        m &= (d.lead_mem == 1) & (d.r2_mem == 0)
    if rule["agree"] is not None:
        need = d.n_cov if rule["agree"] == "all" else d.n_cov - 1
        m &= (d.n_cov >= 4) & (d.n_up >= need)
    if rule["fused"] is not None:
        m &= d.fused >= rule["fused"]
    return m.to_numpy()


def drr(d: pd.DataFrame, fire: np.ndarray) -> np.ndarray:
    """dRR per list when the rule fires: F +0.5 at truth rank 2, -0.5 at rank 1; T -0.5."""
    out = np.zeros(len(d))
    isF = (d.kind == "F").to_numpy()
    rk = d["rank"].to_numpy()
    out[isF & fire & (rk == 2)] = 0.5
    out[isF & fire & (rk == 1)] = -0.5
    out[~isF & fire] = -0.5
    return out


def wilson(k: int, n: int, z: float = 1.645) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def evaluate(rule: dict, d: pd.DataFrame, boot: bool = True) -> dict:
    fire = fires(rule, d)
    g = drr(d, fire)
    F, T = (d.kind == "F").to_numpy(), (d.kind == "T").to_numpy()
    rk = d["rank"].to_numpy()
    res = {"rule": rule["name"]}
    nF, kF = int(F.sum()), int((F & fire).sum())
    res.update(F_n=nF, F_fire=kF, F_rate=kF / nF if nF else math.nan, F_rate_ci=wilson(kF, nF),
               F_promote=int((F & fire & (rk == 2)).sum()), F_broken=int((F & fire & (rk == 1)).sum()),
               F_neutral=int((F & fire & (rk != 1) & (rk != 2)).sum()),
               F_mean=float(g[F].mean()) if nF else math.nan)
    tb = {}
    for b in sorted(d.bank.unique()):
        m = T & (d.bank == b).to_numpy()
        n, k = int(m.sum()), int((m & fire).sum())
        tb[b] = dict(n=n, fire=k, rate=k / n if n else math.nan, ci=wilson(k, n), mean=float(g[m].mean()) if n else 0.0)
    res["T"] = tb
    worst = min(tb, key=lambda b: tb[b]["mean"]) if tb else None
    res["T_worst_bank"] = worst
    res["T_rate_worst"] = max((v["rate"] for v in tb.values() if v["n"]), default=math.nan)
    mF = res["F_mean"] if nF else 0.0
    mT = tb[worst]["mean"] if worst else 0.0
    res["E"] = S_F * mF + S_T * mT
    res["E_F_part"], res["E_T_part"] = S_F * mF, S_T * mT
    if boot and nF:
        rng = np.random.default_rng(SEED)
        gF = g[F]
        gT = {b: g[T & (d.bank == b).to_numpy()] for b in tb if tb[b]["n"]}
        Es = np.empty(N_BOOT)
        for i in range(N_BOOT):
            a = gF[rng.integers(0, len(gF), len(gF))].mean()
            t = min(v[rng.integers(0, len(v), len(v))].mean() for v in gT.values()) if gT else 0.0
            Es[i] = S_F * a + S_T * t
        res["E_ci90"] = (float(np.quantile(Es, 0.05)), float(np.quantile(Es, 0.95)))
    return res


def passes(r: dict) -> bool:
    return (r["F_rate"] >= 0.25 and all(v["rate"] < 0.03 for v in r["T"].values() if v["n"])
            and r["E"] > 0 and r.get("E_ci90", (-1, 0))[0] >= 0)


def qualifies(r: dict) -> bool:
    return r["F_rate"] >= 0.25 and r["T_rate_worst"] < 0.03


# --- driver ----------------------------------------------------------------------------------------------------

def _fmt(r: dict) -> str:
    T = " ".join(f"{b} {v['fire']}/{v['n']}" for b, v in r["T"].items())
    ci = r.get("E_ci90")
    ci = f"[{ci[0]:+.4f}, {ci[1]:+.4f}]" if ci else ""
    return (f"| {r['rule']} | {r['F_fire']}/{r['F_n']} ({r['F_rate']:.2f}) | +{r['F_promote']} / -{r['F_broken']} / "
            f"{r['F_neutral']} | {T} | {r['E']:+.4f} {ci} |")


HDR = ("| rule | F fires (rate) | F promoted / broken / neutral | T fires | E private (90% CI) |\n"
       "|---|---|---|---|---|")


def run() -> dict:
    d = pd.read_parquet(TABLE)
    fam = rule_family()
    disc, held = d[d.split == 0], d[d.split == 1]
    out = {"n": d.groupby(["bank", "kind", "split"]).size().rename("n").reset_index().to_dict("records")}
    D = [evaluate(r, disc) for r in fam]
    q = [r for r in D if qualifies(r)]
    pick = max(q or D, key=lambda r: r["E"])
    out.update(discovery=D, selected=pick["rule"], selected_qualified=bool(q))
    rule = next(r for r in fam if r["name"] == pick["rule"])
    H = evaluate(rule, held)
    A = evaluate(rule, d)
    h95 = d[(d.bank == "np") & d.fold.isin([0, 1])]
    out.update(heldout=H, heldout_pass=passes(H), all=A, all_pass=passes(A),
               honest95=evaluate(rule, h95), per_bank={b: evaluate(rule, d[d.bank == b]) for b in BANKS},
               family_all=[evaluate(r, d) for r in fam], family_heldout=[evaluate(r, held) for r in fam])
    LOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    LOG_JSON.write_text(json.dumps(out, indent=1, default=float))
    md = [f"# G7 run ({len(d)} rows)", "", "## Discovery (selection)", HDR] + [_fmt(r) for r in D]
    md += ["", f"Selected: **{pick['rule']}** (qualified on discovery: {bool(q)})", "", "## Held-out", HDR, _fmt(H),
           f"PASS: {passes(H)}", "", "## All molecules", HDR, _fmt(A), f"PASS: {passes(A)}", "",
           "## bank-np honest-95", HDR, _fmt(out['honest95']), "", "## Per bank", HDR]
    md += [_fmt(v) for v in out["per_bank"].values()]
    md += ["", "## Whole family, held-out (information)", HDR] + [_fmt(r) for r in out["family_heldout"]]
    md += ["", "## Whole family, all molecules (information)", HDR] + [_fmt(r) for r in out["family_all"]]
    LOG_MD.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("table", "run"))
    a = ap.parse_args(argv)
    if a.cmd == "table":
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        t = build_table()
        t.to_parquet(TABLE, index=False)
        print(t.groupby(["bank", "kind", "split"]).size())
    else:
        run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
