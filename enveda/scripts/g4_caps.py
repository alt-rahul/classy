"""G4: rerun compute map and cap-binding check from the two bank runs (docs/G4_RERUN_COMPUTE.md).

Local CPU only. It reads fetched kernel outputs (dist/kaggle/output/casmi26-0527-bank-np_v1, 222 NP molecules, and
casmi26-0527-bank-v1_v1, 400 drug-like molecules): the per-cell timer (bank_stage_times.json), the stage audits, the
frozen pipeline's candidate_audit.json and the run log. Nothing third-party runs: the swap arms are
eval_arbiter_bank.sanpier_arm (our static reimplementation, the one W20 checked against the kernel, 222 / 222 lists).

What it prints:
- ``budgets``: every time budget and session guard of the final notebooks, with its use in each bank run, the session
  hour at which the guarded stage started, and whether anything was cut (scored / covered counts);
- ``projection``: the hidden rerun's wall time per stage (400 molecules, about 1,500 spectra), low (bank v1 rates)
  and high (bank-np rates per molecule, spectrum-heavy stages scaled by spectra per molecule);
- ``caps``: the count caps that a bank can test: candidate recall (truth in the final 25, so window caps cannot
  bind), swap arm a (cap 15) and swap-b arm b (6-of-6, cap 10) eligible counts, and the arm-b dose table on the
  final-1 chain (fork -> swap ab6) and on the final-2 chain (fork -> NLC -> swap), on both banks (bank-np: all 222
  and the honest 95).

Usage::

    python scripts/g4_caps.py [--json OUT.json] [--boot 5000]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

OUT = ROOT / "dist" / "kaggle" / "output"
BANKS = {"np": OUT / "casmi26-0527-bank-np_v1", "v1": OUT / "casmi26-0527-bank-v1_v1"}
HONEST = ROOT / "data" / "processed" / "bank_np" / "honest95" / "bank_truth.parquet"
HIDDEN = {"molecules": 400, "spectra": 1500}      # docs/COMPETITION.md: ~1,500 spectra of ~400 molecules
H = 3600.0

# (stage, notebook place, budget in s (None: no per-stage budget), session guard: start only before this hour)
BUDGETS = (
    ("frozen ICEBERG", "cell 6 frozen cell 26/41", 5400.0, None),
    ("frozen GLACIER", "cell 6 frozen cell 41", 4000.0, None),
    ("N1C D-L1", "cell 16", 1800.0, 8.2),
    ("P5 tail (Engine 1 rerun)", "cell 19", 5400.0, 8.0),
    ("FR 3-25", "cell 20", 2400.0, 8.2),
    ("APRIOR", "cell 21", 1500.0, 8.65),
    ("UNIQ", "cell 23", 1800.0, 8.75),
    ("NPX", "cell 24", 1200.0, 8.72),
    ("NPF", "cell 25", 1200.0, 8.7),
    ("E180X", "cell 26", 900.0, 8.8),
    ("analog dump", "cell 34", 2700.0, 6.5),
    ("VT overlay", "cell 35", 6000.0, 8.75 - 900.0 / H),
    ("e160 ICEBERG", "cell 38", 1500.0, None),
    ("e160 GLACIER", "cell 38", 1500.0, None),
    ("NLC", "cell 41 (final 2)", 900.0, 8.5),
    ("swap", "cell 42", None, 8.8),
)


def _times(d: Path) -> tuple[float, list[dict]]:
    st = json.loads((d / "bank_stage_times.json").read_text())
    t0 = json.loads((d / "bank_dump.json").read_text())["times"]["NB_T0"]
    return float(t0), st


def _start_h(d: Path, needle: str) -> float | None:
    t0, st = _times(d)
    for r in st:
        if needle in r["label"]:
            return round((r["t0"] - t0) / H, 3)
    return None


def _log(d: Path) -> str:
    return next(d.glob("*.log.txt")).read_text(errors="replace")


def _audit(d: Path, name: str) -> dict:
    p = d / name
    return json.loads(p.read_text()) if p.is_file() else {}


def _status_seconds(log: str, tag: str) -> dict:
    """The e160 cell's simulator summary: "{'status': 'ok', ..., 'seconds': ...}" printed after "[ice ... status ok"."""
    m = re.search(r"\[" + tag + r"\s+[\d.]+s\] status (\w+) (\{[^}]*\})\s*\n\s*\n?(\{[^}]*\})", log)
    if not m:
        return {}
    out = ast.literal_eval(m.group(3))
    out["status"] = m.group(1)
    return out


def budgets(d: Path) -> list[dict]:
    log = _log(d)
    ca = _audit(d, "candidate_audit.json").get("stages", {})
    e160 = next((json.loads(p.read_text()) for p in d.glob("e160_*_audit.json")), {})
    rows = []
    use = {
        "frozen ICEBERG": (ca.get("ice", {}).get("seconds"), ca.get("ice", {})),
        "frozen GLACIER": (ca.get("glacier", {}).get("seconds"), ca.get("glacier", {})),
        "N1C D-L1": (_audit(d, "n1c_dl1_audit.json").get("elapsed_s"), {}),
        "P5 tail (Engine 1 rerun)": ((_audit(d, "p5tail_audit.json").get("rerun") or {}).get("wall_s"), {}),
        "FR 3-25": ((_audit(d, "fr3to25_audit.json").get("counts") or {}).get("seconds"),
                    {"skipped_budget": (_audit(d, "fr3to25_audit.json").get("counts") or {}).get("skipped_budget")}),
        "APRIOR": (_audit(d, "aprior_audit.json").get("elapsed_s"), {}),
        "UNIQ": (_audit(d, "uniq_audit.json").get("elapsed_s"), {}),
        "NPX": (_audit(d, "npx_audit.json").get("elapsed_s"), {}),
        "NPF": (_audit(d, "npf_audit.json").get("elapsed_s"), {}),
        "E180X": (_audit(d, "e180x_audit.json").get("elapsed_s"), {}),
        "NLC": (_audit(d, "nlc_report.json").get("seconds"), {}),
        "swap": (_audit(d, "c2a_real_audit.json").get("seconds"), {}),
    }
    m = re.search(r"\[analog\] dumped candidates for (\d+) molecules in (\d+)s", log)
    use["analog dump"] = (float(m.group(2)) if m else None, {"molecules_dumped": int(m.group(1)) if m else None,
                                                             "deadline_hits": None})
    m = re.search(r"\[vt\] vt_runner done (\d+) failed (\d+) .* (\d+)s\n", log)
    use["VT overlay"] = (float(m.group(3)) if m else None, {"done": int(m.group(1)) if m else None,
                                                            "failed": int(m.group(2)) if m else None})
    for tag, name in (("ice", "e160 ICEBERG"), ("gl", "e160 GLACIER")):
        s = _status_seconds(log, tag)
        use[name] = (s.get("seconds"), {k: s.get(k) for k in ("status", "n_mols_covered", "n_mols_scored", "n_cands",
                                                               "n_scored")})
    starts = {"N1C D-L1": "cell 16", "P5 tail (Engine 1 rerun)": "cell 19", "FR 3-25": "cell 20",
              "APRIOR": "cell 21", "UNIQ": "cell 23", "NPX": "cell 24", "NPF": "cell 25", "E180X": "cell 26"}
    t0, st = _times(d)
    by_n = {r["n"]: r for r in st}
    lab = {r["n"]: r["label"] for r in st}

    def start_of(stage: str) -> float | None:
        if stage == "analog dump":
            k = next((n for n, lb in lab.items() if lb.startswith("import collections, json, math, os, time")), None)
        elif stage == "VT overlay":
            k = next((n for n, lb in lab.items() if "code cell 31," in lb), None)
        elif stage.startswith("e160"):
            k = next((n for n, lb in lab.items() if lb.startswith("# Cell 36: e160")), None)
        elif stage == "NLC":
            k = next((n for n, lb in lab.items() if "(NLC): settings" in lb), None)
        elif stage == "swap":
            k = next((n for n, lb in lab.items() if "NEURAL RANK-1 SWAP" in lb), None)
        elif stage in starts:
            k = next((n for n, lb in lab.items() if f"code {starts[stage]}," in lb), None)
        else:
            k = next((n for n, lb in lab.items() if "code cell 8," in lb), None)
        return round((by_n[k]["t0"] - t0) / H, 3) if k is not None else None

    for stage, place, bud, guard in BUDGETS:
        sec, extra = use.get(stage, (None, {}))
        h0 = start_of(stage)
        b = bud
        if stage.startswith("e160") and h0 is not None:   # min(1500, max(120, (left - 360) * 0.45)), left at e160 entry
            left = 8.75 * H - h0 * H - 300.0
            b = min(1500.0, max(120.0, (left - 360.0) * 0.45))
        if stage == "VT overlay" and h0 is not None:
            b = min(6000.0, 8.75 * H - h0 * H - 900.0)
        rows.append({"stage": stage, "place": place, "budget_s": None if b is None else round(b, 1),
                     "used_s": None if sec is None else round(float(sec), 1),
                     "share": None if (sec is None or not b) else round(float(sec) / b, 3),
                     "guard_h": guard, "start_h": h0, "detail": {k: v for k, v in extra.items() if v is not None}})
    return rows


def stage_split(d: Path) -> dict:
    """Seconds per stage group from the per-cell timer."""
    _, st = _times(d)
    g = {"frozen + neural (cell 9)": 0.0, "middle (cells 10-26)": 0.0, "analog dump": 0.0, "VT": 0.0, "e160": 0.0,
         "tail (STRAT .. proof)": 0.0}
    for r in st:
        lb, s = r["label"], float(r["s"])
        if "code cell 8," in lb:
            g["frozen + neural (cell 9)"] += s
        elif lb.startswith("import collections, json, math, os, time") and s > 60:
            g["analog dump"] += s
        elif "code cell 31," in lb:
            g["VT"] += s
        elif lb.startswith("# Cell 36: e160"):
            g["e160"] += s
        elif r["n"] > 35:
            g["tail (STRAT .. proof)"] += s
        else:
            g["middle (cells 10-26)"] += s
    g = {k: round(v, 1) for k, v in g.items()}
    g["total"] = round(sum(g.values()), 1)
    return g


def projection(splits: dict, sizes: dict) -> dict:
    """Hidden rerun wall time: low = bank v1 per stage (400 molecules) with the spectrum-heavy stages scaled by
    spectra; high = bank-np per molecule x 400, spectrum-heavy stages also scaled by spectra per molecule. The middle
    stages are mostly fixed cost (training, library loads, the P5 Engine 1 rerun), taken as the larger bank value."""
    spec_heavy = {"analog dump", "e160"}
    nm, ns = HIDDEN["molecules"], HIDDEN["spectra"]
    low, high = {}, {}
    for k in splits["v1"]:
        if k == "total":
            continue
        v1, npv = splits["v1"][k], splits["np"][k]
        if k == "middle (cells 10-26)":
            low[k] = high[k] = max(v1, npv)
            continue
        f_low = (ns / sizes["v1"]["spectra"]) if k in spec_heavy else 1.0
        low[k] = v1 * f_low
        per_mol = npv / sizes["np"]["molecules"] * nm
        f_high = (ns / nm) / (sizes["np"]["spectra"] / sizes["np"]["molecules"]) if k in spec_heavy else 1.0
        high[k] = per_mol * f_high
    overhead = 300.0   # container start, dataset mounts, notebook export (not in the per-cell timer)
    lo, hi = sum(low.values()) + overhead, sum(high.values()) + overhead
    return {"low_s": round(lo), "high_s": round(hi), "low_h": round(lo / H, 2), "high_h": round(hi / H, 2),
            "per_stage_low_s": {k: round(v) for k, v in low.items()},
            "per_stage_high_s": {k: round(v) for k, v in high.items()}, "overhead_s": overhead}


def _sizes() -> dict:
    import pandas as pd
    out = {}
    for b, p in (("np", ROOT / "data" / "processed" / "bank_np" / "run222" / "bank_test.parquet"),
                 ("v1", ROOT / "data" / "processed" / "bank" / "bank_test.parquet")):
        t = pd.read_parquet(p, columns=["molecule_id"])
        out[b] = {"molecules": int(t.molecule_id.nunique()), "spectra": int(len(t))}
    return out


def caps(n_boot: int = 5000, banks: tuple[str, ...] = ("np", "v1")) -> dict:
    import numpy as np
    import pandas as pd
    import eval_arbiter_bank as ea
    import eval_bank_all as eb
    import eval_bank_np as enp
    import eval_stack_hj as es
    import eval_w4_bank as ew
    enp._use(enp.RUN_DIR)
    hon = set(pd.read_parquet(HONEST).molecule_id.astype(str))
    out = {}
    for bank in banks:
        d = BANKS[bank]
        B = eb.load_bank(d, bank)
        fork = {m: B.lists[m] for m in B.mids}
        rec = eb.recall(B)["splits"]["all"]
        a_e, a_st = ea.sanpier_arm("a", fork, B.scores, B.lm, B.form, B.key)
        b_e, b_st = ea.sanpier_arm("b", fork, B.scores, B.lm, B.form, B.key, agree6=True)
        res = {"n": len(B.mids), "final_25": rec["final_25"], "final_r1": rec["final_r1"], "final_mrr": rec["final_mrr"],
               "arm_a": {"eligible": len(a_e), "cap_per400": 15, "cap_scaled": eb._scaled(B, 15), **a_st},
               "arm_b6": {"eligible": len(b_e), "cap_per400": 10, "cap_scaled": eb._scaled(B, 10), **b_st},
               "b6_fires": [{"order": i + 1, "mid": p["mid"], "fused": round(p["metric"], 3), "chal_rank": p["rank"],
                             "rr_before": round(eb.rr(B, fork[p["mid"]], p["mid"]), 3),
                             "rr_after": round(eb.rr(B, ea.swap_to_front(fork[p["mid"]], p["lead"], p["chal"]),
                                                     p["mid"]), 3), "honest": p["mid"] in hon}
                            for i, p in enumerate(b_e)]}
        chains = {"final 1 (fork -> swap a15 + b6)": fork}
        # both bank kernels ran final 2's tail (STRAT -> NLC -> swap a15); the replay must equal their final lists
        nlc = ew.read_lists(d / "bank_lists_nlc.csv")
        f2, _, _ = es.swap_lists(B, nlc, (("a", 15, False),))
        fin = ew.read_lists(d / "bank_lists_final.csv")
        res["final2_replay_equal"] = sum(f2[m] == fin[m] for m in B.mids)
        res["nlc_lists_changed"] = sum(nlc[m] != fork[m] for m in B.mids)
        chains["final 2 (fork -> NLC -> swap a15 + b6)"] = nlc
        doses = []
        for chain, base_lists in chains.items():
            ref_spec = (("a", 15, False), ("b", 10, True)) if chain.startswith("final 1") else (("a", 15, False),)
            ref, _, _ = es.swap_lists(B, base_lists, ref_spec)
            for cap in (10, 12, 15, 20, 25, None):
                spec = (("a", 15, False), ("b", cap if cap else 10 ** 6, True))
                L, _, st = es.swap_lists(B, base_lists, spec)
                for split, sub in (("all", None), ("honest95", hon)):
                    if split == "honest95" and bank != "np":
                        continue
                    ms = [m for m in B.mids if sub is None or m in sub]
                    dd = np.array([eb.rr(B, L[m], m) - eb.rr(B, ref[m], m) for m in ms])
                    g = sum(eb.rr(B, L[m], m) == 1.0 and eb.rr(B, ref[m], m) < 1.0 for m in ms)
                    lo = sum(eb.rr(B, L[m], m) < 1.0 and eb.rr(B, ref[m], m) == 1.0 for m in ms)
                    ci = eb.boot_ci(dd, n_boot)
                    doses.append({"chain": chain, "ref": "a15 + b6 cap 10" if chain.startswith("final 1") else "a15",
                                  "b_cap_per400": cap or "none", "b_cap_scaled": st["b6"]["cap"] if cap else "none",
                                  "b_fired": st["b6"]["fired"], "split": split, "n": len(ms),
                                  "mrr": round(float(np.mean([eb.rr(B, L[m], m) for m in ms])), 4),
                                  "delta": round(float(dd.mean()), 4), "ci90": [round(ci[0], 4), round(ci[1], 4)],
                                  "gained": int(g), "lost": int(lo)})
        res["b6_dose"] = doses
        out[bank] = res
    return out


def run(n_boot: int = 5000) -> dict:
    sizes = _sizes()
    splits = {b: stage_split(d) for b, d in BANKS.items()}
    return {"sizes": sizes, "budgets": {b: budgets(d) for b, d in BANKS.items()}, "splits": splits,
            "projection": projection(splits, sizes), "caps": caps(n_boot)}


def markdown(r: dict) -> str:
    L = ["| stage | place | bank-np: used / budget s (start h) | bank v1: used / budget s (start h) | guard h |",
         "|---|---|---|---|---|"]
    bv = {x["stage"]: x for x in r["budgets"]["v1"]}
    for x in r["budgets"]["np"]:
        y = bv[x["stage"]]
        f = lambda z: f"{z['used_s']} / {z['budget_s']} ({z['start_h']})"  # noqa: E731
        L.append(f"| {x['stage']} | {x['place']} | {f(x)} | {f(y)} | {x['guard_h'] or '-'} |")
    L += ["", "| stage group | bank-np s | bank v1 s | hidden low s | hidden high s |", "|---|---|---|---|---|"]
    p = r["projection"]
    for k in r["splits"]["np"]:
        if k == "total":
            continue
        L.append(f"| {k} | {r['splits']['np'][k]} | {r['splits']['v1'][k]} | {p['per_stage_low_s'].get(k, '-')} | "
                 f"{p['per_stage_high_s'].get(k, '-')} |")
    L.append(f"| total (+{p['overhead_s']:.0f} s overhead in the projection) | {r['splits']['np']['total']} | "
             f"{r['splits']['v1']['total']} | {p['low_s']} ({p['low_h']} h) | {p['high_s']} ({p['high_h']} h) |")
    L += ["", "| bank | chain | arm-b cap per 400 (scaled) | fired | split | n | MRR | delta vs ref | 90% CI | +/- |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for b, c in r["caps"].items():
        for x in c["b6_dose"]:
            L.append(f"| {b} | {x['chain']} | {x['b_cap_per400']} ({x['b_cap_scaled']}) | {x['b_fired']} | "
                     f"{x['split']} | {x['n']} | {x['mrr']} | {x['delta']:+.4f} | {x['ci90']} | "
                     f"+{x['gained']} / -{x['lost']} |")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    r = run(a.boot)
    print(markdown(r))
    for b, c in r["caps"].items():
        print(f"\n{b}: final_25 {c['final_25']}, arm a eligible {c['arm_a']['eligible']} (cap {c['arm_a']['cap_scaled']}),"
              f" arm b6 eligible {c['arm_b6']['eligible']} (cap {c['arm_b6']['cap_scaled']})")
        for x in c["b6_fires"]:
            print("  ", x)
    if a.json:
        a.json.write_text(json.dumps(r, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
