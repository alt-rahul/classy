"""W6 NEG-GL cell (scripts/negl_cell.py, inlined verbatim into the notebook by scripts/make_negl.py).

Only the pure rerank / rank-1 logic, the runner items and the fail-closed driver are tested; GLACIER-PosNeg (third-party
weights) runs only inside the Kaggle kernel, so ``_ng_score`` is replaced by a stub.
"""

from __future__ import annotations

import collections
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("negl_cell_under_test", SCRIPTS / "negl_cell.py")
CFG = dict(N.NEGL_DEFAULTS, NEGL_R1=True)               # the rank-1 gate under test (off by default)


def _fake_chem(formulas: dict[str, str]):
    return (lambda s: formulas.get(s)), (lambda s: s.upper() if s else None)


def test_rank1_gate_is_off_by_default():
    assert N.NEGL_DEFAULTS['NEGL_R1'] is False and N.NEGL_DEFAULTS['NEGL_MODE'] == 'apply'


def test_z1_matches_numpy_ddof1_and_missing_is_zero():
    v = [1.0, 2.0, 4.0, None, float("nan")]
    z = N._ng_z1(v)
    x = np.array([1.0, 2.0, 4.0])
    ref = (x - x.mean()) / x.std(ddof=1)
    assert z[:3] == pytest.approx(list(ref))
    assert z[3:] == [0.0, 0.0]
    assert N._ng_z1([3.0, None]) == [0.0, 0.0]
    assert N._ng_z1([2.0, 2.0]) == [0.0, 0.0]


def test_rerank_two_member_group_never_flips_with_lam_le_1():
    smis, f = ["a", "b"], ["F", "F"]
    assert N._ng_rerank(smis, f, {"a": 0.0, "b": 1.0}, 1.0) == [0, 1]
    assert N._ng_rerank(smis, f, {"a": 0.0, "b": 1.0}, 1.5) == [1, 0]


def test_rerank_keeps_slots_of_each_formula_group():
    smis = ["a", "x", "b", "y", "c"]
    f = ["F", "G", "F", "G", "F"]
    gl = {"a": 0.1, "b": 0.2, "c": 0.9, "x": 0.5}            # y unscored: G has one scored member -> untouched
    order = N._ng_rerank(smis, f, gl, 1.0)
    assert [smis[i] for i in order][1] == "x" and [smis[i] for i in order][3] == "y"
    assert sorted(order[i] for i in (0, 2, 4)) == [0, 2, 4]
    assert [smis[i] for i in order][::2] == ["a", "c", "b"]    # c's GL lead beats b, not the base lead of a


def _lists_case():
    # one list: leader L1 (formula F), challenger C (F, rank 4), others
    L = ["L1", "P", "Q", "Cx", "R"]
    form = {"L1": "F", "P": "F", "Q": "G", "Cx": "F", "R": "G"}
    return L, form


def test_rank1_fires_only_with_margin_zmargin_and_agreement():
    L, form = _lists_case()
    formula, key = _fake_chem(form)
    gl = {"m1": {"L1": 0.10, "P": 0.12, "Q": 0.11, "Cx": 0.40, "R": 0.09}}
    agree3 = [{"m1": {"L1": 0.1, "Cx": 0.2}}, {"m1": {"L1": 0.1, "Cx": 0.2}}, {"m1": {"L1": 0.1, "Cx": 0.2}},
              {"m1": {"L1": 0.3, "Cx": 0.2}}]
    new, fired, st = N._ng_apply({"m1": L}, ["m1"], gl, agree3, formula, key, CFG)
    assert st["r1_fired"] == 1 and fired[0]["chal"] == "Cx" and fired[0]["agree"] == 3
    assert new["m1"][:2] == ["Cx", "L1"]
    assert collections.Counter(new["m1"]) == collections.Counter(L)
    # 2 of 4 agree: no rank-1 change
    agree2 = agree3[:2] + [{"m1": {"L1": 0.3, "Cx": 0.2}}] * 2
    new2, fired2, _ = N._ng_apply({"m1": L}, ["m1"], gl, agree2, formula, key, CFG)
    assert not fired2 and (new2.get("m1") or L)[0] == "L1"
    # small GL margin: no change
    gl_small = {"m1": {"L1": 0.10, "P": 0.12, "Q": 0.11, "Cx": 0.13, "R": 0.09}}
    _, fired3, _ = N._ng_apply({"m1": L}, ["m1"], gl_small, agree3, formula, key, CFG)
    assert not fired3
    # locked by the swap: no rank-1 change; ranks 2-25 may still move
    new4, fired4, _ = N._ng_apply({"m1": L}, ["m1"], gl, agree3, formula, key, CFG, r1_locked={"m1"})
    assert not fired4 and (new4.get("m1") or L)[0] == "L1"
    # ranks 2-25 already fused (GL-ALL) and no rank-1 fire: list unchanged
    new5, _, st5 = N._ng_apply({"m1": L}, ["m1"], gl, agree2, formula, key, CFG, r2_skip={"m1"})
    assert "m1" not in new5 and st5["r2_skipped"] == 1


def test_rank1_never_on_same_key_or_other_formula_and_cap():
    L = ["L1", "l1", "D"]
    form = {"L1": "F", "l1": "F", "D": "H"}
    formula, key = _fake_chem(form)                            # 'l1' has L1's metric key; D another formula
    gl = {"m": {"L1": 0.0, "l1": 0.9, "D": 0.9}}
    agree = [{"m": {"L1": 0.0, "l1": 1.0, "D": 1.0}}] * 4
    _, fired, _ = N._ng_apply({"m": L}, ["m"], gl, agree, formula, key, CFG)
    assert not fired
    # cap: many eligible lists, NEGL_R1_CAP fire (largest GL margin first)
    lists, gls, n4 = {}, {}, [{}, {}, {}, {}]
    for i in range(10):
        m = f"m{i}"
        lists[m] = ["A", "B", "C", "D"]
        gls[m] = {"A": 0.0, "B": 0.3 + 0.01 * i, "C": 0.05, "D": 0.02}
        for d in n4:
            d[m] = {"A": 0.0, "B": 1.0}
    formula2, key2 = _fake_chem({s: "F" for s in "ABCD"})
    new, fired, st = N._ng_apply(lists, list(lists), gls, n4, formula2, key2, dict(CFG, NEGL_R1_CAP=3))
    assert st["r1_eligible"] == 10 and [e["mid"] for e in fired] == ["m9", "m8", "m7"]
    for m, Lm in new.items():
        assert collections.Counter(Lm) == collections.Counter(lists[m])


def test_only_first_25_move():
    L = [f"s{i}" for i in range(30)]
    form = {s: "F" for s in L}
    formula, key = _fake_chem(form)
    gl = {"m": {s: (1.0 if s == "s28" else 0.1 * (i % 3)) for i, s in enumerate(L)}}
    new, _, _ = N._ng_apply({"m": L}, ["m"], gl, [{}, {}, {}, {}], formula, key, CFG)
    out = new.get("m", L)
    assert out[25:] == L[25:] and out[0] == "s0"


def test_items_keep_negative_spectra_only_and_map_adducts():
    df = pd.DataFrame([
        dict(molecule_id="m1", ionization_mode="negative", adduct="[M+CH2O2-H]-", ms2_mzs=[50.0, 60.0],
             ms2_normalized_intensities=[1.0, 0.5], precursor_mz=200.0, instrument_type="Orbitrap",
             collision_energy_ev=[20.0], collision_energy_orig="20", collision_energy_orig_units="eV"),
        dict(molecule_id="m1", ionization_mode="positive", adduct="[M+H]+", ms2_mzs=[50.0], ms2_normalized_intensities=[1.0],
             precursor_mz=156.0, instrument_type="Orbitrap", collision_energy_ev=[20.0], collision_energy_orig="20",
             collision_energy_orig_units="eV"),
        dict(molecule_id="m2", ionization_mode="positive", adduct="[M+H]+", ms2_mzs=[50.0], ms2_normalized_intensities=[1.0],
             precursor_mz=156.0, instrument_type="Orbitrap", collision_energy_ev=None, collision_energy_orig=None,
             collision_energy_orig_units=None)])
    items = N._ng_items(df, {"m1": ["CCO", "OCC", "CCO"], "m2": ["CC"]})
    assert len(items) == 1 and items[0]["mid"] == "m1" and items[0]["cands"] == ["CCO", "OCC"]
    sp = items[0]["spectra"]
    assert len(sp) == 1 and sp[0]["adduct"] == "[M+CHO2]-" and sp[0]["mode"] == "negative" and sp[0]["ce_ev"] == [20.0]


def test_wrapper_overrides_is_covered(tmp_path):
    orig = tmp_path / "gl_runner.py"
    orig.write_text("COV = ('[M+H]+',)\n\ndef is_covered(sp):\n    return sp.get('adduct') in COV\n\n"
                    "def plan(sp):\n    return is_covered(sp)\n\ndef main():\n    return 0\n")
    w = tmp_path / "w.py"
    w.write_text(N._NG_WRAPPER.format(orig=str(orig)))
    mod = _load("w6_wrapper_test", w)
    assert mod.G.plan({"mode": "negative", "adduct": "[M-H]-"})
    assert not mod.G.plan({"mode": "positive", "adduct": "[M+H]+"})
    assert not mod.G.plan({"mode": "negative", "adduct": "[M+Na]+"})


# --- driver ----------------------------------------------------------------------------------------------------

def _work(tmp_path, neg_mids, dual_mids, lists):
    rows = []
    for m in lists:
        modes = ["negative"] if m in neg_mids else (["negative", "positive"] if m in dual_mids else ["positive"])
        for md in modes:
            rows.append(dict(molecule_id=m, ionization_mode=md, adduct="[M-H]-" if md == "negative" else "[M+H]+",
                             ms2_mzs=[50.0, 60.0], ms2_normalized_intensities=[1.0, 0.5], precursor_mz=180.0,
                             instrument_type="Orbitrap", collision_energy_ev=[20.0], collision_energy_orig="20",
                             collision_energy_orig_units="eV"))
    comp = tmp_path / "comp"
    comp.mkdir()
    pd.DataFrame(rows).to_parquet(comp / "test.parquet")
    work = tmp_path / "work"
    work.mkdir()
    pd.DataFrame({"molecule_id": list(lists), "smiles": [";".join(v) for v in lists.values()]}).to_csv(
        work / "submission.csv", index=False)
    return comp, work


# isomers C6H12O6-like are not needed: three same-formula alcohols (C4H10O) and one other formula
ISO = ["CCCCO", "CC(C)CO", "CCC(C)O", "CC(C)(C)O"]
OTHER = "c1ccccc1"


def _state(lists, better="CC(C)(C)O"):
    d = {m: {s: (1.0 if s == better else 0.0) for s in L} for m, L in lists.items()}
    return {"_v10_out": d, "_v9_out": d, "_cp_out": d, "_v11_out": d, "_audit": {"status": "applied"}}


def test_run_rerun_writes_and_keeps_multisets(tmp_path, monkeypatch):
    lists = {"n1": ISO + [OTHER], "n2": [OTHER] + ISO, "p1": ISO + [OTHER]}
    comp, work = _work(tmp_path, {"n1", "n2"}, set(), lists)

    def fake_score(items, cfg, work_, device, budget, inp="/kaggle/input", log=print):
        sc = {it["mid"]: {c: (0.9 if c == "CC(C)(C)O" else 0.1 + 0.01 * i) for i, c in enumerate(it["cands"])} for it in items}
        return sc, {"mols_scored": len(sc), "cands_scored": sum(map(len, sc.values()))}
    monkeypatch.setattr(N, "_ng_score", fake_score)
    monkeypatch.setenv("KAGGLE_IS_COMPETITION_RERUN", "1")
    g = {"COMP": str(comp), "_C2_E160_STATE": _state(lists), "NB_T0": __import__("time").time() - 3600}
    au = N._ng_run(dict(CFG), str(work), g)
    out = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
    new = {m: s.split(";") for m, s in zip(out.molecule_id, out.smiles)}
    assert au["reason"] is None and au["targets"] == 2
    assert new["p1"] == lists["p1"]                              # positive list untouched
    assert new["n1"][0] == "CC(C)(C)O" and new["n1"][1] == "CCCCO"   # rank 1 moved (all four agree, GL margin)
    assert new["n2"][0] == OTHER                                   # leader's formula has no group: rank 1 stays
    for m in lists:
        assert collections.Counter(new[m]) == collections.Counter(lists[m])
    assert (work / "submission_pre_negl.csv").is_file()
    assert json.loads((work / "negl_audit.json").read_text())["rank1_changed"] == 1


def test_run_fail_closed_and_commit_dry_run(tmp_path, monkeypatch):
    lists = {"n1": ISO + [OTHER], "d1": ISO}
    comp, work = _work(tmp_path, {"n1"}, {"d1"}, lists)
    before = (work / "submission.csv").read_bytes()

    def boom(*a, **k):
        raise RuntimeError("runner exploded")
    monkeypatch.setattr(N, "_ng_score", boom)
    monkeypatch.setenv("KAGGLE_IS_COMPETITION_RERUN", "1")
    g = {"COMP": str(comp), "_C2_E160_STATE": _state(lists)}
    au = N._ng_run(dict(CFG), str(work), g)
    assert au["reason"].startswith("error") and (work / "submission.csv").read_bytes() == before
    # session guard
    g2 = dict(g, NB_T0=__import__("time").time() - 9 * 3600)
    au2 = N._ng_run(dict(CFG), str(work), g2)
    assert "session" in au2["reason"] and (work / "submission.csv").read_bytes() == before
    # commit run: errors raise; a working scorer writes only the dry-run file, and the dual list is probed
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN")
    with pytest.raises(RuntimeError):
        N._ng_run(dict(CFG), str(work), g)
    seen = {}

    def fake_score(items, cfg, work_, device, budget, inp="/kaggle/input", log=print):
        seen["mids"] = sorted(it["mid"] for it in items)
        sc = {it["mid"]: {c: (0.9 if c == "CC(C)(C)O" else 0.1) for c in it["cands"]} for it in items}
        return sc, {"mols_scored": len(sc), "cands_scored": sum(map(len, sc.values()))}
    monkeypatch.setattr(N, "_ng_score", fake_score)
    au3 = N._ng_run(dict(CFG), str(work), g)
    assert seen["mids"] == ["d1", "n1"] and au3["to_score"] == {"targets": 1, "probe": 1}
    assert (work / "submission.csv").read_bytes() == before and (work / "negl_dryrun.csv").is_file()
    assert "probe_apply" in au3


def test_cell_source_compiles_without_em_dash():
    mk = _load("make_negl_under_test", SCRIPTS / "make_negl.py")
    src = mk.cell_source()
    compile(src, "negl", "exec")
    compile(mk.bank_source(), "negl_bank", "exec")
    assert "\u2014" not in src and "_ng_run(NEGL" in src
    assert "c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528" in src


def test_eval_negl_bank_on_a_synthetic_bank(tmp_path):
    """scripts/eval_negl_bank.py on the synthetic bank dump of tests/test_eval_bank_all.py: an oracle GL (truth high)
    never loses a rank-1 truth and does not lower MRR; every arm keeps the lists' members."""
    import sys
    sys.path.insert(0, str(SCRIPTS))
    sys.path.insert(0, str(SCRIPTS.parent / "tests"))
    import test_eval_bank_all as T
    E = _load("eval_negl_bank_under_test", SCRIPTS / "eval_negl_bank.py")
    dump = T.make_dump(tmp_path / "bank")
    tr = pd.read_parquet(dump["truth"])
    tk = dict(zip(tr.molecule_id, tr.ik14))
    sub = pd.read_csv(dump["dir"] / "submission_pre_rrf.csv")
    rows = []
    for m, x in zip(sub.molecule_id, sub.smiles):
        for i, s in enumerate(x.split(";")):
            k = T.mkey(s)
            rows.append(dict(bank="bank", molecule_id=m, mkey=k, ckpt="glacier_posneg_fold0",
                             score=0.9 if k == tk[m] else 0.1 + 0.01 * i))
    glp = tmp_path / "gl.parquet"
    pd.DataFrame(rows).to_parquet(glp, index=False)
    rep = E.run(dump["dir"], "neg", glp, n_boot=200, truth=dump["truth"], test=dump["test"], keyfn=T.keyfn)
    assert rep["targets"] > 0 and rep["gl_covered"] > 0
    for name, a in rep["arms"].items():
        assert a["r1_lost"] == 0 and a["delta_mrr_scope"] >= 0.0, (name, a)
    assert rep["arms"]["lam1.0_r1"]["r1_gained"] >= rep["arms"]["lam1.0"]["r1_gained"]
