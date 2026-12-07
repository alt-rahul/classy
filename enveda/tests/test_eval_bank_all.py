"""scripts/eval_bank_all.py on a synthetic bank dump in the real kernel-output format (no Kaggle, no network).

The dump mirrors scripts/make_rrf_bank.py fetch: submission_pre_rrf.csv (the fork's final lists), submission.csv,
submission_pre_overlay.csv, w4_scores.json / w4_icegl.json (scorer -> molecule_id -> SMILES -> score), w4_lists.json,
frozen_candidate_evidence.parquet (molecule_id, smiles, metric_key, library_max), an e160 audit; plus a bank truth and a
bank test parquet in the bank schema."""

from __future__ import annotations

import collections
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import eval_arbiter_bank as ea  # noqa: E402
import eval_bank_all as eb  # noqa: E402
from casmi.metric import mkey  # noqa: E402

FAMS = [
    ["Cc1ccccc1O", "Cc1cccc(O)c1", "Cc1ccc(O)cc1", "COc1ccccc1", "OCc1ccccc1"],               # C7H8O
    ["CCCCCC=O", "CCCCC(C)=O", "CCCC(=O)CC", "OC1CCCCC1", "CC(C)CCC=O"],                      # C6H12O
    ["CCc1ccccc1O", "CCc1ccc(O)cc1", "Cc1ccc(C)c(O)c1", "COc1ccc(C)cc1", "OCCc1ccccc1"],       # C8H10O
    ["CCCCC(=O)O", "CC(C)CC(=O)O", "CCCC(=O)OC", "CCOC(=O)CC", "CC(=O)OCCC"],                 # C5H10O2
    ["CCCc1ccccc1", "CC(C)c1ccccc1", "Cc1ccc(C)c(C)c1", "CCc1ccccc1C", "Cc1cc(C)cc(C)c1"],     # C9H12
]
DECOYS = ["c1ccccc1", "CCO", "CCCCO", "c1ccncc1", "CCOCC"]
MASS = {0: 108.0575, 1: 100.0888, 2: 122.0732, 3: 102.0681, 4: 120.0939}
SIGNAL = {"v10": 2.5, "v9": 1.0, "cp": 0.6, "v11": 0.6, "ice": 1.0, "gl": 0.5}
N_MOL = 60


def keyfn(smi):
    return [mkey(s) for s in smi]


def make_dump(tmp: Path, n: int = N_MOL, seed: int = 0) -> dict:
    """n molecules. Every 6th is library-protected (library_max 0.95); odd ones are positive-only (weak unless
    library); negative-only ones and every 7th positive one are ICE-blind. Each list: 4 of the 5 members of one
    isomer family plus 2 decoys; the truth is a listed member (mostly) or the unlisted 5th member (recall loss; that
    one sits in the pre-overlay list and the frozen pool for every 3rd such molecule). Scorers: noise plus a
    truth signal (v10 strongest)."""
    rng = np.random.default_rng(seed)
    d = tmp / "casmi26-0527-bank_v9"
    d.mkdir(parents=True)
    rows, pre_ov, truth, test, ev = [], [], [], [], []
    S = {nm: {} for nm in eb.SCORERS}
    exp = {"lib": set(), "pos": set(), "blind": set(), "absent": set(), "in_pool_only": set()}
    for i in range(n):
        mid = f"m_{i:06x}"
        fam = FAMS[i % len(FAMS)]
        order = list(rng.permutation(5))
        listed, unlisted = [fam[j] for j in order[:4]], fam[order[4]]
        absent = rng.random() < 0.2
        if absent:
            t = unlisted
            exp["absent"].add(mid)
        else:
            t = listed[int(rng.choice([0, 0, 1, 2, 3]))]
        L = listed[:]
        for dcy in rng.choice(DECOYS, size=2, replace=False):
            L.insert(int(rng.integers(0, len(L) + 1)), str(dcy))
        lib = i % 6 == 0
        pos = i % 2 == 1
        blind = (not pos) or i % 7 == 3
        if lib:
            exp["lib"].add(mid)
        if pos:
            exp["pos"].add(mid)
        if blind:
            exp["blind"].add(mid)
        rows.append({"molecule_id": mid, "smiles": ";".join(L)})
        po = L + ([t] if absent and i % 3 == 0 else [])
        pre_ov.append({"molecule_id": mid, "smiles": ";".join(po)})
        if absent and i % 3 == 0:
            exp["in_pool_only"].add(mid)
        truth.append({"molecule_id": mid, "smiles": t})
        lm = 0.95 if lib else float(rng.uniform(0.05, 0.6))
        for s in po:
            ev.append({"molecule_id": mid, "smiles": s, "metric_key": mkey(s), "baseline_rank": 1, "library_max": lm})
        for nm in eb.SCORERS:
            if nm in ("ice", "gl") and blind:
                if i % 4 == 0:   # a blind list present in the dict with None values (as negative mode can be)
                    S[nm][mid] = {s: None for s in L}
                continue
            S[nm][mid] = {s: float(rng.normal() + (SIGNAL[nm] if s == t else 0.0)) for s in L}
        prec = MASS[i % len(FAMS)] + (1.00728 if pos else -1.00728)
        for k in range(2):
            mz = sorted([round(prec - 18.0106, 4), round(prec * 0.5, 4), round(prec * 0.7, 4), round(prec - 28.0313, 4)])
            test.append({"molecule_id": mid, "spectrum_id": f"s_{i:06x}{k:02x}", "ms2_mzs": mz,
                         "ms2_normalized_intensities": [float(x) for x in rng.uniform(0.1, 1.0, size=4)],
                         "adduct": "[M+H]+" if pos else "[M-H]-", "ionization_mode": "positive" if pos else "negative",
                         "precursor_mz": prec})
    pd.DataFrame(rows).to_csv(d / "submission_pre_rrf.csv", index=False)
    pd.DataFrame(rows).to_csv(d / "submission.csv", index=False)
    pd.DataFrame(pre_ov).to_csv(d / "submission_pre_overlay.csv", index=False)
    (d / "w4_scores.json").write_text(json.dumps({k: S[k] for k in ("v10", "v9", "cp", "v11")}))
    (d / "w4_icegl.json").write_text(json.dumps({k: S[k] for k in ("ice", "gl")}))
    (d / "w4_lists.json").write_text(json.dumps({"top25": {r["molecule_id"]: r["smiles"].split(";") for r in rows},
                                                 "fc": {}, "an2": {}}))
    (d / "w4_times.json").write_text(json.dumps({"e160": 1234.5}))
    pd.DataFrame(ev).to_parquet(d / "frozen_candidate_evidence.parquet", index=False)
    (d / "e160_0524_strat_k1_6p_h1n1_audit.json").write_text(json.dumps({"status": "applied"}))
    tdf = pd.DataFrame(truth)
    tdf["ik14"] = [mkey(s) for s in tdf.smiles]
    tdf.to_parquet(tmp / "truth.parquet", index=False)
    pd.DataFrame(test).to_parquet(tmp / "test.parquet", index=False)
    return {"dir": d, "truth": tmp / "truth.parquet", "test": tmp / "test.parquet", "exp": exp, "S": S}


@pytest.fixture(scope="module")
def dump(tmp_path_factory):
    return make_dump(tmp_path_factory.mktemp("bankall"))


@pytest.fixture(scope="module")
def ext_file(dump, tmp_path_factory):
    """An external scorer that gives the truth 10 and every other candidate key uniform noise below 1."""
    rng = np.random.default_rng(1)
    tr = pd.read_parquet(dump["truth"])
    tk = dict(zip(tr.molecule_id, tr.ik14))
    sub = pd.read_csv(dump["dir"] / "submission_pre_rrf.csv")
    rows = []
    for m, x in zip(sub.molecule_id, sub.smiles):
        for s in x.split(";"):
            k = mkey(s)
            rows.append({"molecule_id": m, "mkey": k, "score": 10.0 if k == tk[m] else float(rng.uniform(0, 1))})
    p = tmp_path_factory.mktemp("ext") / "oracle.parquet"
    pd.DataFrame(rows).to_parquet(p, index=False)
    return p


@pytest.fixture(scope="module")
def bank(dump, ext_file):
    return eb.load_bank(dump["dir"], truth=dump["truth"], test=dump["test"], ext={"orc": ext_file}, keyfn=keyfn)


def _rank1_same(B, new, m):
    return new[m][0] == B.lists[m][0]


def test_load_groups_and_flags(bank, dump):
    B, exp = bank, dump["exp"]
    assert B.base_file == "submission_pre_rrf.csv" and len(B.mids) == N_MOL and len(B.lists) == N_MOL
    assert {m for m in B.mids if B.group(m) == "lib"} == exp["lib"]
    # weak = positive-only, no library match, ExtLib left rank 1 alone (no layer file here)
    assert {m for m in B.mids if B.group(m) == "weak"} == exp["pos"] - exp["lib"]
    assert B.blind == exp["blind"]
    assert "w4_times.json" in B.info["dumps"] and B.info["dumps"]["w4_times.json"] == {"e160": 1234.5}
    assert B.tkey[B.mids[0]] == mkey(B.truth[B.mids[0]])


def test_recall(bank, dump):
    B, exp = bank, dump["exp"]
    r = eb.recall(B)["splits"]["all"]
    n = N_MOL
    assert r["final_25"] == pytest.approx(round((n - len(exp["absent"])) / n, 4))
    assert r["pre_overlay_any"] == pytest.approx(round((n - len(exp["absent"]) + len(exp["in_pool_only"])) / n, 4))
    assert r["frozen_pool"] == r["pre_overlay_any"] and r["any_layer"] == r["pre_overlay_any"]
    assert r["scorers_top25"] == r["final_25"]
    base = [eb.rr(B, B.lists[m], m) for m in B.mids]
    assert r["final_mrr"] == pytest.approx(round(sum(base) / n, 4))
    assert r["final_r1"] == pytest.approx(round(sum(x == 1.0 for x in base) / n, 4))
    lay = eb.recall(B)["layers"]
    assert set(lay) == {"submission_pre_overlay.csv", "submission.csv"}


def test_judge_identity_and_oracle(bank):
    B = bank
    same = eb.judge(B, dict(B.lists), n_boot=200)["all"]
    assert same["delta"] == 0 and same["changed"] == 0 and same["r1_changed"] == 0 and same["ci90"] == [0.0, 0.0]
    oracle = {}
    for m in B.lists:
        L = B.lists[m]
        hit = [s for s in L if m in B.tkey and B.key.get(s) == B.tkey[m]]
        oracle[m] = (hit[:1] + [s for s in L if s not in hit[:1]]) if hit else L
    r = eb.judge(B, oracle, n_boot=500)["all"]
    base = {m: eb.rr(B, B.lists[m], m) for m in B.mids}
    want_gain = sum(0 < base[m] < 1 for m in B.mids)
    assert r["gained"] == want_gain and r["lost"] == 0 and r["precision"] == 1.0 and r["r1_changed"] == want_gain
    assert r["delta"] == pytest.approx(round(sum((1 - base[m]) for m in B.mids if base[m] > 0) / N_MOL, 5), abs=1e-5)
    assert r["ci90"][0] <= r["delta"] <= r["ci90"][1] and r["ci90"][0] > 0
    assert eb.verdict(r) == "GATE"
    # splits partition the molecules
    sp = eb.judge(B, oracle, n_boot=100)
    assert sp["weak"]["n"] + sp["nonweak"]["n"] + sp["lib"]["n"] == N_MOL
    assert sp["ice_blind"]["n"] + sp["ice_covered"]["n"] == N_MOL


def test_every_arm_runs_and_keeps_its_contract(bank):
    B = bank
    reg = eb.registry(["orc"], (1.0,), ltr=True, ltr_repeats=1)
    names = set(reg)
    for want in ("nlc", "wtr", "nlc+wtr", "swap_a15", "swap_a25", "swap_ab", "arb_k5", "w4a", "ext:orc@w1",
                 "ext:orc@w1_lock", "ext:orc@w1_all", "ltr_lgbm", "ltr_lgbm_lock", "ltr_plr", "ltr_plr_lock"):
        assert want in names, want
    lib = {m for m in B.lists if B.group(m) == "lib"}
    weak = {m for m in B.lists if B.group(m) == "weak"}
    for name, arm in reg.items():
        new, note = eb.run_arm(B, arm)
        changed = {m for m in B.lists if new[m] != B.lists[m]}
        r1 = {m for m in B.lists if not _rank1_same(B, new, m)}
        if name in ("nlc", "wtr", "nlc+wtr") or name.endswith("_lock"):
            assert not r1, (name, r1)
        if name == "wtr":
            assert changed <= weak, name
        if not (name.endswith("_all") or name in ("ltr_lgbm", "ltr_lgbm_lock", "ltr_plr", "ltr_plr_lock")):
            assert not changed & lib, (name, changed & lib)
        if name.startswith(("swap", "arb")):
            for m in changed:   # swap shape: [challenger, old leader] + the rest in order
                a, b = new[m], B.lists[m]
                assert a[1] == b[0] and a == [a[0], b[0]] + [t for t in b[1:] if t != a[0]], (name, m)
        if name.startswith("arb"):
            assert not changed & B.blind
            assert all(new[m][:2] == B.lists[m][1::-1] for m in changed)


def test_swap_matches_the_reference(bank):
    """The cell's own _c2_neural (uncapped) gives the same picks as eval_arbiter_bank's re-implementation."""
    B = bank
    ns, how = eb.swap_cell()
    assert ns is not None, how
    note = {}
    out = eb.step_swap(B, B.lists, note, arms="a", cap=10 ** 6)
    ref, _ = ea.sanpier_arm("a", B.lists, B.scores, B.lm, B.form, B.key)
    want = {e["mid"]: ea.swap_to_front(B.lists[e["mid"]], e["lead"], e["chal"]) for e in ref}
    got = {m: L for m, L in out.items() if L != B.lists[m]}
    assert got == want and len(got) > 0
    assert set(got) <= B.blind and not set(got) & {m for m in B.lists if B.group(m) == "lib"}
    capped = eb.step_swap(B, B.lists, {}, arms="a", cap=15)   # 15 per 400 lists -> 2 of 60
    assert sum(capped[m] != B.lists[m] for m in B.lists) == min(len(ref), eb._scaled(B, 15)) == 2
    ab = eb.step_swap(B, B.lists, {}, arms="ab", cap=10 ** 6)
    refb, _ = ea.sanpier_arm("b", B.lists, B.scores, B.lm, B.form, B.key)
    assert sum(ab[m] != B.lists[m] for m in B.lists) == len(ref) + len(refb)


def test_swap_skipped_when_e160_failed(bank):
    B = bank
    old = B.e160
    try:
        B.e160 = {"status": "error"}
        note = {}
        assert eb.step_swap(B, B.lists, note) == B.lists and "swap_skipped" in note
    finally:
        B.e160 = old


def test_arbiter_matches_the_gate(bank):
    B = bank
    note = {}
    out = eb.step_arb(B, B.lists, note, k=5, ceil=0.65, cap=None)
    fired = {m for m in B.lists if out[m] != B.lists[m]}
    want = {m for m in B.lists if m not in B.blind and ea.arbiter_fires(m, B.lists[m], B.scores, B.lm, 5, 0.65, False)}
    assert fired == want
    # after the swap, a swapped list is never touched again
    sw = eb.step_swap(B, B.lists, {}, arms="a", cap=10 ** 6)
    both = eb.step_arb(B, sw, {}, k=5, ceil=0.65, cap=None, scope="all")
    for m in B.lists:
        if sw[m][0] != B.lists[m][0]:
            assert both[m] == sw[m]


def test_w4a_and_wtr_reuse_the_cells(bank):
    B = bank
    R, W = eb.cell("rrf"), eb.cell("wtr")
    out = eb.step_rrf(B, B.lists, {}, mode="w4a")
    fams = tuple(R.RRF_DEFAULTS["RRF_FAMILIES"])
    for m, L in B.lists.items():
        if B.group(m) == "nonweak":
            assert out[m] == R._rrf_list(L, m, B.scores, fams, 10.0, 1.0, "gate", (2, 3))[0]
        else:
            assert out[m] == L
    out = eb.step_wtr(B, B.lists, {})
    for m, L in B.lists.items():
        if B.group(m) == "weak":
            assert out[m] == W._wtr_list(L, W._wtr_formulas(L, {}), m, B.scores, fams, 10.0, 1.0)[0]


def test_nlc_matches_eval_arbiter_bank(bank):
    """Same NLC lists as eval_arbiter_bank.apply_nlc when the gate uses the frozen library_max."""
    B = bank
    out = eb.step_nlc(B, B.lists, {})
    ref = ea.apply_nlc(dict(B.lists), B.lm_frozen, B.test_path)
    assert out == ref
    for m in B.lists:
        if B.lm_frozen[m] >= 0.5:
            assert out[m] == B.lists[m]


def test_external_scorer_rrf(bank, ext_file):
    B = bank
    free = eb.judge(B, eb.step_ext(B, B.lists, {}, name="orc", w=2.0), n_boot=300)["all"]
    assert free["gained"] > 0 and free["lost"] == 0 and free["precision"] == 1.0 and free["delta"] > 0
    lock = eb.step_ext(B, B.lists, {}, name="orc", w=2.0, lock=True)
    assert all(lock[m][0] == B.lists[m][0] for m in B.lists)
    assert eb.judge(B, lock, n_boot=100)["all"]["delta"] >= 0
    # a SMILES-keyed file loads to the same keys
    df = pd.read_parquet(ext_file)
    inv = {}
    for L in B.lists.values():
        for s in L:
            inv.setdefault(B.key[s], s)
    p2 = ext_file.parent / "orc_smiles.parquet"
    df.assign(smiles=[inv[k] for k in df.mkey]).drop(columns=["mkey"]).to_parquet(p2, index=False)
    assert eb.load_ext(p2, keyfn) == B.ext["orc"]


def test_learned_reranker_cv(bank, tmp_path):
    B = bank
    F = eb.ltr_frame(B)
    assert F["X"].shape == (sum(len(B.lists[m]) for m in B.mids), len(F["features"]))
    assert "v10_z" in F["features"] and "ext_orc_rank" in F["features"]
    folds = eb._folds(B.mids, 0)
    assert sorted(collections.Counter(folds.values()).values()) == [12] * 5
    assert eb._folds(B.mids, 1) != folds
    for kind in ("lgbm", "plr"):
        note = {}
        out = eb.step_ltr(B, B.lists, note, kind=kind, repeats=2)
        r = eb.judge(B, out, n_boot=300)["all"]
        assert r["delta"] > 0, (kind, r)            # the oracle-like ext column and v10 carry the truth
        assert len(note["ltr"]["repeat_deltas"]) == 2
        lock = eb.step_ltr(B, B.lists, {}, kind=kind, lock=True, repeats=1)
        assert all(lock[m][0] == B.lists[m][0] for m in B.lists)
        nl = eb.step_ltr(B, B.lists, {}, kind=kind, scope="nonlib", repeats=1)
        assert all(nl[m] == B.lists[m] for m in B.lists if B.group(m) == "lib")
    with pytest.raises(ValueError):
        eb.step_ltr(B, {m: L[::-1] for m, L in B.lists.items()}, {})
    info = eb.ltr_save(B, tmp_path / "ltr")
    assert (tmp_path / "ltr" / "ltr_lgbm.txt").stat().st_size < 1_000_000
    plr = json.loads((tmp_path / "ltr" / "ltr_plr.json").read_text())
    assert len(plr["coef"]) == len(plr["features"]) == len(F["features"])
    assert info["lgb_top_gain"] and info["rows"] > 0
    # the saved LightGBM model reproduces its predictions from the text file
    import lightgbm as lgb
    m2 = lgb.Booster(model_file=str(tmp_path / "ltr" / "ltr_lgbm.txt"))
    assert np.all(np.isfinite(m2.predict(F["X"][:20])))


def test_main_end_to_end(dump, ext_file, tmp_path, monkeypatch):
    import casmi.metric as cm
    monkeypatch.setattr(cm, "mkeys", lambda smi, n_jobs=None: keyfn(list(smi)))
    md = tmp_path / "res.md"
    st = dump["dir"] / "bank_stage_times.json"
    assert not st.exists()
    # a kernel cell label with a dash the repo style bans must not reach the report
    st.write_text(json.dumps([{"n": 35, "label": "# Cell 36: e160 " + chr(0x2014) + " strat", "s": 99.0, "ok": True}]))
    rc = eb.main([str(dump["dir"]), "--truth", str(dump["truth"]), "--test", str(dump["test"]),
                  "--ext", f"orc={ext_file}", "--ext-ws", "1", "--boot", "300", "--ltr-repeats", "1",
                  "--md", str(md), "--ltr-save", str(tmp_path / "ltr")])
    assert rc == 0
    rep = json.loads((dump["dir"] / "bank_all_eval.json").read_text())
    assert not [n for n, r in rep["arms"].items() if "error" in r], {n: r.get("error") for n, r in rep["arms"].items()}
    text = md.read_text()
    for name in rep["arms"]:
        assert f"| {name} |" in text
    assert chr(0x2014) not in text and "Caveat" in text and "e160 - strat" in text
    st.unlink()
    assert rep["recall"]["splits"]["all"]["n"] == N_MOL and rep["ltr_model"]["rows"] > 0
    assert rep["arms"]["swap_a15"]["notes"]["swap_impl"].startswith("sanpier cell 41 verbatim")


def test_list_arms_and_selection(capsys):
    assert eb.main(["--list-arms", "--ext", "hj=x.parquet"]) == 0
    out = capsys.readouterr().out
    assert "ext:hj@w0.5_lock" in out and "ltr_plr_lock" in out and "nlc+swap_a15" in out


def test_weak_dump_overrides(dump, tmp_path):
    import shutil
    d = tmp_path / dump["dir"].name
    shutil.copytree(dump["dir"], d)
    some = sorted(pd.read_csv(d / "submission_pre_rrf.csv").molecule_id)[:5]
    (d / "w4_weak.json").write_text(json.dumps({"weak": some}))
    B = eb.load_bank(d, truth=dump["truth"], test=dump["test"], keyfn=keyfn)
    assert B.weak == set(some) and any("kernel dump" in n for n in B.info["notes"])


@pytest.mark.data("data/processed/bank/bank_truth.parquet", "data/processed/bank_np/bank_truth.parquet")
def test_pick_bank_by_ids():
    v1 = set(pd.read_parquet(eb.BANK_DIRS["v1"] / "bank_truth.parquet").molecule_id)
    npb = set(pd.read_parquet(eb.BANK_DIRS["np"] / "bank_truth.parquet").molecule_id)
    assert eb.pick_bank(v1, "casmi26-0527-bank_v1") == "v1"
    assert eb.pick_bank(npb, "casmi26-0527-bank-np_v1") == "np"
    assert eb.pick_bank(set(), "casmi26-0527-bank-np_v2") == "np"


def test_no_em_dash_in_the_script():
    assert chr(0x2014) not in (ROOT / "scripts" / "eval_bank_all.py").read_text(encoding="utf-8")
    assert chr(0x2014) not in Path(__file__).read_text(encoding="utf-8")
    assert not math.isnan(eb.Z90)


def test_kernel_tail_dump_and_consistency(dump, tmp_path):
    """The bank kernel's stacked tail (fork -> NLC -> swap arm a cap 15) rebuilt with the reference implementations
    (eval_arbiter_bank.apply_nlc / sanpier_arm): the harness reproduces it list for list, reads the kernel's weak group,
    library_max and stage times from bank_dump.json / bank_stage_times.json, and flags a perturbed list."""
    import shutil
    d = tmp_path / "casmi26-0527-bank-v1_v1"
    shutil.copytree(dump["dir"], d)
    B0 = eb.load_bank(d, truth=dump["truth"], test=dump["test"], keyfn=keyfn)
    fork = B0.lists
    nlc = ea.apply_nlc(dict(fork), B0.lm_frozen, dump["test"])
    elig, _ = ea.sanpier_arm("a", nlc, B0.scores, B0.lm, B0.form, B0.key)
    final = dict(nlc)
    for e in elig[:eb._scaled(B0, 15)]:
        final[e["mid"]] = ea.swap_to_front(nlc[e["mid"]], e["lead"], e["chal"])
    eb_ = {a: ea.sanpier_arm(a, nlc, B0.scores, B0.lm, B0.form, B0.key)[0] for a in ("a", "b")}

    def write(name, lists):
        pd.DataFrame({"molecule_id": list(lists), "smiles": [";".join(v) for v in lists.values()]}).to_csv(d / name, index=False)

    write("bank_lists_fork.csv", fork)
    write("bank_lists_nlc.csv", nlc)
    write("bank_lists_final.csv", final)
    (d / "bank_swap_all.json").write_text(json.dumps(eb_))
    kweak = sorted(B0.weak)[:-1]                        # the kernel's own weak group (one fewer than recomputed)
    (d / "bank_dump.json").write_text(json.dumps({
        "weak": {"weak_group": kweak, "nlc_weak": sorted(m for m, v in B0.lm_frozen.items() if v < 0.5)},
        "library_max": {"max_e160": B0.lm, "frozen_evidence": B0.lm_frozen}}))
    (d / "bank_stage_times.json").write_text(json.dumps([{"n": 0, "label": "# setup", "s": 12.5},
                                                         {"n": 1, "label": "# e160", "s": 3600.0}]))
    B = eb.load_bank(d, truth=dump["truth"], test=dump["test"], keyfn=keyfn)
    assert B.weak == set(kweak) and B.info["stages"][1] == ["cell 1: # e160", None, 3600.0]
    assert "bank_lists_nlc.csv" in B.layers and "bank_lists_final.csv" in B.layers
    c = eb.consistency(B, eb.registry(ltr=False))
    assert c["nlc"]["identical"] == c["nlc"]["lists"] == N_MOL
    assert c["nlc+swap_a15"]["identical"] == N_MOL
    assert c["swap_eligible"]["a"]["kernel"] == c["swap_eligible"]["a"]["both"] == c["swap_eligible"]["a"]["offline"]
    assert c["weak_group"] == {"kernel": len(kweak), "recomputed": len(kweak) + 1, "both": len(kweak)}
    assert c["nlc_gate"]["both"] == c["nlc_gate"]["kernel"]
    m0 = next(iter(nlc))
    write("bank_lists_nlc.csv", dict(nlc, **{m0: nlc[m0][::-1]}))
    B2 = eb.load_bank(d, truth=dump["truth"], test=dump["test"], keyfn=keyfn)
    assert eb.consistency(B2, eb.registry(ltr=False))["nlc"]["differ"] == [m0]


def test_npq_split(dump, tmp_path):
    """npq = the top quarter of the evaluated truths by NP_Score, when the truth carries np_score."""
    t = pd.read_parquet(dump["truth"])
    t["np_score"] = np.linspace(-3.0, 2.0, len(t))
    tp = tmp_path / "truth_np.parquet"
    t.to_parquet(tp)
    B = eb.load_bank(dump["dir"], truth=tp, test=dump["test"], keyfn=keyfn, n_jobs=1)
    thr = float(pd.Series(t.np_score.values).quantile(0.75))
    assert B.npq == set(t.molecule_id[t.np_score >= thr].astype(str))
    assert 0 < len(B.npq) <= len(t) // 4 + 1
    assert all(B.in_split(m, "npq") == (m in B.npq) for m in B.mids)
    j = eb.judge(B, B.lists, 50)
    assert j["npq"]["n"] == len(B.npq) and j["npq"]["delta"] == 0.0
