"""Offline tests of the VA-insert cell (scripts/make_va_insert.py) on a synthetic /kaggle layout."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_va_insert as mvi  # noqa: E402

PROTON = 1.007276452091
# p = sigmoid(s1 - s2 - 2): margin 3 -> 0.73, margin 0 -> 0.12
MODEL = {"features": list(mvi.FEATURES), "intercept": -2.0, "coef": [0.0, 1.0, 0.0]}


def _layout(tmp: Path) -> tuple[Path, Path, Path]:
    work, inp, comp = tmp / "working", tmp / "input", tmp / "input" / "comp"
    for d in (work, comp, inp / "casmi-db-va-compact"):
        d.mkdir(parents=True, exist_ok=True)
    # tier: four rows near 300.10 (n_seeds 5, 2, 2, 2) and one far away
    # plus one n_seeds = 1 row (E5 windows only: VA_MIN_SEEDS = 1)
    va = pd.DataFrame({
        "ik14": ["AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB", "CCCCCCCCCCCCCC", "DDDDDDDDDDDDDD", "FFFFFFFFFFFFFF",
                 "EEEEEEEEEEEEEE"],
        "smiles": ["OCC(O)c1ccccc1O", "CCCCO", "CCCCCO", "CCCCCCO", "CCCCCCCCO", "CCCCCCCO"],
        "formula": ["x"] * 6,
        "mono_mass": [300.0995, 300.1000, 300.1001, 300.1002, 300.1003, 305.0],
        "seed_id": np.array([0, 1, 2, 3, 4, 4], np.int32), "rule": np.zeros(6, np.int16),
        "n_seeds": np.array([5, 2, 2, 2, 1, 9], np.int32), "n_pairs": np.array([6, 2, 2, 2, 1, 9], np.int32)})
    va.to_parquet(inp / "casmi-db-va-compact" / "mass_0300.parquet", index=False)
    pd.DataFrame({"seed_id": np.arange(5, dtype=np.int32), "pubmed_count": np.array([1, 2, 3, 4, 5], np.int32)}
                 ).to_parquet(inp / "casmi-db-va-compact" / "seeds.parquet", index=False)
    # test: m1 weak (positive, no library), m2 negative, m3 library match
    M = 300.1
    pd.DataFrame({"molecule_id": ["m1", "m1", "m2", "m3"], "spectrum_id": ["s1", "s2", "s3", "s4"],
                  "adduct": ["[M+H]+", "[M+Na]+", "[M-H]-", "[M+H]+"],
                  "ionization_mode": ["positive", "positive", "negative", "positive"],
                  "precursor_mz": [M + PROTON, M + 22.989220700091, M - PROTON, M + PROTON]}
                 ).to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "smiles": ["CCO"] * 3}).to_csv(comp / "sample_submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "smiles": ["c1ccccc1;CC;CCC", "CN;CCN", "CO;CCO"]}
                 ).to_csv(work / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": ["m1", "m2", "m3"], "library_max": [0.3, 0.2, 0.95]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    return work, inp, comp


def _run(work: Path, inp: Path, comp: Path, monkeypatch, elapsed_h: float | None = None, glob: dict | None = None,
         **cfg) -> dict:
    c = dict(mvi.DEFAULT_CFG, **cfg)
    monkeypatch.setenv("VA_WORK_DIR", str(work))
    monkeypatch.setenv("VA_INPUT_DIR", str(inp))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": True, "COMP": comp, **(glob or {})}
    if elapsed_h is not None:                      # the fork's NB_T0: notebook start
        import time
        g["NB_T0"] = time.time() - elapsed_h * 3600
    exec(compile(mvi.cell_source(c, MODEL), "va_cell", "exec"), g)  # noqa: S102
    return g["VA_STATE"]


def _lists(work: Path) -> dict[str, list[str]]:
    df = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
    return {m: x.split(";") for m, x in zip(df.molecule_id, df.smiles)}


def test_rank2_insert_weak_only(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5)
    assert st["status"] == "applied", st
    assert st["weak"] == 1 and st["eligible"] == 1 and st["rank1_changed"] == 0
    L = _lists(work)
    assert L["m1"] == ["c1ccccc1", "OCC(O)c1ccccc1O", "CC", "CCC"]
    assert L["m2"] == ["CN", "CCN"] and L["m3"] == ["CO", "CCO"]
    assert (work / "submission_pre_va.csv").is_file()
    rep = json.loads((work / "va_insert_report.json").read_text())
    assert rep["inserted_n_seeds"] == {"5": 1}
    assert not (work / "submission.csv.va_tmp").exists()


def test_threshold_and_modes(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, VA_T=0.9)        # p = 0.73 < 0.9: nothing changes
    assert st["status"].startswith("no list changed") and (work / "submission.csv").read_bytes() == before
    st = _run(work, inp, comp, monkeypatch, VA_MODE="rank3", VA_T=0.5)
    assert _lists(work)["m1"] == ["c1ccccc1", "CC", "OCC(O)c1ccccc1O", "CCC"]
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_MODE="replace", VA_T1=0.6)
    assert st["rank1_changed"] == 1
    assert _lists(work)["m1"] == ["OCC(O)c1ccccc1O", "c1ccccc1", "CC", "CCC"]
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_MODE="replace", VA_T1=0.8, VA_T2=0.5)   # below 0.8: rank-2 fallback
    assert st["rank1_changed"] == 0 and _lists(work)["m1"][1] == "OCC(O)c1ccccc1O"


def test_failure_keeps_fork_file(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    for f in (inp / "casmi-db-va-compact").iterdir():
        os.remove(f)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    assert st["status"].startswith("failed") and "not attached" in st["error"]
    assert (work / "submission.csv").read_bytes() == before


def test_cell_has_no_local_paths_or_em_dash():
    src = mvi.cell_source(dict(mvi.DEFAULT_CFG), MODEL)
    compile(src, "va_cell", "exec")
    assert "/home/" not in src and "/root/" not in src and "\u2014" not in src
    assert "VA_MODE = 'rank2'" in src                       # default: the fork's rank 1 never changes


def test_no_evidence_file_no_weak_group(tmp_path, monkeypatch):
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    os.remove(work / "frozen_candidate_evidence.parquet")
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    assert st["weak"] == 0 and st["status"].startswith("no eligible")
    assert (work / "submission.csv").read_bytes() == before


def test_control2_same_molecules_as_rank2(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _layout(tmp_path)
    base = _lists(work)
    before = (work / "submission.csv").read_bytes()
    st2 = _run(work, inp, comp, monkeypatch, VA_T=0.0)
    L2 = _lists(work)
    (work / "submission.csv").write_bytes(before)
    stc = _run(work, inp, comp, monkeypatch, VA_MODE="control2", VA_T=0.0)
    Lc = _lists(work)
    assert stc["status"] == "applied" and stc["rank1_changed"] == 0 and stc["eligible"] == st2["eligible"]
    assert Lc["m1"] == ["c1ccccc1", "C", "CC", "CCC"]           # methane at rank 2
    changed = lambda L: {m for m in L if L[m] != base[m]}       # noqa: E731
    assert changed(Lc) == changed(L2) == {"m1"}
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert [d["action"] for d in dec] == ["control2_inserted"]


_STUB = '''
import numpy as np


class _Conf:
    weights = {"ls": 1.0}
    calib_coef = {"gap": 1.0}


class VAScorer:
    def __init__(self):
        self.conf = _Conf()

    @classmethod
    def from_files(cls, ckpt, conf, device="auto", n_jobs=1):
        return cls()

    def encode(self, spec, deadline=None):
        return int(spec["molecule_id"].nunique())

    def prefetch(self, smiles):
        pass

    def rank(self, g, m):
        if FAIL:
            raise RuntimeError("stub failure")
        s = -g["n_seeds"].to_numpy(float)              # reverse of the n_seeds order; ties by ik14 as VAScorer
        o = np.lexsort((g["ik14"].astype(str).to_numpy(), -s))
        return g.iloc[o].assign(va_score=s[o]).reset_index(drop=True), 0.9
'''


def _joint_layout(inp: Path, fail: bool) -> None:
    code = inp / "casmi-code"
    (code / "casmi").mkdir(parents=True, exist_ok=True)
    (code / "configs").mkdir(parents=True, exist_ok=True)
    (code / "casmi" / "__init__.py").write_text("")
    (code / "casmi" / "va_score.py").write_text(f"FAIL = {fail}\n" + _STUB)
    (code / "configs" / "va_score.yaml").write_text("weights: {ls: 1.0}\n")
    enc = inp / "casmi-encoder-models" / "encoder" / "v1"
    enc.mkdir(parents=True, exist_ok=True)
    (enc / "encoder_e1_focal_con.pt").write_bytes(b"stub")


def test_joint_score_reorders_window(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint")
    assert st["joint"]["status"] == "ok", st["joint"]
    assert st["ranked"] == {"joint": 1} and st["status"] == "applied"
    # the stub prefers fewer seeds, ties by ik14: B (CCCCO) first
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCO", "CC", "CCC"]
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert dec[0]["p"] == 0.9 and dec[0]["s1"] == 2
    assert (work / "va_joint_child_status.json").is_file()


def test_joint_failure_falls_back_to_nseeds(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=True)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint")
    assert st["joint"]["status"].startswith("failed") and st["ranked"] == {"nseeds_fallback": 1}
    assert _lists(work)["m1"] == ["c1ccccc1", "OCC(O)c1ccccc1O", "CC", "CCC"]
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_JOINT_FALLBACK="skip")
    assert st["ranked"] == {"skipped": 1} and st["actions"].get("joint_missing") == 1


def test_build_on_other_base_keeps_base_cells(monkeypatch):
    """--base e160: the base's cells unchanged (plain: nothing else), the VA cell appended last, the
    COMMIT_MODE rewrite touches one line only."""
    base = {"cells": [{"cell_type": "markdown", "source": ["# e160\n"], "metadata": {}},
                      {"cell_type": "code", "source": ["COMMIT_MODE = 'smoke'         # note\n", "x = 1\n"],
                       "outputs": [{"output_type": "stream", "text": "old"}], "execution_count": 3,
                       "metadata": {}}],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    seen = []

    def fake_fork_notebook(refresh=False, base="0527"):
        seen.append(base)
        return json.loads(json.dumps(base_nb)), {}

    base_nb = base
    monkeypatch.setattr(mvi, "fork_notebook", fake_fork_notebook)
    plain = mvi.build(dict(mvi.DEFAULT_CFG), MODEL, base="e160", plain=True)
    assert seen == ["e160"] and len(plain["cells"]) == 2
    assert mvi.code_sha(plain) == mvi.code_sha(base) and plain["cells"][1]["outputs"] == []
    assert plain["metadata"]["va_insert"]["fork"] == "jnliang/" + mvi.BASES["e160"]["slug"]
    assert plain["metadata"]["va_insert"]["appended"] == 0
    full = mvi.build(dict(mvi.DEFAULT_CFG, VA_SCORE="joint"), MODEL, base="e160")
    assert len(full["cells"]) == 3 and full["cells"][-1]["id"] == "va-insert"
    assert "VA_SCORE = 'joint'" in mvi._src(full["cells"][-1])
    assert [mvi._src(c) for c in full["cells"][:2]] == [mvi._src(c) for c in plain["cells"]]
    fast = mvi.build(dict(mvi.DEFAULT_CFG), MODEL, commit_mode="fast", base="e160")
    assert fast["metadata"]["va_insert"]["edited_fork_cells"] == [1]
    assert mvi._src(fast["cells"][1]).splitlines()[1] == "x = 1"


_ICE_STUB = """
import json, os
SC = {'CCCCO': 0.1, 'CCCCCO': 0.2, 'CCCCCCO': 0.9, 'OCC(O)c1ccccc1O': 0.0}
FAIL = %r
def build_ice_input(test_df, cands_by_mid, covered_only=True):
    if FAIL:
        raise RuntimeError('stub ICEBERG failure')
    by = {}
    for r in test_df.itertuples(index=False):
        by.setdefault(str(r.molecule_id), []).append(r)
    out = []
    for mid, cands in cands_by_mid.items():
        sp = [dict(adduct=r.adduct, mode=r.ionization_mode, prec=float(r.precursor_mz)) for r in by.get(str(mid), [])
              if not covered_only or (r.ionization_mode == 'positive' and r.adduct in ('[M+H]+', '[M+Na]+'))]
        out.append(dict(mid=str(mid), spectra=sp, cands=list(cands)))
    return out
def run_ice(pkg_dir, items, workdir='/tmp/x', device='cuda', budget_s=1, site='', extra_args=(), grace_s=300, log=print):
    os.makedirs(workdir, exist_ok=True)
    out = {it['mid']: {c: SC.get(c) for c in it['cands']} for it in items}
    json.dump({'status': 'ok', 'n_scored': sum(len(v) for v in out.values())}, open(os.path.join(workdir, 'ice_out.json.meta.json'), 'w'))
    return out
"""

_GL_STUB = """
def run_gl(pkg_dir, items, workdir='/tmp/x', device='cuda', budget_s=1, site='', wheels=None, extra_args=(), grace_s=300,
           log=print):
    return {it['mid']: {c: None for c in it['cands']} for it in items}     # GLACIER covers nothing here
"""


def _fwd_layout(inp: Path, fail: bool = False) -> None:
    ice = inp / "casmi26-iceberg"
    (ice / "wheels").mkdir(parents=True, exist_ok=True)
    (ice / "fuse.py").write_text(_ICE_STUB % fail)
    (ice / "ice_runner.py").write_text("")
    gl = inp / "casmi26-glacier"
    gl.mkdir(parents=True, exist_ok=True)
    (gl / "gl_fuse.py").write_text(_GL_STUB)
    (gl / "gl_runner.py").write_text("")


def test_joint2_fused_top_row_inserted(tmp_path, monkeypatch):
    """Joint order B, C, D, A (stub: fewer seeds first); ICEBERG favours D: 1.374 x joint + 0.893 x z_ice puts D
    (CCCCCCO) first, inserted at rank 2 with the joint p."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    pytest.importorskip("packaging")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    _fwd_layout(inp)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_FWD=True)
    assert st["fwd"]["status"] == "ok", st["fwd"]
    assert st["fwd"]["fused"] == {"covered": 1, "reordered": 1, "top_changed": 1}
    assert st["fwd"]["gl"]["wall_s"] >= 0 and st["fwd"]["ice_mols"] == 1 and st["fwd"]["gl_mols"] == 0
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCCCO", "CC", "CCC"]
    top = pd.read_csv(work / "va_joint2_top10.csv")
    assert list(top.sort_values("fused_pos").smiles) == ["CCCCCCO", "CCCCCO", "CCCCO", "OCC(O)c1ccccc1O"]
    assert (top.p == 0.9).all()
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert dec[0]["p"] == 0.9 and dec[0]["action"] == "rank2_inserted"


def test_joint2_fails_closed_to_joint_order(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    _fwd_layout(inp, fail=True)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_FWD=True)
    assert st["fwd"]["status"].startswith("failed") and st["status"] == "applied"
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCO", "CC", "CCC"]          # the joint top row
    # below the threshold nothing is sent to the forward models
    (work / "submission.csv").write_text("molecule_id,smiles\nm1,c1ccccc1;CC;CCC\nm2,CN;CCN\nm3,CO;CCO\n")
    st = _run(work, inp, comp, monkeypatch, VA_T=0.95, VA_SCORE="joint", VA_FWD=True)
    assert st["fwd"]["status"] == "skipped: nothing to score" and st["changed"] == 0


def test_e5_rows_and_nseeds_fallback(tmp_path, monkeypatch):
    """VA_MIN_SEEDS = 1 adds the n_seeds = 1 row to the window; the 'nseeds' fallback keeps only n_seeds >= 2 rows."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_MIN_SEEDS=1)
    assert st["windows"]["rows"] == 5 and _lists(work)["m1"][1] == "CCCCCCCCO"   # stub: fewest seeds first
    before = "molecule_id,smiles\nm1,c1ccccc1;CC;CCC\nm2,CN;CCN\nm3,CO;CCO\n"
    (work / "submission.csv").write_text(before)
    _joint_layout(inp, fail=True)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_MIN_SEEDS=1)
    assert st["ranked"] == {"nseeds_fallback": 1} and _lists(work)["m1"][1] == "OCC(O)c1ccccc1O"
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert dec[0]["n_window"] == 4


def test_windows_read_only_needed_row_groups(tmp_path, monkeypatch):
    """_va_windows on a shard with many row groups equals a plain filter of the whole shard."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    d = tmp_path / "tier"
    d.mkdir()
    rng = np.random.default_rng(0)
    mm = np.sort(rng.uniform(300.0, 310.0, 5000))
    df = pd.DataFrame({"ik14": [f"K{i:013d}" for i in range(5000)], "smiles": ["C" * (1 + i % 7) for i in range(5000)],
                       "formula": "x", "mono_mass": mm, "seed_id": np.zeros(5000, np.int32),
                       "rule": np.zeros(5000, np.int16), "n_seeds": rng.integers(1, 4, 5000).astype(np.int32),
                       "n_pairs": np.ones(5000, np.int32)})
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), d / "mass_0300.parquet", row_group_size=100)
    monkeypatch.setenv("VA_WORK_DIR", str(tmp_path))
    g = {"__name__": "__main__"}
    exec(compile(mvi.cell_source(dict(mvi.DEFAULT_CFG, VA_ON=False, VA_MIN_SEEDS=1), MODEL), "va_cell", "exec"), g)  # noqa: S102
    tier = g["_VATier"](str(d))
    masses = {"a": float(mm[100]), "b": float(mm[2500]), "c": float(mm[4995])}      # spans row-group edges
    W = g["_va_windows"](tier, masses, 1)
    for m, M in masses.items():
        lo, hi = M / (1 + 8e-6), M / (1 - 4e-6)
        ref = df[(df.mono_mass >= lo) & (df.mono_mass <= hi)]
        assert list(W[m].ik14) == list(ref.ik14) and len(ref) > 0
    assert len(pq.ParquetFile(d / "mass_0300.parquet").metadata.to_dict()["row_groups"]) == 50


def test_session_guards(tmp_path, monkeypatch):
    """Notebook-elapsed guards: > 8.5 h no insert; > 8.0 h v5 path (n_seeds >= 2, configs/va_score.yaml) and no
    ICEBERG / GLACIER; > 7.75 h E5 path without ICEBERG / GLACIER; the step budget ends at VA_FWD_END_S."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    pytest.importorskip("packaging")
    work, inp, comp = _layout(tmp_path)
    _joint_layout(inp, fail=False)
    _fwd_layout(inp)
    before = (work / "submission.csv").read_bytes()
    e5 = dict(VA_T=0.0, VA_SCORE="joint", VA_FWD=True, VA_MIN_SEEDS=1, VA_SCORE_CONFIG="configs/va_score_e5.yaml")
    st = _run(work, inp, comp, monkeypatch, elapsed_h=8.6, **e5)
    assert st["status"].startswith("skipped: notebook elapsed 8.6") and st["session"]["t0_source"] == "NB_T0"
    assert (work / "submission.csv").read_bytes() == before
    st = _run(work, inp, comp, monkeypatch, elapsed_h=8.1, **e5)      # e5 config absent here: the v5 path is used
    assert st["session"]["late_path"] and st["session"]["min_seeds"] == 2 and st["joint"]["status"] == "ok"
    assert st["windows"]["rows"] == 4 and st["fwd"]["status"].startswith("skipped: notebook elapsed")
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCO", "CC", "CCC"]                    # joint top, no fusion
    (work / "submission.csv").write_bytes(before)
    (inp / "casmi-code" / "configs" / "va_score_e5.yaml").write_text("weights: {ls: 1.0}\n")
    st = _run(work, inp, comp, monkeypatch, elapsed_h=7.8, **e5)
    assert not st["session"]["late_path"] and st["windows"]["rows"] == 5 and st["session"]["fwd"] == "skipped: elapsed"
    assert _lists(work)["m1"][1] == "CCCCCCCCO"
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, elapsed_h=7.7, VA_FWD_END_S=7.7 * 3600 + 100, **e5)
    assert st["fwd"]["status"] == "skipped: no time left" and st["fwd"]["budget_s"] < 100
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, elapsed_h=7.7, VA_BUDGET_S=3900, **e5)
    assert st["fwd"]["status"] == "ok" and st["fwd"]["budget_s"] == 1200                # min(20 min, 8.25 h - 7.7 h)
    assert 7.69 < st["session"]["elapsed_h_at_entry"] < 7.71


# VA-NW (docs/FABLE_LEVERS_1207C.md 2.4): non-weak molecules with library_max < 0.825, any polarity
_G, _H, _I, _J1, _J2 = ("CCCCCCCCCCO", "CCCCCCCCCCCO", "CCCCCCCCCCCCO", "CCCCCCCCCCCCCO", "CCCCCCCCCCCCCCO")
_A = "OCC(O)c1ccccc1O"
_NW_BASE = {"m1": "c1ccccc1;CC;CCC", "m2": "CN;CCN;CCCN", "m3": "CO;CCO", "m4": f"CS;CCS;CCCS;CCCCS;{_G}",
            "m5": "CF;CCF", "m6": f"CCl;{_J1};CCCl"}


def _nw_layout(tmp: Path) -> tuple[Path, Path, Path]:
    """m1 weak (A, p 0.73; rows 2-3 D, C); m2 negative-only, I alone (p 0.73, rank 2); m3 library 0.95; m4 dual,
    G over H (p 0.27, rank 3, G at rank 5 in the list: moved); m5 negative-only, I again (same p, later: duplicate
    key); m6 dual, J1 over J2 (p 0.12) already at rank 2 (left)."""
    work, inp, comp = _layout(tmp)
    va = pd.DataFrame({"ik14": ["GGGGGGGGGGGGGG", "HHHHHHHHHHHHHH", "IIIIIIIIIIIIII", "JJJJJJJJJJJJJA", "JJJJJJJJJJJJJB"],
                       "smiles": [_G, _H, _I, _J1, _J2], "formula": ["x"] * 5,
                       "mono_mass": [312.0, 312.0001, 315.0, 318.0, 318.0001],
                       "seed_id": np.array([0, 1, 2, 1, 0], np.int32), "rule": np.zeros(5, np.int16),
                       "n_seeds": np.array([3, 2, 3, 2, 2], np.int32), "n_pairs": np.array([3, 2, 3, 2, 2], np.int32)})
    va.to_parquet(inp / "casmi-db-va-compact" / "mass_0310.parquet", index=False)
    rows = [("m1", "[M+H]+", "positive", 300.1 + PROTON), ("m1", "[M+Na]+", "positive", 300.1 + 22.989220700091),
            ("m2", "[M-H]-", "negative", 315.0 - PROTON), ("m3", "[M+H]+", "positive", 300.1 + PROTON),
            ("m4", "[M+H]+", "positive", 312.0 + PROTON), ("m4", "[M-H]-", "negative", 312.0 - PROTON),
            ("m5", "[M-H]-", "negative", 315.0 - PROTON), ("m6", "[M+H]+", "positive", 318.0 + PROTON),
            ("m6", "[M-H]-", "negative", 318.0 - PROTON)]
    pd.DataFrame({"molecule_id": [r[0] for r in rows], "spectrum_id": [f"s{i}" for i in range(len(rows))],
                  "adduct": [r[1] for r in rows], "ionization_mode": [r[2] for r in rows],
                  "precursor_mz": [r[3] for r in rows]}).to_parquet(comp / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": list(_NW_BASE), "smiles": ["CCO"] * 6}).to_csv(comp / "sample_submission.csv", index=False)
    pd.DataFrame({"molecule_id": list(_NW_BASE), "smiles": list(_NW_BASE.values())}).to_csv(work / "submission.csv",
                                                                                            index=False)
    pd.DataFrame({"molecule_id": list(_NW_BASE), "library_max": [0.3, 0.2, 0.95, 0.5, 0.1, 0.4]}
                 ).to_parquet(work / "frozen_candidate_evidence.parquet", index=False)
    return work, inp, comp


def _base_lists() -> dict[str, list[str]]:
    return {m: x.split(";") for m, x in _NW_BASE.items()}


def _check_invariants(work: Path) -> None:
    """rank 1 unchanged everywhere; the library-protected list byte-identical; a VA key written for one molecule only."""
    from collections import Counter

    base, L = _base_lists(), _lists(work)
    assert all(L[m][0] == base[m][0] for m in base)
    rows = {r.split(",")[0]: r for r in (work / "submission.csv").read_text().splitlines()[1:]}
    assert rows["m3"] == "m3,CO;CCO"
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert "m3" not in {d["molecule_id"] for d in dec}
    n = Counter(k for d in dec for k in set(d.get("written") or []))
    assert n and all(c == 1 for c in n.values()), n


def test_nw_placement_and_weak_rows(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_NW=True, VA_WEAK_EXTRA=2)
    assert st["status"] == "applied" and st["rank1_changed"] == 0, st
    L, base = _lists(work), _base_lists()
    assert L["m1"] == ["c1ccccc1", _A, "CCCCCCO", "CCCCCO", "CC", "CCC"]       # weak: VA rows 1-3 at ranks 2-4
    assert L["m2"] == ["CN", _I, "CCN", "CCCN"]                               # negative-only, p 0.73: rank 2
    assert L["m4"] == ["CS", "CCS", _G, "CCCS", "CCCCS"]                       # p 0.27: moved up from rank 5 to 3
    assert L["m5"] == base["m5"] and L["m6"] == base["m6"]                     # duplicate key; already at rank 2
    nw = st["nw"]
    assert (nw["eligible_weak"], nw["eligible_nonweak"], nw["nonweak_negative_only"], nw["nonweak_dual"],
            nw["protected"]) == (1, 4, 2, 2, 1)
    assert nw["placement"] == {"rank2": 1, "rank3": 1, "inserted": 1, "moved": 1, "left": 1, "below": 0, "dup_key": 1}
    assert nw["nonweak"]["changed"] == 2 and nw["weak"]["changed"] == 1
    assert nw["nonweak"]["changed_by_polarity"] == {"neg": 1, "dual": 1}
    assert st["weak_extra"] == {"inserted": 2, "k": 2}
    dec = {d["molecule_id"]: d for d in json.loads((work / "va_insert_decisions.json").read_text())}
    assert dec["m5"]["action"] == "nw_dup_key" and dec["m6"]["action"] == "nw_left_r2"
    assert dec["m2"]["branch"] == "nonweak" and dec["m2"]["polarity"] == "neg" and dec["m2"]["lib_max"] == 0.2
    _check_invariants(work)
    rep = json.loads((work / "va_insert_report.json").read_text())
    assert rep["config"]["nw"] is True and rep["nw"]["placement"]["rank2"] == 1


def test_nw_thresholds_and_exercise(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_NW=True, VA_NW_T3=0.3)
    L, base = _lists(work), _base_lists()
    assert L["m4"] == base["m4"] and st["nw"]["placement"]["below"] == 1        # p 0.27 < 0.3: nothing
    assert L["m6"] == base["m6"] and st["nw"]["placement"]["left"] == 1         # left whatever p
    assert L["m1"] == ["c1ccccc1", _A, "CC", "CCC"]                             # VA_WEAK_EXTRA = 0: row 1 only
    _check_invariants(work)
    # commit exercise (not the rerun): the same eligibility, rank-3 threshold 0, rank-2 threshold kept
    (work / "submission.csv").write_bytes(before)
    c = dict(mvi.DEFAULT_CFG, VA_T=0.9, VA_NW=True, VA_NW_T3=0.3)
    monkeypatch.setenv("VA_WORK_DIR", str(work))
    monkeypatch.setenv("VA_INPUT_DIR", str(inp))
    monkeypatch.delenv("KAGGLE_IS_COMPETITION_RERUN", raising=False)
    g = {"__name__": "__main__", "IS_RERUN": False, "COMP": comp}
    exec(compile(mvi.cell_source(c, MODEL), "va_cell", "exec"), g)  # noqa: S102
    st = g["VA_STATE"]
    assert st["exercise"] and st["eligible"] == 5 and st["nw"]["t3"] == 0.0
    L = _lists(work)
    assert L["m4"] == ["CS", "CCS", _G, "CCCS", "CCCCS"] and L["m1"][1] == _A
    _check_invariants(work)


def test_nw_control_methane_at_the_same_positions(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    sa = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_NW=True, VA_WEAK_EXTRA=2)
    La = _lists(work)
    (work / "submission.csv").write_bytes(before)
    sc = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_NW=True, VA_WEAK_EXTRA=2, VA_NW_CONTROL=True)
    Lc, base = _lists(work), _base_lists()
    assert Lc["m1"] == La["m1"]                                                  # weak inserts kept
    assert Lc["m2"] == ["CN", "C", "CCN", "CCCN"]
    assert Lc["m4"] == ["CS", "CCS", "C", "CCCS", "CCCCS", _G]
    assert {m for m in base if Lc[m] != base[m]} == {m for m in base if La[m] != base[m]} == {"m1", "m2", "m4"}
    assert sc["nw"]["placement"] == sa["nw"]["placement"] and sc["nw"]["control"] and not sa["nw"]["control"]
    assert all(Lc[m][0] == base[m][0] for m in base) and Lc["m3"] == base["m3"]
    dec = {d["molecule_id"]: d for d in json.loads((work / "va_insert_decisions.json").read_text())}
    assert dec["m2"]["written"] is None and dec["m1"]["written"] == [mvi_ik(_A), mvi_ik("CCCCCCO"), mvi_ik("CCCCCO")]


def mvi_ik(smi: str) -> str:
    from rdkit import Chem

    return Chem.MolToInchiKey(Chem.MolFromSmiles(smi))[:14]


def test_nw_off_keeps_old_behaviour(tmp_path, monkeypatch):
    """Without VA_NW the non-weak lists are not touched (and m3 stays protected) on the same layout."""
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5)
    L, base = _lists(work), _base_lists()
    assert st["eligible"] == 1 and "nw" not in st and L["m1"] == ["c1ccccc1", _A, "CC", "CCC"]
    assert all(L[m] == base[m] for m in base if m != "m1")


def test_nw_fwd_skips_negative_only(tmp_path, monkeypatch):
    """ICEBERG / GLACIER only for molecules with a positive spectrum: the negative-only m2 / m5 are not sent."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    pytest.importorskip("packaging")
    work, inp, comp = _nw_layout(tmp_path)
    _joint_layout(inp, fail=False)
    _fwd_layout(inp)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.0, VA_SCORE="joint", VA_FWD=True, VA_NW=True, VA_WEAK_EXTRA=2)
    assert st["status"] == "applied" and st["fwd"]["status"] == "ok", st.get("fwd")
    assert st["nw"]["fwd_todo"] == {"weak": 1, "nonweak": 2, "negative_only_skipped": 2}
    assert st["fwd"]["molecules"] == 3 and st["fwd"]["covered"] == 3
    _check_invariants(work)


# E4-both (docs/FABLE_LEVERS_1207C.md row 2): rank-1 promotion at E5 joint p >= VA_E4_P in both groups
_E5 = {"VA_SCORE": "joint", "VA_SCORE_CONFIG": "configs/va_score_e5.yaml"}


def _e4_layout(tmp: Path) -> tuple[Path, Path, Path]:
    """_nw_layout with the joint stub (p 0.9 everywhere) and an E5 config: m1 weak, top B (CCCCO); m2 non-weak,
    library 0.2, I; m4 non-weak, library 0.5, H; m5 I again (duplicate key); m6 non-weak, library 0.4, J1 already at
    rank 2."""
    work, inp, comp = _nw_layout(tmp)
    _joint_layout(inp, fail=False)
    (inp / "casmi-code" / "configs" / "va_score_e5.yaml").write_text("weights: {ls: 1.0}\n")
    return work, inp, comp


def _e4_check(work: Path, off: dict[str, list[str]], promoted: set[str]) -> None:
    """Promoted lists = the E4-off lists with ranks 1 and 2 swapped (the fork's leader at rank 2); others as off;
    the library-protected m3 untouched; a VA key written for one molecule only."""
    from collections import Counter

    L, base = _lists(work), _base_lists()
    for m in base:
        if m in promoted:
            assert L[m] == [off[m][1], off[m][0]] + off[m][2:] and L[m][1] == base[m][0], (m, L[m], off[m])
        else:
            assert L[m] == off[m], (m, L[m], off[m])
    assert L["m3"] == base["m3"]
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    n = Counter(k for d in dec for k in set(d.get("written") or []))
    assert n and all(c == 1 for c in n.values()), n


def test_e4_both_promotes_in_both_groups(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _e4_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    cfg = dict(VA_T=0.5, VA_NW=True, VA_WEAK_EXTRA=2, **_E5)
    st0 = _run(work, inp, comp, monkeypatch, **cfg)                       # E4 off: the VA-NW v3 placement
    off = _lists(work)
    assert st0["rank1_changed"] == 0 and "e4" not in st0
    assert off["m1"] == ["c1ccccc1", "CCCCO", "CCCCCO", "CCCCCCO", "CC", "CCC"]
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_E4_P=0.7, **cfg)
    assert st["status"] == "applied" and st["rank1_changed"] == 3, st
    # m1 weak; m2 / m6 library < 0.5 (m6: J1 moved up from rank 2); m4 library 0.5 and H not the fork's insert: rank 2
    _e4_check(work, off, {"m1", "m2", "m6"})
    L = _lists(work)
    assert L["m1"] == ["CCCCO", "c1ccccc1", "CCCCCO", "CCCCCCO", "CC", "CCC"]    # weak rows 2-3 below the leader
    assert L["m4"] == ["CS", _H, "CCS", "CCCS", "CCCCS", _G] and L["m6"] == [_J1, "CCl", "CCCl"]
    assert st["e4"] == {"p": 0.7, "nw_lib": 0.5, "status": "on", "final_list": "submission.csv", "before_vt": False,
                        "promoted": 3, "by": {"weak": 1, "no_lib_hit": 2, "nonweak_blocked": 1}}
    assert st["nw"]["placement"]["e4_rank1"] == 2 and "e4_rank1" not in st0["nw"]["placement"]
    dec = {d["molecule_id"]: d["action"] for d in json.loads((work / "va_insert_decisions.json").read_text())}
    assert dec == {"m1": "e4_rank1_inserted", "m2": "nw_e4_rank1_inserted", "m4": "nw_rank2_inserted",
                   "m5": "nw_dup_key", "m6": "nw_e4_rank1_moved"}
    rep = json.loads((work / "va_insert_report.json").read_text())
    assert rep["config"]["e4_p"] == 0.7 and rep["config"]["e4_nw_lib"] == 0.5
    # threshold: p 0.9 < 0.95, nothing promoted
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_E4_P=0.95, **cfg)
    assert st["rank1_changed"] == 0 and st["e4"]["promoted"] == 0 and _lists(work) == off


def test_e4_nonweak_fork_vt_insert_key(tmp_path, monkeypatch):
    """m4 (library 0.5): promoted only when H is the fork's own VT / AN2 insert, i.e. at ranks 1-2 of its final list
    (submission_pre_strat.csv when present) and absent from its submission_before_vt.csv list."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    work, inp, comp = _e4_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    cfg = dict(VA_T=0.5, VA_NW=True, VA_E4_P=0.7, **_E5)
    strat = dict(_NW_BASE, m4=f"CS;{_H};CCS;CCCS")
    pd.DataFrame({"molecule_id": list(strat), "smiles": list(strat.values())}).to_csv(
        work / "submission_pre_strat.csv", index=False)
    bv = dict(_NW_BASE, m4="CS;CCS;CCCS")
    pd.DataFrame({"molecule_id": list(bv), "smiles": list(bv.values())}).to_csv(
        work / "submission_before_vt.csv", index=False)
    st = _run(work, inp, comp, monkeypatch, **cfg)
    assert st["e4"]["final_list"] == "submission_pre_strat.csv" and st["e4"]["before_vt"]
    assert st["e4"]["by"] == {"weak": 1, "no_lib_hit": 2, "vt_insert": 1}
    assert _lists(work)["m4"] == [_H, "CS", "CCS", "CCCS", "CCCCS", _G]
    # H already in the before_vt list: not the fork's insert, VA-NW rank 2
    (work / "submission.csv").write_bytes(before)
    bv["m4"] = f"CS;CCS;CCCS;{_H}"
    pd.DataFrame({"molecule_id": list(bv), "smiles": list(bv.values())}).to_csv(
        work / "submission_before_vt.csv", index=False)
    st = _run(work, inp, comp, monkeypatch, **cfg)
    assert st["e4"]["by"]["nonweak_blocked"] == 1 and _lists(work)["m4"] == ["CS", _H, "CCS", "CCCS", "CCCCS", _G]
    # no pre_strat file: the final list is submission.csv, whose ranks 1-2 (CS, CCS) are in before_vt
    (work / "submission.csv").write_bytes(before)
    os.remove(work / "submission_pre_strat.csv")
    bv["m4"] = "CS;CCS;CCCS"
    pd.DataFrame({"molecule_id": list(bv), "smiles": list(bv.values())}).to_csv(
        work / "submission_before_vt.csv", index=False)
    st = _run(work, inp, comp, monkeypatch, **cfg)
    assert st["e4"]["final_list"] == "submission.csv" and st["e4"]["by"]["nonweak_blocked"] == 1
    assert _lists(work)["m4"][:2] == ["CS", _H]


def test_e4_needs_e5_joint_p(tmp_path, monkeypatch):
    """No promotion with the n_seeds p, the v5 config, the late (v5) path or a fused top row other than the joint one."""
    pytest.importorskip("rdkit")
    pytest.importorskip("torch")
    pytest.importorskip("packaging")
    work, inp, comp = _layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_E4_P=0.7)               # n_seeds p 0.73
    assert st["e4"]["status"].startswith("off: needs the joint score") and st["rank1_changed"] == 0
    assert _lists(work)["m1"] == ["c1ccccc1", "OCC(O)c1ccccc1O", "CC", "CCC"]
    _joint_layout(inp, fail=False)
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_E4_P=0.7, VA_SCORE="joint")     # v5 config
    assert st["e4"]["status"].startswith("off") and st["rank1_changed"] == 0
    (inp / "casmi-code" / "configs" / "va_score_e5.yaml").write_text("weights: {ls: 1.0}\n")
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, elapsed_h=8.1, VA_T=0.5, VA_E4_P=0.7, **_E5)  # late path: v5 config
    assert st["session"]["late_path"] and st["e4"]["status"].startswith("off") and st["rank1_changed"] == 0
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_E4_P=0.7, **_E5)
    assert st["e4"]["status"] == "on" and _lists(work)["m1"] == ["CCCCO", "c1ccccc1", "CC", "CCC"]
    # ICEBERG moves D to the top: the joint p is not the fused row's, no promotion
    _fwd_layout(inp)
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_E4_P=0.7, VA_FWD=True, **_E5)
    assert st["fwd"]["fused"]["top_changed"] == 1 and st["e4"]["promoted"] == 0 and st["rank1_changed"] == 0
    assert _lists(work)["m1"] == ["c1ccccc1", "CCCCCCO", "CC", "CCC"]


def test_e4_with_a_control_arm_is_refused(tmp_path, monkeypatch):
    import argparse

    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    for extra in ({"VA_NW": True, "VA_NW_CONTROL": True}, {"VA_MODE": "control2"}):
        st = _run(work, inp, comp, monkeypatch, VA_T=0.5, VA_E4_P=0.7, **extra)
        assert st["status"].startswith("failed") and "VA_E4_P with a control arm" in st["error"]
        assert (work / "submission.csv").read_bytes() == before
    # build time: the CLI refuses the same and a non-E5 score
    ns = {"mode": None, "t": None, "t1": None, "t2": None, "score": "joint", "budget": None, "win": None,
          "no_exercise": False, "score_config": "configs/va_score_e5.yaml", "e4_p": 0.7}
    cfg = mvi._cfg(argparse.Namespace(**ns, nw=True))
    assert cfg["VA_E4_P"] == 0.7 and cfg["VA_E4_NW_LIB"] == 0.5 and cfg["VA_NW"] and cfg["VA_WEAK_EXTRA"] == 2
    for bad in ({"nw_control": True}, {"mode": "control2"}, {"score": "nseeds"},
                {"score_config": "configs/va_score.yaml"}):
        with pytest.raises(SystemExit):
            mvi._cfg(argparse.Namespace(**{**ns, **bad}))
    src = mvi.cell_source(dict(mvi.DEFAULT_CFG), MODEL)
    assert "VA_E4_P = None" in src and "VA_E4_NW_LIB = 0.5" in src


def test_nw_weak_rank3_rows_4_5_and_weak_off(tmp_path, monkeypatch):
    """v4: weak branch at rank 3 with VA rows 2-3 at ranks 4-5, non-weak unchanged; VA_WEAK = False: no weak insert."""
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    st = _run(work, inp, comp, monkeypatch, VA_MODE="rank3", VA_T=0.1, VA_NW=True, VA_WEAK_EXTRA=2)
    L, base = _lists(work), _base_lists()
    assert L["m1"] == ["c1ccccc1", "CC", _A, "CCCCCCO", "CCCCCO", "CCC"]
    assert L["m2"] == ["CN", _I, "CCN", "CCCN"] and L["m4"] == ["CS", "CCS", _G, "CCCS", "CCCCS"]
    assert st["weak_extra"] == {"inserted": 2, "k": 2} and st["nw"]["weak"]["actions"] == {"rank3_inserted": 1}
    _check_invariants(work)
    (work / "submission.csv").write_bytes(before)
    st = _run(work, inp, comp, monkeypatch, VA_MODE="rank3", VA_T=0.1, VA_NW=True, VA_WEAK_EXTRA=2, VA_WEAK=False)
    L = _lists(work)
    assert L["m1"] == base["m1"] and L["m2"] == ["CN", _I, "CCN", "CCCN"] and L["m4"] == ["CS", "CCS", _G, "CCCS", "CCCCS"]
    nw = st["nw"]
    assert nw["eligible_weak"] == 0 and nw["eligible_nonweak"] == 4 and nw["protected"] == 1 and not nw["weak_on"]
    assert "weak_extra" not in st or st["weak_extra"].get("inserted", 0) == 0
    dec = json.loads((work / "va_insert_decisions.json").read_text())
    assert {d["branch"] for d in dec} == {"nonweak"}
    _check_invariants(work)


def test_swap_guard_takes_back_e160_scored_inserts(tmp_path, monkeypatch):
    """The swap cell (stacked last) takes challengers only from strings the e160 cell scored. With its export present,
    a VA list that inserted such a string is taken back whole (weak extra rows included); a moved row (the fork's
    own string) is kept; without the export nothing changes."""
    pytest.importorskip("rdkit")
    work, inp, comp = _nw_layout(tmp_path)
    before = (work / "submission.csv").read_bytes()
    cfg = dict(VA_MODE="rank3", VA_T=0.1, VA_NW=True, VA_WEAK_EXTRA=2)
    st = _run(work, inp, comp, monkeypatch, **cfg)
    plain = _lists(work)
    assert "swap_guard" not in st and plain["m2"] == ["CN", _I, "CCN", "CCCN"]
    (work / "submission.csv").write_bytes(before)
    S = {"_v10_out": {"m2": {_I: 0.4, "CN": 0.1}, "m4": {_G: 0.9}}, "_v9_out": {"m1": {"CCCCCO": 1.0}},
         "_cp_out": None, "_v11_out": {}, "_audit": {"status": "applied"}}
    st = _run(work, inp, comp, monkeypatch, glob={"_C2_E160_STATE": S}, **cfg)
    L, base = _lists(work), _base_lists()
    assert L["m1"] == base["m1"] and L["m2"] == base["m2"]                    # inserted strings e160 scored: taken back
    assert L["m4"] == plain["m4"] == ["CS", "CCS", _G, "CCCS", "CCCCS"]       # moved: the fork's own string, kept
    assert {m: L[m] for m in L if m not in ("m1", "m2")} == {m: plain[m] for m in plain if m not in ("m1", "m2")}
    assert st["swap_guard"] == {"changed": 3, "reverted": 2, "checked": True}
    assert st["actions"]["swap_scored_kept"] == 2 and st["changed"] == 1
    dec = {d["molecule_id"]: d for d in json.loads((work / "va_insert_decisions.json").read_text())}
    assert dec["m2"]["action"] == "swap_scored_kept" and dec["m2"]["action_before_guard"] == "nw_rank2_inserted"
    assert dec["m1"]["written"] is None and dec["m2"]["written"] is None
    _check_invariants(work)


def _fake_stack_parts(monkeypatch):
    """A 3-cell stand-in base (cell 1 = 'e160'), make_swap's patch / cell / sha replaced by stubs."""
    import make_swap as ms

    nb0 = {"cells": [{"cell_type": "markdown", "source": "# base", "metadata": {}, "id": "c00"},
                      {"cell_type": "code", "source": "E160 = 1\n", "metadata": {}, "id": "c01",
                       "outputs": [], "execution_count": None},
                      {"cell_type": "code", "source": "STRAT = 1\n", "metadata": {}, "id": "c02",
                       "outputs": [], "execution_count": None}],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    monkeypatch.setattr(mvi, "fork_notebook", lambda refresh=False, base="0527": (json.loads(json.dumps(nb0)), {}))
    monkeypatch.setattr(ms.mr, "E160_INDEX", 1)
    monkeypatch.setattr(ms, "patch_e160_cell", lambda src: src + "EXPORT = 1\n")
    monkeypatch.setattr(ms, "swap_cell_source", lambda: "SWAP = 1\n")
    return nb0


def test_stack_swap_appends_swap_last_and_guards_the_va_cell(monkeypatch):
    base = _fake_stack_parts(monkeypatch)
    old_cell = mvi.cell_source(dict(mvi.DEFAULT_CFG), MODEL).replace(mvi.swap_guard_block(), "")
    assert mvi.SWAP_GUARD_ANCHOR in old_cell and "swap guard" not in old_cell     # a VA cell built before the guard
    nb = json.loads(json.dumps(base))
    nb["cells"] += [{"cell_type": "code", "source": "NLC = 1\n", "metadata": {}, "id": "nlc-rerank"},
                    {"cell_type": "code", "source": old_cell, "metadata": {}, "id": "va-insert"}]
    nb["metadata"]["va_insert"] = {"base": "0527", "appended": 1, "edited_fork_cells": []}
    out = mvi.stack_swap(nb)
    ids = [c["id"] for c in out["cells"]]
    assert ids == ["c00", "c01", "c02", "nlc-rerank", "va-insert", "c2-swap"]
    src = [mvi._src(c) for c in out["cells"]]
    assert src[1] == "E160 = 1\nEXPORT = 1\n" and src[0] == "# base" and src[2] == "STRAT = 1\n"
    assert src[3] == "NLC = 1\n" and src[5] == "SWAP = 1\n"
    assert src[4] == mvi.cell_source(dict(mvi.DEFAULT_CFG), MODEL)               # = a VA cell built with the guard
    assert out["metadata"]["va_insert"]["edited_fork_cells"] == [1] and out["metadata"]["va_insert"]["swap_guard"]
    assert out["metadata"]["swap"]["stacked_on"] == ["nlc-rerank", "va-insert"]
    assert mvi._nb_cfg(out)["VA_DATASET"] == mvi.DEFAULT_CFG["VA_DATASET"]        # read from the VA cell, not the last
    assert mvi._src(nb["cells"][4]) == old_cell                                    # input untouched
    with pytest.raises(AssertionError):
        mvi.stack_swap(out)                                                        # already stacked
    bad = json.loads(json.dumps(nb))
    bad["cells"][2]["source"] = "STRAT = 2\n"
    with pytest.raises(AssertionError):
        mvi.stack_swap(bad)                                                        # another base cell changed

